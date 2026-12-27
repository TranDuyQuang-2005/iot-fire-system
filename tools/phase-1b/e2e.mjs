import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { createRequire } from 'node:module';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setTimeout as wait } from 'node:timers/promises';

const repo = fileURLToPath(new URL('../..', import.meta.url));
const out = path.resolve(process.env.ANTAM_TEST_OUTPUT);
const sourceTrace = new URL('../../docs/audit/phase-1a/evidence/phase0b-replay.json', import.meta.url);
const trace = JSON.parse(await readFile(sourceTrace, 'utf8'));
assert.equal(trace.source, 'SIMULATED');
const wire = trace.timeline.flatMap(f => f.frames);
const samples = wire.filter(f => f.channel === 'telemetry').slice(0, 6);
const fire = wire.find(f => f.channel === 'event' && f.payload.eventType === 'FIRE_DETECTED').payload;
const fixture = createRequire(path.resolve(process.env.ANTAM_TEST_DEPS, 'package.json'));
const load = name => import(pathToFileURL(fixture.resolve(name)).href);
const { default: Aedes } = await load('aedes');
const { default: EmbeddedPostgres } = await load('embedded-postgres');
const { connectAsync } = await load('mqtt');
const { HubConnectionBuilder, LogLevel } = createRequire(path.join(repo, 'frontend/package.json'))('@microsoft/signalr');
const host = '127.0.0.1';
const database = 'antam_phase_1b';
const principal = 'backend-stage';
const password = randomBytes(24).toString('hex');
const brokerSecret = randomBytes(24).toString('hex');
const deviceCode = i => 'SIM-E2E-' + String(i).padStart(3, '0');
const topic = (id, channel) => 'iot/fire/device/' + id + '/' + channel;
const names = Array.from({ length: 100 }, (_, i) => deviceCode(i));
const authorized = new Set(names);
const devicePasswords = new Map(names.map(code => [code,randomBytes(24).toString('hex')]));
const subscribers = new Set(['telemetry', 'event', 'command-response']);
const outputs = new Set(['command', 'event-ack']);
const stageClients = new Map();
let broker, server, backend, pg, started, sql, phase = 'initialization';
const hubs = [];
const accounts = {};
const telemetryDelivery = new Map(), receipts = new Map(), commandInbox = new Map();
const reconnect = {};
let mismatchedRealtime = 0;
const listen = async (socket, port = 0) => {
  await new Promise((resolve, reject) => {
    socket.once('error', reject);
    socket.listen(port, host, resolve);
  });
  return socket.address().port;
};
async function ephemeral() {
  const socket = createServer();
  const port = await listen(socket);
  await new Promise(resolve => socket.close(resolve));
  return port;
}
const pgPort = await ephemeral(), httpPort = await ephemeral(), mqttPort = await ephemeral();
const origin = 'http://' + host + ':' + httpPort;
const address = 'mqtt://' + host + ':' + mqttPort;

async function until(check, timeout = 25000) {
  const end = performance.now() + timeout;
  while (performance.now() < end) {
    const result = await Promise.resolve().then(check).catch(() => false);
    if (result) return result;
    await wait(40);
  }
  throw new Error('timeout in ' + phase);
}
async function health() {
  await until(async () => (await fetch(origin + '/health')).ok, 30000);
}
async function startup() {
  backend = spawn('dotnet', [path.join(repo, 'backend/bin/Debug/net9.0/IotFire.Api.dll')], {
    cwd: path.join(repo, 'backend/bin/Debug/net9.0'), windowsHide: true,
    stdio: ['ignore', 'ignore', 'ignore'],
    env: {
      Path: process.env.Path, SystemRoot: process.env.SystemRoot, TEMP: process.env.TEMP, TMP: process.env.TMP,
      ASPNETCORE_ENVIRONMENT: 'Staging', ASPNETCORE_URLS: origin, Staging__Tenancy: 'true',
      Database__Provider: 'Postgres', ConnectionStrings__DefaultConnection:
        'Host=' + host + ';Port=' + pgPort + ';Database=' + database + ';Username=phase1b;Password=' + password,
      Jwt__Key: password, SeedAdmin__Username: 'stage-admin', SeedAdmin__Password: password,
      Mqtt__Mode: 'local', Mqtt__Host: host, Mqtt__Port: String(mqttPort), Mqtt__UseTls: 'false',
      Mqtt__Username: principal, Mqtt__Password: brokerSecret,
      Firebase__Enabled: 'false', CommandTimeoutSeconds: '3', DeviceOfflineSeconds: '5',
      ...(process.env.ANTAM_STAGE_WEB ? { Staging__WebRoot:path.resolve(process.env.ANTAM_STAGE_WEB) } : {}),
      TelemetryPersistence__IntervalSeconds: '1', Logging__LogLevel__Default: 'Warning',
      TelemetryRetention__Enabled: 'false',
    },
  });
  await health();
}
async function stopBackend() {
  if (!backend || backend.exitCode !== null) return;
  const ended = once(backend, 'exit');
  backend.kill();
  await ended;
}
async function startBroker() {
  broker = Aedes();
  broker.authenticate = (client, username, bytes, done) => {
    const expectedPassword = username === principal ? brokerSecret : devicePasswords.get(username);
    if (!expectedPassword || bytes?.toString() !== expectedPassword) return done(null, false);
    client.stageIdentity = username;
    done(null, true);
  };
  const match = /^iot\/fire\/device\/(SIM-E2E-\d{3})\/([^/]+)$/;
  broker.authorizePublish = (client, packet, done) => {
    if (!client) return done(null);
    const parts = match.exec(packet.topic);
    const ok = parts && !packet.retain && (client.stageIdentity === principal
      ? authorized.has(parts[1]) && outputs.has(parts[2]) : parts[1] === client.stageIdentity && subscribers.has(parts[2]));
    done(ok ? null : new Error('stage ACL denied publish'));
  };
  broker.authorizeSubscribe = (client, subscription, done) => {
    const parts = match.exec(subscription.topic);
    const ok = client.stageIdentity === principal
      ? [...subscribers].some(channel => subscription.topic === topic('+', channel))
      : parts && parts[1] === client.stageIdentity && outputs.has(parts[2]);
    done(null, ok ? subscription : null);
  };
  server = createServer(broker.handle);
  await listen(server, mqttPort);
}
async function stopBroker() {
  if (!broker) return;
  const closed = new Promise(resolve => server.close(resolve));
  await new Promise(resolve => broker.close(resolve));
  await closed;
  broker = undefined;
}
async function connectDevice(code) {
  const client = await connectAsync(address, { username: code, password: devicePasswords.get(code), reconnectPeriod: 0, connectTimeout: 6000 });
  await client.subscribeAsync([topic(code,'event-ack'), topic(code,'command')]);
  client.on('message', (name, value) => {
    if (name.endsWith('/event-ack')) {
      const id = value.toString();
      const times = receipts.get(id) ?? [];
      times.push({ code, time: performance.now() });
      receipts.set(id, times);
    } else {
      const frame = JSON.parse(value);
      commandInbox.set(frame.commandId, { target: code, time: performance.now(), ...frame });
    }
  });
  stageClients.set(code, client);
  return client;
}
async function disconnectDevices() {
  await Promise.all([...stageClients.values()].map(client => client.endAsync(true)));
  stageClients.clear();
}
async function mqttPublish(client, id, suffix, payload) {
  await client.publishAsync(topic(id,suffix), JSON.stringify({ ...payload, deviceId:id }), { qos:1, retain:false });
}
async function auth(username) {
  const response = await fetch(origin + '/api/auth/login', { method:'POST', headers:{'Content-Type':'application/json'},
    body:JSON.stringify({ username, password }) });
  assert.equal(response.status,200);
  accounts[username] = (await response.json()).accessToken;
}
function request(user, route, method = 'GET', data) {
  return fetch(origin + route, {
    method, headers: { Authorization:'Bearer ' + accounts[user], 'Content-Type':'application/json' },
    ...(data === undefined ? {} : { body:JSON.stringify(data) }),
  });
}
async function openHubs() {
  for (const [username, token] of Object.entries(accounts)) {
    if (username === 'stage-admin') continue;
    const home = username.endsWith('-b') ? 1 : 0;
    const hub = new HubConnectionBuilder().withUrl(origin + '/iotHub', { accessTokenFactory:() => token })
      .configureLogging(LogLevel.None).build();
    hub.on('TelemetryUpdated', data => {
      if (names.indexOf(data.deviceId) % 2 !== home) mismatchedRealtime++;
      if (username === 'owner-a' || username === 'owner-b')
        telemetryDelivery.set(data.deviceId + ':' + data.bootId + ':' + data.sequence, {
          time:performance.now(), receivedAt:Date.parse(data.receivedAt), state:data.systemState,
        });
    });
    for (const event of ['AlertCreated','FireDetected','DeviceConnectionChanged','CommandStatusChanged'])
      hub.on(event,data => { if (names.indexOf(data.deviceId) % 2 !== home) mismatchedRealtime++; });
    await hub.start();
    hubs.push(hub);
  }
}
async function closeHubs() {
  while (hubs.length) await hubs.pop().stop();
}
const bootId = epoch => epoch.toString(16).padStart(16,'0');
function simulatedCommand(code, command) {
  const proc = spawnSync(path.resolve(process.env.ANTAM_TWIN_HOST),[],{
    input:JSON.stringify({deviceId:code,offsetMs:0,untilMs:3000,steps:[
      {atMs:1,temperature:26,humidity:55,adc:3000},
      {atMs:250,command:command.command,commandId:command.commandId,ttlSeconds:15},
    ]}),encoding:'utf8',timeout:8000,
  });
  assert.equal(proc.status,0);
  const data = JSON.parse(proc.stdout);
  const reply = data.frames.flatMap(row=>row.frames)
    .find(row=>row.channel==='command-response' && row.payload.commandId===command.commandId);
  assert.equal(reply?.payload.status,'APPLIED');
  assert.ok(data.frames.some(row=>row.output.fan));
  return reply.payload;
}

function backendResources() {
  if (process.platform !== 'win32') return null;
  const result = spawnSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',
    'Get-Process -Id '+backend.pid+' | Select-Object CPU,WorkingSet64 | ConvertTo-Json -Compress'],
    {encoding:'utf8',timeout:6000});
  return result.status===0 ? JSON.parse(result.stdout) : null;
}
function telemetry(index, sequence, epoch, extra = {}) {
  const { sampledAtUnix, bootStartedAtUnix, ...payload } = samples[index % samples.length].payload;
  return { ...payload, bootId:bootId(epoch), bootEpoch:epoch, sequence, ...extra };
}
function distribution(values) {
  const ordered = values.toSorted((a,b) => a-b);
  return Object.fromEntries([50,95,99].map(p => ['p'+p, +(ordered[Math.ceil(ordered.length*p/100)-1] ?? 0).toFixed(2)]));
}
async function loadRun(count, iteration, epoch) {
  const codes = names.slice(0,count);
  await Promise.all(codes.map(connectDevice));
  const resourcesBefore = backendResources();
  const begin = performance.now();
  const usage = process.cpuUsage();
  const mqtt = [], telemetryEnd = [], signalR = [], eventAck = [], sqlRead = [];
  for (let i = 0; i < samples.length; i++) {
    const batch = codes.map(code => ({code,time:performance.now()}));
    await Promise.all(batch.map(async row => {
      await mqttPublish(stageClients.get(row.code),row.code,'telemetry',telemetry(i,i+1,epoch));
      mqtt.push(performance.now()-row.time);
    }));
    await until(async () => batch.every(row => telemetryDelivery.has(row.code+':'+bootId(epoch)+':'+(i+1))));
    for (const row of batch) {
      const received = telemetryDelivery.get(row.code+':'+bootId(epoch)+':'+(i+1));
      telemetryEnd.push(received.time-row.time);
      signalR.push(Math.max(0, performance.timeOrigin+received.time-received.receivedAt));
    }
  }
  const telemetryTime = performance.now()-begin;
  const eventBegin = performance.now();
  const emitted = codes.map(code => ({ code, id:code+':'+bootId(epoch)+':1', time:performance.now() }));
  await Promise.all(emitted.map(({code,id}) => mqttPublish(stageClients.get(code),code,'event',
    { ...fire, historical:true, sourceEventId:id })));
  await until(async () => emitted.every(({id}) => receipts.get(id)?.length === 1));
  const eventTime = performance.now()-eventBegin;
  for (const {code,id,time} of emitted) {
    assert.equal(receipts.get(id)[0].code,code);
    eventAck.push(receipts.get(id)[0].time-time);
  }
  const sample = emitted[0];
  await mqttPublish(stageClients.get(sample.code),sample.code,'event',{...fire,historical:true,sourceEventId:sample.id});
  await until(async () => receipts.get(sample.id)?.length === 2);
  for (let i = 0; i < 10; i++) {
    const before = performance.now();
    const result = await sql.query('SELECT "Sequence" FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[sample.code]);
    assert.equal(+result.rows[0].Sequence,samples.length);
    sqlRead.push(performance.now()-before);
  }
  const persisted = await sql.query('SELECT COUNT(*) AS n FROM public."Events" WHERE "SourceEventId"=ANY($1)',[emitted.map(e=>e.id)]);
  assert.equal(+persisted.rows[0].n,count);
  assert.equal(mismatchedRealtime,0);
  const size = await sql.query('SELECT pg_database_size(current_database()) AS size');
  const cpu = process.cpuUsage(usage);
  const resourcesAfter = backendResources();
  await disconnectDevices();
  return { count, iteration, telemetry:telemetryEnd.length, events:count, mqttConnections:count+1,
    eventLoss:0, injectedDuplicate:1, duplicateStored:0,
    telemetryPerSec:+(telemetryEnd.length*1000/telemetryTime).toFixed(2), eventsPerSec:+(count*1000/eventTime).toFixed(2),
    mqttPublishMs:distribution(mqtt), endToEndTelemetryMs:distribution(telemetryEnd),
    signalRFromBackendReceiptMs:distribution(signalR), eventAckMs:distribution(eventAck),
    postgresWatermarkReadMs:distribution(sqlRead), driverCpuMs:(cpu.user+cpu.system)/1000,
    driverRssBytes:process.memoryUsage().rss, databaseBytes:+size.rows[0].size,
    backendCpuMs:resourcesBefore && resourcesAfter ? +(1000*(resourcesAfter.CPU-resourcesBefore.CPU)).toFixed(2) : null,
    backendRssBytes:resourcesAfter?.WorkingSet64 ?? null };
}

async function provision() {
  const up = await readFile(new URL('tenant-up.sql',import.meta.url),'utf8');
  const down = await readFile(new URL('tenant-down.sql',import.meta.url),'utf8');
  await sql.query('BEGIN');
  try {
    await sql.query(up);
    await sql.query(down);
    assert.equal((await sql.query("SELECT to_regnamespace('antam_stage') AS schema")).rows[0].schema,null);
    await sql.query('COMMIT');
  } catch (error) {
    await sql.query('ROLLBACK');
    throw error;
  }
  await sql.query(up);
  await sql.query("INSERT INTO antam_stage.home VALUES ('home-a','House A'),('home-b','House B'),('holiday','Holiday home')");
  await sql.query("INSERT INTO antam_stage.room VALUES ('a0','home-a','Room A'),('a1','home-a','Other room'),('b0','home-b','Room B'),('vacation','holiday','Guest room')");
  for (const [user,home,role] of [
    ['owner-a','home-a','Owner'], ['owner-b','home-b','Owner'], ['operator-a','home-a','Operator'], ['viewer-a','home-a','Viewer'],
  ]) {
    await sql.query('INSERT INTO public."Users" ("Username","PasswordHash","Role","CreatedAt") SELECT $1,"PasswordHash",$2,now() FROM public."Users" WHERE "Username"=$3',
      [user,'USER','stage-admin']);
    await sql.query('INSERT INTO antam_stage.member SELECT $1,"Id",$2 FROM public."Users" WHERE "Username"=$3',[home,role,user]);
    await auth(user);
  }
  await sql.query('INSERT INTO antam_stage.member SELECT $1,"Id",$2 FROM public."Users" WHERE "Username"=$3',['holiday','Owner','owner-a']);
  await sql.query('INSERT INTO antam_stage.member SELECT $1,"Id",$2 FROM public."Users" WHERE "Username"=$3',['home-a','Owner','stage-admin']);
  await auth('stage-admin');
  for (const [i,code] of names.entries())
    await sql.query("INSERT INTO antam_stage.device VALUES ($1,$2,'SIMULATED')",[code,i%2?'b0':i===2?'vacation':'a0']);
  console.log('PASS PostgreSQL tenant migration apply, rollback and reapply');
}

async function verifyFaults(epoch) {
  const [a,b] = names;
  await Promise.all([connectDevice(a),connectDevice(b)]);
  const route = '/api/devices/'+a;
  const requestCommand = (user,command) => request(user,route+'/commands','POST',{command});
  const valid = (sequence, extra={}) => mqttPublish(stageClients.get(a),a,'telemetry',telemetry(0,sequence,epoch,extra));
  const key = seq => a+':'+bootId(epoch)+':'+seq;
  await valid(1,{state:'NORMAL',mode:'MANUAL'});
  await until(async () => telemetryDelivery.get(key(1)));
  await valid(2,{state:'NORMAL',mode:'MANUAL'});
  await until(async () => telemetryDelivery.get(key(2)));
  await valid(1,{state:'FIRE'});
  await valid(2,{state:'FIRE'});
  const newest = await (await request('owner-a',route+'/latest')).json();
  assert.equal(newest.reading.systemState,'NORMAL');
  const list = await (await request('owner-a','/api/staging/devices')).json();
  assert.equal(new Set(list.map(d=>d.homeId)).size,2);
  assert.equal((await request('owner-b',route+'/latest')).status,404);
  assert.equal((await requestCommand('viewer-a','FAN_ON')).status,404);
  assert.equal((await request('operator-a',route+'/reset-alarm','POST',{verifiedOnSite:true})).status,403);
  assert.equal((await request('owner-b','/api/staging/devices/'+a+'/room/a1','PUT')).status,404);
  assert.equal((await request('owner-a','/api/staging/devices/'+a+'/room/b0','PUT')).status,404);
  assert.equal((await request('owner-a','/api/staging/devices/'+a+'/room/a1','PUT')).status,204);
  assert.equal((await sql.query('SELECT count(*) AS n FROM antam_stage.device_audit WHERE code=$1',[a])).rows[0].n,'1');
  const events = await (await request('owner-a','/api/events?deviceId='+b)).json();
  assert.deepEqual(events,[]);
  const foreign = await sql.query('SELECT "Id" FROM public."Events" WHERE "SourceEventId" LIKE $1 LIMIT 1',[b+':%']);
  assert.equal((await request('owner-a','/api/events/'+foreign.rows[0].Id)).status,404);
  const alerts = await (await request('owner-b','/api/alerts?deviceId='+a)).json();
  assert.deepEqual(alerts,[]);
  console.log('PASS tenant REST, history, owner move audit, Operator/Viewer and RESET role');

  await assert.rejects(stageClients.get(b).subscribeAsync(topic(a,'command')), {name:'ErrorWithSubackPacket'});
  await assert.rejects(connectAsync(address,{
    username:a,password:devicePasswords.get(b),reconnectPeriod:0,connectTimeout:3000,
  }));
  // A separate client is used since the broker disconnects unauthorized publishers.
  const rogue = await connectAsync(address,{ username:b,password:devicePasswords.get(b),reconnectPeriod:0 });
  rogue.on('error', () => {});
  let wasClosed = false;
  rogue.once('close',() => wasClosed = true);
  await Promise.race([rogue.publishAsync(topic(a,'event-ack'),'invalid',{qos:1}).catch(()=>{}),wait(400)]);
  await until(async () => wasClosed,3000);
  await rogue.endAsync(true);
  console.log('PASS broker rejects wrong principal, cross-device subscription and unauthorized publisher');

  const start = performance.now();
  const send = await requestCommand('operator-a','FAN_ON');
  assert.equal(send.status,202);
  const command = (await send.json()).commandId;
  await until(async () => commandInbox.get(command));
  assert.equal(commandInbox.get(command).target,a);
  const response = simulatedCommand(a,commandInbox.get(command));
  await mqttPublish(stageClients.get(b),b,'command-response',response);
  await wait(160);
  assert.equal((await (await request('operator-a',route+'/commands/'+command)).json()).status,'SENT');
  await mqttPublish(stageClients.get(a),a,'command-response',response);
  await until(async () => (await (await request('operator-a',route+'/commands/'+command)).json()).status==='APPLIED');
  reconnect.commandAckMs = +(performance.now()-start).toFixed(2);
  const pending = await requestCommand('operator-a','SET_AUTO_MODE');
  assert.equal(pending.status,202);
  const overdue = (await pending.json()).commandId;
  await until(async () => (await (await request('operator-a',route+'/commands/'+overdue)).json()).status==='TIMEOUT');
  await mqttPublish(stageClients.get(a),a,'command-response',{commandId:overdue,command:'SET_AUTO_MODE',status:'APPLIED'});
  await wait(150);
  assert.equal((await (await request('operator-a',route+'/commands/'+overdue)).json()).status,'TIMEOUT');
  await until(async () => (await (await request('owner-a',route)).json()).status==='OFFLINE');
  console.log('PASS command wrong device, successful response, TIMEOUT, late response and stale/offline');

  const brokerAt = performance.now();
  await disconnectDevices();
  await stopBroker();
  await startBroker();
  await health();
  await Promise.all(names.slice(0,5).map(connectDevice));
  for (const code of names.slice(0,5))
    await mqttPublish(stageClients.get(code),code,'telemetry',telemetry(0,3,epoch+1));
  await until(async () => names.slice(0,5).every(code => telemetryDelivery.has(code+':'+bootId(epoch+1)+':3')));
  reconnect.brokerMs = +(performance.now()-brokerAt).toFixed(2);
  const dbAt = performance.now();
  await closeHubs();
  await stopBackend();
  await sql.end();
  await pg.stop();
  started = false;
  await pg.start();
  started = true;
  sql = pg.getPgClient(database);
  await sql.connect();
  await startup();
  await openHubs();
  await valid(99,{state:'FIRE'});
  await wait(150);
  assert.equal(telemetryDelivery.has(key(99)),false);
  assert.equal(+(await sql.query('SELECT "BootEpoch" FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[a])).rows[0].BootEpoch,epoch+1);
  await mqttPublish(stageClients.get(a),a,'telemetry',telemetry(0,4,epoch+1));
  await until(async () => telemetryDelivery.has(a+':'+bootId(epoch+1)+':4'));
  reconnect.postgresAndBackendMs = +(performance.now()-dbAt).toFixed(2);
  const legacy = 'SIM-E2E-099';
  await sql.query('DELETE FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[legacy]);
  await connectDevice(legacy);
  const { bootId:legacyBootId, bootEpoch, sequence, bootStartedAtUnix, ...legacyPayload } = telemetry(0,1,1);
  await mqttPublish(stageClients.get(legacy),legacy,'telemetry',legacyPayload);
  await until(async () => (await sql.query('SELECT "BootId" FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[legacy])).rows[0]?.BootId===null);
  await mqttPublish(stageClients.get(legacy),legacy,'telemetry',telemetry(0,1,1));
  await until(async () => telemetryDelivery.has(legacy+':'+bootId(1)+':1'));
  await mqttPublish(stageClients.get(legacy),legacy,'telemetry',{...legacyPayload,state:'FIRE'});
  await wait(150);
  assert.equal((await (await request('owner-b','/api/devices/'+legacy+'/latest')).json()).reading.systemState,'NORMAL');
  console.log('PASS broker restart, five reconnects, PostgreSQL/backend restart, watermark and legacy upgrade');
  assert.equal(mismatchedRealtime,0);
}

try {
  await mkdir(out,{recursive:true});
  const run = await mkdtemp(path.join(out,'loopback-'));
  pg = new EmbeddedPostgres({ databaseDir:path.join(run,'pg'),user:'phase1b',password,port:pgPort,
    postgresFlags:['-c','listen_addresses=127.0.0.1'],onLog:()=>{},onError:()=>{} });
  await pg.initialise();
  await pg.start();
  started = true;
  await pg.createDatabase(database);
  await startBroker();
  await startup();
  phase = 'migrations and fixture provisioning';
  sql = pg.getPgClient(database);
  await sql.connect();
  await provision();
  await openHubs();
  const measurements = [];
  let epoch = 1;
  for (const count of [1,5,20,100]) {
    for (let iteration=1; iteration<=2; iteration++) {
      phase = 'scale '+count+' iteration '+iteration;
      measurements.push(await loadRun(count,iteration,epoch++));
      console.log('PASS '+phase);
    }
  }
  phase = 'end-to-end faults';
  await verifyFaults(epoch);
  phase = 'web integration';
  if (process.env.ANTAM_STAGE_WEB) {
    const { verifyWeb } = await import('./web.mjs');
    await verifyWeb(origin,password,async () => {
      await mqttPublish(stageClients.get(names[0]),names[0],'telemetry',
        telemetry(0,5,epoch+1,{temperature:38.6,state:'HOT',mode:'AUTO'}));
    });
    console.log('PASS Angular live staging portal, selector and SignalR telemetry');
  }
  await writeFile(path.join(out,'metrics.json'),JSON.stringify({
    source:'SIMULATED', os:os.platform()+' '+os.release(), cpu:os.cpus()[0].model,
    logicalCpus:os.cpus().length, memoryBytes:os.totalmem(), processVersion:process.version,
    signalRClients:Object.keys(accounts).length-1, tenantRealtimeLeaks:mismatchedRealtime,
    timings:reconnect, measurements,
  },null,2)+'\n',{ flag:'wx' });
} catch (error) {
  // Avoid printing URIs, fixture credentials, or SQL containing account data.
  console.error('FAIL '+phase+' ('+error.name+(error.code?', '+error.code:'')+')');
  console.error(error.stack?.split('\n').filter(line=>line.trimStart().startsWith('at ')).slice(0,3).join('\n'));
  process.exitCode=1;
} finally {
  await closeHubs();
  await disconnectDevices();
  await stopBackend();
  await stopBroker();
  if (sql) await sql.end().catch(()=>{});
  if (started) await pg.stop();
}
