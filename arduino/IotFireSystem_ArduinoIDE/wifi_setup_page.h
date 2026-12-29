#pragma once

static const char WifiSetupPage[] PROGMEM = R"HTML(<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>An Tâm · Cài đặt kết nối</title>
<style>
:root{color-scheme:light dark;font:16px system-ui;--bg:#edf5f2;--paper:#fff;--text:#12343b;--muted:#48636a;--line:#788e88;--accent:#006951;--on:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#101f26;--paper:#172d32;--text:#e8f7f4;--muted:#b7d3ce;--line:#78988f;--accent:#82dfbe;--on:#092d24}}
*{box-sizing:border-box}body{max-width:35rem;margin:1rem auto;padding:0 1rem;background:var(--bg);color:var(--text)}h1,h2{margin:0}h2{font-size:1.1rem}p,small{color:var(--muted);line-height:1.45}
header,section{background:var(--paper);border:1px solid var(--line);border-radius:.85rem;padding:1rem;margin:.8rem 0}header{border-inline-start:5px solid var(--accent)}
label{display:block;margin:.65rem 0}input:not([type=checkbox]),select{width:100%;background:var(--paper);color:var(--text);border:1px solid var(--line);border-radius:.55rem;font:inherit;min-height:44px;padding:.5rem}
button{background:var(--paper);color:var(--text);border:1px solid var(--line);border-radius:.55rem;font:inherit;min-height:44px;padding:.5rem .7rem;margin:.25rem 0}
.primary{background:var(--accent);color:var(--on);border-color:var(--accent);font-weight:bold}button:disabled{opacity:.58}:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.pw{display:grid;grid-template-columns:1fr auto;gap:.5rem;align-items:center}#status{min-height:2.4em;padding:.5rem;border-inline-start:3px solid var(--accent);color:var(--text);overflow-wrap:anywhere}li{margin:.4rem 0;overflow-wrap:anywhere}
</style>
<header><h1>An Tâm</h1><p>Cài Wi-Fi 2,4 GHz cho ESP32. Hãy giữ điện thoại kết nối với điểm phát trong khi cài đặt.</p></header>
<section><h2>Xác thực ESP32</h2><label>Mã OLED <input id="proof" type="password" maxlength="26" autocomplete="off" autocapitalize="off" spellcheck="false" aria-describedby="proof-help"></label>
<small id="proof-help">Nhập liền 24 ký tự từ hai dòng trên OLED.</small><br><button id="read" type="button">Xác thực và xem mạng đã lưu</button></section>
<section><h2>Kết nối Wi-Fi</h2><button id="scan" type="button">Quét Wi-Fi</button><select id="networks" aria-label="Mạng tìm được"><option value="">Chọn mạng tìm được</option></select>
<form id="network"><label>Tên mạng (SSID) <input id="ssid" required maxlength="32" autocomplete="off" spellcheck="false"></label>
<label for="password">Mật khẩu Wi-Fi</label><div class="pw"><input id="password" type="password" maxlength="64" autocomplete="off" autocapitalize="off"><button id="reveal" type="button" aria-pressed="false">Hiện</button></div>
<small>Để trống nếu mạng không có mật khẩu.</small>
<label><input id="remember" type="checkbox" checked> Ghi nhớ mạng</label>
<button class="primary" type="submit">Lưu và kết nối</button><p id="status" role="status" aria-live="polite"></p></form></section>
<section><h2>Mạng đã lưu</h2><ul id="profiles"></ul></section>
<script>
const el=id=>document.getElementById(id);
const status=m=>{el('status').textContent=m;};
const messages={ready:'Phiên cấu hình đang mở.',busy:'Thiết bị đang xử lý. Thử lại sau.',
 denied:'Kiểm tra mã OLED và phiên cấu hình.', accepted:'Đã nhận yêu cầu.',
 connected:'Đã kết nối Wi-Fi và lưu theo lựa chọn.', temporary:'Đã kết nối Wi-Fi tạm thời.',
 failed:'Chưa kết nối được. Kiểm tra SSID và mật khẩu rồi thử lại.',
 full:'Đã lưu đủ 5 mạng. Hãy xóa một mạng trước.',
 storage:'Không ghi được hồ sơ. Thiết bị sẽ dùng cấu hình đã lưu.',
 invalid:'Thông tin chưa hợp lệ.', scan_ready:'Quét Wi-Fi hoàn tất.', updated:'Đã cập nhật mạng đã lưu.'};
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function call(op, fields={}) {
  const proof=el('proof').value.replace(/[\s-]/g,'').toLowerCase();
  if(!/^[0-9a-f]{24}$/.test(proof))throw new Error('Nhập đủ 24 ký tự mã OLED hiện tại.');
  const response=await fetch('/api',{method:'POST',cache:'no-store',
    headers:{'Content-Type':'application/json','Authorization':'Bearer '+proof},
    body:JSON.stringify({op,...fields})});
  const data=await response.json();
  if (!response.ok || data.error) throw new Error(messages[data.error]||'Không thể gửi yêu cầu.');
  return data;
}
async function run(action) {
  if (document.body.inert) return;
  document.body.inert=true;
  try {await action();} catch(error){status(error instanceof TypeError?'Mất kết nối với mạng cấu hình. Kết nối lại để thử tiếp.':error.message);}
  finally{document.body.inert=false;}
}
async function awaitResult(expected) {
  for(let attempt=0;attempt<25;attempt++){
    await wait(700);
    const value=await call('state');
    if (expected.includes(value.phase)) return value;
  }
  throw new Error('Hết thời gian chờ. Kiểm tra trạng thái thiết bị.');
}
async function render() {
  const value=await call('state');
  status((value.wifi?'Wi-Fi đã kết nối. ':'Wi-Fi chưa kết nối. ')+(value.mqtt?'MQTT online.':'MQTT offline.'));
  el('profiles').replaceChildren();
  for(let index=0;index<value.profiles;index++){
    const profile=await call('profile',{index});
    const li=document.createElement('li');
    li.append(profile.ssid+' · ưu tiên '+profile.priority+' ');
    for(const [title,op,fields] of [['Ưu tiên','priority',{priority:9}],['Xóa','forget',{}]]){
      const button=document.createElement('button');button.type='button';button.textContent=title;
      button.onclick=()=>run(async()=>{if(op==='forget'&&!confirm('Xóa mạng này khỏi ESP32?'))return;
        await call(op,{index,...fields});await awaitResult(['updated','storage','invalid']);await render();});
      li.append(button);
    }
    el('profiles').append(li);
  }
}
el('read').onclick=()=>run(async()=>{status('Đang đọc trạng thái ESP32…');await render();});
el('reveal').onclick=()=>{const p=el('password'),b=el('reveal'),show=p.type==='password';p.type=show?'text':'password';b.textContent=show?'Ẩn':'Hiện';b.setAttribute('aria-pressed',show?'true':'false');};
el('scan').onclick=()=>run(async()=>{
  status('ESP32 đang quét Wi-Fi…');await call('scan');
  const value=await awaitResult(['scan_ready','failed']);
  el('networks').replaceChildren(new Option('Chọn mạng tìm được',''));
  for(let index=0;index<value.networks;index++){
    const result=await call('result',{index});
    el('networks').add(new Option(result.ssid,result.ssid));
  }
  status(value.phase==='failed'?'Không quét được Wi-Fi. Thử lại hoặc nhập tên mạng.':value.networks?messages.scan_ready:'Không tìm thấy mạng. Bạn có thể nhập tên mạng.');
});
el('networks').onchange=()=>{if(el('networks').value)el('ssid').value=el('networks').value;};
el('network').onsubmit=event=>{
  event.preventDefault();
  run(async()=>{
    const enc=new TextEncoder(),key=el('password').value,len=enc.encode(key).length;
    if(enc.encode(el('ssid').value).length>32||len&&(len<8||len>63&&!/^[0-9a-f]{64}$/i.test(key)))throw new Error('Kiểm tra độ dài tên mạng hoặc mật khẩu.');
    status('Đang gửi yêu cầu kết nối Wi-Fi…');
    try{await call('connect',{ssid:el('ssid').value,password:el('password').value,remember:el('remember').checked});}
    finally{const p=el('password'),b=el('reveal');p.value='';p.type='password';b.textContent='Hiện';b.setAttribute('aria-pressed','false');}
    status('ESP32 đang thử kết nối Wi-Fi…');
    const value=await awaitResult(['connected','temporary','failed','storage','full']);
    status(messages[value.phase]+' '+(value.mqtt?'MQTT online.':'MQTT chưa được xác nhận online.'));
  });
};
</script></html>)HTML";
