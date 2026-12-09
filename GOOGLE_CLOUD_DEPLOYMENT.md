# Google Cloud + Supabase deployment

The repository is source-ready only. Do not call it deployed until a real VM, Supabase project, Firebase Hosting site, ESP32, and phone have passed the final checks with the laptop powered off.

The source-level realtime/firmware audit is recorded in
[`AUDIT_GCP_REALTIME_2026-12-09.md`](AUDIT_GCP_REALTIME_2026-12-09.md). It does
not replace the cloud acceptance checks in this document.

## 1. Capacity and cost guardrails

Before creating anything, recheck the [Google Cloud Free Tier limits](https://cloud.google.com/free/docs/free-cloud-features). As checked on 2026-11-18, the eligible Compute Engine allowance is one non-preemptible `e2-micro` in `us-west1`, `us-central1`, or `us-east1`, 30 GB-month standard persistent disk, and 1 GB/month outbound data transfer. A billing account is still required; overages can be billed. GPUs/TPUs are not included.

Create manually: name `iot-fire-cloud`, region `us-west1`, machine `e2-micro`, Ubuntu 24.04 LTS x86_64, Standard persistent disk no more than 30 GB, and no GPU. Do not add Cloud SQL, a load balancer, premium disk, or paid extras. The backend is not exposed through a GCP firewall port; Tailscale Funnel reaches loopback port 8080.

## 2. Supabase production database

Create a Free Supabase project manually. Never paste its password into Git or chat. In Dashboard **Connect**, copy the provided connection details. A GCP VM may be IPv4-only, so use the **shared pooler / Session mode** endpoint (port 5432) instead of inventing a hostname. Supabase documents this in [Connect to your database](https://supabase.com/docs/guides/database/connecting-to-postgres).

Download the project root certificate from Database Settings. The backend requires Npgsql `SSL Mode=VerifyFull` and the certificate at `/run/secrets/supabase-root.crt`; `Require` alone encrypts but does not validate the server certificate in current Npgsql. Enable Supabase's **Enforce SSL on incoming connections** setting as defense in depth.

Copy the certificate and existing Firebase Admin credential to the VM without adding them to the repo:

```powershell
scp E:\iot-fire-secrets\firebase-service-account.json USER@VM_IP:/tmp/firebase-service-account.json
scp C:\path\downloaded-supabase-root.crt USER@VM_IP:/tmp/supabase-root.crt
```

```bash
sudo install -d -m 750 /opt/iot-fire/secrets
sudo install -m 600 /tmp/firebase-service-account.json /opt/iot-fire/secrets/firebase-service-account.json
sudo install -m 600 /tmp/supabase-root.crt /opt/iot-fire/secrets/supabase-root.crt
rm /tmp/firebase-service-account.json /tmp/supabase-root.crt
```

EF PostgreSQL migrations create the schema and enable RLS with no public policies on all eight `public` tables. This denies Supabase `anon`/`authenticated` Data API access; the trusted backend database role remains the only application data path. No Supabase SDK is used.

### SQL Server to Supabase migration

Keep local SQL Server unchanged. Set secrets only in the laptop process environment and use an absolute certificate path:

```powershell
$env:SOURCE_SQLSERVER_CONNECTION='Server=localhost,1434;Database=IotFireDb;User Id=sa;Password=SECRET;TrustServerCertificate=True'
$env:DESTINATION_SUPABASE_CONNECTION='Host=FROM_DASHBOARD;Port=5432;Database=postgres;Username=FROM_DASHBOARD;Password=SECRET;SSL Mode=VerifyFull;Root Certificate=C:\path\supabase-root.crt'
dotnet run -c Release --project tools\IotFire.DataMigration\IotFire.DataMigration.csproj
```

The utility applies migrations, refuses a non-empty destination, preserves IDs/FKs/timestamps for Users, Devices, SensorReadings, Events, Alerts, Commands, UserPushTokens, and AuditLogs, resets sequences, then prints `Table | SQL Server rows | Supabase rows | Result`, FK integrity, and sequence checks. Do not delete SQL Server after migration.

## 3. Telemetry capacity and retention

Both firmware variants still set `TELEMETRY_INTERVAL_MS = 2000`, so MQTT and SignalR remain near 2 seconds. Raw PostgreSQL persistence is independently sampled per device by `TelemetryPersistence__IntervalSeconds=10`. Critical states and every state transition bypass sampling and persist immediately. Normal operation therefore produces 8,640 rows/day and 259,200 rows/30-day month for one online device.

Measurement method: PostgreSQL 16, the exact `SensorReadings` columns and its PK plus `(DeviceId, ReceivedAt)` index, 100,000 representative NORMAL rows, measured with `pg_column_size`, `pg_relation_size`, and `pg_indexes_size`.

| Measurement | Result |
|---|---:|
| Average tuple payload | 120.00 bytes |
| Heap | 126.07 bytes/row |
| Indexes (PK + telemetry index) | 54.39 bytes/row |
| Total measured | 180.72 bytes/row |
| Index share | 30.10% of total |
| Growth/day/device | 1.56 MB (1.49 MiB) |
| Growth/30 days/device | 46.84 MB (44.67 MiB) |
| 500 MB from empty | about 320 days |
| 500 MB after a 40–60 MB project baseline | about 282–295 days |

Supabase currently lists a [500 MB database quota on Free](https://supabase.com/pricing), while its database-size guide notes new projects commonly start around 40–60 MB. These are reproducible estimates, not a promise: real strings, statistics, dead tuples, WAL, and other tables change usage. Check the real database:

```sql
select pg_size_pretty(pg_database_size(current_database()));
select pg_size_pretty(pg_total_relation_size('public."SensorReadings"'));
select count(*), min("ReceivedAt"), max("ReceivedAt") from public."SensorReadings";
```

Production keeps both controls: `TelemetryPersistence__IntervalSeconds=10` reduces rows created, while `TelemetryRetention__Enabled=true` and `TelemetryRetention__RawDays=30` remove old raw rows daily. Events, Alerts, Commands, users, push tokens, ONLINE/OFFLINE handling, and command responses are not sampled. Critical telemetry can add rows above the normal estimate during an incident. At the measured rate, 30 retained days use about 46.84 MB/device plus database baseline and other tables. Autovacuum reuses deleted space but may not immediately shrink the physical relation; monitor bloat and database size.

Free projects can pause after roughly a week of insufficient database activity; see [Supabase project pausing](https://supabase.com/docs/guides/platform/free-project-pausing). Real IoT writes should normally provide activity, but no synthetic keep-alive is included and Free has no production uptime SLA.

## 4. VM bootstrap and backend deploy

Clone or copy this repository only to obtain deployment files; the VM never builds source:

```bash
sudo bash deploy/gcp/bootstrap-ubuntu.sh
sudo tailscale up
sudo tailscale set --hostname=iot-fire-cloud
```

Bootstrap installs Docker and Tailscale, enables both services, creates `/opt/iot-fire`, and enables a 2 GB `/swapfile`. Swap is an OOM safety margin, not replacement RAM.

Copy `.env.gcp.example` to `/opt/iot-fire/.env.gcp`, replace every placeholder, and use the exact Supabase/Firebase origins and secrets. Then run `sudo bash deploy/gcp/deploy.sh`. It installs the current compose, validates env and mounted files, pulls `ghcr.io/tranduyquang-2005/iot-fire-backend:<tag>`, starts only the backend, and waits for loopback health. The container is amd64, limited to 700 MB with a 256 MB reservation, and uses `restart: unless-stopped`. If GHCR is private, run `docker login ghcr.io` with a read-only package token outside the repo.

After health succeeds:

```bash
sudo tailscale funnel --bg http://127.0.0.1:8080
sudo tailscale funnel status
docker stats --no-stream
free -h
```

Copy the real Funnel URL from status; never infer it. Expected shape is `https://iot-fire-cloud.<tailnet>.ts.net`. The old laptop URL is local fallback only.

## 5. Firebase Hosting and CORS

`firebase.json` serves `frontend/dist/iot-fire-ui/browser`; its final `** -> /index.html` rewrite supports Angular routes without overriding existing static files. Authenticate interactively, then deploy with the verified Funnel URL:

```powershell
firebase login
.\deploy\gcp\deploy-firebase-hosting.ps1 -CloudUrl 'https://REAL-GCP-FUNNEL.ts.net'
```

The script runs `npm ci`, `npm run build`, selects `iot-fire-monitoring-85448`, and runs `firebase deploy --only hosting`. It fails if Firebase CLI/login is missing and never uploads Firebase Admin credentials.

Copy the exact deployed `web.app` and `firebaseapp.com` origins into `/opt/iot-fire/.env.gcp` as `Cors__AllowedOrigins__0/1`, then redeploy backend. CORS uses an allow-list with credentials; it never uses `AllowAnyOrigin`. Local Angular remains relative `/api` and `/iotHub`; Firebase uses the centralized absolute URL in `web-server.ts`.

## 6. Image and Android release

`.github/workflows/build-backend-image.yml` builds and pushes only `linux/amd64` to GHCR on `v*` tags or manual dispatch using `GITHUB_TOKEN`. No production secret enters the image. Prefer an immutable release tag in `BACKEND_IMAGE_TAG` after validation.

Do not publish Android v1.0.1 before cloud checks pass. Reuse the existing keystore and external signing properties:

```powershell
.\deploy\gcp\prepare-android-v1.0.1.ps1 `
  -CloudUrl 'https://REAL-GCP-FUNNEL.ts.net' `
  -SigningPropertiesPath 'E:\iot-fire-secrets\android\release-signing.properties'
```

This produces versionName `1.0.1`, versionCode `2`; it does not overwrite v1.0.0 or create a keystore. Safe-area changes for Capacitor 8/targetSdk 36 remain. The FCM payload still omits custom `event_time`/`createdAt`, preventing the former “2032 years” timestamp.

## 7. Network estimate and final verification

At 2 seconds, representative firmware JSON is 290 bytes and current SignalR telemetry JSON is 421 bytes before protocol/TLS framing. MQTT and realtime rates are unchanged; only normal raw database writes drop from one per 2 seconds to one per 10 seconds:

| Path, one device | Estimated monthly traffic | GCP direction |
|---|---:|---|
| ESP32 -> EMQX -> backend | 375.84 MB payload; roughly 380–430 MB with MQTT/TLS | inbound |
| Backend -> Supabase | roughly 0.064–0.156 GB in a normal month | outbound |
| Backend -> one continuously connected SignalR client | 545.62 MB payload; roughly 0.55–0.62 GB with framing/TLS | outbound |

The database figure is the previous Npgsql estimate divided by the measured 5× sampling reduction; protocol reuse, events, commands, critical periods, and string lengths still vary. For one device and one connected client, the normal monthly GCP outbound scenarios are:

| Realtime usage | SignalR outbound | Database + SignalR total |
|---|---:|---:|
| Light: 1 hour/day | about 0.023–0.026 GB | about 0.087–0.182 GB |
| Medium: 4 hours/day | about 0.092–0.103 GB | about 0.156–0.259 GB |
| Heavy: 24 hours/day | about 0.55–0.62 GB | about 0.614–0.776 GB |

These exclude small API/FCM/command traffic and should be validated with GCP metrics. The Light and Medium forecasts are comfortably below 1 GB; Heavy normally remains below it but has less margin during critical incidents or multiple clients/devices. Static Angular assets are on Firebase; history APIs are capped/paginated/date-filtered; SignalR sends every current telemetry packet, not history; firmware frequency remains unchanged.

Before calling deployment complete, verify `/health` reports API Ready, Database Connected, MQTT Connected, and Firebase Ready/Degraded; login from Firebase and Android; telemetry; history filters; SignalR; fan/pump/buzzer commands; WARNING/FIRE FCM; reboot recovery; and a full laptop-powered-off test. Only those real tests justify `LAPTOP-INDEPENDENT VERIFIED`.
