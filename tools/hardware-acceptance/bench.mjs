import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { once } from 'node:events';
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setTimeout as wait } from 'node:timers/promises';

const source = fileURLToPath(new URL('../..', import.meta.url));
const requireFixture = createRequire(path.resolve(process.env.ANTAM_TEST_DEPS, 'package.json'));
const load = name => import(pathToFileURL(requireFixture.resolve(name)).href);
const { default: Aedes } = await load('aedes');
const { default: EmbeddedPostgres } = await load('embedded-postgres');
const { connectAsync } = await load('mqtt');
const root = path.resolve(process.env.ANTAM_BENCH_PRIVATE);
const devicePassword = process.env.ANTAM_DEVICE_PASSWORD;
assert.match(devicePassword, /^[a-f0-9]{48}$/);

const ip = '127.0.0.1', mqttPort = 48766, httpPort = 48765;
const database = 'antam_phase_1b';
const physical = 'ESP32_001';
const simulated = 'SIM-BENCH-001';
const backendPrincipal = 'bench-backend';
const username = 'antam-bench';
const newSecret = () => randomBytes(24).toString('hex');
const loginPassword = process.env.ANTAM_BENCH_LOGIN ?? newSecret();
assert.match(loginPassword,/^[a-f0-9]{48}$/);
const dbPassword = newSecret();
const hybridMode=process.env.ANTAM_BENCH_HYBRID==='true';
const hybridAccounts=new Map(hybridMode ? Array.from({length:99},(_,i)=>['SIM-H-'+String(i+1).padStart(3,'0'),newSecret()]) : []);
const auth = new Map([[physical,devicePassword],[simulated,newSecret()],[backendPrincipal,newSecret()],...hybridAccounts]);
const channels = new Set(['telemetry','event','command-response']);
const deviceTopics = new Set([physical,simulated,...hybridAccounts.keys()]);
const output = (device, channel) => 'iot/fire/device/'+device+'/'+channel;
const broker = Aedes({ connectionsLimit:hybridMode ? 108 : 16 });
let activeDevice = null;
let hadTelemetry = false;
let captureStart = null;
const observations = [];
broker.authenticate = (client, name, bytes, done) => {
  const key = auth.get(name);
  if (!key || bytes?.toString() !== key) return done(null,false);
  client.identity = name;
  return done(null,true);
};
broker.authorizePublish = (client, packet, done) => {
  if (!client) return done(null);
  const parts = packet.topic.split('/');
  const [one,two,three,device,channel] = parts;
  const valid = parts.length === 5 && one==='iot' && two==='fire' && three==='device' && deviceTopics.has(device) && !packet.retain;
  const allowed = client.identity === backendPrincipal
    ? channel==='event-ack' || (device!==physical && channel==='command')
    : device === client.identity && channels.has(channel);
  done(valid && allowed ? null : new Error('bench ACL denied'));
};
broker.authorizeSubscribe = (client, sub, done) => {
  const exact = new Set(['command','event-ack']);
  const allowed = client.identity === backendPrincipal
    ? [...channels].some(channel => sub.topic === output('+',channel))
    : [...exact].some(channel => sub.topic === output(client.identity,channel));
  done(null,allowed ? sub : null);
};
broker.on('clientReady', client => {
  if (client.identity === physical) {
    activeDevice = client.id;
    console.log('PASS authorized physical MQTT connection');
  }
});
broker.on('publish',(packet,client) => {
  if (client?.identity!==physical || packet.topic!==output(physical,'telemetry')) return;
  if (!hadTelemetry && activeDevice) {
      hadTelemetry = true;
      console.log('PASS physical telemetry reached isolated MQTT broker');
  }
  if (captureStart===null || Date.now()-captureStart>=30000) return;
  try {
    const wire=JSON.parse(packet.payload.toString('utf8'));
    if (wire.deviceId!==physical || !Number.isInteger(wire.sequence) || typeof wire.bootId!=='string') return;
    const { bootId, bootEpoch, sequence, sampledAtUnix, temperature, humidity, smokeRaw, flameDetected,
      flameConfirmed, state, mode, fanOn, pumpOn, buzzerOn, dhtQuality }=wire;
    observations.push({ receiveTimestamp:new Date().toISOString(),bootId,bootEpoch,sequence,sampledAtUnix,
      temperature,humidity,smokeRaw,flameDetected,flameConfirmed,state,mode,fanOn,pumpOn,buzzerOn,dhtQuality });
  } catch { /* Ignore malformed samples. Backend independently validates its contract. */ }
});
const listener = createServer(broker.handle);
const listen = (server,port) => new Promise((resolve,reject) => {
  server.once('error',reject);
  server.listen(port,ip,() => resolve(server.address().port));
});
const probe = createServer();
const pgPort = await listen(probe,0);
await new Promise(resolve => probe.close(resolve));
await mkdir(root,{recursive:true});
const dir = await mkdtemp(path.join(root,'bench-'));
const pg = new EmbeddedPostgres({ databaseDir:path.join(dir,'pg'),user:'benchdb',password:dbPassword,port:pgPort,
  postgresFlags:['-c','listen_addresses=127.0.0.1'],onLog:()=>{},onError:()=>{} });
let backend, db, sim, started=false, ending=false;
const cleanup = async () => {
  if (ending) return;
  ending=true;
  if (sim) await sim.endAsync(true);
  if (backend?.exitCode===null) { const ended=once(backend,'exit'); backend.kill(); await ended; }
  if (db) await db.end();
  const closed = new Promise(resolve => listener.close(resolve));
  await new Promise(resolve => broker.close(resolve));
  await closed;
  if (started) await pg.stop();
};
process.once('SIGINT', () => cleanup().then(() => process.exit(0)));
process.once('SIGTERM', () => cleanup().then(() => process.exit(0)));

try {
  await listen(listener,mqttPort);
  await pg.initialise();
  await pg.start();
  started=true;
  await pg.createDatabase(database);
  const application=path.join(source,'backend/bin/Debug/net9.0/IotFire.Api.dll');
  backend=spawn('dotnet',[application],{cwd:path.dirname(application),windowsHide:true,stdio:'ignore',
    env:{Path:process.env.Path,SystemRoot:process.env.SystemRoot,TEMP:process.env.TEMP,TMP:process.env.TMP,
      ASPNETCORE_ENVIRONMENT:'Staging',ASPNETCORE_URLS:'http://'+ip+':'+httpPort,Staging__Tenancy:'true',
      Staging__BenchDevice:physical,Staging__BenchClockOffsetSeconds:process.env.ANTAM_BENCH_CLOCK_OFFSET_SECONDS ?? '0',
      Database__Provider:'Postgres',Firebase__Enabled:'false',
      ConnectionStrings__DefaultConnection:'Host='+ip+';Port='+pgPort+';Database='+database+';Username=benchdb;Password='+dbPassword,
      Mqtt__Mode:'local',Mqtt__Host:ip,Mqtt__Port:String(mqttPort),Mqtt__UseTls:'false',
      Mqtt__Username:backendPrincipal,Mqtt__Password:auth.get(backendPrincipal),
      Jwt__Key:newSecret(),SeedAdmin__Username:username,SeedAdmin__Password:loginPassword,
      Logging__LogLevel__Default:'Warning',TelemetryRetention__Enabled:'false'}});
  const origin='http://'+ip+':'+httpPort;
  let healthy=false;
  for(let i=0;i<150;i++){
    healthy=await fetch(origin+'/health').then(r=>r.ok).catch(()=>false);
    if(healthy) break;
    await wait(200);
  }
  assert.ok(healthy);
  db=pg.getPgClient(database);
  await db.connect();
  await db.query(await readFile(new URL('../phase-1b/tenant-up.sql',import.meta.url),'utf8'));
  await db.query("INSERT INTO antam_stage.home VALUES ('bench','Bench'),('simulation','Simulation')");
  await db.query("INSERT INTO antam_stage.room VALUES ('physical','bench','ESP32'),('twin','simulation','Digital Twin')");
  await db.query('INSERT INTO antam_stage.member SELECT home.id,u."Id",\'Owner\' FROM antam_stage.home CROSS JOIN public."Users" u WHERE u."Username"=$1',[username]);
  await db.query("INSERT INTO antam_stage.device VALUES ($1,'physical','REAL_DEVICE'),($2,'twin','SIMULATED')",[physical,simulated]);
  if(hybridMode){
    await db.query('INSERT INTO public."Users" ("Username","PasswordHash","Role","CreatedAt") SELECT $1,"PasswordHash",$2,now() FROM public."Users" WHERE "Username"=$3',
      ['sim-observer','USER',username]);
    await db.query('INSERT INTO antam_stage.member SELECT $1,"Id",$2 FROM public."Users" WHERE "Username"=$3',
      ['simulation','Viewer','sim-observer']);
    await db.query("INSERT INTO antam_stage.device SELECT code,'twin','SIMULATED' FROM unnest($1::text[]) AS code",
      [[...hybridAccounts.keys()]]);
  }
  sim=await connectAsync('mqtt://'+ip+':'+mqttPort,{username:simulated,password:auth.get(simulated),reconnectPeriod:0});
  let seq=0;
  const sample=async () => sim.publishAsync(output(simulated,'telemetry'),JSON.stringify({
    deviceId:simulated,state:'NORMAL',mode:'AUTO',temperature:27,humidity:56,smokeRaw:3000,
    smokeLevel:'NORMAL',dhtOk:true,flameDetected:false,flameConfirmed:false,fanOn:false,pumpOn:false,buzzerOn:false,
    wifiRssi:-45,bootId:'0000000000000001',bootEpoch:1,sequence:++seq,uptimeMs:seq*3000,
  }),{qos:1});
  await sample();
  console.log('PASS isolated staging API/database/broker ready');
  const timer=setInterval(()=>sample().catch(()=>{}),3000);
  const stop=path.join(root,process.env.ANTAM_BENCH_STOP_NAME ?? 'STOP');
  const collect=path.join(root,'COLLECT_REAL_30S');
  let captureClosed=false;
  let hybridComplete=false;
  for (;;) {
    await wait(700);
    if (await readFile(stop).then(()=>true).catch(()=>false)) break;
    if (hadTelemetry) {
      const result=await db.query('SELECT "BootEpoch", "Sequence" FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[physical]);
      if (result.rowCount) {
        console.log('PASS physical telemetry reached persistent watermark');
        hadTelemetry=false;
        activeDevice=null;
        if(hybridMode && !hybridComplete){
          clearInterval(timer);
          await sim.endAsync(true);
          sim=null;
          const { runHybrid }=await import('./hybrid.mjs');
          await runHybrid({connectAsync,brokerAddress:'mqtt://'+ip+':'+mqttPort,accounts:hybridAccounts,
            origin,user:username,password:loginPassword,source,db,privateDirectory:root});
          hybridComplete=true;
          console.log('PASS all requested hybrid scales recorded');
        }
      }
    }
    if (captureStart===null && await readFile(collect).then(()=>true).catch(()=>false)) captureStart=Date.now();
    if(captureStart!==null && !captureClosed && Date.now()-captureStart>=30000) {
      await writeFile(path.join(root,'real-bench-observations.json'),JSON.stringify(observations,null,2)+'\n',{flag:'wx'});
      captureClosed=true;
      console.log('Captured '+observations.length+' authorized AN_TAM_REAL observations');
    }
  }
  clearInterval(timer);
} catch(error) {
  console.error('FAIL bench startup or operation ('+error.name+')');
  process.exitCode=1;
} finally {
  await cleanup();
}
