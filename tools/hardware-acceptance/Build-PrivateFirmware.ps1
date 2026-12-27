param(
    [Parameter(Mandatory)][string]$WifiCredential,
    [Parameter(Mandatory)][string]$BrokerCredential,
    [Parameter(Mandatory)][string]$BrokerHost,
    [Parameter(Mandatory)][string]$CaPem,
    [Parameter(Mandatory)][string]$BuildDirectory,
    [Parameter(Mandatory)][string]$PlatformIo,
    [int]$BrokerPort = 8443
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$wifi = Import-Clixml -LiteralPath $WifiCredential
$broker = Import-Clixml -LiteralPath $BrokerCredential
if ($BrokerHost -notmatch '^[a-z0-9.-]+\.ts\.net$' -or $BrokerPort -ne 8443) { throw 'Expected the isolated bench MQTT/TLS Funnel endpoint' }
$ca = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $CaPem).Path)
if ($ca -notmatch '^-{5}BEGIN CERTIFICATE-{5}' -or $ca.Contains(')ANTAM_CA"')) { throw 'Invalid trust bundle' }
if (Test-Path -LiteralPath $BuildDirectory) { throw 'Use a new private build directory' }
$directory = New-Item -ItemType Directory -Path $BuildDirectory

function ConvertTo-CppBytes([string]$Value) {
    return '"' + (([Text.Encoding]::UTF8.GetBytes($Value) | ForEach-Object { '\x{0:x2}' -f $_ }) -join '') + '"'
}

Copy-Item -LiteralPath (Join-Path $project 'firmware/platformio.ini') -Destination $directory
foreach ($name in @('src','include')) {
    Copy-Item -LiteralPath (Join-Path $project "firmware/$name") -Recurse -Destination $directory
}
$secretHeader = Join-Path $directory 'include/secrets.h'
$caHeader = Join-Path $directory 'include/mqtt_ca.h'
try {
    $content = @(
        '#pragma once',
        ('#define WIFI_SSID ' + (ConvertTo-CppBytes $wifi.UserName)),
        ('#define WIFI_PASSWORD ' + (ConvertTo-CppBytes ($wifi.GetNetworkCredential().Password))),
        ('#define MQTT_HOST ' + (ConvertTo-CppBytes $BrokerHost)),
        "#define MQTT_PORT $BrokerPort",
        '#define MQTT_USE_TLS true',
        ('#define MQTT_USERNAME ' + (ConvertTo-CppBytes $broker.UserName)),
        ('#define MQTT_PASSWORD ' + (ConvertTo-CppBytes ($broker.GetNetworkCredential().Password)))
    )
    [IO.File]::WriteAllLines($secretHeader,$content,[Text.UTF8Encoding]::new($false))
    $caContent = '#pragma once' + [Environment]::NewLine +
        'static const char MQTT_ROOT_CA[] PROGMEM = R"ANTAM_CA(' + [Environment]::NewLine + $ca + ')ANTAM_CA";'
    [IO.File]::WriteAllText($caHeader,$caContent,[Text.UTF8Encoding]::new($false))
    $log = & $PlatformIo run -d $directory.FullName 2>&1
    $code = $LASTEXITCODE
    $log | Where-Object { $_ -match '^Processing |^PLATFORM:|^RAM:|^Flash:|\[SUCCESS\]' }
    if ($code -ne 0) {
        foreach ($line in $log) {
            if ($line -match '([a-zA-Z0-9_.-]+\.(h|cpp)):(\d+)(?::\d+)?: (fatal error|error):') {
                Write-Output ('Compiler diagnostic ' + $Matches[1] + ':' + $Matches[3] + ' ' + $Matches[4])
            } elseif ($line -match '(^Error:|undefined reference|No such file|Permission denied|CreateProcess|FileNotFoundError)') {
                Write-Output ('Build diagnostic category: ' + $Matches[1].Trim())
            }
        }
        throw 'Private firmware build failed; source lines and settings were suppressed'
    }
    $artifact = Join-Path $directory '.pio/build/esp32dev/firmware.bin'
    Get-FileHash -LiteralPath $artifact | Select-Object Algorithm,Hash
} finally {
    if (Test-Path -LiteralPath $secretHeader) { Remove-Item -LiteralPath $secretHeader -Force }
    if (Test-Path -LiteralPath $caHeader) { Remove-Item -LiteralPath $caHeader -Force }
}
