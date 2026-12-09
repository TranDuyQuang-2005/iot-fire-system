param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^https://[a-zA-Z0-9.-]+\.ts\.net/?$')]
    [string]$CloudUrl
)

$ErrorActionPreference = 'Stop'
$CloudUrl = $CloudUrl.TrimEnd('/')
if ($CloudUrl -like '*laptop-jq3b9t7h*') { throw 'The laptop Funnel URL is not a production backend.' }

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$frontend = Join-Path $repoRoot 'frontend'
$webConfig = Join-Path $frontend 'src\environments\web-server.ts'

if (-not (Get-Command firebase.cmd -ErrorAction SilentlyContinue)) {
    throw 'Firebase CLI is not installed. Install firebase-tools, then run: firebase login'
}
& firebase.cmd login:list | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Firebase CLI is not authenticated. Run: firebase login' }

$configContent = "// Generated from the verified GCP VM Funnel URL.`nexport const webServerUrl = '$CloudUrl';`n"
[System.IO.File]::WriteAllText($webConfig, $configContent, [System.Text.UTF8Encoding]::new($false))

Push-Location $frontend
try {
    & npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Angular production build failed.' }
}
finally { Pop-Location }

Push-Location $repoRoot
try {
    & firebase.cmd use iot-fire-monitoring-85448
    if ($LASTEXITCODE -ne 0) { throw 'Cannot select Firebase project.' }
    & firebase.cmd deploy --only hosting
    if ($LASTEXITCODE -ne 0) { throw 'Firebase Hosting deploy failed.' }
}
finally { Pop-Location }

Write-Host 'Firebase Hosting deployed. Copy the exact reported domains into Cors__AllowedOrigins__0/1.'

