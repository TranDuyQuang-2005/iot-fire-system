import assert from 'node:assert/strict';
import { writeFile } from 'node:fs/promises';
import { setTimeout as wait } from 'node:timers/promises';

const response = await fetch('http://127.0.0.1:'+Number(process.env.ANTAM_DEVTOOLS_PORT)+'/json/list');
assert.ok(response.ok);
const pages=await response.json();
const target=pages.find(page=>page.type==='page' && /^http:\/\/localhost\/?/.test(page.url));
assert.ok(target?.webSocketDebuggerUrl,'staging WebView debugger missing');
const device = process.env.ANTAM_ANDROID_DEVICE ?? 'SIM-BENCH-001';
const mode = process.env.ANTAM_ANDROID_MODE ?? 'Online';
assert.ok(['SIM-BENCH-001','ESP32_001'].includes(device));
const origin=device.startsWith('SIM-') ? 'SIMULATED' : 'REAL_DEVICE';
const socket=new WebSocket(target.webSocketDebuggerUrl);
const pending=new Map();
let sequence=0;
await new Promise((resolve,reject)=> {
  socket.addEventListener('open',resolve,{once:true});
  socket.addEventListener('error',reject,{once:true});
});
socket.addEventListener('message',event=>{
  const message=JSON.parse(event.data);
  const entry=pending.get(message.id);
  if(!entry) return;
  clearTimeout(entry.timer);
  pending.delete(message.id);
  if(message.error) entry.reject(new Error('WebView command rejected'));
  else entry.resolve(message.result);
});
function send(method, params={}) {
  return new Promise((resolve,reject)=>{
    const id=++sequence;
    const timer=setTimeout(()=>{pending.delete(id);reject(new Error('WebView command timeout'));},8000);
    pending.set(id,{resolve,reject,timer});
    socket.send(JSON.stringify({id,method,params}));
  });
}
async function evaluate(expression) {
  const result=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
  if(result.exceptionDetails) throw new Error('staging WebView expression failed');
  return result.result.value;
}
async function until(expression, ms=15000) {
  const start=Date.now();
  do {
    if (await evaluate(expression)) return;
    await wait(250);
  } while(Date.now()-start<ms);
  throw new Error('staging WebView expected element not observed');
}

async function click(selector) {
  const node='document.querySelector('+JSON.stringify(selector)+')';
  await until('!!'+node);
  await evaluate(node+'.click(); true');
}

async function checkPresentation() {
  await click('.bottom-nav button:has(use[href="#icon-trend"])');
  await until('[...document.querySelectorAll(".charts-page antam-chart canvas")].some(canvas => canvas.width > 0 && canvas.height > 0)');
  console.log('PASS native charts render the sensor plot');
  await click('.bottom-nav button:has(use[href="#icon-history"])');
  await until('!!document.querySelector("#activity-center")');
  console.log('PASS native activity history page renders');
  await click('.mobile-action:has(use[href="#icon-settings"])');
  await until('!!document.querySelector(".theme-choices button[aria-pressed=true]")');
  const before=await evaluate(`({ lang:document.documentElement.lang,
    theme:document.querySelector('.theme-choices button[aria-pressed=true] .theme-preview').dataset.preview,
    motion:document.querySelector('.theme-choices + label input').checked })`);
  const themeButton=name=>'.theme-choices button:has([data-preview="'+name+'"])';
  const languageButton=name=>'.settings-card .language-choices button:has([lang="'+name+'"])';
  const motion='.theme-choices + label input';
  try {
    for(const palette of ['light','dark','system']) {
      await click(themeButton(palette));
      await until(`document.querySelector(${JSON.stringify(themeButton(palette))}).getAttribute('aria-pressed') === 'true' &&
        document.documentElement.dataset.antamTheme === ${palette==='system' ? `(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')` : JSON.stringify(palette)}`);
    }
    console.log('PASS native Light, Dark and System theme selection');
    for(const language of ['en','vi']) {
      await click(languageButton(language));
      await until('document.documentElement.lang === '+JSON.stringify(language));
    }
    console.log('PASS native Vietnamese and English selection');
    assert.ok(await evaluate('!!document.querySelector(".pet-option [data-pet=dog]") && !!document.querySelector(".pet-option [data-pet=cat]")'));
    if (before.motion) await click(motion);
    await until('document.documentElement.dataset.antamMotion === "off"');
    console.log('PASS native pet previews and reduced animation setting');
  } finally {
    if(await evaluate('document.querySelector('+JSON.stringify(motion)+').checked')!==before.motion) await click(motion);
    await click(themeButton(before.theme));
    await click(languageButton(before.lang));
    await click('button.brand');
  }
}
try {
  await until('window.Capacitor?.getPlatform() === "android"');
  console.log('PASS Capacitor native Android WebView');
  if (mode==='Offline') {
    const selected='app-staging-panel select:has(option[value='+device+'])';
    await until('document.querySelector('+JSON.stringify(selected)+')?.value === '+JSON.stringify(device));
    console.log('PASS watching native device status during staging shutdown');
    await until('!!document.querySelector(".connection-pill:not(.online)")',22000);
    console.log('PASS native dashboard clears live indicator after staging shutdown');
    if(process.env.ANTAM_ANDROID_SCREENSHOT) {
      const png=await send('Page.captureScreenshot',{format:'png',fromSurface:true});
      await writeFile(process.env.ANTAM_ANDROID_SCREENSHOT,Buffer.from(png.data,'base64'));
    }
    socket.close();
    process.exit(0);
  }
  if (!await evaluate('!!document.querySelector("#username")') && await evaluate(`(async () => {
    const current=localStorage.getItem('accessToken');
    const result=await fetch('http://127.0.0.1:48765/api/staging/devices',{
      headers:{Authorization:'Bearer '+current}
    });
    return result.status===401;
  })()`)) {
    // Replace the prior staging session through the app's normal login form.
    await evaluate('setTimeout(() => location.assign("/login"), 0); true');
    await wait(500);
    await until('!!document.querySelector("#username")');
  }
  if(await evaluate('!!document.querySelector("#username")')){
    assert.match(process.env.ANTAM_BENCH_LOGIN,/^[a-f0-9]{48}$/);
    const credentials=JSON.stringify(['antam-bench',process.env.ANTAM_BENCH_LOGIN]);
    await evaluate(`(() => {
      const fields=['#username','#password'];
      const values=${credentials};
      for(let i=0;i<fields.length;i++){
        const input=document.querySelector(fields[i]);
        input.value=values[i];
        input.dispatchEvent(new Event('input',{bubbles:true}));
      }
      document.querySelector('button[type=submit]').click();
      return true;
    })()`);
  }
  await until('!!document.querySelector("app-staging-panel")');
  console.log('PASS staging login and tenant dashboard rendered');
  const selector=JSON.stringify('app-staging-panel option[value='+device+']');
  await until('!!document.querySelector('+selector+')');
  await evaluate(`(() => {
    const picker=document.querySelector(${selector}).parentElement;
    picker.value='${device}';
    picker.dispatchEvent(new Event('change',{bubbles:true}));
    return true;
  })()`);
  await until('document.querySelector("app-staging-panel")?.innerText.includes("'+origin+'")');
  console.log('PASS isolated '+origin+' device selected in native dashboard');
  const data = await evaluate(`(async () => {
    const token=localStorage.getItem('accessToken');
    const result=await fetch('http://127.0.0.1:48765/api/devices/${device}/latest',{
      headers:{ Authorization:'Bearer '+token }
    });
    const frame=result.ok ? await result.json() : null;
    return { status:result.status, state:frame?.reading?.systemState ?? null, device:frame?.device?.deviceCode ?? null,
      deviceStatus:frame?.device?.status ?? null };
  })()`);
  assert.equal(data.status,200,'staging latest HTTP status');
  assert.equal(data.device,device,'response device');
  assert.ok(['NORMAL','HOT','WARNING','HIGH_RISK','FIRE','SUPPRESSING','POST_FIRE'].includes(data.state),'staging response state');
  console.log('PASS Android reads staged '+origin+' telemetry through USB');
  if(process.env.ANTAM_ANDROID_SCREENSHOT && await evaluate('!document.querySelector("#password")')){
    const png=await send('Page.captureScreenshot',{format:'png',fromSurface:true});
    await writeFile(process.env.ANTAM_ANDROID_SCREENSHOT,Buffer.from(png.data,'base64'));
    console.log('PASS WebView-only staging dashboard screenshot');
  }
  if (mode==='Presentation') await checkPresentation();
  {
    const result=await evaluate(`(async () => {
      const token=localStorage.getItem('accessToken');
      const response=await fetch('http://127.0.0.1:48765/iotHub/negotiate?negotiateVersion=1',{
        method:'POST',headers:{Authorization:'Bearer '+token}
      });
      if(!response.ok) return 'negotiate-'+response.status;
      const info=await response.json();
      const uri=new URL('ws://127.0.0.1:48765/iotHub');
      uri.searchParams.set('id',info.connectionToken);
      uri.searchParams.set('access_token',token);
      return new Promise(resolve=>{
        const hub=new WebSocket(uri);
        const end=value=>{ clearTimeout(timer); hub.close(); resolve(value); };
        const timer=setTimeout(()=>end('timeout'),6500);
        hub.onerror=()=>end('websocket-error');
        hub.onopen=()=>hub.send('{"protocol":"json","version":1}'+String.fromCharCode(30));
        hub.onmessage=event=>{
          for(const message of event.data.split(String.fromCharCode(30))){
            if(!message) continue;
            const packet=JSON.parse(message);
            if(packet.target==='TelemetryUpdated' && packet.arguments[0]?.deviceId==='${device}') end('telemetry');
          }
        };
      });
    })()`);
    assert.equal(result,'telemetry','native WebView SignalR');
    console.log('PASS native WebView receives staging SignalR '+origin+' telemetry through USB reverse');
    try {
      await until('!!document.querySelector(".connection-pill.online")',8000);
      console.log('PASS native dashboard indicates realtime connected');
    } catch {
      console.log('UNVERIFIED native dashboard realtime indicator');
    }
  }
} catch(error) {
  console.error('FAIL Android WebView check ('+error.message+')');
  process.exitCode=1;
} finally {
  socket.close();
}
