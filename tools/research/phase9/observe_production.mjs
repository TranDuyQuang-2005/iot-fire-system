// Read-only service observation. Secrets are read once from the local credential file, never printed.
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { connect } from 'node:tls';
const [local, out, ...flags] = process.argv.slice(2);
const timeout = (ms = 9500) => AbortSignal.timeout(ms);
const worker = 'https://iot-fire-worker.duyquang022005.workers.dev';
const site = 'https://iot-fire-monitoring-85448.web.app';
const supabase = 'https://lmmqianbtgivdobqouwr.supabase.co';
const device = 'ESP32_001';
const cfg = {};
for (const line of readFileSync(local,'utf8').split(/\r?\n/)) {
  const parts = line.match(/^\s*([A-Z_]+)\s*=\s*(.*?)\s*$/);
  if (parts) cfg[parts[1]] = parts[2].replace(/^(['"])(.*)\1$/,'$2');
}
const broker = new URL(cfg.EMQX_API_URL);
if (broker.protocol !== 'https:' || !broker.hostname.endsWith('.emqxsl.com') || broker.username || broker.search)
  throw new Error('Configured broker endpoint does not match production allowlist');
const api = new URL(broker.href.replace(/\/$/, '').replace(/(?:\/api\/v5)?$/, '/api/v5')+'/');
const stamp=()=>new Date().toISOString();
const get = (u, init={}) => fetch(u,{...init,signal:timeout(),redirect:'error'});
const basic = {Authorization:'Basic '+Buffer.from(cfg.EMQX_API_KEY+':'+cfg.EMQX_API_SECRET).toString('base64')};
const service = {apikey:cfg.SUPABASE_SECRET_KEY};
if (!cfg.SUPABASE_SECRET_KEY.startsWith('sb_secret_')) service.Authorization='Bearer '+cfg.SUPABASE_SECRET_KEY;
const safe = async (job) => { try { return await job(); } catch (err) { return {error:err.name}; } };
function tlsEndpoint() {
  return new Promise(resolve=>{
    const sock=connect({host:broker.hostname,port:8883,servername:broker.hostname,rejectUnauthorized:true});
    sock.setTimeout(8000);
    sock.once('secureConnect',()=>{resolve({verified:sock.authorized,protocol:sock.getProtocol()});sock.end();});
    sock.once('timeout',()=>{sock.destroy();resolve({verified:false,reason:'timeout'});});
    sock.once('error',e=>resolve({verified:false,reason:e.code??e.name}));
  });
}
async function status(url,init) {
  const response=await get(url,init);
  return {http:response.status, cors:response.headers.get('access-control-allow-origin')===site};
}
async function hosting() {
  const response=await get(site+'/login');
  const html=await response.text();
  const match=html.match(/(?:src|href)="(main-[A-Z0-9]+\.js)"/);
  const bytes=match?Buffer.from(await (await get(site+'/'+match[1])).arrayBuffer()):null;
  return {http:response.status,asset:match?.[1],sha256:bytes?createHash('sha256').update(bytes).digest('hex'):null};
}
async function sessions() {
  const query = new URL('clients',api);
  query.search = new URLSearchParams({like_clientid:device,limit:'20'});
  const response=await get(query,{headers:basic});
  const data=response.ok?await response.json():null;
  const rows=(data?.data??[]).filter(row=>row.clientid===device||row.clientid.startsWith(device+'-'));
  return {http:response.status,matched:rows.length,connected:rows.filter(row=>row.connected===true).length,
          receive_messages:rows.reduce((n,r)=>n+(Number(r.recv_msg)||0),0)};
}
let deviceKey;
async function resolveDevice() {
  const query=new URL('/rest/v1/Devices',supabase);
  query.search=new URLSearchParams({select:'Id',DeviceCode:'eq.'+device,limit:'1'});
  const r=await get(query,{headers:service});
  const rows=r.ok?await r.json():[];
  if (rows.length===1 && Number.isSafeInteger(rows[0].Id)) deviceKey=rows[0].Id;
  return {http:r.status,device_match:deviceKey!==undefined};
}
async function dbRows(table, columns, order, limit) {
  const query=new URL('/rest/v1/'+table,supabase);
  if (deviceKey===undefined) return {http:null,data:[]};
  query.search=new URLSearchParams({select:columns,DeviceId:'eq.'+deviceKey,order,limit:String(limit)});
  const response=await get(query,{headers:service});
  const data=response.ok?await response.json():[];
  return {http:response.status,server_date:response.headers.get('date'),data};
}
async function telemetry() {
  const got=await dbRows('SensorReadings','ReceivedAt,Temperature,Humidity,SmokeRaw,FlameDetected,SystemState,Mode,FanOn,PumpOn,BuzzerOn,DhtOk,DhtQuality,UptimeMs','ReceivedAt.desc',8);
  const d=got.data;
  const age=d[0]?(Date.parse(got.server_date)-Date.parse(d[0].ReceivedAt))/1000:null;
  const newRows=d.map(r=>({received_utc:r.ReceivedAt,uptime_ms:r.UptimeMs,state:r.SystemState,mode:r.Mode,
     all_load_flags_off:[r.FanOn,r.PumpOn,r.BuzzerOn].every(x=>x===false),
     dht_quality:r.DhtQuality,dht_ok:r.DhtOk,temp_present:Number.isFinite(r.Temperature),
     humidity_present:Number.isFinite(r.Humidity),ao_rail:r.SmokeRaw===4095,flame:r.FlameDetected}));
  return {http:got.http,server_date:got.server_date,newest_age_s:age,rows:newRows};
}
async function watermark() {
  const path=new URL('/rest/v1/TelemetryWatermarks',supabase);
  path.search=new URLSearchParams({select:'BootEpoch,Sequence,AcceptedAt',DeviceCode:'eq.'+device,limit:'1'});
  const res=await get(path,{headers:service});
  return {http:res.status,data:res.ok?await res.json():[],scope:'ASP.NET ledger where present; the live Worker uses its Durable Object'};
}
async function webhookGates() {
  const opts={method:'POST',body:'null',headers:{'Content-Type':'application/json'}};
  const result={};
  for (const key of ['telemetry','event','command-response']) {
    const endpoint=worker+'/webhooks/emqx/'+key;
    result[key]={anonymous:(await status(endpoint,opts)).http,
       authenticated_invalid:(await status(endpoint,{...opts,headers:{...opts.headers,'X-EMQX-Webhook-Secret':cfg.EMQX_WEBHOOK_SECRET}})).http};
  }
  return result;
}
async function naturalEvents() {
  const r=await dbRows('Events','CreatedAt,EventType,SourceUptimeMs','CreatedAt.desc',3);
  return {http:r.http,data:r.data.map(x=>({at:x.CreatedAt,kind:x.EventType,source_uptime_present:x.SourceUptimeMs!=null}))};
}
const latest=worker+'/api/devices/'+device+'/latest';
const proof={started_utc:stamp()};
proof.device_lookup=await safe(resolveDevice);
const requests={health:()=>status(worker+'/health'),anonymous_rest:()=>status(latest,{headers:{Origin:site}}),
  anonymous_ws:()=>status(worker+'/realtime?deviceId='+device),hosting,tls:tlsEndpoint,
  supabase:telemetry,emqx:sessions,watermark,natural_events:naturalEvents};
if (flags.includes('--webhook-gates')) requests.webhook=webhookGates;
Object.assign(proof,Object.fromEntries(await Promise.all(Object.entries(requests).map(async ([k,v])=>[k,await safe(v)]))));
const wait=flags.includes('--quick')?0:18000;
if (wait) await new Promise(resolve=>setTimeout(resolve,wait));
proof.repeat={supabase:await safe(telemetry),emqx:await safe(sessions),watermark:await safe(watermark)};
proof.finished_utc=stamp();
writeFileSync(out,JSON.stringify(proof,null,2)+'\n');
const column=key=>proof[key]?.http;
console.log(JSON.stringify({health:column('health'),rest_no_auth:column('anonymous_rest'),ws_no_auth:column('anonymous_ws'),
  hosting:column('hosting'),emqx:column('emqx'),session_connected:proof.emqx?.connected,tls:proof.tls?.verified,
  supabase:column('supabase'),latest_age_s:proof.supabase?.newest_age_s,advanced:proof.supabase?.rows?.[0]?.received_utc!==proof.repeat.supabase?.rows?.[0]?.received_utc,
  watermark_http:column('watermark'),events_http:column('natural_events')}));
