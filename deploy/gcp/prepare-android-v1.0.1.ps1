param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^https://[a-zA-Z0-9.-]+\.ts\.net/?$')]
    [string]$CloudUrl,
    [Parameter(Mandatory = $true)]
    [string]$SigningPropertiesPath
)

$ErrorActionPreference = 'Stop'
$CloudUrl = $CloudUrl.TrimEnd('/')
if ($CloudUrl -like '*laptop-jq3b9t7h*') { throw 'The laptop Funnel URL cannot be used for v1.0.1.' }
if (-not (Test-Path -LiteralPath $SigningPropertiesPath -PathType Leaf)) {
    throw "Signing properties file not found: $SigningPropertiesPath"
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$frontend = Join-Path $repoRoot 'frontend'
$mobileConfig = Join-Path $frontend 'src\environments\mobile-server.ts'
$configContent = "// Generated from the verified GCP VM Funnel URL for Android v1.0.1.`nexport const mobileServerUrl = '$CloudUrl';`n"
[System.IO.File]::WriteAllText($mobileConfig, $configContent, [System.Text.UTF8Encoding]::new($false))

Push-Location $frontend
try {
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Angular build failed.' }
    & npx.cmd cap sync android
    if ($LASTEXITCODE -ne 0) { throw 'Capacitor sync failed.' }
    $env:IOT_FIRE_SIGNING_PROPERTIES = (Resolve-Path -LiteralPath $SigningPropertiesPath).Path
    Push-Location (Join-Path $frontend 'android')
    try {
        & .\gradlew.bat assembleRelease '-PiotFireVersionCode=2' '-PiotFireVersionName=1.0.1'
        if ($LASTEXITCODE -ne 0) { throw 'Signed Android release build failed.' }
    }
    finally { Pop-Location }
}
finally { Pop-Location }

Write-Host "Built Android v1.0.1 (code 2) for $CloudUrl"
Write-Host "APK: $frontend\android\app\build\outputs\apk\release\app-release.apk"

