import { writeFile } from "node:fs/promises";

const [output, duration = "90"] = process.argv.slice(2);
const seconds = Number(duration);
const token = process.env.ANTAM_CAPTURE_TOKEN;
if (!output || !Number.isInteger(seconds) || seconds < 10 || seconds > 180 || !token) {
  throw new Error("Provide an output path, 10–180 seconds and an An Tam session token in ANTAM_CAPTURE_TOKEN.");
}

const deviceId = "ESP32_001";
const fields = [
  "bootId", "bootEpoch", "sequence", "sampledAtUnix", "receivedAt", "temperature",
  "humidity", "smokeRaw", "flameDetected", "flameConfirmed", "systemState", "mode",
  "dhtQuality", "dhtOk", "pumpOn", "buzzerOn", "fanOn", "wifiRssi", "uptimeMs",
];
const rows = [];
const socket = new WebSocket(
  "wss://iot-fire-worker.duyquang022005.workers.dev/realtime?deviceId=" + deviceId,
  ["iot-fire", "jwt." + token],
);
const started = performance.now();
socket.addEventListener("message", ({ data }) => {
  let message;
  try {
    message = JSON.parse(data);
  } catch {
    return;
  }
  if (message?.type !== "TelemetryUpdated" || message.data?.deviceId !== deviceId) return;
  const row = { deviceId, elapsedMs: Math.round(performance.now() - started) };
  for (const key of fields) {
    if (Object.hasOwn(message.data, key)) row[key] = message.data[key];
  }
  rows.push(row);
});
const result = await new Promise((resolve) => {
  const deadline = setTimeout(() => resolve("window-complete"), seconds * 1000);
  const finish = (reason) => {
    clearTimeout(deadline);
    resolve(reason);
  };
  socket.addEventListener("close", ({ code }) => finish("close-" + code), { once: true });
  socket.addEventListener("error", () => finish("transport-error"), { once: true });
});
if (socket.readyState < WebSocket.CLOSING) socket.close();
// A peer can leave the closing handshake pending. The observation is already complete.
setTimeout(() => process.exit(process.exitCode ?? 0), 2000).unref();
if (rows.length === 0) throw new Error("The observation window contained no device telemetry.");
await writeFile(output, JSON.stringify({ termination: result, rows }, null, 2) + "\n", { flag: "wx" });
console.log(`Observed ${rows.length} real telemetry frames.`);
