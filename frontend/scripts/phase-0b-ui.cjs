const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.ANTAM_PLAYWRIGHT_MODULE || 'playwright-core');
const { serve, setup, go, deviceCode, instant } = require('./antam-ui-smoke.cjs');

const commandId = i => i.toString(16).padStart(32,'0');
const report = (name, fn) => [name,fn];
const equalText = async (locator, text) => assert.equal(await locator.innerText(), text);
const results = [];
const before = process.argv.includes('--before');

async function run(browser, host, name, action, options={}) {
  const qa = await setup(browser,host,options);
  try {
    await qa.navigate();
    await qa.page.waitForFunction(() => document.querySelector('.connection-pill')?.classList.contains('online'));
    await action(qa);
    console.log('PASS '+name);
    results.push(true);
  } catch (error) {
    console.log((before ? 'REPRODUCED ' : 'FAIL ')+name+' '+error.message.split('\n')[0]);
    results.push(before);
  } finally {
    await qa.page.close();
  }
}

async function main() {
  const app = await serve(path.resolve(process.env.ANTAM_BUILD));
  const browser = await chromium.launch({ executablePath: process.env.ANTAM_CHROMIUM });
  try {
    await run(browser,app.url,'F13 ignores unrelated response and distinguishes APPLIED output',async qa => {
      await go(qa.page,'devices','Thiết bị');
      const buttons=qa.page.locator('.control-panel .toggle-group button');
      await buttons.nth(2).click();
      await qa.page.locator('.command-status').getByText(/Đã gửi/).waitFor();
      qa.send('CommandStatusChanged',{deviceId:deviceCode,commandId:commandId(8),command:'FAN_ON',status:'ACKNOWLEDGED'});
      await qa.page.waitForTimeout(150);
      assert.equal(await buttons.nth(2).isDisabled(),true);
      qa.send('CommandStatusChanged',{deviceId:deviceCode,commandId:commandId(1),command:'FAN_ON',status:'APPLIED'});
      await qa.page.locator('.command-status').getByText(/Firmware đã áp dụng/).waitFor();
      assert.equal(await buttons.nth(2).isDisabled(),false);
      assert.equal(await qa.page.locator('.equipment-row[data-device=fan].running').count(),0);
    });
    if (!before) await run(browser,app.url,'F13 missing hub reply releases controls with reconciled TIMEOUT',async qa => {
      await go(qa.page,'devices','Thiết bị');
      const buttons=qa.page.locator('.control-panel .toggle-group button');
      await qa.page.clock.install();
      await buttons.nth(2).click();
      await qa.page.locator('.command-status').getByText(/Đã gửi/).waitFor();
      await qa.page.clock.fastForward(19_000);
      await qa.page.locator('.command-status').getByText(/Quá thời gian/).waitFor();
      assert.equal(await buttons.nth(2).isDisabled(),false);
      qa.send('CommandStatusChanged',{deviceId:deviceCode,commandId:commandId(1),command:'FAN_ON',status:'APPLIED'});
      await qa.page.waitForTimeout(100);
      assert.match(await qa.page.locator('.command-status').innerText(),/Quá thời gian/);
    },{commandStatus: commandId => ({deviceId:deviceCode, commandId, command:'FAN_ON', status:'TIMEOUT'})});
    await run(browser,app.url,'F05 historical FIRE cannot raise a live banner or toast',async qa => {
      const event={ eventId:'hist', deviceId:deviceCode, eventType:'FIRE_DETECTED', severity:'CRITICAL', historical:true, createdAt:instant(20000) };
      qa.send('AlertCreated',event);
      qa.send('FireDetected',event);
      await qa.page.waitForTimeout(150);
      await equalText(qa.page.locator('.system-banner h2'),'Mọi thứ bình thường');
      assert.equal(await qa.page.locator('.toast').count(),0);
    });
    await run(browser,app.url,'F02/F12 reports cutoff and invalid DHT without inventing output',async qa => {
      qa.update('FIRE',{pumpOn:false,pumpLimited:true,dhtOk:false,dhtQuality:'INVALID',temperature:null,humidity:null,temperatureRate:null});
      await qa.page.locator('.system-banner').getByText('Phát hiện cháy',{exact:true}).first().waitFor();
      await qa.page.locator('.equipment-row[data-device=pump]').getByText('Bơm đã đạt giới hạn vận hành').waitFor();
      assert.equal(await qa.page.locator('.equipment-row[data-device=pump].running').count(),0);
      await qa.page.getByText('Lỗi cảm biến',{exact:false}).first().waitFor();
    },{viewport:{width:390,height:845},touch:true});
    if (!before) await run(browser,app.url,'F11 RESET sends attestation only after confirmation',async qa => {
      await go(qa.page,'devices','Thiết bị');
      qa.update('POST_FIRE');
      const reset=qa.page.locator('.reset-button');
      await qa.page.locator('.reset-button:enabled').waitFor();
      qa.page.once('dialog',dialog => dialog.dismiss());
      await reset.click();
      assert.deepEqual(qa.commands,[]);
      qa.page.once('dialog',dialog => dialog.accept());
      const request=qa.page.waitForRequest(req => req.url().endsWith('/reset-alarm'));
      await reset.click();
      assert.deepEqual((await request).postDataJSON(),{verifiedOnSite:true});
      assert.deepEqual(qa.commands,[['reset-alarm',{verifiedOnSite:true}]]);
    });
    if (!before) await run(browser,app.url,'A10 52 C with NORMAL remains NORMAL and never sends a command',async qa => {
      qa.update('NORMAL',{temperature:52});
      await qa.page.waitForTimeout(150);
      await equalText(qa.page.locator('.system-banner h2'),'Mọi thứ bình thường');
      assert.equal(qa.commands.length,0);
      assert.equal(await qa.page.locator('.toast').count(),0);
    });
  } finally {
    await browser.close();
    app.stop();
  }
  if (results.includes(false)) process.exitCode=1;
}
main().catch(error => { console.error(error.message); process.exitCode=1; });
