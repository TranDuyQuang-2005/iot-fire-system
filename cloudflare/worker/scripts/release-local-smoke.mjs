// Local Worker/SQLite Durable Object wiring; all upstream HTTP routes are fixtures.
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
import { convertV4MiniflareOptions, Miniflare, Response } from 'miniflare';

const compile = async name => (await build({
  entryPoints: [fileURLToPath(new URL('../src/' + name + '.ts',import.meta.url))],
  bundle: true, write: false, format: 'esm', platform: 'neutral'
})).outputFiles[0].text;
const [workerCode, authCode] = await Promise.all([compile('index'),compile('auth')]);
const { createJwt } = await import('data:text/javascript;base64,' + Buffer.from(authCode).toString('base64'));
const bindings = {
  JWT_SECRET: randomBytes(32).toString('hex'), JWT_AUDIENCE:'IotFireClient', JWT_ISSUER:'IotFire',
  JWT_EXPIRES_SECONDS:'3600', SUPABASE_URL:'https://data.example.invalid',
  SUPABASE_SECRET_KEY:'sb_secret_fixture_only', EMQX_WEBHOOK_SECRET:randomBytes(24).toString('hex'),
  EMQX_API_URL:'https://broker.example.invalid', EMQX_API_KEY:'fixture', EMQX_API_SECRET:'fixture',
  TELEMETRY_PERSIST_SECONDS:'10', DEVICE_OFFLINE_SECONDS:'15', ALLOWED_ORIGINS:'http://localhost'
};
const device = 'RELEASE-BENCH-001';
let storedDevice={ Id:1, DeviceCode:device, Status:'OFFLINE' };
let history, historicalId;
const acks=[];
const outboundService = async request => {
  const url = new URL(request.url);
  if (url.hostname === 'broker.example.invalid' && url.pathname === '/publish') {
    acks.push(await request.json());
    return new Response(null,{status:202});
  }
  assert.equal(url.hostname,'data.example.invalid');
  assert.equal(request.headers.get('apikey'),bindings.SUPABASE_SECRET_KEY);
  if (url.pathname.endsWith('/Devices')) {
    if (request.method==='PATCH') storedDevice={...storedDevice,...await request.json()};
    return Response.json([storedDevice]);
  }
  if (url.pathname.endsWith('/SensorReadings')) {
    if (request.method==='POST') history={Id:1,...await request.json()};
    return Response.json(history ? [history] : []);
  }
  if (url.pathname.endsWith('/Events')) return Response.json([{Id:1}]);
  if (url.pathname.endsWith('/UserPushTokens')) return Response.json([]);
  if (url.pathname.endsWith('/rpc/ingest_iot_fire_event')) {
    const event=await request.json();
    assert.equal(event.p_historical,true);
    const inserted=historicalId===undefined;
    historicalId=2;
    return Response.json([{event_id:historicalId,inserted}]);
  }
  throw new Error('Unexpected fixture request');
};
const mf=new Miniflare(convertV4MiniflareOptions({modules:true,script:workerCode,
  compatibilityDate:'2026-11-19', durableObjects:{REALTIME:{className:'RealtimeCoordinator',useSQLite:true}},
  outboundService, bindings }));

try {
  const request=(route,init)=>mf.dispatchFetch('https://worker.local'+route,init);
  const {token}=await createJwt(bindings,{username:'fixture',role:'USER'});
  const route='/realtime?deviceId='+device;
  assert.equal((await request('/health')).status,200);
  assert.equal((await request(route)).status,401);
  const ws=await request(route,{headers:{Upgrade:'websocket','Sec-WebSocket-Protocol':'iot-fire, jwt.'+token}});
  assert.equal(ws.status,101);
  assert.equal(ws.headers.get('Sec-WebSocket-Protocol'),'iot-fire');
  const messages=[];
  ws.webSocket.addEventListener('message',event=>messages.push(JSON.parse(String(event.data))));
  ws.webSocket.accept();

  const ingest=(channel,data)=>request('/webhooks/emqx/'+channel,{method:'POST',
    headers:{'X-EMQX-Webhook-Secret':bindings.EMQX_WEBHOOK_SECRET},body:JSON.stringify(data)});
  const snapshot = { deviceId:device, temperature:null, humidity:null, temperatureRate:null,dhtQuality:'STALE',
    dhtOk:false, smokeRaw:1234, smokeLevel:'CRITICAL', state:'WARNING', mode:'AUTO', flameDetected:false,
    flameConfirmed:false, fanOn:false, pumpOn:false, buzzerOn:false, wifiRssi:-52, uptimeMs:3000,
    bootId:'a'.repeat(16),bootEpoch:1,sequence:1,sampledAtUnix:Math.floor(Date.now()/1000) };
  assert.equal((await (await ingest('telemetry',snapshot)).json()).accepted,true);
  assert.equal((await (await ingest('telemetry',snapshot)).json()).reason,'OLD_OR_DUPLICATE');
  const response = await request('/api/devices/'+device+'/latest',{headers:{Authorization:'Bearer '+token}});
  assert.equal(response.status,200);
  const latest=await response.json();
  assert.equal(latest.reading.dhtQuality,'STALE');
  assert.equal(latest.reading.temperatureRate,null);
  await new Promise(resolve=>setTimeout(resolve,100));
  assert.equal(messages.filter(message=>message.type==='TelemetryUpdated').length,1);
  console.log('PASS local production-shaped Worker, SQLite DO, authenticated REST and live WebSocket frame');

  const replay={deviceId:device,eventType:'FIRE_DETECTED',severity:'CRITICAL',state:'FIRE',
    message:'local fixture',uptimeMs:3000,historical:true,sourceEventId:device+':bench:1'};
  const before=messages.length;
  assert.equal((await ingest('event',replay)).status,200);
  assert.equal((await ingest('event',replay)).status,200);
  await new Promise(resolve=>setTimeout(resolve,100));
  assert.equal(messages.length,before);
  assert.equal(acks.length,2);
  for(const ack of acks) {
    assert.equal(ack.topic,'iot/fire/device/'+device+'/event-ack');
    assert.equal(ack.payload,replay.sourceEventId);
    assert.equal(ack.retain,false);
  }
  console.log('PASS replay ACKs twice without a repeated database insert or live WebSocket notification');
  ws.webSocket.close();
} finally {
  await mf.dispose();
}
