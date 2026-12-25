import assert from 'node:assert/strict';
import { createServer } from 'node:net';
import { randomBytes } from 'node:crypto';
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const requireFixture=createRequire(path.join(path.resolve(process.env.ANTAM_TEST_DEPS ?? '.'),'package.json'));
const load=name=>import(pathToFileURL(requireFixture.resolve(name)).href);
const { default:Aedes }=await load('aedes');
const { connectAsync }=await load('mqtt');
const broker=Aedes();
const testValue=randomBytes(18).toString('hex');
const principals=new Set(['device-a','device-b','fixture-api']);
const base='iot/fire/device/';
function right(client, topic, publish) {
  const parts=topic.split('/');
  if(parts.length!==5 || parts.slice(0,3).join('/')!=='iot/fire/device') return false;
  const [, , , device, operation]=parts;
  const sending=['telemetry','event','command-response'];
  const receiving=['event-ack','command'];
  if(!['device-a','device-b'].includes(device)) return false;
  if(client.id==='fixture-api') return (publish?receiving:sending).includes(operation);
  return device===client.id && (publish?sending:receiving).includes(operation);
}
broker.authenticate=(client,user,password,callback)=>callback(null,principals.has(client.id) &&
  user===client.id && password?.toString()===testValue);
broker.authorizePublish=(client,packet,callback)=>callback(right(client,packet.topic,true) && !packet.retain ? null : new Error('ACL denied'));
broker.authorizeSubscribe=(client,subscription,callback)=>callback(null,right(client,subscription.topic,false)?subscription:null);
const server=createServer(broker.handle);
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const url='mqtt://127.0.0.1:'+server.address().port;
const open=(id)=>connectAsync(url,{clientId:id,username:id,password:testValue,reconnectPeriod:0});
const api=await open('fixture-api');
const one=await open('device-a');
const two=await open('device-b');
try {
  assert.equal((await one.subscribeAsync(base+'device-a/event-ack'))[0].qos,0);
  await assert.rejects(two.subscribeAsync(base+'device-a/event-ack'));
  await assert.rejects(one.subscribeAsync(base+'+/command'));
  const receipt=new Promise((resolve,reject)=>{
    one.once('message',(_,b)=>resolve(b.toString()));
    const t=setTimeout(()=>reject(new Error('message timeout')),1500); t.unref();
  });
  await api.publishAsync(base+'device-a/event-ack','device-a:fixture:1',{qos:1});
  assert.equal(await receipt,'device-a:fixture:1');
  const close=new Promise(resolve=>two.once('close',resolve));
  two.publish(base+'device-a/event-ack','device-a:fixture:1',{qos:1});
  await close;
  console.log('PASS ACL API ACK delivered only to assigned device, wildcard and cross-device denied');
} finally {
  await Promise.all([api.endAsync(true),one.endAsync(true),two.endAsync(true)]);
  await new Promise(resolve=>broker.close(resolve));
  server.close();
}
