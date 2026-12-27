import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export async function verifyWeb(origin, password, publish) {
  const { chromium } = createRequire(import.meta.url)(process.env.ANTAM_PLAYWRIGHT_MODULE);
  const browser = await chromium.launch({ executablePath:process.env.ANTAM_CHROMIUM });
  try {
    const mobile = await browser.newContext({ viewport:{width:390,height:845},isMobile:true,hasTouch:true });
    const page = await mobile.newPage();
    await page.goto(origin);
    await page.locator('#username').fill('owner-a');
    await page.locator('#password').fill(password);
    await page.locator('button[type=submit]').click();
    const panel=page.locator('app-staging-panel');
    await panel.locator('select').first().waitFor();
    assert.equal(await panel.locator('select').nth(0).locator('option').count(),3);
    assert.equal(await panel.locator('option[value="SIM-E2E-001"]').count(),0);
    await panel.locator('select').nth(0).selectOption('home-a');
    await panel.locator('select').nth(1).selectOption('a1');
    await panel.locator('select').nth(2).selectOption('SIM-E2E-000');
    await page.waitForFunction(() => !!document.querySelector('app-staging-panel p')?.textContent?.includes('Other room'));
    await publish();
    await page.waitForFunction(() => document.querySelector('.system-banner')?.textContent?.includes('38,6') ||
      document.body.innerText.includes('38,6') || document.body.innerText.includes('38.6'));
    await page.goto(origin+'/?view=devices');
    await panel.locator('summary').click();
    await panel.locator('input[type=file]').setInputFiles(fileURLToPath(new URL('../../docs/audit/phase-1a/evidence/risk.json',import.meta.url)));
    await panel.locator('tbody tr').first().waitFor();
    assert.ok(await panel.locator('tbody tr').count()>1);
  } finally {
    await browser.close();
  }
}
