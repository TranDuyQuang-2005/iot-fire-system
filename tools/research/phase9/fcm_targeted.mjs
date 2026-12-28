// One harmless Firebase notification per condition, only after correlation with the USB handset.
import { execFileSync } from 'node:child_process';
import { readFileSync,writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { sign, randomBytes } from 'node:crypto';

const [vault,serviceFile,out,followup,caseOnly]=process.argv.slice(2);
const adb=join(process.env.LOCALAPPDATA,'Android','Sdk','platform-tools','adb.exe');
const pkg='com.iotfire.monitoring', project='iot-fire-monitoring-85448';
const start=()=>shell('am','start','-W','-n',pkg+'/.MainActivity');
const startMs=Date.now();
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const request=(url,opts={})=>fetch(url,{...opts,redirect:'error',signal:AbortSignal.timeout(8000)});
function local(...args) {
  return execFileSync(adb,args,{encoding:'utf8',windowsHide:true,timeout:14000,maxBuffer:16*1024*1024,
                              stdio:['ignore','pipe','pipe']});
}
function shell(...args){return local('shell',...args).replaceAll('\r','').trim();}
const active=local('devices').split(/\r?\n/).slice(1).filter(l=>/\sdevice\s*$/.test(l));
if (active.length!==1) throw new Error('The USB recipient is not unique');
const cfg={};
for (const line of readFileSync(vault,'utf8').split(/\r?\n/)) {
  const m=line.match(/^\s*([A-Z_]+)\s*=\s*(.*?)\s*$/);
  if (m) cfg[m[1]]=m[2].replace(/^(['"])(.*)\1$/,'$2');
}
const account=JSON.parse(readFileSync(serviceFile,'utf8'));
if (account.project_id!==project || account.token_uri!=='https://oauth2.googleapis.com/token')
  throw new Error('Unexpected Firebase project');
const label=[shell('getprop','ro.product.manufacturer'),shell('getprop','ro.product.model')].join(' ');
const b64=v=>Buffer.from(JSON.stringify(v)).toString('base64url');
const result={project_matches:true,auth_binding:'unique active registration and observed timestamp advance after USB launch',
              verified_recipient:false,attempts:[],started_utc:new Date().toISOString()};
let stage='verify-package-and-device';
async function tokens(select,extra={}) {
  const u=new URL('https://lmmqianbtgivdobqouwr.supabase.co/rest/v1/UserPushTokens');
  u.search=new URLSearchParams({select,IsActive:'eq.true',Platform:'eq.android',DeviceName:'eq.'+label,limit:'2',...extra});
  const headers={apikey:cfg.SUPABASE_SECRET_KEY};
  if (cfg.SUPABASE_SECRET_KEY.startsWith('eyJ')) headers.Authorization='Bearer '+cfg.SUPABASE_SECRET_KEY;
  const res=await request(u,{headers});
  if (!res.ok) throw new Error('registration-http-'+res.status);
  return {payload:await res.json(),clock:Date.parse(res.headers.get('date'))};
}
function foreground() {
  return shell('dumpsys','activity','activities').split('\n').some(l=>/topResumedActivity|mResumedActivity/.test(l)&&l.includes(pkg));
}
function matchingNotifications(marker) {
  // Return counts only. Do not retain notification records.
  const records=shell('dumpsys','notification',pkg);
  return records.split('\n').filter(l=>l.includes('NotificationRecord(')&&l.includes(pkg)&&l.includes(marker)).length;
}
function logs(marker) {
  let pid;
  try { pid=shell('pidof',pkg).split(/\s/)[0]; } catch { pid=''; }
  if (!/^\d+$/.test(pid)) return {app_pid_present:false,marker_lines:0,gms_or_firebase_app_lines:0};
  const text=local('logcat','-d','--pid='+pid,'-t','130','-s','FirebaseMessaging:D','Capacitor/Plugin:D','PushNotificationsPlugin:D');
  const lines=text.split('\n');
  return {app_pid_present:true,marker_lines:lines.filter(l=>l.includes(marker)).length,
          gms_or_firebase_app_lines:lines.filter(l=>/FcmBroadcast|FirebaseMessaging|pushNotificationReceived/i.test(l)).length};
}
function foregroundMarker(marker) {
  if (!foreground()) return false;
  const path='/data/local/tmp/antam-phase9-fcm.xml';
  try {
    shell('uiautomator','dump',path);
    return shell('cat',path).includes(marker);
  } catch { return false; }
  finally { try { shell('rm','-f',path); } catch {} }
}
async function oauth() {
  const now=Math.floor(Date.now()/1000);
  const head=b64({alg:'RS256',typ:'JWT'});
  const claims=b64({iss:account.client_email,scope:'https://www.googleapis.com/auth/firebase.messaging',
                   aud:account.token_uri,iat:now,exp:now+300});
  const input=head+'.'+claims;
  const assertion=input+'.'+sign('RSA-SHA256',Buffer.from(input),account.private_key).toString('base64url');
  const res=await request(account.token_uri,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
      body:new URLSearchParams({grant_type:'urn:ietf:params:oauth:grant-type:jwt-bearer',assertion})});
  if (!res.ok) throw new Error('firebase-oauth-'+res.status);
  return (await res.json()).access_token;
}
async function sendOne(token,key,mode,options={}) {
  if (foreground()!==(mode==='foreground')) throw new Error('application-state-gate');
  const marker=options.marker??('ANTAM-TEST-'+randomBytes(4).toString('hex'));
  const original=matchingNotifications(marker);
  const t=performance.now();
  const response=await request('https://fcm.googleapis.com/v1/projects/'+project+'/messages:send',
    {method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},
     body:JSON.stringify({message:{token,notification:{title:marker,body:'Thử kỹ thuật trên một điện thoại. Không phải cảnh báo.'},
          data:{eventType:'TEST',eventId:marker,route:'/'},android:{priority:'high',ttl:options.ttl??'45s',
            notification:{channel_id:'system',tag:marker,proxy:'ALLOW'}}}})});
  const attempt={mode,marker,http:response.status,http_elapsed_ms:Math.round(performance.now()-t),preexisting:original,
                 observation:'NO_POSITIVE_MARKER',delivery_elapsed_ms:null,window_limit_s:(options.observe??37000)/1000};
  result.attempts.push(attempt);
  if (options.afterSend) await options.afterSend(attempt);
  if (!response.ok) return false;
  const deadline=performance.now()+(options.observe??37000);
  let logSample;
  while (performance.now()<deadline) {
    const n=matchingNotifications(marker);
    if (n>0) {
      attempt.notification_records=n;attempt.observation='OS_NOTIFICATION_RECORD';break;
    }
    if (mode==='foreground' && foregroundMarker(marker)) {
      attempt.observation='APP_UI_MARKER';break;
    }
    logSample=logs(marker);
    if (logSample.marker_lines>0) {
      attempt.observation='APP_LOG_MARKER';break;
    }
    await pause(1500);
  }
  if (attempt.observation!=='NO_POSITIVE_MARKER') attempt.delivery_elapsed_ms=Math.round(performance.now()-t);
  attempt.filtered_log=logSample??logs(marker);
  return attempt.observation!=='NO_POSITIVE_MARKER';
}
try {
  const packageDump=shell('dumpsys','package',pkg);
  if (!packageDump.includes('versionName=1.3.0')||
      !/POST_NOTIFICATIONS: granted=true/.test(packageDump)) throw new Error('app-identity-or-permission');
  result.standby_bucket=shell('am','get-standby-bucket',pkg);
  stage='read-google-play-version';
  result.google_play_version=(shell('dumpsys','package','com.google.android.gms').match(/versionName=([^\s]+)/)||[])[1]??null;
  stage='bind-registration';
  const prior=await tokens('Id,LastSeenAt');
  if (prior.payload.length!==1 || !Number.isFinite(prior.clock)) throw new Error('recipient-not-unique');
  shell('am','force-stop',pkg);
  if (!start().includes('Status: ok')) throw new Error('launch-failed');
  const initial=prior.payload[0];
  let match;
  for (let i=0;i<14;i++) {
    await pause(1300);
    const latest=await tokens('Id,LastSeenAt');
    if (latest.payload.length!==1||latest.payload[0].Id!==initial.Id) throw new Error('recipient-changed');
    const hit=latest.payload[0];
    if (Date.parse(hit.LastSeenAt)>Date.parse(initial.LastSeenAt) && Date.parse(hit.LastSeenAt)>=prior.clock-2000
        && Date.parse(hit.LastSeenAt)<=latest.clock+2000) { match=hit; break; }
  }
  if (!match) throw new Error('recipient-not-correlated');
  const t=await tokens('Token,LastSeenAt',{Id:'eq.'+match.Id});
  if (t.payload.length!==1 || t.payload[0].LastSeenAt!==match.LastSeenAt || (t.payload[0].Token?.length??0)<20)
    throw new Error('recipient-validation-changed');
  result.verified_recipient=true;
  stage='google-oauth';
  const key=await oauth();
  const token=t.payload[0].Token;
  if (followup) {
    const previous=JSON.parse(readFileSync(followup,'utf8'));
    if (!previous.verified_recipient || !previous.positive_reference) throw new Error('recipient-validation-changed');
    stage='airgap-preflight';
    result.network_before={wifi:shell('settings','get','global','wifi_on'),mobile:shell('settings','get','global','mobile_data'),
                           bluetooth:shell('settings','get','global','bluetooth_on')};
    shell('input','keyevent','KEYCODE_HOME');
    await pause(1100);
    if (caseOnly==='swiped-only') {
      stage='owner-swiped-recent-task';
      const inRecents=()=>shell('dumpsys','activity','recents').split('\n')
        .some(line=>line.includes('Recent #')&&line.includes(pkg));
      result.task_present_before_swipe=inRecents();
      console.log('Waiting for only the An Tam card to be removed; do not Force Stop');
      const until=performance.now()+95000;
      while (result.task_present_before_swipe && performance.now()<until) {
        await pause(2200);
        if (!inRecents() && !foreground() && /\bstopped=false\b/.test(shell('dumpsys','package',pkg))) {
          result.recents_card_removed_without_force_stop=true;
          await sendOne(token,key,'swiped-recents',{ttl:'42s',observe:24000});
          break;
        }
      }
    } else if (caseOnly==='lock-only') {
      stage='lock-screen';
      shell('input','keyevent','KEYCODE_SLEEP');
      for (let i=0;i<18;i++) {
        await pause(650);
        if (/\bshowing=true\b/.test(shell('dumpsys','window','policy'))) {
          result.keyguard_confirmed=true;
          break;
        }
      }
      if (result.keyguard_confirmed) {
        await sendOne(token,key,'locked',{ttl:'45s',observe:27000});
      }
      shell('input','keyevent','KEYCODE_WAKEUP');
    } else {
    if (caseOnly!=='force-only') {
    stage='duplicate-test';
    const stable='ANTAM-TEST-'+randomBytes(4).toString('hex');
    const first=await sendOne(token,key,'background-dedup',{marker:stable,observe:18000});
    if (first) {
      await sendOne(token,key,'background-duplicate',{marker:stable,observe:6000});
      await pause(2500);
      result.duplicate_records_after_settle=matchingNotifications(stable);
    }
    stage='offline-recovery';
    if (result.network_before.wifi==='1' && result.network_before.mobile==='0') {
      try {
        shell('svc','wifi','disable');
        await pause(3000);
        const active=shell('dumpsys','connectivity').match(/Active default network:\s*([^\r\n]+)/i)?.[1]?.trim();
        result.offline_default_network_absent=!!active&&/^none|null$/i.test(active);
        if (result.offline_default_network_absent) {
          const t0=performance.now();
          await sendOne(token,key,'offline-then-wifi-restore',{ttl:'100s',afterSend:async attempt=>{
            await pause(3600);
            attempt.notifications_confirmed_offline=matchingNotifications(attempt.marker);
            shell('svc','wifi','enable');
            attempt.wifi_enable_elapsed_ms=Math.round(performance.now()-t0);
          }});
        }
      } finally { shell('svc','wifi','enable'); }
    }
    }
    stage='force-stop-isolated-test';
    shell('am','force-stop',pkg);
    await pause(650);
    result.force_stopped_flag=/\bstopped=true\b/.test(shell('dumpsys','package',pkg));
    if (result.force_stopped_flag) await sendOne(token,key,'force-stopped',{ttl:'18s',observe:23000});
    }
    result.network_after={wifi:shell('settings','get','global','wifi_on'),mobile:shell('settings','get','global','mobile_data'),
                          bluetooth:shell('settings','get','global','bluetooth_on')};
  } else {
    stage='foreground-test';
    const fg=await sendOne(token,key,'foreground');
    stage='background-test';
    shell('input','keyevent','KEYCODE_HOME');
    await pause(1100);
    const bg=await sendOne(token,key,'background');
    result.positive_reference=fg||bg;
    result.next_condition_status=result.positive_reference?'SAFE_TO_PLAN_FOLLOW_UP':'STOPPED_WITHOUT_POSITIVE_REFERENCE';
  }
} catch (err) {
  result.stopped_at=stage;
  const allowed=/^(registration-http-\d+|firebase-oauth-\d+|recipient-[a-z-]+|launch-failed|application-state-gate|app-identity-or-permission)$/;
  result.reason=allowed.test(err.message)?err.message:err.name;
} finally {
  try { result.restored_app=start().includes('Status: ok'); } catch { result.restored_app=false; }
  result.duration_s=(Date.now()-startMs)/1000;
  writeFileSync(out,JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify({matched:result.verified_recipient,statuses:result.attempts.map(r=>[r.mode,r.http,r.observation]),
                              blocked_at:result.stopped_at,reason:result.reason,restored:result.restored_app}));
}
