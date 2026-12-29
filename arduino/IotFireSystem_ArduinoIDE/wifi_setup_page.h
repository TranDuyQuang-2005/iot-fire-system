#pragma once

static const char WifiSetupPage[] PROGMEM = R"HTML(<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>An Tâm · Cài đặt kết nối</title>
<style>
:root{color-scheme:light dark;font:16px system-ui}body{max-width:35rem;margin:2rem auto;padding:0 1rem}h1{margin-bottom:.2rem}
section{border:1px solid #8886;border-radius:.65rem;padding:1rem;margin:1rem 0}label{display:block;margin:.6rem 0}
input:not([type=checkbox]),select{box-sizing:border-box;width:100%;font:inherit;padding:.45rem}
button{font:inherit;padding:.45rem .65rem;margin:.25rem 0}#status{min-height:2.5em}li{margin:.4rem 0;overflow-wrap:anywhere}
</style>
<h1>An Tâm</h1><p>Cài đặt Wi-Fi cho ESP32</p>
<section><label>Mã trên OLED <input id="proof" type="password" maxlength="24" autocomplete="off"></label>
<button id="read">Kiểm tra kết nối và mạng đã lưu</button></section>
<section><button id="scan">Quét Wi-Fi</button><select id="networks" aria-label="Mạng tìm được"><option value="">Chọn mạng tìm được</option></select>
<form id="network"><label>Tên mạng (SSID) <input id="ssid" required maxlength="32" autocomplete="off"></label>
<label>Mật khẩu Wi-Fi <input id="password" type="password" maxlength="64" autocomplete="off"></label>
<label><input id="remember" type="checkbox" checked> Ghi nhớ mạng</label>
<button type="submit">Lưu và kết nối</button><p id="status" role="status" aria-live="polite"></p></form></section>
<section><strong>Mạng đã lưu</strong><ul id="profiles"></ul></section>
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
  const response=await fetch('/api',{method:'POST',cache:'no-store',
    headers:{'Content-Type':'application/json','Authorization':'Bearer '+el('proof').value.trim()},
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
el('read').onclick=()=>run(render);
el('scan').onclick=()=>run(async()=>{
  await call('scan');
  const value=await awaitResult(['scan_ready','failed']);
  el('networks').replaceChildren(new Option('Chọn mạng tìm được',''));
  for(let index=0;index<value.networks;index++){
    const result=await call('result',{index});
    el('networks').add(new Option(result.ssid,result.ssid));
  }
  status(messages[value.phase]);
});
el('networks').onchange=()=>{if(el('networks').value)el('ssid').value=el('networks').value;};
el('network').onsubmit=event=>{
  event.preventDefault();
  run(async()=>{
    status('Đang gửi yêu cầu kết nối Wi-Fi…');
    try{await call('connect',{ssid:el('ssid').value,password:el('password').value,remember:el('remember').checked});}
    finally{el('password').value='';}
    status('ESP32 đang thử kết nối Wi-Fi…');
    const value=await awaitResult(['connected','temporary','failed','storage','full']);
    status(messages[value.phase]+' '+(value.mqtt?'MQTT online.':'MQTT chưa được xác nhận online.'));
  });
};
</script></html>)HTML";
