import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { setTimeout as wait } from 'node:timers/promises';

const real = 'ESP32_001';
const base = (device, suffix) => 'iot/fire/device/'+device+'/'+suffix;

async function login(origin, username, password) {
  const result=await fetch(origin+'/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({username,password})});
  assert.equal(result.status,200);
  return (await result.json()).accessToken;
}

async function until(check, timeout=18000) {
  const deadline=performance.now()+timeout;
  while(performance.now()<deadline) {
    if(await check()) return;
    await wait(40);
  }
  throw new Error('Hybrid observation deadline');
}

const percentiles = values => {
  const ordered=values.toSorted((a,b)=>a-b);
  return Object.fromEntries([50,95,99].map(p=>['p'+p,ordered.length?+ordered[Math.ceil(p*ordered.length/100)-1].toFixed(2):null]));
};

export async function runHybrid(config) {
  const { connectAsync, brokerAddress, accounts, origin, user, password, source, db, privateDirectory }=config;
  const signalR = createRequire(path.join(source,'frontend/package.json'))('@microsoft/signalr');
  const [owner,viewer]=await Promise.all([login(origin,user,password),login(origin,'sim-observer',password)]);
  const makeHub=token=>new signalR.HubConnectionBuilder().withUrl(origin+'/iotHub',{accessTokenFactory:()=>token})
    .configureLogging(signalR.LogLevel.None).build();
  const hub=makeHub(owner), simOnly=makeHub(viewer);
  const seen=new Map(), actual=[];
  let leaks=0, mismatchedAck=0;
  simOnly.on('TelemetryUpdated', item=>{ if(item.deviceId===real) leaks++; });
  hub.on('TelemetryUpdated', item=>{
    if(item.deviceId===real) {
      actual.push(performance.now());
      return;
    }
    seen.set(item.deviceId+':'+item.bootEpoch+':'+item.sequence,performance.now());
  });
  const unauthorized=await fetch(origin+'/api/devices/'+real+'/latest',{headers:{Authorization:'Bearer '+viewer}});
  assert.equal(unauthorized.status,404);
  const raw=JSON.parse(await readFile(new URL('../../docs/audit/phase-1a/evidence/phase0b-replay.json',import.meta.url),'utf8'));
  assert.equal(raw.source,'SIMULATED');
  const frames=raw.timeline.flatMap(row=>row.frames);
  const telemetry=frames.find(frame=>frame.channel==='telemetry').payload;
  const historical=frames.find(frame=>frame.channel==='event' && frame.payload.eventType==='FIRE_DETECTED').payload;
  await Promise.all([hub.start(),simOnly.start()]);
  const result=[];
  let epoch=0;
  try {
    for (const n of [0,4,19,99]) {
      const connections=new Map();
      const samples=[], mqttTimes=[], sqlTimes=[], eventTimes=[];
      const observedEvents=new Map();
      const ids=[...accounts.keys()].slice(0,n);
      epoch++;
      try {
        await Promise.all(ids.map(async id=>{
          const client=await connectAsync(brokerAddress,{username:id,password:accounts.get(id),reconnectPeriod:0});
          connections.set(id,client);
          await client.subscribeAsync(base(id,'event-ack'));
          client.on('message',(_topic,bytes)=>{
            const event=bytes.toString();
            if(!event.startsWith(id+':')) mismatchedAck++;
            const existing=observedEvents.get(event)??[];
            existing.push(performance.now());
            observedEvents.set(event,existing);
          });
        }));
        const firstActual=actual.length;
        const cpu=process.cpuUsage();
        const initial=performance.now();
        for(let seq=1;seq<=3;seq++){
          const sent=new Map();
          await Promise.all(ids.map(async id=>{
            sent.set(id,performance.now());
            const { sampledAtUnix,bootStartedAtUnix,...payload }=telemetry;
            await connections.get(id).publishAsync(base(id,'telemetry'),
              JSON.stringify({...payload,deviceId:id,bootEpoch:epoch,sequence:seq,bootId:epoch.toString(16).padStart(16,'0')}),{qos:1});
            mqttTimes.push(performance.now()-sent.get(id));
          }));
          await until(()=>ids.every(id=>seen.has(id+':'+epoch+':'+seq)));
          for(const id of ids) samples.push(seen.get(id+':'+epoch+':'+seq)-sent.get(id));
        }
        const duration=Math.max(performance.now()-initial,1);
        const startEvents=performance.now();
        const eventIds=ids.map(id=>id+':hybrid:'+epoch);
        async function publishEvent(id){
          const payload={...historical,deviceId:id,historical:true,sourceEventId:id+':hybrid:'+epoch};
          await connections.get(id).publishAsync(base(id,'event'),JSON.stringify(payload),{qos:1});
        }
        await Promise.all(ids.map(publishEvent));
        await until(()=>eventIds.every(id=>observedEvents.get(id)?.length===1));
        for(const record of eventIds) eventTimes.push(observedEvents.get(record)[0]-startEvents);
        const eventDuration=Math.max(performance.now()-startEvents,1);
        if(n){
          await publishEvent(ids[0]);
          await until(()=>observedEvents.get(eventIds[0])?.length===2);
        }
        const current=await db.query('SELECT COUNT(*) AS n FROM public."Events" WHERE "SourceEventId"=ANY($1)',[eventIds]);
        assert.equal(Number(current.rows[0].n),n);
        await until(()=>actual.length-firstActual>=2);
        for(let i=0;i<5;i++){
          const at=performance.now();
          const probe=await db.query('SELECT "Sequence" FROM public."TelemetryWatermarks" WHERE "DeviceCode"=$1',[real]);
          assert.ok(probe.rowCount>0);
          sqlTimes.push(performance.now()-at);
        }
        assert.equal(leaks,0);
        assert.equal(mismatchedAck,0);
        const usage=process.cpuUsage(cpu);
        result.push({ group:'H'+(n+1), physical:1, simulated:n, actualTelemetry:actual.length-firstActual,
          simulatedTelemetry:samples.length, simulatedEvents:n, injectedEventDuplicate:n?1:0,
          eventLoss:0, eventDuplicatesStored:0, tenantRealtimeLeaks:leaks,
          simulatedTelemetryPerSecond:+(samples.length*1000/duration).toFixed(2), simulatedEventsPerSecond:+(n*1000/eventDuration).toFixed(2),
          mqttPublishMs:percentiles(mqttTimes), signalREndToEndMs:percentiles(samples), eventAcknowledgementMs:percentiles(eventTimes),
          postgresWatermarkReadMs:percentiles(sqlTimes), driverCpuMs:(usage.user+usage.system)/1000,
          driverRssBytes:process.memoryUsage().rss, observationMs:+(performance.now()-initial).toFixed(2),
          physicalCommandAckMs:null });
        await writeFile(path.join(privateDirectory,'hybrid-metrics.json'),JSON.stringify(result,null,2)+'\n');
        console.log('PASS hybrid H'+(n+1)+' with one physical device and '+n+' Twin publishers');
      } finally {
        await Promise.all([...connections.values()].map(client=>client.endAsync(true).catch(()=>{})));
      }
    }
  } finally {
    await Promise.all([hub.stop(),simOnly.stop()]);
  }
}
