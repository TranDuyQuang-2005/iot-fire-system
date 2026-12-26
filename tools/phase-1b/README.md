# Phase 1B staging

Run from the isolated Phase 1B worktree with .NET SDK, Node 22, Python 3, PostgreSQL fixture dependencies and the frontend dependencies installed. The fixture starts its own broker, PostgreSQL instance and HTTP server on ephemeral loopback ports. The application restricts the tenant profile to its dedicated PostgreSQL database. The fixture generates all test credentials in memory.

```powershell
dotnet build backend/IotFire.Api.csproj
npm ci --prefix frontend
npm ci --prefix tools/phase-1b
$env:ANTAM_TEST_DEPS = (Resolve-Path tools/phase-1b).Path
$env:ANTAM_TEST_OUTPUT = 'C:/work/antam-stage-run'
$env:ANTAM_TWIN_HOST = 'C:/work/host/twin_host.exe'
node tools/phase-1b/e2e.mjs
```

Build the Twin host with the Phase 1A guide. Use a new output directory per run. The driver replays checked-in Twin samples through MQTT. Its command check feeds the received command into the host binary and verifies a firmware-produced response.

To include the real web UI, build Angular and set the three extra environment variables before running the same command.

```powershell
npm run build --prefix frontend
$env:ANTAM_STAGE_WEB = (Resolve-Path frontend/dist/iot-fire-ui/browser).Path
$env:ANTAM_PLAYWRIGHT_MODULE = (Resolve-Path tools/phase-1b/node_modules/playwright-core).Path
$env:ANTAM_CHROMIUM = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
```

The hardware manifest builder takes an observations CSV conforming to the checked-in template and a firmware binary for hashing. It stores observations separately by test/layer/run without opening hardware. Run `python tools/phase-1b/capture.py --help` for the complete arguments.
