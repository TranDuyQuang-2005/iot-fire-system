# GCP realtime compatibility audit — 2026-12-09

## Scope and baseline

- Repository baseline: `95dfe418ecd96d96fc7cca86e771738a35a56aca`.
- Audit covers PlatformIO and Arduino IDE firmware, ASP.NET Core, Angular,
  Capacitor Android, realtime routing, persistence, retention, and credentials.
- This is source/build/local evidence only. No GCP VM, Tailscale Funnel,
  Firebase Hosting, Supabase production project, physical ESP32, or physical
  Android device was tested. It is therefore **not** evidence of a successful
  GCP deployment.

## Findings and corrections

### Firmware interval mismatch

Git history identifies the cause: commit `a8acd4df` changed both firmware
variants from 2000 ms to 4000 ms for the former Cloudflare/EMQX free-quota
architecture. Commit `95dfe418` changed the target architecture and its report
back to GCP/SignalR and described a 2-second stream, but did not restore either
constant.

Both active constants are now synchronized at
`TELEMETRY_INTERVAL_MS = 2000`. The PlatformIO and Arduino IDE copies of
`config.h`, `types.h`, and the application source remain byte-for-byte equal.

### Realtime transport and endpoint selection

The frontend had retained the Worker's native WebSocket contract
`/realtime?deviceId=...` with the `iot-fire, jwt.*` subprotocol. The ASP.NET
backend exposes an authenticated SignalR hub at `/iotHub`, so those protocols
were incompatible even though both used WebSockets underneath.

Angular now uses `@microsoft/signalr` 8.0.7, sends the current JWT through the
SignalR access-token factory, consumes the five existing backend event names,
and uses automatic reconnect. Endpoint behavior is:

| Runtime | REST | Realtime |
|---|---|---|
| Angular dev at localhost/127.0.0.1 | relative `/api` through the Angular proxy | relative `/iotHub` through the proxy |
| Firebase-hosted web | `<verified Funnel URL>/api` | `<verified Funnel URL>/iotHub` |
| Capacitor Android | `<verified Funnel URL>/api` | `<verified Funnel URL>/iotHub` |

The committed web/mobile origins are deliberately `.invalid`. The existing GCP
release scripts replace only the relevant origin after receiving a validated
HTTPS `*.ts.net` URL. This prevents an unverified release from silently falling
back to the obsolete Worker while preserving local development.

### Persistence and retention invariants

No change was made to the persistence gate or retention service:

- normal raw telemetry: at most once per device per 10 seconds;
- `WARNING`, `HIGH_RISK`, `FIRE`, `SUPPRESSING`, and `POST_FIRE`: immediate;
- every observed state transition: immediate;
- raw `SensorReadings` retention in production: 30 days;
- events, alerts, commands, command responses, and connection handling are not
  reduced by raw-telemetry sampling.

The local `docker-compose.yml` default was also corrected from an obsolete
2-second persistence override to 10 seconds. `backend/appsettings.json` and
`docker-compose.gcp.yml` were already set to 10 seconds; production retention
remains enabled at 30 days in the GCP compose file.

## Verification evidence

### Passed source/build regressions

- PlatformIO `esp32dev` Release build: PASS; RAM 47,000/327,680 bytes (14.3%),
  flash 956,165/1,310,720 bytes (72.9%).
- ASP.NET Core Release build with `--no-restore`: PASS, 0 warnings, 0 errors.
- Angular production build after clean `npm ci`: PASS, initial bundle 686.17 kB.
- Capacitor `cap sync android`: PASS; web assets and five plugins synchronized.
- PlatformIO/Arduino source parity (`config.h`, `types.h`, main source): PASS.
- Static scan confirms current frontend source has no Worker origin or
  `/realtime` dependency and resolves realtime through `/iotHub`.

### Passed simulated regression

`IotFire.TelemetrySamplingVerifier` passed its deterministic in-process cases:

- 15 packets over 30 seconds all produce realtime sends, while only 3 normal
  raw readings are persisted;
- a FIRE packet at +7 seconds bypasses the 10-second gate;
- state transition, per-device isolation, and concurrent single-claim cases
  pass.

This verifier validates gate semantics; it is not an external broker/database
integration test.

### Passed local integration: 2-second realtime and 10-second persistence

The test used isolated loopback services: PostgreSQL 16 on port 15434,
Mosquitto 2 on port 18884, and the real ASP.NET backend. Migrations, admin seed,
JWT login, MQTT subscribe, and authenticated SignalR WebSocket negotiation all
succeeded.

Seven valid NORMAL packets were published for one device. The MQTT publish
calls completed 2.18–2.36 seconds apart (the requested 2-second sleep plus
Docker command overhead). SignalR delivered all 7/7 packets. Backend
`receivedAt` intervals were 2.18–2.21 seconds. Apart from the first packet's
connection/setup overhead, measured backend timestamp to client receipt was
approximately 0–1 ms.

PostgreSQL contained exactly two rows for that stream:

| Persisted uptime | ReceivedAt UTC |
|---:|---|
| 2,000 ms | 2026-12-09 06:50:58.403942 |
| 12,000 ms | 2026-12-09 06:51:09.404583 |

The approximately 11.00-second database interval confirms that realtime
broadcast remains packet-by-packet while normal persistence is independently
gated for at least 10 seconds.

### Passed local integration: critical states and transitions

A separate 14-packet stream was sent in under ten seconds:
`NORMAL, HOT, HOT, WARNING, WARNING, HIGH_RISK, HIGH_RISK, FIRE, FIRE,
SUPPRESSING, SUPPRESSING, POST_FIRE, POST_FIRE, NORMAL`.

SignalR delivered 14/14. PostgreSQL persisted 13/14:

| State | Input uptimes (ms) | Persisted uptimes (ms) |
|---|---|---|
| NORMAL | 500, 7,000 | 500, 7,000 |
| HOT | 1,000, 1,500 | 1,000 |
| WARNING | 2,000, 2,500 | 2,000, 2,500 |
| HIGH_RISK | 3,000, 3,500 | 3,000, 3,500 |
| FIRE | 4,000, 4,500 | 4,000, 4,500 |
| SUPPRESSING | 5,000, 5,500 | 5,000, 5,500 |
| POST_FIRE | 6,000, 6,500 | 6,000, 6,500 |

The second unchanged non-critical HOT packet was the only packet gated. Every
transition persisted immediately, and the repeated packet for every critical
state also persisted immediately without waiting ten seconds.

### Passed local integration: Angular

Angular was served at `127.0.0.1:14200` with its existing proxy to backend port
8082. A real browser logged in through relative `/api` and opened the dashboard.
After the selected device received a marker packet over MQTT, the visible UI
changed without reload from 33.2 °C to 45.6 °C, changed the status to high
temperature, fan to on, smoke to warning, and chart samples from one to two.
This verifies the compiled Angular `RealtimeService` path through proxied
SignalR `/iotHub`, including JWT authentication and the `TelemetryUpdated`
contract.

### Passed fault injection

| Failure | Observed behavior | Recovery evidence |
|---|---|---|
| PostgreSQL container stopped | `/health` returned 503; MQTT ingestion and SignalR remained active; the outage packet reached the client about 11 ms after backend receipt; persistence logged a transient Npgsql failure | after restart, `/health` returned 200; the next packet after the gate was persisted; query showed only recovered uptime 4,000 ms |
| Mosquitto container stopped | `/health` returned 503; backend logged disconnect/refused connection and a 2-second retry; the existing SignalR connection stayed open | replacement audit broker was detected automatically, backend reconnected and re-subscribed, `/health` returned 200, and the client received the recovery packet |

These tests demonstrate graceful realtime degradation and automatic recovery,
but the backend does not durably queue raw telemetry while PostgreSQL is down:
the outage packet was broadcast but was not backfilled. This is consistent with
the design that local ESP32 safety remains authoritative and realtime is
independent of sampled persistence.

The health database check proves connectivity (`CanConnectAsync`), not full
schema integrity. A reachable but empty/corrupt database requires migration and
schema monitoring beyond `/health`.

### Not executed

- Native Android Gradle/APK build: Java/JDK is not installed in this workspace.
- Arduino IDE/`arduino-cli` compilation: the CLI is not installed; PlatformIO
  compiled the identical application/config source successfully.
- Cloud production smoke tests and laptop-powered-off verification: not run.

No real Supabase, GCP VM, Tailscale Funnel, Firebase Hosting, EMQX cloud broker,
FCM delivery, physical ESP32, or physical Android device participated in these
local tests.

After the audit, only the two isolated test containers
`iot-fire-audit-postgres` and `iot-fire-audit-mqtt` were stopped and removed.
The dedicated PostgreSQL bind directory created under the system temporary
directory was also removed after its absolute path was validated. No existing
container, Docker volume, production database, or production data was changed.

## Required production acceptance

Before declaring GCP deployed, use the real Funnel URL and verify `/health`,
login, SignalR telemetry, history, commands, WARNING/FIRE FCM, reconnect/reboot,
physical ESP32 behavior, Android release behavior, 30-day retention scheduling,
and operation with the development laptop powered off.
