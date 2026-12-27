import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { mkdtemp, readFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setTimeout as wait } from 'node:timers/promises';

const workRoot = path.resolve(process.env.ANTAM_TEST_OUTPUT ?? '.phase-0b-test');
const moduleRoot = path.resolve(process.env.ANTAM_TEST_DEPS ?? workRoot);
const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const requireFixture = createRequire(path.join(moduleRoot, 'package.json'));
const load = name => import(pathToFileURL(requireFixture.resolve(name)).href);
const { default: Aedes } = await load('aedes');
const { default: EmbeddedPostgres } = await load('embedded-postgres');
const { connectAsync } = await load('mqtt');
const signalR = createRequire(path.join(repo,'frontend/package.json'))('@microsoft/signalr');

const testBefore = process.argv.includes('--before');
const backendAssembly = path.resolve(process.env.ANTAM_BACKEND_DLL ??
  path.join(repo,'backend/bin/Debug/net9.0/IotFire.Api.dll'));
const device = 'PHASE_0B_SIM';
const baseTopic = 'iot/fire/device/' + device;
const host = '127.0.0.1';
const testValue = randomBytes(24).toString('hex');
const listen = server => new Promise(resolve => server.listen(0,host,() => resolve(server.address().port)));
async function freePort() {
  const temporary = createServer();
  const port = await listen(temporary);
  await new Promise(resolve => temporary.close(resolve));
  return port;
}
await import('node:fs/promises').then(fs => fs.mkdir(workRoot,{recursive:true}));
const runDir = await mkdtemp(path.join(workRoot,'loopback-'));
const pgPort = await freePort();
const port = await freePort();
const origin = 'http://' + host + ':' + port;
const pg = new EmbeddedPostgres({
  databaseDir:path.join(runDir,'pg'),user:'phase_0b',password:testValue,port:pgPort,
  postgresFlags:['-c','listen_addresses=127.0.0.1'],
  onLog:()=>{}, onError:()=>{}
});
const broker=Aedes();
const server=createServer(broker.handle);
const mqttPort=await listen(server);
let backend, mqtt, hub, started=false;
const receipts=[];
const published=[];
const realtime=[];
let headers={};
let operatingStage='startup';
function pass(id,description) { console.log('PASS '+id+' '+description); }
async function until(check, maxMs=20000) {
  const expires=Date.now()+maxMs;
  while(Date.now()<expires) {
    try {
      const result=await check();
      if (result) return result;
    } catch {}
    await wait(40);
  }
  throw new Error('wait condition timed out in '+operatingStage);
}
const fetchApi = (url, init={}) => fetch(origin+url,{...init,headers:{...headers,...init.headers}});
const read = async url => {
  const response=await fetchApi(url);
  if (!response.ok) return undefined;
  return response.json();
};
async function startBackend() {
  backend=spawn('dotnet',[backendAssembly],{
    cwd:path.dirname(backendAssembly),windowsHide:true,stdio:'ignore',
    env:{
      Path:process.env.Path, SystemRoot:process.env.SystemRoot, TEMP:process.env.TEMP, TMP:process.env.TMP,
      ASPNETCORE_ENVIRONMENT:'Development', ASPNETCORE_URLS:origin,
      ConnectionStrings__DefaultConnection:'Host='+host+';Port='+pgPort+';Database=phase_0b;Username=phase_0b;Password='+testValue,
      Database__Provider:'Postgres', Jwt__Key:testValue, SeedAdmin__Username:'phase_0b', SeedAdmin__Password:testValue,
      Mqtt__Mode:'local', Mqtt__Host:host, Mqtt__Port:String(mqttPort), Mqtt__UseTls:'false',
      Firebase__Enabled:'false', CommandTimeoutSeconds:'3', TelemetryPersistence__IntervalSeconds:'10',
      Logging__LogLevel__Default:'Warning', TelemetryRetention__Enabled:'false'
    }
  });
  await until(async()=> (await fetchApi('/health')).ok,30000);
  const login=await fetchApi('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({username:'phase_0b',password:testValue})});
  assert.equal(login.status,200);
  const credentials=await login.json();
  headers={Authorization:'Bearer '+credentials.accessToken};
  hub=new signalR.HubConnectionBuilder()
    .withUrl(origin+'/iotHub',{accessTokenFactory:()=>credentials.accessToken})
    .configureLogging(signalR.LogLevel.None).build();
  for(const type of ['TelemetryUpdated','FireDetected','AlertCreated','CommandStatusChanged','DeviceConnectionChanged'])
    hub.on(type,data=>{if(data.deviceId===device) realtime.push({type,data});});
  await hub.start();
}
async function stopBackend() {
  if(hub) await hub.stop();
  hub=undefined;
  if(backend && backend.exitCode===null) {
    const done=once(backend,'exit');
    backend.kill();
    await done;
  }
  backend=undefined;
}
async function publish(suffix, data) {
  const target = data.deviceId ?? device;
  await mqtt.publishAsync('iot/fire/device/'+target+'/'+suffix,JSON.stringify({deviceId:target,...data}),{qos:1,retain:false});
}
let uptime=0;
const telemetry=(state,extra={}) => publish('telemetry',{
  state, mode:'AUTO', temperature:26, humidity:70, temperatureRate:0.01, smokeRaw:2800,
  smokeLevel:'NORMAL', flameDetected:false,flameConfirmed:false,fanOn:false,pumpOn:false,
  buzzerOn:false,dhtOk:true,wifiRssi:-44,uptimeMs:(uptime+=2000),...extra
});
const endpoint = '/api/devices/'+device;
const send = command => fetchApi(endpoint+'/commands',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({command})});
const commandStatus = id => read(endpoint+'/commands/'+id);
const idA='0000000000000001', idB='0000000000000002';

try {
  await pg.initialise(); await pg.start(); started=true; await pg.createDatabase('phase_0b');
  await startBackend();
  mqtt=await connectAsync('mqtt://'+host+':'+mqttPort,{reconnectPeriod:0});
  await mqtt.subscribeAsync([baseTopic+'/command',baseTopic+'/event-ack']);
  mqtt.on('message',(topic,body)=>{
    if(topic.endsWith('/event-ack')) receipts.push(body.toString());
    else published.push(JSON.parse(body));
  });

  operatingStage='F08 stored-versus-runtime state';
  await telemetry('NORMAL');
  await until(async()=> (await read(endpoint+'/latest'))?.reading?.mode==='AUTO');
  await telemetry('NORMAL',{mode:'MANUAL'});
  await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.mode==='MANUAL'));
  const buzzer=await send('BUZZER_ON');
  if(testBefore) {
    assert.equal(buzzer.status,409);
    console.log('REPRODUCED F08 recent runtime MANUAL but DB gate still holds AUTO');
    const duplicate={eventType:'FIRE_DETECTED',severity:'CRITICAL',state:'FIRE',message:'test fire',uptimeMs:100,
      sourceEventId:device+':boot:1',historical:true};
    await publish('event',duplicate); await publish('event',duplicate);
    const events=await until(async()=> {
      const list=await read('/api/events?deviceId='+device);
      return list?.length>=2 ? list : undefined;
    });
    assert.equal(events.length,2);
    assert.ok(realtime.some(e=>e.type==='FireDetected'));
    console.log('REPRODUCED F05 duplicate historical events produce two rows and live FIRE');
  } else {
    assert.equal(buzzer.status,202);
    const accepted=await buzzer.json();
    await until(()=>published.some(p=>p.commandId===accepted.commandId));
    await publish('command-response',{commandId:accepted.commandId,command:'BUZZER_ON',status:'APPLIED'});
    await until(async()=> (await commandStatus(accepted.commandId))?.status==='APPLIED');
    assert.equal((await read(endpoint+'/latest')).reading.buzzerOn,false);
    pass('I01/F08/F09','live unsampled MANUAL controls precheck; APPLIED does not invent output');

    operatingStage='F08 state changed before execution';
    const fan=await send('FAN_ON');
    assert.equal(fan.status,202);
    const pending=await fan.json();
    await until(()=>published.some(p=>p.commandId===pending.commandId));
    await telemetry('FIRE',{mode:'MANUAL',pumpOn:false,pumpLimited:true,pumpLimitReason:'PUMP_MAX_RUNTIME'});
    await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.state==='FIRE'));
    await publish('command-response',{commandId:pending.commandId,command:'FAN_ON',status:'REJECTED',reason:'FAN_ON_NOT_ALLOWED_DURING_SAFETY_STATE'});
    await until(async()=> (await commandStatus(pending.commandId))?.status==='REJECTED');
    assert.equal((await send('FAN_ON')).status,409);
    const current=await read(endpoint+'/latest');
    assert.equal(current.reading.pumpOn,false); assert.equal(current.reading.pumpLimited,true);
    pass('I02/F02/F08','changed safety state blocks new request and simulated firmware rejects in-flight command');

    operatingStage='F16 versioned source ordering';
    await telemetry('NORMAL',{bootId:idA,sequence:2,bootStartedAtUnix:1800000000});
    await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.bootId===idA));
    const beforeOld=realtime.length;
    await telemetry('FIRE',{bootId:idA,sequence:1,bootStartedAtUnix:1800000000});
    await telemetry('FIRE');
    await wait(200);
    assert.equal(realtime.length,beforeOld);
    await telemetry('HOT',{bootId:idB,sequence:1,bootStartedAtUnix:1800000010});
    await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.bootId===idB));
    await telemetry('FIRE',{bootId:idA,sequence:3,bootStartedAtUnix:1800000000});
    await wait(120);
    assert.equal((await read(endpoint+'/latest')).reading.systemState,'HOT');
    pass('I03/F16','duplicate, delayed sequence, retired boot and version downgrade do not replace the new state');

    operatingStage='F16 terminal TIMEOUT';
    const mode=await send('SET_MANUAL_MODE');
    assert.equal(mode.status,202);
    const command=await mode.json();
    await until(async()=> (await commandStatus(command.commandId))?.status==='TIMEOUT',12000);
    await publish('command-response',{commandId:command.commandId,command:'SET_MANUAL_MODE',status:'ACKNOWLEDGED'});
    await wait(180);
    assert.equal((await commandStatus(command.commandId)).status,'TIMEOUT');
    pass('I04/F13/F16','command status endpoint preserves terminal TIMEOUT against late ACK');

    operatingStage='F12 invalid sensor payload';
    await telemetry('NORMAL',{bootId:idB,sequence:2,bootStartedAtUnix:1800000010,dhtOk:false,
      temperature:null,humidity:null,temperatureRate:0,dhtQuality:'INVALID'});
    const quality=await until(()=>realtime.find(e=>e.type==='TelemetryUpdated' && e.data.dhtQuality==='INVALID'));
    assert.equal(quality.data.temperatureRate,null);
    const rows=await until(async()=>{
      const data=await read(endpoint+'/readings');
      return data?.items?.find(x=>x.dhtQuality==='INVALID');
    });
    assert.equal(rows.temperatureRate,null);
    pass('I05/F12','invalid DHT is null in SignalR and persisted readings');

    operatingStage='F05 replay and retry';
    const event={eventType:'FIRE_DETECTED',severity:'CRITICAL',state:'FIRE',message:'fixture fire',uptimeMs:4000,
      sourceEventId:device+':boot-a:1',occurredAtUnix:1700000123,historical:true,pumpOn:false,pumpLimited:true};
    const recovered={...event,eventType:'FIRE_CLEARED',severity:'INFO',state:'POST_FIRE',sourceEventId:device+':boot-a:2',uptimeMs:10000};
    await publish('event',event); await publish('event',event); await publish('event',recovered);
    await until(()=>receipts.filter(id=>id===event.sourceEventId).length===2 && receipts.includes(recovered.sourceEventId));
    await until(()=>realtime.some(e=>e.type==='AlertCreated' && e.data.sourceEventId===event.sourceEventId));
    const events=await read('/api/events?deviceId='+device);
    const alerts=await read('/api/alerts?deviceId='+device);
    assert.equal(events.filter(e=>e.sourceEventId===event.sourceEventId).length,1);
    assert.equal(alerts.filter(e=>e.type==='FIRE_DETECTED').length,1);
    assert.equal(realtime.filter(e=>e.type==='FireDetected').length,0);
    assert.equal(Date.parse(events.find(e=>e.sourceEventId===event.sourceEventId).occurredAt),event.occurredAtUnix*1000);
    pass('I06/F05','replay persisted once per event and alert; confirmed by ACK; event time differs from receive');

    operatingStage='F05 backend restart';
    await stopBackend(); await startBackend();
    await publish('event',event);
    await until(()=>receipts.filter(id=>id===event.sourceEventId).length===3);
    assert.equal((await read('/api/events?deviceId='+device)).filter(e=>e.sourceEventId===event.sourceEventId).length,1);
    assert.equal((await read('/api/alerts?deviceId='+device)).filter(e=>e.type==='FIRE_DETECTED').length,1);
    pass('I07/F05','persisted uniqueness survives backend restart and retransmission');

    operatingStage='F05 PostgreSQL RPC and durable dedupe';
    const dbClient=pg.getPgClient('phase_0b');
    await dbClient.connect();
    try {
      const result=await dbClient.query('SELECT "Id" AS id FROM "Devices" WHERE "DeviceCode"=$1',[device]);
      const id=result.rows[0].id;
      const query='SELECT * FROM public.ingest_iot_fire_event($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)';
      const args=[id,device+':rpc:3','PUMP_RUNTIME_LIMIT','WARNING','FIRE','fixture limit',30000,null,false,false,true];
      assert.equal((await dbClient.query(query,args)).rows[0].inserted,true);
      assert.equal((await dbClient.query(query,args)).rows[0].inserted,false);
      const alerts=await dbClient.query('SELECT COUNT(*) AS n FROM "Alerts" WHERE "DeviceId"=$1 AND "Type"=$2',[id,'PUMP_RUNTIME_LIMIT']);
      assert.equal(Number(alerts.rows[0].n),1);
    } finally {
      await dbClient.end();
    }
    pass('I08/F02/F05','Worker RPC atomically deduplicates event and alert on test PostgreSQL');

    operatingStage='F16 durable source watermark after restart';
    const durableStart=realtime.length;
    await telemetry('FIRE',{bootId:idA,sequence:100,bootStartedAtUnix:1800000000,
      sampledAtUnix:Math.floor(Date.now()/1000)});
    await telemetry('FIRE',{bootId:idB,sequence:2,bootStartedAtUnix:1800000010});
    await telemetry('FIRE');
    await wait(180);
    assert.equal(realtime.slice(durableStart).filter(e=>e.type==='TelemetryUpdated').length,0);
    assert.equal((await send('FAN_ON')).status,409);
    await telemetry('POST_FIRE',{bootId:idB,sequence:3,bootStartedAtUnix:1800000010});
    await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.sequence===3));
    const reset = (target, verified, authorized=true) => fetch(origin+'/api/devices/'+target+'/reset-alarm',{
      method:'POST',headers:{'Content-Type':'application/json',...(authorized?headers:{})},
      body:JSON.stringify({verifiedOnSite:verified})});
    assert.equal((await reset(device,true,false)).status,401);
    assert.equal((await reset(device+'-unknown',true)).status,404);
    assert.equal((await reset(device,false)).status,409);
    const acceptedReset=await reset(device,true);
    assert.equal(acceptedReset.status,202);
    const resetRecord=await acceptedReset.json();
    const dispatched=await until(()=>published.find(x=>x.commandId===resetRecord.commandId));
    assert.equal(dispatched.verifiedOnSite,true);
    assert.equal(dispatched.bootId,idB);
    assert.ok(dispatched.expiresAt>0);
    await publish('command-response',{commandId:resetRecord.commandId,command:'RESET_ALARM',status:'REJECTED',reason:'RESET_FLAME_ACTIVE'});
    await until(async()=> (await commandStatus(resetRecord.commandId))?.reason==='RESET_FLAME_ACTIVE');
    pass('I11/F11/F16','persistent replay fence; reset requires permitted device and explicit field check; audited reason');
    const records=pg.getPgClient('phase_0b');
    await records.connect();
    try {
      const evidence=await records.query('SELECT "RequestedBy", "VerifiedOnSite", "Status" FROM "Commands" WHERE "CommandId"=$1',[resetRecord.commandId]);
      assert.deepEqual(evidence.rows[0],{RequestedBy:'phase_0b',VerifiedOnSite:true,Status:'REJECTED'});
      const water=await records.query('SELECT "BootId", "Sequence" FROM "TelemetryWatermarks" WHERE "DeviceCode"=$1',[device]);
      assert.equal(water.rows[0].BootId,idB); assert.equal(Number(water.rows[0].Sequence),3);
      operatingStage='F11 provision authenticated non-admin fixture';
      await records.query('INSERT INTO "Users" ("Username","PasswordHash","Role","CreatedAt") SELECT $1,"PasswordHash",$2,now() FROM "Users" WHERE "Username"=$3',
        ['phase_reader','USER','phase_0b']);
      operatingStage='F16 interleaved v3 and legacy telemetry';
      await Promise.all([telemetry('HOT',{deviceId:'PHASE_0C_OTHER',bootId:idA,bootEpoch:1,sequence:1}),
        telemetry('POST_FIRE',{bootId:'0000000000000003',bootEpoch:1,sequence:1}),
        telemetry('NORMAL',{deviceId:'PHASE_0C_LEGACY'})]);
      const readDevice=async code => read('/api/devices/'+code+'/latest');
      await until(async()=> (await readDevice('PHASE_0C_OTHER'))?.reading?.systemState==='HOT');
      await until(async()=> (await readDevice('PHASE_0C_LEGACY'))?.reading?.systemState==='NORMAL');
      await telemetry('NORMAL',{deviceId:'PHASE_0C_OTHER',bootId:idB,bootEpoch:2,sequence:1});
      await until(async()=> (await readDevice('PHASE_0C_OTHER'))?.reading?.systemState==='NORMAL');
      await telemetry('FIRE',{deviceId:'PHASE_0C_OTHER',bootId:idA,bootEpoch:1,sequence:900});
      await wait(120);
      assert.equal((await readDevice('PHASE_0C_OTHER')).reading.systemState,'NORMAL');
      assert.equal((await readDevice(device)).reading.systemState,'POST_FIRE');
      pass('I13/F16','v3 boot counter and concurrently interleaved devices remain isolated; legacy still accepted separately');
      operatingStage='F11 authenticated non-admin reset';
      const viewer=await fetch(origin+'/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({username:'phase_reader',password:testValue})});
      assert.equal(viewer.status,200);
      const viewerSession=await viewer.json();
      const forbidden=await fetch(origin+endpoint+'/reset-alarm',{method:'POST',headers:{
        Authorization:'Bearer '+viewerSession.accessToken,'Content-Type':'application/json'},body:JSON.stringify({verifiedOnSite:true})});
      assert.equal(forbidden.status,403);
      pass('I14/F11','authenticated non-ADMIN cannot reset a device');
    } finally { await records.end(); }
    pass('I12/F11/F16','command actor and verified attestation persisted; watermark remains per device');
    await stopBackend(); await startBackend();
    operatingStage='F16 stale source after restart';
    const staleStart=realtime.length;
    assert.equal((await send('FAN_ON')).status,409);
    await telemetry('FIRE',{bootId:idA,sequence:3,bootStartedAtUnix:1800000000,
      sampledAtUnix:Math.floor(Date.now()/1000)-30});
    await wait(180);
    assert.equal(realtime.slice(staleStart).filter(e=>e.type==='TelemetryUpdated' && e.data.sequence===3).length,0);
    assert.equal((await send('FAN_ON')).status,409);
    pass('I10/F08/F16','expired source telemetry after backend restart cannot authorize a command');

    if(process.env.ANTAM_REPLAY_EXE && process.env.ANTAM_REPLAY_INPUT) {
      operatingStage='replay emitted MQTT payloads';
      const input=await readFile(process.env.ANTAM_REPLAY_INPUT,'utf8');
      const replay=spawnSync(process.env.ANTAM_REPLAY_EXE,['--replay'],{input,encoding:'utf8'});
      assert.equal(replay.status,0);
      const trace=replay.stdout;
      const rows=trace.trim().split('\n').map(line=>JSON.parse(line.replace(/^\uFEFF/,'')));
      const frame=rows.flatMap(row=>row.mqtt).find(message=>message.topic.endsWith('/telemetry'));
      assert.ok(frame);
      const { deviceId: _simulatedOriginal, ...data }=frame.payload;
      await publish('telemetry',data);
      await until(()=>realtime.some(e=>e.type==='TelemetryUpdated' && e.data.bootId===data.bootId));
      pass('I09','C++ firmware replay JSON reaches backend and SignalR through dedicated broker');
    }
  }
} catch (error) {
  console.error('FAIL integration stage: '+operatingStage+' ('+error.name+')');
  process.exitCode=1;
} finally {
  if(mqtt) await mqtt.endAsync(true);
  await stopBackend();
  await new Promise(resolve=>server.close(resolve));
  await new Promise(resolve=>broker.close(resolve));
  if(started) await pg.stop();
}
