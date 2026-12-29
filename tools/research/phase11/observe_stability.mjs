import { mkdir, readFile, writeFile, rename } from 'node:fs/promises';
import path from 'node:path';

const [credentialFile, start, finish, output] = process.argv.slice(2);
const from = Date.parse(start);
const requestedEnd = Date.parse(finish);
if (!credentialFile || !output || !(requestedEnd > from) || requestedEnd-from>72*3600000)
  throw new Error('Pass an existing credential file, UTC start and end bounded to 72 hours, and private output directory.');

const key = (await readFile(credentialFile,'utf8')).split(/\r?\n/)
  .find(row => /^\s*SUPABASE_SECRET_KEY\s*=/.test(row))?.split('=').slice(1).join('=').trim().replace(/^(['"])(.*)\1$/,'$2');
if (!key) throw new Error('Missing approved read credential.');
const headers = { apikey:key };
if (!key.startsWith('sb_secret_')) headers.Authorization='Bearer '+key;
const origin='https://lmmqianbtgivdobqouwr.supabase.co/rest/v1/';
let serverDate, requests=0;
async function query(table, parameters){
  requests++;
  const response=await fetch(origin+table+'?'+parameters,{headers,redirect:'error',signal:AbortSignal.timeout(15000)});
  if (!response.ok) throw new Error(table+' HTTP '+response.status);
  serverDate=response.headers.get('Date');
  return response.json();
}
const [device]=await query('Devices',new URLSearchParams({select:'Id',DeviceCode:'eq.ESP32_001',limit:'1'}));
if (!Number.isSafeInteger(device?.Id) || !Number.isFinite(Date.parse(serverDate))) throw new Error('Device or server clock is unavailable.');
const until=Math.min(requestedEnd,Date.parse(serverDate));
if (until<=from) throw new Error('Observation window has not opened.');
const iso=ms=>new Date(ms).toISOString();

async function history(table, clock, select, filter){
  const rows=[];
  let cursor;
  for(let page=0;page<60;page++){
    const params=new URLSearchParams({select,DeviceId:'eq.'+device.Id,order:'Id.asc',limit:'1000'});
    params.append(clock,'gte.'+iso(from));params.append(clock,'lt.'+iso(until));
    if(filter) params.set('EventType',filter);
    if(cursor!==undefined)params.set('Id','gt.'+cursor);
    const chunk=await query(table,params);
    rows.push(...chunk);
    if(chunk.length<1000) return {rows,truncated:false};
    const next=chunk.at(-1)?.Id;
    if(!Number.isSafeInteger(next)||(cursor!==undefined&&next<=cursor))throw Error('Invalid keyset cursor');
    cursor=next;
  }
  return {rows,truncated:true};
}

const samples=await history('SensorReadings','ReceivedAt','Id,ReceivedAt,UptimeMs');
const events=await history('Events','CreatedAt','Id,CreatedAt,EventType','in.(DEVICE_OFFLINE,DEVICE_ONLINE)');
const order=(rows,key)=>rows.map(r=>({...r,time:Date.parse(r[key])})).filter(r=>Number.isFinite(r.time)).sort((a,b)=>a.time-b.time||a.Id-b.Id);
const r=order(samples.rows,'ReceivedAt');
const es=order(events.rows,'CreatedAt');
const gaps=r.slice(1).map((row,index)=>row.time-r[index].time);
const q=(a,f)=>a.length?[...a].sort((x,y)=>x-y)[Math.max(0,Math.ceil(f*a.length)-1)]:null;
const normalGaps=gaps.filter(ms=>ms>0&&ms<=25000);
const median=q(normalGaps,.5);
const downtime=[];
let offline, unpairedOnline=0, unpairedOffline=0;
for(const event of es){
  if(event.EventType==='DEVICE_OFFLINE'){
    if(offline)unpairedOffline++;
    offline=event;
  }else if(offline){
    downtime.push(event.time-offline.time);
    offline=undefined;
  }else unpairedOnline++;
}
if(offline)unpairedOffline++;
const elapsed=(until-from)/3600000;
const result={
  status:samples.truncated||events.truncated?'INCOMPLETE_PAGINATION':elapsed>=48&&r.length?'OBSERVATION_WINDOW_AVAILABLE':'OBSERVATION_PENDING',
  windowFromUtc:iso(from),windowToUtc:iso(until),requestedEndUtc:iso(requestedEnd),observedHours:elapsed,
  source:'Supabase persisted SensorReadings and Events, ESP32_001',requests, persistedSamples:r.length,
  firstSampleUtc:r[0]?.ReceivedAt??null,lastSampleUtc:r.at(-1)?.ReceivedAt??null,
  gaps:{count:gaps.length,p50Ms:q(gaps,.5),p95Ms:q(gaps,.95),maxMs:gaps.length?Math.max(...gaps):null,over25Seconds:gaps.filter(g=>g>25000).length,
      leadingBoundaryMs:r.length?r[0].time-from:null,trailingBoundaryMs:r.length?until-r.at(-1).time:null},
  jitter:{definition:'P95 absolute deviation from median of positive persisted-record intervals up to 25 s',p95Ms:median===null?null:q(normalGaps.map(g=>Math.abs(g-median)),.95)},
  timestampDuplicates:r.length-new Set(r.map(x=>x.time)).size,idDuplicates:r.length-new Set(r.map(x=>x.Id)).size,
  invalidTimestamps:samples.rows.length-r.length,
  uptimeDecreases:r.slice(1).filter((x,i)=>Number.isSafeInteger(x.UptimeMs)&&Number.isSafeInteger(r[i].UptimeMs)&&x.UptimeMs<r[i].UptimeMs).length,
  connectivity:{offline:es.filter(e=>e.EventType==='DEVICE_OFFLINE').length,online:es.filter(e=>e.EventType==='DEVICE_ONLINE').length,
    paired: downtime.length, p50BackendOfflineToOnlineMs:q(downtime,.5),p95BackendOfflineToOnlineMs:q(downtime,.95),unpairedOnline,unpairedOffline},
  limitations:['Two-second firmware publishing is not equivalent to conditional roughly ten-second persistence. No packet loss rate is computed.',
    'Backend event duration is not Wi-Fi/MQTT reconnect latency. Decreasing uptime is not proof of a watchdog cause.',
    'Outage cause and missing periods require separate evidence. SensorReadings does not have boot identity, sequence or Worker watermark.']
};
await mkdir(output,{recursive:true});
const final=path.join(output,'stability-observation.json');
const temporary=final+'.partial';
await writeFile(temporary,JSON.stringify(result,null,2)+'\n');
await rename(temporary,final);
console.log(JSON.stringify({status:result.status, hours:elapsed, samples:r.length, requests}));
