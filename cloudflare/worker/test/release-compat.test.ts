import { afterEach, expect, it, vi } from "vitest";
import worker from "../src/index";
import { createJwt } from "../src/auth";
import { RealtimeCoordinator } from "../src/realtime";
import { decideTelemetry } from "../src/runtime";
import { env, telemetry } from "./fixtures";
import type { RuntimeState } from "../src/types";

afterEach(() => vi.restoreAllMocks());

it("keeps fresh V3 telemetry realtime and rejects 53-second skew and duplicate frames", async () => {
  const unix = 1800000000;
  vi.spyOn(Date, "now").mockReturnValue(unix * 1000);
  const reading = { ...telemetry, bootId: "a".repeat(16), bootEpoch: 3, sequence: 2, sampledAtUnix: unix };
  let saved: RuntimeState | null = decideTelemetry(null, { ...reading, sequence: 1 }, unix * 1000 - 2000, 10000).next;
  const put = vi.fn(async (_key: string, value: RuntimeState) => { saved = value; });
  const alarm = vi.fn(async () => {});
  const socket = { send: vi.fn() };
  const state = { storage: { get: async () => saved, put, setAlarm: alarm }, getWebSockets: () => [socket] };
  const config = env({ SUPABASE_URL: "https://db.example.invalid" });
  const coordinator = new RealtimeCoordinator(state as unknown as DurableObjectState, config);
  const ingest = async (payload: object) => coordinator.fetch(new Request("https://do/telemetry", {
    method: "POST", body: JSON.stringify(payload)
  })).then(response => response.json());

  expect(await ingest({ ...reading, sampledAtUnix: unix + 53 })).toMatchObject({ accepted: false, reason: "STALE_SOURCE" });
  expect(await ingest({ ...reading, sampledAtUnix: unix - 53 })).toMatchObject({ accepted: false, reason: "STALE_SOURCE" });
  expect(put).not.toHaveBeenCalled();
  expect(await ingest(reading)).toMatchObject({ accepted: true, persisted: false });
  expect(await ingest(reading)).toMatchObject({ accepted: false, reason: "OLD_OR_DUPLICATE" });
  expect(put).toHaveBeenCalledOnce();
  expect(alarm).toHaveBeenCalledOnce();
  expect(socket.send).toHaveBeenCalledOnce();
});

it("requires explicit on-site RESET attestation, a fresh boot, and POST_FIRE", async () => {
  let reading = { ...telemetry, state: "NORMAL", bootId: "a".repeat(16), bootEpoch: 3, sequence: 2 };
  const status = vi.fn(async () => Response.json({ online: true, lastTelemetryAt: Date.now(), latest: reading }));
  const config = env({ SUPABASE_URL: "https://db.example.invalid", EMQX_API_URL: "https://broker.example.invalid",
    REALTIME: { idFromName: () => "fixture", get: () => ({ fetch: status }) } as unknown as DurableObjectNamespace });
  const publish = vi.fn();
  const record = vi.fn();
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = new URL(String(input));
    if (url.pathname.endsWith("/Devices")) return Response.json([{ Id: 1, CurrentState: "POST_FIRE" }]);
    if (url.pathname.endsWith("/Commands")) {
      record(JSON.parse(String(init?.body)));
      return Response.json([{ Id: 1 }]);
    }
    if (url.pathname.endsWith("/publish")) {
      publish(JSON.parse(String(init?.body)));
      return new Response(null, { status: 202 });
    }
    throw new Error("Unexpected fixture route");
  });
  const owner = await createJwt(config, { username: "fixture-admin", role: "ADMIN" });
  const user = await createJwt(config, { username: "fixture-user", role: "USER" });
  const invoke = (token: string, data: object) => worker.fetch!(new Request("https://worker.test/api/devices/ESP32_001/reset-alarm", {
    method: "POST", headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" }, body: JSON.stringify(data)
  }) as Parameters<NonNullable<typeof worker.fetch>>[0], config, {} as ExecutionContext);

  expect((await invoke(user.token, { verifiedOnSite: true })).status).toBe(403);
  expect((await invoke(owner.token, {})).status).toBe(409);
  expect((await invoke(owner.token, { verifiedOnSite: true })).status).toBe(409);
  reading = { ...reading, state: "POST_FIRE", bootId: "" };
  expect((await invoke(owner.token, { verifiedOnSite: true })).status).toBe(409);
  expect(record).not.toHaveBeenCalled();
  expect(publish).not.toHaveBeenCalled();

  reading = { ...reading, bootId: "a".repeat(16) };
  expect((await invoke(owner.token, { verifiedOnSite: true })).status).toBe(202);
  expect(record).toHaveBeenCalledWith(expect.objectContaining({ VerifiedOnSite: true, CommandType: "RESET_ALARM" }));
  expect(publish).toHaveBeenCalledOnce();
  const item = publish.mock.calls[0]![0];
  expect(item.topic).toBe("iot/fire/device/ESP32_001/command");
  expect(item.retain).toBe(false);
  expect(JSON.parse(item.payload)).toMatchObject({ verifiedOnSite: true, bootId: reading.bootId, expiresAt: expect.any(Number) });
});
