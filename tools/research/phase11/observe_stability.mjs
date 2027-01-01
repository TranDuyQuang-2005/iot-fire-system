import { mkdir, readFile, writeFile, rename } from 'node:fs/promises';
import path from 'node:path';

const [credentialFile, start, finish, output] = process.argv.slice(2);
const from = Date.parse(start);
const requestedEnd = Date.parse(finish);
const hour = 3_600_000;
if (!credentialFile || !output || !(requestedEnd > from) || requestedEnd - from > 72 * hour) {
  throw new Error('Pass an existing credential file, UTC start and end bounded to 72 hours, and a private output directory.');
}

const key = (await readFile(credentialFile, 'utf8')).split(/\r?\n/)
  .find(row => /^\s*SUPABASE_SECRET_KEY\s*=/.test(row))?.split('=').slice(1).join('=').trim()
  .replace(/^(['"])(.*)\1$/, '$2');
if (!key) throw new Error('Missing approved read credential.');

const headers = { apikey: key };
if (!key.startsWith('sb_secret_')) headers.Authorization = 'Bearer ' + key;
const origin = 'https://lmmqianbtgivdobqouwr.supabase.co/rest/v1/';
let requests = 0;
async function query(table, parameters, count = false) {
  requests++;
  const response = await fetch(origin + table + '?' + parameters, {
    method: 'GET',
    headers: count ? { ...headers, Prefer: 'count=exact' } : headers,
    redirect: 'error',
    signal: AbortSignal.timeout(25_000)
  });
  if (!response.ok) throw new Error(table + ' HTTP ' + response.status);
  const range = response.headers.get('content-range');
  const total = count && /\/\d+$/.test(range ?? '') ? Number(range.split('/').at(-1)) : null;
  if (count && !Number.isSafeInteger(total)) throw new Error('Missing exact count for ' + table);
  return { rows: await response.json(), total, date: response.headers.get('Date') };
}

const lookup = await query('Devices', new URLSearchParams({ select: 'Id', DeviceCode: 'eq.ESP32_001', limit: '1' }));
const [device] = lookup.rows;
const serverTime = Date.parse(lookup.date);
if (!Number.isSafeInteger(device?.Id) || !Number.isFinite(serverTime)) {
  throw new Error('Device or server clock is unavailable.');
}
const until = Math.min(requestedEnd, serverTime);
if (until <= from) throw new Error('Observation window has not opened.');
const iso = ms => new Date(ms).toISOString();

async function history(table, clock, select, filter) {
  const rows = [];
  let cursor;
  let exactCount;
  for (let page = 0; page < 120; page++) {
    const params = new URLSearchParams({
      select, DeviceId: 'eq.' + device.Id, order: 'Id.asc', limit: '1000'
    });
    params.append(clock, 'gte.' + iso(from));
    params.append(clock, 'lt.' + iso(until));
    if (filter) params.set('EventType', filter);
    if (cursor !== undefined) params.set('Id', 'gt.' + cursor);
    const result = await query(table, params, page === 0);
    if (page === 0) exactCount = result.total;
    if (result.rows.length === 0) break;
    for (const row of result.rows) {
      if (!Number.isSafeInteger(row.Id) || (cursor !== undefined && row.Id <= cursor)) {
        throw new Error('Invalid keyset cursor in ' + table);
      }
      rows.push(row);
      cursor = row.Id;
    }
    if (rows.length >= exactCount) break;
  }
  if (rows.length !== exactCount) throw new Error('Pagination count mismatch for ' + table);
  return { rows, exactCount };
}

const samples = await history('SensorReadings', 'ReceivedAt', 'Id,ReceivedAt,UptimeMs');
const events = await history('Events', 'CreatedAt', 'Id,CreatedAt,EventType', 'in.(DEVICE_OFFLINE,DEVICE_ONLINE)');
const order = (rows, key) => rows.map(row => ({ ...row, time: Date.parse(row[key]) }))
  .filter(row => Number.isFinite(row.time)).sort((a, b) => a.time - b.time || a.Id - b.Id);
const r = order(samples.rows, 'ReceivedAt');
const es = order(events.rows, 'CreatedAt');

const gaps = [];
const interruptions = [];
for (let i = 1; i < r.length; i++) {
  const gapMs = r[i].time - r[i - 1].time;
  gaps.push(gapMs);
  if (gapMs > 25_000) {
    interruptions.push({ afterRecordUtc: iso(r[i - 1].time), beforeRecordUtc: iso(r[i].time), gapMs,
      backendOffline: 0, backendOnline: 0 });
  }
}

const q = (values, fraction) => values.length
  ? [...values].sort((a, b) => a - b)[Math.ceil(fraction * values.length) - 1] : null;
const normalGaps = gaps.filter(ms => ms > 0 && ms <= 25_000);
const median = q(normalGaps, 0.5);
const nearbyEvents = (first, last) => es.filter(e => e.time >= first && e.time <= last);
for (const gap of interruptions) {
  const related = nearbyEvents(Date.parse(gap.afterRecordUtc), Date.parse(gap.beforeRecordUtc) + 2_000);
  gap.backendOffline = related.filter(e => e.EventType === 'DEVICE_OFFLINE').length;
  gap.backendOnline = related.filter(e => e.EventType === 'DEVICE_ONLINE').length;
}

const eventPairs = [];
let offline;
let unpairedOnline = 0;
let unpairedOffline = 0;
for (const event of es) {
  if (event.EventType === 'DEVICE_OFFLINE') {
    if (offline) unpairedOffline++;
    offline = event;
  } else if (offline) {
    eventPairs.push({
      offlineUtc: iso(offline.time), onlineUtc: iso(event.time), durationMs: event.time - offline.time
    });
    offline = undefined;
  } else {
    unpairedOnline++;
  }
}
if (offline) unpairedOffline++;
const pairedDurations = eventPairs.map(pair => pair.durationMs);
const usableUptime = value => Number.isSafeInteger(value) && value >= 0 && value <= 0xffffffff;
const uptimeDrops = [];
for (let i = 1; i < r.length; i++) {
  const before = r[i - 1];
  const after = r[i];
  if (!usableUptime(before.UptimeMs) || !usableUptime(after.UptimeMs) || after.UptimeMs >= before.UptimeMs) continue;
  const previous = r[i - 2];
  const next = r[i + 1];
  const gapMs = after.time - before.time;
  const rolloverDelta = 2 ** 32 - before.UptimeMs + after.UptimeMs;
  const wrapPlausible = Math.abs(rolloverDelta - gapMs) <= 5_000;
  const related = nearbyEvents(before.time - 30_000, after.time + 30_000);
  uptimeDrops.push({
    beforeUtc: iso(before.time), beforeUptimeMs: before.UptimeMs,
    afterUtc: iso(after.time), afterUptimeMs: after.UptimeMs, gapMs,
    previousUptimeMs: previous?.UptimeMs ?? null, nextUptimeMs: next?.UptimeMs ?? null,
    wrapPlausible, nearbyOffline: related.filter(e => e.EventType === 'DEVICE_OFFLINE').length,
    nearbyOnline: related.filter(e => e.EventType === 'DEVICE_ONLINE').length
  });
}

const hours = [];
for (let time = from; time < until; time += hour) {
  hours.push({ fromUtc: iso(time), toUtc: iso(Math.min(time + hour, until)), records: 0 });
}
for (const record of r) hours[Math.floor((record.time - from) / hour)].records++;
const elapsed = (until - from) / hour;
const result = {
  status: elapsed >= 48 && r.length ? 'OBSERVATION_WINDOW_AVAILABLE' : 'OBSERVATION_PENDING',
  windowFromUtc: iso(from), windowToUtc: iso(until), requestedEndUtc: iso(requestedEnd),
  queriedAtUtc: iso(serverTime), observedHours: elapsed, requests,
  source: 'Supabase SensorReadings and connectivity Events for one provisioned device',
  checks: { sensorReadingsExactCount: samples.exactCount, connectivityEventsExactCount: events.exactCount },
  persistedSamples: r.length,
  firstSampleUtc: r[0] ? iso(r[0].time) : null,
  lastSampleUtc: r.length ? iso(r.at(-1).time) : null,
  gaps: {
    count: gaps.length, p50Ms: q(gaps, 0.5), p95Ms: q(gaps, 0.95),
    maxMs: gaps.reduce((max, gap) => max === null ? gap : Math.max(max, gap), null),
    over25Seconds: interruptions.length,
    leadingBoundaryMs: r.length ? r[0].time - from : null,
    trailingBoundaryMs: r.length ? until - r.at(-1).time : null
  },
  jitter: {
    definition: 'P95 absolute deviation from the median of positive persisted-record intervals up to 25 s',
    eligibleIntervals: normalGaps.length, medianMs: median,
    p95Ms: median === null ? null : q(normalGaps.map(gap => Math.abs(gap - median)), 0.95)
  },
  timestampDuplicates: r.length - new Set(r.map(x => x.time)).size,
  idDuplicates: r.length - new Set(r.map(x => x.Id)).size,
  invalidTimestamps: samples.rows.length - r.length,
  invalidEventTimestamps: events.rows.length - es.length,
  uptimeDecreases: uptimeDrops.length,
  missingOrInvalidUptime: r.filter(row => !usableUptime(row.UptimeMs)).length,
  connectivity: {
    offline: es.filter(e => e.EventType === 'DEVICE_OFFLINE').length,
    online: es.filter(e => e.EventType === 'DEVICE_ONLINE').length,
    paired: eventPairs.length, p50BackendOfflineToOnlineMs: q(pairedDurations, 0.5),
    p95BackendOfflineToOnlineMs: q(pairedDurations, 0.95),
    maxBackendOfflineToOnlineMs: pairedDurations.reduce((max, ms) => max === null ? ms : Math.max(max, ms), null),
    unpairedOnline, unpairedOffline
  },
  limitations: [
    'Persisted records are conditionally sampled; no MQTT packet loss rate is available.',
    'Backend event duration does not measure Wi-Fi association, DHCP, or MQTT reconnect latency.',
    'Uptime comes from firmware millis. Historical SensorReadings do not contain a reset reason, boot ID, or sequence.',
    'Long gaps and window boundaries identify absent persisted observations, not the physical cause.'
  ]
};

await mkdir(output, { recursive: true });
async function save(name, data) {
  const final = path.join(output, name);
  const temporary = final + '.partial';
  await writeFile(temporary, JSON.stringify(data, null, 2) + '\n');
  await rename(temporary, final);
}
await save('stability-window-details.json', { hourlyCounts: hours, interruptions, uptimeDrops, backendEventPairs: eventPairs });
await save('stability-observation.json', result);
console.log(JSON.stringify({ status: result.status, hours: elapsed, samples: r.length, requests }));
