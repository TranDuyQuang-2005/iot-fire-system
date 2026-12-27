import { afterEach, expect, it, vi } from "vitest";
import { handleCommandResponse, webhook } from "../src/index";
import { acceptsSource, decideTelemetry } from "../src/runtime";
import { fcmPayload, pushContent } from "../src/fcm";
import { parseCommandResponse, parseEvent, parseTelemetry } from "../src/validation";
import { env, telemetry } from "./fixtures";

afterEach(() => vi.restoreAllMocks());

it("reserves the simulation namespace on every Worker ingress channel", () => {
  for (const deviceId of ["SIM-example", "sim-example"]) {
    expect(parseTelemetry({ ...telemetry, deviceId })).toBeNull();
    expect(parseEvent({ deviceId, eventType: "FIRE_DETECTED", severity: "CRITICAL", state: "FIRE",
      message: "fixture", uptimeMs: 1000 })).toBeNull();
    expect(parseCommandResponse({ deviceId, commandId: "a".repeat(32), command: "FAN_ON", status: "APPLIED" })).toBeNull();
  }
});

it("F07 accepts firmware CRITICAL and legacy DANGER", () => {
  for (const smokeLevel of ["CRITICAL", "DANGER"]) {
    expect(parseTelemetry({ ...telemetry, smokeRaw: 1300, smokeLevel })?.smokeLevel).toBe(smokeLevel);
  }
});

it("F12 carries unavailable DHT rate as null", () => {
  const input = { ...telemetry, dhtOk: false, temperature: null, humidity: null, temperatureRate: null, dhtQuality: "INVALID" };
  expect(parseTelemetry(input)).toMatchObject(input);
});

it("F16 rejects a late reply without replacing TIMEOUT", async () => {
  const fanCommand = { Id: 7, DeviceId: 1, Status: "TIMEOUT", CommandType: "FAN_ON",
    RequestedAt: new Date(Date.now() - 30000).toISOString() };
  const routes = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
  const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (url, init) => {
    const path = new URL(String(url)).pathname;
    if (init?.method === "PATCH") return Response.json([{ Id: 7 }]);
    return Response.json(path.endsWith("/Commands") ? [fanCommand] : [{ Id: 1, DeviceCode: "ESP32_001" }]);
  });
  await handleCommandResponse(env({
    REALTIME: { idFromName: () => "fixture", get: () => ({ fetch: routes }) } as unknown as DurableObjectNamespace
  }), { deviceId: "ESP32_001", commandId: "a".repeat(32), command: "FAN_ON", status: "ACKNOWLEDGED" });
  expect(fetchMock.mock.calls.some(([, req]) => req?.method === "PATCH")).toBe(false);
  expect(routes).not.toHaveBeenCalled();
});

it("F12 recognizes a missing value without normalizing it to zero", () => {
  const { humidity, ...withoutHumidity } = telemetry;
  expect(humidity).not.toBeNull();
  expect(parseTelemetry(withoutHumidity)).toMatchObject({
    humidity: null, temperature: null, temperatureRate: null, dhtQuality: "MISSING", dhtOk: false
  });
});

it("F16 orders v2 telemetry and retains compatibility before a v2 stream starts", () => {
  const first = { ...telemetry, bootId: "a".repeat(16), sequence: 2, bootStartedAtUnix: 1800000000 };
  const second = { ...telemetry, bootId: "b".repeat(16), sequence: 1, bootStartedAtUnix: 1800000010 };
  const state = decideTelemetry(null, first, 10000, 10000).next;
  expect(acceptsSource(null, telemetry)).toBe(true);
  expect(acceptsSource(state, { ...first, sequence: 1 })).toBe(false);
  expect(acceptsSource(state, first)).toBe(false);
  expect(acceptsSource(state, telemetry)).toBe(false);
  expect(acceptsSource(state, second)).toBe(true);
  const rebooted = decideTelemetry(state, second, 12000, 10000).next;
  expect(acceptsSource(rebooted, { ...first, sequence: 3 })).toBe(false);
});

it("F16 rejects a retired v3 boot and v2 downgrade with newer clock evidence", () => {
  const first = { ...telemetry, bootId: "a".repeat(16), sequence: 5, bootEpoch: 1 };
  const second = { ...telemetry, bootId: "b".repeat(16), sequence: 1, bootEpoch: 2 };
  const state = decideTelemetry(null, first, 10000, 10000).next;
  expect(acceptsSource(state, second)).toBe(true);
  const persisted = JSON.parse(JSON.stringify(decideTelemetry(state, second, 12000, 10000).next));
  expect(acceptsSource(persisted, { ...first, sequence: 999 })).toBe(false);
  const downgraded = { ...telemetry, bootId: first.bootId, sequence: 999, bootStartedAtUnix: 1800000080 };
  expect(acceptsSource(persisted, downgraded)).toBe(false);
  expect(acceptsSource(persisted, second)).toBe(false);
  expect(acceptsSource(persisted, { ...second, sequence: 2 })).toBe(true);
});

it("F05 acknowledges an idempotent stored occurrence without re-emitting a live FIRE", async () => {
  let inserts = 0;
  const sent: { topic: string; payload: string; retain: boolean }[] = [];
  const eventTimes: { p_occurred_at?: string; p_sent_at?: string }[] = [];
  const realtime = vi.fn(async () => new Response(null, { status: 204 }));
  const namespace = { idFromName: () => "fixture", get: () => ({ fetch: realtime }) } as unknown as DurableObjectNamespace;
  const config = env({ REALTIME: namespace });
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = new URL(String(input));
    if (url.pathname.endsWith("/Devices")) return Response.json([{ Id: 1, DeviceCode: "ESP32_001" }]);
    if (url.pathname.endsWith("/rpc/ingest_iot_fire_event")) {
      eventTimes.push(JSON.parse(String(init?.body)));
      return Response.json([{ event_id: 5, inserted: ++inserts === 1 }]);
    }
    if (url.pathname.endsWith("/publish")) {
      sent.push(JSON.parse(String(init?.body)));
      return new Response(null, { status: 202 });
    }
    throw new Error("Unexpected external call");
  });
  const input = { deviceId: "ESP32_001", eventType: "FIRE_DETECTED", severity: "CRITICAL", state: "FIRE",
    message: "fixture", uptimeMs: 2000, sourceEventId: "ESP32_001:fixture:1",
    occurredAtUnix: 1700000100, sentAtUnix: 1700000160 };
  for (let i = 0; i < 2; i++) {
    const result = await webhook(new Request("https://worker.test/event", {
      method: "POST", headers: { "X-EMQX-Webhook-Secret": config.EMQX_WEBHOOK_SECRET }, body: JSON.stringify(input)
    }), config, "event");
    expect(result.ok).toBe(true);
  }
  expect(realtime).not.toHaveBeenCalled();
  expect(sent).toHaveLength(2);
  expect(sent.every(p => p.topic.endsWith("/event-ack") && !p.retain && p.payload === input.sourceEventId)).toBe(true);
  expect(eventTimes).toHaveLength(2);
  for (const times of eventTimes) {
    expect(times.p_sent_at).toBe(new Date(input.sentAtUnix * 1000).toISOString());
    expect(times.p_occurred_at).toBe(new Date(input.occurredAtUnix * 1000).toISOString());
  }
});

it("F15 uses neutral fire notifications and a separate, explicit pump cutoff message", () => {
  for (const event of ["FIRE", "HIGH_RISK", "SUPPRESSING"]) {
    const content = pushContent(event);
    expect(content).toBeDefined();
    const payload = fcmPayload("fixture", event, "one", content!);
    expect(JSON.stringify(payload)).not.toMatch(/bơm|running|pump|kích hoạt/i);
  }
  const cutoff = pushContent("PUMP_RUNTIME_LIMIT")!;
  expect(cutoff.channelId).toBe("warning");
  expect(cutoff.body).toContain("ngắt ngõ ra bơm");
});
