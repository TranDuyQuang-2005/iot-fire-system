param([Parameter(Mandatory)][string]$Adb,
      [Parameter(Mandatory)][string]$PrivateDirectory,
      [Parameter(Mandatory)][string]$Screenshot,
      [string]$Apk,
      [string]$ApkSha256,
      [ValidateSet('Online','Presentation','Offline')][string]$Mode='Online',
      [ValidateSet('SIM-BENCH-001','ESP32_001')][string]$DeviceCode='SIM-BENCH-001')
$ErrorActionPreference = 'Stop'
$devices = @(& $Adb devices -l | Where-Object { $_ -match '^\S+\s+device\b' })
if ($devices.Count -ne 1) { throw 'Expected exactly one authorized USB Android device' }
$serial = ($devices[0] -split '\s+')[0]
if (@(& $Adb -d get-serialno 2>$null) -notcontains $serial) { throw 'Android is not the selected USB transport' }
$app = 'com.iotfire.monitoring.staging'
if ($Apk) {
    if (!(Test-Path -LiteralPath $Apk) -or !$ApkSha256 -or (Get-FileHash -LiteralPath $Apk).Hash -ne $ApkSha256) {
        throw 'APK does not match the reviewed Android staging build'
    }
    & $Adb -s $serial install -r $Apk
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $Adb -s $serial shell am start -W -n "$app/com.iotfire.monitoring.MainActivity" | Select-String 'Status:'
$appPid = (& $Adb -s $serial shell pidof $app).Trim()
if ($appPid -notmatch '^\d+$') { throw 'Staging app not running' }
$forward = & $Adb -s $serial forward tcp:0 ('localabstract:webview_devtools_remote_'+$appPid)
if ($forward -notmatch '^\d+$') { throw 'Cannot reach the staging WebView' }
$env:ANTAM_DEVTOOLS_PORT = $forward
$env:ANTAM_BENCH_LOGIN = (Import-Clixml -LiteralPath (Join-Path $PrivateDirectory 'android-login.dpapi.xml')).GetNetworkCredential().Password
$env:ANTAM_ANDROID_MODE = $Mode
$env:ANTAM_ANDROID_SCREENSHOT = $Screenshot
$env:ANTAM_ANDROID_DEVICE = $DeviceCode
try {
    node (Join-Path $PSScriptRoot 'android-webview.mjs')
    $code = $LASTEXITCODE
} finally {
    & $Adb -s $serial forward --remove ('tcp:'+$forward) | Out-Null
}
exit $code
