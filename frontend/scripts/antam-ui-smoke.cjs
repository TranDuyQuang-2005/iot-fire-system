const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');

const { chromium } = require(process.env.ANTAM_PLAYWRIGHT_MODULE || 'playwright-core');
const build = path.resolve(process.env.ANTAM_BUILD || 'dist/iot-fire-ui/browser');
const baseline = process.env.ANTAM_BASELINE;
const results = [];
const toJson = body => ({ json: body });
const frame = '\x1e';
const deviceCode = 'ESP32_001';
const clock = Date.now() - 2_000;
const instant = offset => new Date(clock + offset).toISOString();

function reading(overrides = {}) {
  return {
    id: null, deviceId: deviceCode, receivedAt: instant(0), lastSeen: instant(0),
    temperature: 28.4, humidity: 64, temperatureRate: 0.02, smokeRaw: 2850, smokeLevel: 'NORMAL',
    state: 'NORMAL', systemState: 'NORMAL', mode: 'AUTO', flameDetected: false, flameConfirmed: false,
    fanOn: false, pumpOn: false, buzzerOn: false, dhtOk: true, uptimeMs: 90_000, wifiRssi: -53,
    ...overrides
  };
}

async function serve(dir) {
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
  const server = http.createServer(async (req, res) => {
    const name = new URL(req.url, 'http://localhost').pathname.replace(/^\/+/, '');
    const file = path.resolve(dir, name && path.extname(name) ? name : 'index.html');
    try {
      if (!file.startsWith(dir + path.sep)) throw new Error('Invalid path');
      const content = await fs.readFile(file);
      res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream' });
      res.end(content);
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return { url: 'http://127.0.0.1:' + server.address().port, stop: () => server.close() };
}

async function setup(browser, host, options = {}) {
  const { viewport = { width: 1440, height: 1024 }, role = 'ADMIN', login = true, stale = false, empty = false, failHistory = false, storageFailure = false, touch = false, largeHistory = false } = options;
  const page = await browser.newPage({ viewport, hasTouch: touch, isMobile: touch, deviceScaleFactor: 1 });
  page.setDefaultTimeout(6000);
  let socket;
  let connections = 0;
  let telemetry = reading();
  const errors = [];
  const commands = [];
  const queries = [];
  const liveEvents = [];
  const seeded = { id: 42, deviceId: 1, eventType: 'DEVICE_ONLINE', state: 'NORMAL', severity: 'INFO', message: '', createdAt: instant(-45_000) };
  let historyFails = failHistory;
  const token = 'offline-fixture.' + Buffer.from(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 })).toString('base64url') + '.fixture';
  await page.addInitScript(({ login, token, role, storageFailure }) => {
    if (login) {
      localStorage.setItem('accessToken', token);
      localStorage.setItem('role', role);
      localStorage.setItem('username', 'qa-local');
    }
    if (storageFailure) {
      const setItem = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key, value) {
        if (key.startsWith('antam.appearance')) throw new DOMException('QA local storage blocked', 'SecurityError');
        setItem.call(this, key, value);
      };
    }
  }, { login, token, role, storageFailure });
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== host) return route.abort();
    const endpoint = url.pathname;
    if (!endpoint.startsWith('/api/') && endpoint !== '/iotHub/negotiate') return route.continue();
    const device = {
      id: 1, deviceCode, status: stale ? 'OFFLINE' : 'ONLINE', currentState: telemetry.state,
      currentMode: telemetry.mode, lastSeen: telemetry.receivedAt
    };
    if (endpoint === '/api/auth/login') {
      if (route.request().postDataJSON().password !== 'local-test') return route.fulfill({ status: 401 });
      return route.fulfill(toJson({ accessToken: token, role, username: 'qa-local', expiresIn: 3600 }));
    }
    if (endpoint === '/api/devices') return route.fulfill(toJson([device]));
    if (/\/commands\/[a-f0-9]{32}$/.test(endpoint)) {
      const commandId = endpoint.split('/').at(-1);
      return route.fulfill(toJson(options.commandStatus?.(commandId) ?? { commandId, deviceId: deviceCode, status: 'SENT' }));
    }
    if (endpoint.endsWith('/latest')) return route.fulfill(toJson({ device, reading: empty ? null : { ...telemetry, id: 1, deviceId: 1 } }));
    if (endpoint.endsWith('/readings')) {
      queries.push(url.search);
      if (historyFails) return route.fulfill({ status: 503 });
      const rangePage = Number(url.searchParams.get('page') || '1');
      const offsetPage = largeHistory ? (rangePage - 1) * 500 * 10_000 : 0;
      const items = empty ? [] : Array.from({ length: 15 }, (_, index) => {
        const offset = (index - 14) * 10_000 - (index < 6 ? 40_000 : 0) - offsetPage;
        return reading({ id: index + 1, deviceId: 1, receivedAt: instant(offset), uptimeMs: 90_000 + offset, temperature: index === 14 ? 28.4 : 27.7 + Math.sin(index / 2) * .5, humidity: 64 + Math.round(Math.cos(index) * 2) });
      }).reverse();
      return route.fulfill(toJson({ page: rangePage, total: largeHistory ? 1201 : items.length, items }));
    }
    if (endpoint === '/api/events') return route.fulfill(toJson([seeded, ...liveEvents]));
    if (endpoint === '/api/alerts') return route.fulfill(toJson([]));
    if (endpoint === '/iotHub/negotiate') return route.fulfill(toJson({
      negotiateVersion: 1, connectionId: 'qa', connectionToken: 'fixture', availableTransports: [{ transport: 'WebSockets', transferFormats: ['Text'] }]
    }));
    if (/\/(commands|mode|reset-alarm)$/.test(endpoint)) {
      assert.equal(role, 'ADMIN');
      commands.push([endpoint.split('/').at(-1), route.request().postDataJSON()]);
      const next = commands.length.toString(16).padStart(32, '0');
      return route.fulfill(toJson({ status: 'SENT', commandId: next }));
    }
    return route.abort();
  });
  await page.routeWebSocket('**/iotHub?**', ws => {
    socket = ws;
    connections++;
    ws.onMessage(message => {
      if (String(message).includes('"protocol":"json"')) ws.send('{}' + frame);
    });
  });
  const send = (target, payload) => {
    assert(socket, 'SignalR websocket should have negotiated');
    socket.send(JSON.stringify({ type: 1, target, arguments: [payload] }) + frame);
  };
  let sequence = 0;
  return {
    page, errors, commands, queries,
    navigate: (section = '') => page.goto(host + '/' + section),
    connections: () => connections,
    disconnect: () => socket.close({ code: 1011, reason: 'isolated reconnect test' }),
    historyWorks: () => { historyFails = false; },
    update: (state, overrides = {}) => {
      sequence++;
      telemetry = reading({
        temperature: state === 'HOT' ? 43 : 28.4, systemState: state, state,
        receivedAt: instant(sequence * 500), lastSeen: instant(sequence * 500), uptimeMs: 90_000 + sequence * 500,
        ...overrides
      });
      send('TelemetryUpdated', telemetry);
      return telemetry;
    },
    send,
    fire: () => {
      const event = { eventId: '901', id: 901, deviceId: deviceCode, eventType: 'FIRE_DETECTED', state: 'FIRE', severity: 'CRITICAL', message: '', createdAt: instant(20_000) };
      liveEvents.push(event);
      send('FireDetected', event);
      send('AlertCreated', event);
      return event;
    }
  };
}

const stateLabels = {
  NORMAL: 'Bình thường', HOT: 'Nhiệt độ cao', WARNING: 'Cảnh báo', HIGH_RISK: 'Nguy cơ cao',
  FIRE: 'Phát hiện cháy', SUPPRESSING: 'Đang xử lý', POST_FIRE: 'Sau sự cố'
};
const disabled = page => page.locator('.control-panel .toggle-group button, .control-panel .reset-button')
  .evaluateAll(nodes => nodes.map(node => node.disabled));

async function go(page, view, label) {
  const nav = page.locator('.desktop-nav:visible,.bottom-nav:visible');
  await nav.getByRole('button', { name: label, exact: true }).click();
  if (view) await page.waitForURL('**/*view=' + view + '*');
}

async function check(name, test) {
  try {
    await test();
    console.log('PASS ' + name);
    results.push(true);
  } catch (error) {
    console.error('FAIL ' + name + '\n' + (error.stack || error));
    results.push(false);
  }
}

async function screenshot(page, filename, fullPage = true) {
  if (!process.env.ANTAM_SCREENSHOTS) return;
  await fs.mkdir(process.env.ANTAM_SCREENSHOTS, { recursive: true });
  await page.screenshot({ path: path.join(process.env.ANTAM_SCREENSHOTS, filename), fullPage });
}

async function main() {
  const app = await serve(build);
  const old = baseline ? await serve(path.resolve(baseline)) : null;
  const browser = await chromium.launch({ executablePath: process.env.ANTAM_CHROMIUM });
  try {
    await check(old ? 'baseline/current: 16 identical control matrices and command payloads' : '16 expected control matrices and command payloads', async () => {
      const current = await setup(browser, app.url);
      const original = old && await setup(browser, old.url);
      try {
        await current.navigate('?view=devices');
        await current.page.locator('.control-panel button').first().waitFor();
        await current.page.locator('.connection-pill.online').waitFor();
        if (original) {
          await original.navigate();
          await original.page.locator('.overall-status.state-normal').waitFor();
        }
        for (const mode of ['AUTO', 'MANUAL']) {
          for (const state of Object.keys(stateLabels)) {
            current.update(state, { mode });
            await current.page.locator('.mode-chip').getByText(mode === 'AUTO' ? 'Tự động' : 'Thủ công', { exact: true }).waitFor();
            if (original) {
              original.update(state, { mode });
              await original.page.locator('.overall-status').getByText(stateLabels[state], { exact: true }).waitFor();
            }
            const guard = [false, false, ['WARNING','HIGH_RISK','FIRE','SUPPRESSING'].includes(state), false,
              state !== 'NORMAL', ['FIRE','SUPPRESSING'].includes(state), mode !== 'MANUAL',
              mode !== 'MANUAL' || ['HIGH_RISK','FIRE','SUPPRESSING','POST_FIRE'].includes(state), state !== 'POST_FIRE'];
            await current.page.waitForFunction(value => JSON.stringify([...document.querySelectorAll('.control-panel .toggle-group button, .control-panel .reset-button')].map(node => node.disabled)) === JSON.stringify(value), guard);
            if (original) assert.deepEqual(await disabled(current.page), await disabled(original.page), state + ' ' + mode);
          }
          for (const candidate of [current, original].filter(Boolean)) {
            candidate.send('DeviceConnectionChanged', { deviceId: deviceCode, status: 'OFFLINE', online: false, lastSeen: instant(0) });
            await candidate.page.waitForFunction(() => [...document.querySelectorAll('.control-panel button')].every(button => button.disabled));
          }
          if (original) assert.deepEqual(await disabled(current.page), await disabled(original.page));
        }
        for (const candidate of [current, original].filter(Boolean)) {
          candidate.update('NORMAL', { mode: 'MANUAL' });
          await candidate.page.locator('.control-panel .toggle-group').nth(1).getByRole('button', { name: 'Bật', exact: true }).click();
          candidate.send('CommandStatusChanged', { deviceId: deviceCode, commandId: 'fixture-1', command: 'FAN_ON', status: 'ACKNOWLEDGED' });
          await candidate.page.locator('.command-status').getByText(/Đã thực hiện/).waitFor();
          await candidate.page.locator('.control-panel').getByRole('button', { name: 'Tự động', exact: true }).click();
          candidate.send('CommandStatusChanged', { deviceId: deviceCode, commandId: 'fixture-2', command: 'SET_AUTO_MODE', status: 'ACKNOWLEDGED' });
          candidate.update('POST_FIRE');
          await candidate.page.locator('.reset-button').click();
          await candidate.page.waitForFunction(() => document.querySelector('.command-status')?.textContent.includes('Đã gửi'));
          assert.deepEqual(candidate.commands, [['commands', { command: 'FAN_ON' }], ['mode', { mode: 'AUTO' }], ['reset-alarm', {}]]);
        }
      } finally { await current.page.close(); await original?.page.close(); }
    });

    await check('warm NORMAL, actual states, real event priority, deduplication, offline', async () => {
      const qa = await setup(browser, app.url);
      const { page } = qa;
      try {
        await qa.navigate();
        await page.locator('.connection-pill.online').waitFor();
        await screenshot(page, 'web-light.png');
        qa.update('NORMAL', { temperature: 48.2 });
        await page.locator('.house-visual[data-mood=warm]').waitFor();
        assert.equal(await page.locator('.system-banner h2').innerText(), 'Mọi thứ bình thường');
        assert.equal(await page.locator('.toast, .nav-unread').count(), 0);
        assert.deepEqual(qa.commands, []);
        for (const [state, mood] of Object.entries({ HOT: 'warm', WARNING: 'alert', HIGH_RISK: 'run', SUPPRESSING: 'run', POST_FIRE: 'rest' })) {
          qa.update(state, { pumpOn: state === 'SUPPRESSING' });
          await page.locator('.system-banner h2').getByText(stateLabels[state], { exact: true }).waitFor();
          await page.locator('.house-visual[data-mood=' + mood + ']').waitFor();
          const running = await page.locator('.equipment-row[data-device=pump].running').count();
          assert.equal(running, state === 'SUPPRESSING' ? 1 : 0);
        }
        await page.locator('.quick-pets').click();
        const event = qa.fire();
        qa.send('AlertCreated', event);
        await page.getByRole('alert').getByRole('heading', { name: 'Phát hiện cháy', exact: true }).waitFor();
        assert.equal(await page.locator('.toast').count(), 1);
        assert.equal(await page.locator('.pet-track').count(), 0);
        await go(page, 'notifications', 'Thông báo');
        await page.locator('.notification-item').first().click();
        await page.waitForURL('**/*view=history');
        await page.locator('.activity-item').getByText('Phát hiện nguy cơ cháy', { exact: true }).waitFor();
        await go(page, null, 'Trang chủ');
        qa.send('DeviceConnectionChanged', { deviceId: deviceCode, status: 'OFFLINE', online: false, lastSeen: instant(0) });
        await page.getByText('Trạng thái gần nhất · Chưa có dữ liệu mới').waitFor();
        assert.equal(await page.locator('.pet-track').count(), 0);
        assert.deepEqual(qa.commands, []);
        assert.deepEqual(qa.errors, []);
      } finally { await page.close(); }
    });

    await check('viewer auth, application login and sign-out', async () => {
      const qa = await setup(browser, app.url, { role: 'VIEWER', login: false });
      try {
        const { page } = qa;
        await qa.navigate('?view=devices');
        await page.waitForURL('**/login');
        await page.locator('#username').fill('qa-local');
        await page.locator('#password').fill('incorrect');
        await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
        await page.getByRole('alert').waitFor();
        await page.locator('#password').fill('local-test');
        await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
        await page.locator('.connection-pill.online').waitFor();
        await go(page, 'devices', 'Thiết bị');
        assert.equal(await page.locator('.control-panel').count(), 0);
        await page.getByRole('button', { name: 'Cài đặt giao diện', exact: true }).filter({ visible: true }).click();
        await page.getByRole('button', { name: 'Đăng xuất' }).click();
        await page.waitForURL('**/login');
        assert.equal(await page.evaluate(() => localStorage.getItem('accessToken')), null);
      } finally { await qa.page.close(); }
    });

    await check('charts range, units, exact readings, out-of-order and duplicate, retry and reconnect', async () => {
      const qa = await setup(browser, app.url, { failHistory: true });
      const { page } = qa;
      try {
        await qa.navigate('?view=charts');
        await page.getByText('Không thể tải dữ liệu biểu đồ.', { exact: false }).waitFor();
        qa.historyWorks();
        await page.getByRole('button', { name: 'Thử lại' }).click();
        await page.locator('canvas').first().waitFor();
        assert.equal(await page.locator('canvas').count(), 5);
        await page.getByRole('button', { name: '24 giờ' }).click();
        await page.waitForFunction(() => document.querySelector('.charts-page .notice') === null);
        assert(qa.queries.some(query => new URLSearchParams(query).has('from') && new URLSearchParams(query).get('pageSize') === '500'));
        const row = qa.update('NORMAL', { temperature: 41.2 });
        qa.send('TelemetryUpdated', row);
        qa.send('TelemetryUpdated', reading({ receivedAt: instant(-11_000), uptimeMs: 79_000, temperature: 17.8 }));
        const card = page.locator('.trend-card').first();
        await card.locator('.trend-title strong').getByText('41,2 °C', { exact: true }).waitFor();
        await card.locator('.trend-stats').getByText('17,8 °C', { exact: true }).waitFor();
        assert.equal(await card.locator('input[type=range]').getAttribute('max'), '16');
        await card.locator('input[type=range]').focus();
        await page.keyboard.press('Home');
        await card.locator('output').getByText(/°C/).waitFor();
        await screenshot(page, 'web-charts.png');
        const prior = qa.connections();
        qa.disconnect();
        await page.waitForFunction(() => document.querySelector('.connection-pill.online'));
        await page.waitForTimeout(400);
        assert(qa.connections() > prior);
        assert.deepEqual(qa.errors, []);
      } finally { await page.close(); }
    });

    await check('long history pages and WCAG contrast targets for both palettes', async () => {
      const qa = await setup(browser, app.url, { largeHistory: true });
      const { page } = qa;
      try {
        await qa.navigate('?view=charts');
        await page.getByRole('button', { name: '7 ngày' }).click();
        await page.getByText('Trang 1 / 3', { exact: true }).waitFor();
        await page.getByRole('button', { name: 'Mẫu cũ hơn' }).click();
        await page.getByText('Trang 2 / 3', { exact: true }).waitFor();
        await page.locator('canvas').first().waitFor();
        await page.getByRole('button', { name: 'Mẫu mới hơn' }).click();
        await page.getByText('Trang 1 / 3', { exact: true }).waitFor();
        const history = qa.queries.map(query => new URLSearchParams(query)).filter(query => query.has('from'));
        assert(history.some(query => query.get('page') === '2'));
        assert.equal(new Set(history.map(query => query.get('to'))).size, 1);
        await page.getByRole('button', { name: 'Cài đặt giao diện', exact: true }).filter({ visible: true }).click();
        for (const [name, palette] of [['An Tâm sáng', 'light'], ['An Tâm tối', 'dark']]) {
          await page.getByRole('button', { name, exact: true }).click();
          await page.waitForFunction(value => document.documentElement.dataset.antamTheme === value, palette);
          const pairs = await page.evaluate(() => {
            const tokens = getComputedStyle(document.documentElement);
            const luminance = key => {
              const raw = tokens.getPropertyValue('--' + key).trim().slice(1);
              const hex = raw.length === 3 ? [...raw].map(digit => digit + digit).join('') : raw;
              const rgb = hex.match(/.{2}/g).map(value => parseInt(value, 16) / 255)
                .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
              return rgb[0] * .2126 + rgb[1] * .7152 + rgb[2] * .0722;
            };
            return [['foreground','surface'], ['foreground','background'], ['muted','surface'], ['muted','background'],
              ['muted','raised'], ['accent','accent-soft'], ['warning','warning-soft'], ['danger','danger-soft'],
              ['on-accent','accent'], ['accent','surface']].map(([a, b]) => {
                const [low, high] = [luminance(a), luminance(b)].sort((x, y) => x - y);
                return { a, b, ratio: (high + .05) / (low + .05) };
              });
          });
          for (const pair of pairs) assert(pair.ratio >= 4.5, JSON.stringify({ palette, ...pair }));
        }
      } finally { await page.close(); }
    });

    await check('preferences, language/theme matrix, persistence, motion and storage errors', async () => {
      const qa = await setup(browser, app.url, { viewport: { width: 390, height: 844 }, touch: true });
      const { page } = qa;
      try {
        await qa.navigate();
        await page.locator('.connection-pill.online').waitFor();
        await page.setViewportSize({ width: 390, height: 1190 });
        await screenshot(page, 'app-light.png', false);
        await page.setViewportSize({ width: 390, height: 844 });
        await screenshot(page, 'app-light-viewport.png', false);
        await page.getByRole('button', { name: 'Cài đặt giao diện', exact: true }).filter({ visible: true }).click();
        for (const [language, names] of [['vi', ['An Tâm sáng','An Tâm tối','Theo hệ thống']], ['en', ['An Tâm Light','An Tâm Dark','System']]]) {
          await page.getByRole('button', { name: language === 'vi' ? 'Tiếng Việt' : 'English', exact: true }).click();
          assert.equal(await page.locator('html').getAttribute('lang'), language);
          for (const [i, theme] of names.entries()) {
            await page.getByRole('button', { name: theme, exact: true }).click();
            if (i === 2) await page.emulateMedia({ colorScheme: 'dark' });
            await page.waitForFunction(value => document.documentElement.dataset.antamTheme === value, i === 0 ? 'light' : 'dark');
          }
        }
        for (let index = 0; index < 2; index++) await page.getByRole('button', { name: 'Add cat' }).click();
        assert(await page.getByRole('button', { name: 'Add dog' }).isDisabled());
        await page.getByLabel('Pet type 1').selectOption('cat');
        await page.getByRole('checkbox', { name: 'Show', exact: true }).first().uncheck();
        await page.getByRole('checkbox', { name: 'Motion effects' }).uncheck();
        await page.reload();
        await page.getByText('Appearance settings', { exact: true }).waitFor();
        assert.equal(await page.locator('.pet-option').count(), 4);
        assert.equal(await page.getByLabel('Pet type 1').inputValue(), 'cat');
        assert.equal(await page.getByRole('checkbox', { name: 'Show', exact: true }).first().isChecked(), false);
        assert.equal(await page.locator('html').getAttribute('data-antam-motion'), 'off');
        await screenshot(page, 'app-settings-dark.png');
        await page.getByRole('checkbox', { name: 'Show pets' }).uncheck();
        for (let index = 4; index > 0; index--) await page.getByRole('button', { name: 'Remove pet ' + index, exact: true }).click();
        await page.getByText('No pets yet.').waitFor();
        await go(page, null, 'Home');
        qa.update('FIRE', { flameDetected: true, flameConfirmed: true, buzzerOn: true });
        await page.getByRole('alert').getByRole('heading', { name: 'Fire detected' }).waitFor();
        assert.equal(await page.locator('.pet-track').count(), 0);
        await screenshot(page, 'app-fire-dark.png', false);
        assert.deepEqual(qa.commands, []);
        await go(page, 'devices', 'Devices');
        qa.send('CommandStatusChanged', { deviceId: deviceCode, commandId: 'fixture-rejected', command: 'FAN_ON',
          status: 'REJECTED', reason: 'FAN_ON_NOT_ALLOWED_DURING_SAFETY_STATE' });
        await page.locator('.command-status').getByText('The fan cannot be turned on during a warning or fire response.').waitFor();
        assert.deepEqual(qa.errors, []);
      } finally { await page.close(); }
      const storage = await setup(browser, app.url, { storageFailure: true });
      try {
        await storage.navigate('?view=appearance');
        await storage.page.getByRole('button', { name: 'An Tâm tối' }).click();
        await storage.page.waitForFunction(() => document.documentElement.dataset.antamTheme === 'dark');
        assert.deepEqual(storage.errors, []);
      } finally { await storage.page.close(); }
    });

    await check('responsive 8 widths, touch, keyboard, back, and reduced motion', async () => {
      const qa = await setup(browser, app.url);
      const { page } = qa;
      try {
        await qa.navigate();
        await page.locator('.connection-pill.online').waitFor();
        for (const width of [320, 360, 390, 430, 768, 1024, 1280, 1440]) {
          await page.setViewportSize({ width, height: 820 });
          const compact = width < 768;
          await page.waitForFunction(value => document.querySelector('.app-shell').classList.contains('compact-layout') === value, compact);
          for (const [view, label] of [['charts','Biểu đồ'], ['devices','Thiết bị'], ['history','Lịch sử'], ['notifications','Thông báo'], [null,'Trang chủ']]) {
            await go(page, view, label);
            const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
            assert(overflow <= 1, width + 'px ' + label + ' overflow ' + overflow);
          }
        }
        await page.emulateMedia({ reducedMotion: 'reduce' });
        await page.waitForFunction(() => document.documentElement.dataset.antamMotion === 'off');
        assert.equal(await page.locator('.pet-track').count(), 0);
        await page.locator('.sensor-pin[data-pin=drop]').focus();
        assert.equal(await page.locator('.sensor-detail strong').textContent(), 'Độ ẩm');
        await go(page, 'charts', 'Biểu đồ');
        await page.goBack();
        await page.locator('.home-grid').waitFor();
        assert.equal(qa.connections(), 1);
        assert.deepEqual(qa.errors, []);
      } finally { await page.close(); }
      const touch = await setup(browser, app.url, { viewport: { width: 390, height: 844 }, touch: true });
      try {
        await touch.navigate();
        await touch.page.locator('.sensor-pin[data-pin=flame]').tap();
        assert.equal(await touch.page.locator('.sensor-detail strong').textContent(), 'Cảm biến lửa');
        await touch.page.setViewportSize({ width: 844, height: 390 });
        assert.equal(await touch.page.evaluate(() => document.documentElement.scrollWidth), 844);
      } finally { await touch.page.close(); }
    });

    await check('empty and offline UI never shows safety or invented actuator values', async () => {
      const qa = await setup(browser, app.url, { stale: true, empty: true });
      try {
        await qa.navigate();
        await qa.page.locator('.system-banner h2').getByText('Mất kết nối').waitFor();
        assert.equal(await qa.page.locator('.pet-track').count(), 0);
        assert.equal(await qa.page.locator('.equipment-row.running').count(), 0);
        assert.equal(await qa.page.locator('.equipment-row').getByText('Chưa xác định', { exact: true }).count(), 3);
        assert.equal(await qa.page.locator('.sensor-card .numeric').first().innerText(), '—');
      } finally { await qa.page.close(); }
    });
  } finally {
    await browser.close();
    old?.stop();
    app.stop();
  }
  console.log(results.filter(Boolean).length + ' passed, ' + results.filter(result => !result).length + ' failed');
  if (results.includes(false)) process.exitCode = 1;
}

module.exports = { serve, setup, go, reading, deviceCode, instant };
if (require.main === module) main().catch(error => { console.error(error); process.exitCode = 1; });
