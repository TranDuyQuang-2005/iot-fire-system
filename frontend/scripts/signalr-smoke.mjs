import * as signalR from '@microsoft/signalr';

const hubUrl = process.env.IOT_FIRE_HUB_URL;
const accessToken = process.env.IOT_FIRE_ACCESS_TOKEN;
const expectedDeviceId = process.env.IOT_FIRE_DEVICE_ID ?? 'integration-smoke';
const timeoutMs = Number(process.env.IOT_FIRE_TIMEOUT_MS ?? 15000);
const expectedCount = Number(process.env.IOT_FIRE_EXPECTED_COUNT ?? 1);

if (!hubUrl || !accessToken) {
  console.error('IOT_FIRE_HUB_URL and IOT_FIRE_ACCESS_TOKEN are required.');
  process.exit(2);
}

const connection = new signalR.HubConnectionBuilder()
  .withUrl(hubUrl, { accessTokenFactory: () => accessToken })
  .build();

const timeout = setTimeout(async () => {
  console.error(`Timed out waiting for TelemetryUpdated from ${expectedDeviceId}.`);
  await connection.stop().catch(() => undefined);
  process.exit(1);
}, timeoutMs);

const received = [];
connection.on('TelemetryUpdated', async payload => {
  if (payload?.deviceId !== expectedDeviceId) return;
  received.push({ sequence: received.length + 1, clientReceivedAt: new Date().toISOString(), payload });
  console.log(JSON.stringify(received.at(-1)));
  if (received.length < expectedCount) return;
  clearTimeout(timeout);
  console.log(JSON.stringify({ event: 'TelemetryUpdatedComplete', count: received.length }));
  await connection.stop();
  process.exit(0);
});

try {
  await connection.start();
  console.log(`SignalR connected to ${hubUrl}; waiting for ${expectedCount} event(s) from ${expectedDeviceId}.`);
} catch (error) {
  clearTimeout(timeout);
  console.error(error);
  process.exit(1);
}
