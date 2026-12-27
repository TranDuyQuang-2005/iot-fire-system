[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('Development', 'Staging', 'Production')]
    [string]$Profile,
    [ValidateSet('All', 'PlatformIO', 'Arduino')]
    [string]$Target = 'All',
    [string]$ConfigDirectory
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$productionHost = 'e1110a86.ala.asia-southeast1.emqxsl.com'
$encoding = [Text.UTF8Encoding]::new($false)

if ($ConfigDirectory) {
    $source = (Resolve-Path -LiteralPath $ConfigDirectory).Path
    $secret = [IO.File]::ReadAllText((Join-Path $source 'secrets.h'))
    $ca = [IO.File]::ReadAllText((Join-Path $source 'mqtt_ca.h'))
} elseif ($Profile -eq 'Development') {
    $secret = @'
#pragma once
#define WIFI_SSID ""
#define WIFI_PASSWORD ""
#define MQTT_HOST "127.0.0.1"
#define MQTT_PORT 1883
#define MQTT_USE_TLS false
#define MQTT_USERNAME ""
#define MQTT_PASSWORD ""
'@
    $ca = "#pragma once`nstatic const char MQTT_ROOT_CA[] PROGMEM = `"`";`n"
} else {
    throw 'Staging and Production require -ConfigDirectory with private headers.'
}

$hostDefine = [regex]::Match($secret, '(?m)^\s*#\s*define\s+MQTT_HOST\s+"([a-zA-Z0-9.-]+)"\s*$')
if (!$hostDefine.Success) { throw 'secrets.h must define a literal MQTT_HOST.' }
$brokerHost = $hostDefine.Groups[1].Value

if ($Profile -eq 'Production') {
    if ($brokerHost -ne $productionHost -or
        $secret -notmatch '(?m)^\s*#\s*define\s+MQTT_PORT\s+8883\s*$' -or
        $secret -notmatch '(?m)^\s*#\s*define\s+MQTT_USE_TLS\s+true\s*$') {
        throw 'Production firmware requires the production EMQX endpoint, TLS and port 8883.'
    }
    if ($secret -notmatch '(?m)^\s*#\s*define\s+MQTT_USERNAME\s+"[^"\r\n]+"' -or
        $secret -notmatch '(?m)^\s*#\s*define\s+MQTT_PASSWORD\s+"[^"\r\n]+"' -or
        $secret -match 'YOUR_WIFI_|IOT_DEVICE_PASSWORD|CHANGE_ME') {
        throw 'Production firmware requires provisioned MQTT credentials.'
    }
    $pem = [regex]::Match($ca, '(?s)-----BEGIN CERTIFICATE-----[^-]+-----END CERTIFICATE-----')
    if (!$pem.Success) { throw 'Production firmware requires a PEM broker CA.' }
    try {
        $certificate = [Security.Cryptography.X509Certificates.X509Certificate2]::CreateFromPem($pem.Value)
        $certificate.Dispose()
    } catch {
        throw 'The production broker CA is invalid.'
    }
} elseif ($brokerHost -eq $productionHost) {
    throw 'Production EMQX requires -Profile Production.'
}

$headers = [ordered]@{ 'secrets.h' = $secret; 'mqtt_ca.h' = $ca }
$targetPaths = @{
    PlatformIO = 'firmware/include'
    Arduino = 'arduino/IotFireSystem_ArduinoIDE'
}
$locations = if ($Target -eq 'All') { $targetPaths.Values } else { $targetPaths[$Target] }
$pending = @()
foreach ($relativePath in $locations) {
    foreach ($name in $headers.Keys) {
        $relativeFile = "$relativePath/$name"
        git -C $root check-ignore -q -- $relativeFile
        if ($LASTEXITCODE -ne 0) { throw "Expected Git to ignore $relativeFile." }
        $path = Join-Path $root $relativeFile
        if (Test-Path -LiteralPath $path) {
            if ([IO.File]::ReadAllText($path).TrimEnd() -cne $headers[$name].TrimEnd()) {
                throw "Existing $relativeFile differs. Keep a private copy and select the matching profile before replacing it."
            }
        } else {
            $pending += [pscustomobject]@{ Path = $path; Name = $name }
        }
    }
}

foreach ($header in $pending) {
    $stream = [IO.File]::Open($header.Path, [IO.FileMode]::CreateNew)
    try {
        $bytes = $encoding.GetBytes($headers[$header.Name] + "`n")
        $stream.Write($bytes, 0, $bytes.Length)
    } finally {
        $stream.Dispose()
    }
}
Write-Output "Local firmware configuration ready for $Profile ($Target)."
