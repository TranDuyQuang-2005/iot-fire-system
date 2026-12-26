param([Parameter(Mandatory)][string]$PrivateDirectory,
      [Parameter(Mandatory)][string]$TestDependencies,
      [string]$StopFile = 'STOP',
      [ValidateRange(-300,300)][int]$ClockOffsetSeconds = 0,
      [switch]$Hybrid)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $PrivateDirectory).Path
$account = Join-Path $root 'android-login.dpapi.xml'
if (!(Test-Path -LiteralPath $account)) {
    $bytes = [byte[]]::new(24)
    [Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    $password = [Convert]::ToHexString($bytes).ToLowerInvariant() | ConvertTo-SecureString -AsPlainText -Force
    [pscredential]::new('antam-bench',$password) | Export-Clixml -LiteralPath $account
}
$env:ANTAM_BENCH_LOGIN = (Import-Clixml -LiteralPath $account).GetNetworkCredential().Password
$env:ANTAM_DEVICE_PASSWORD = (Import-Clixml -LiteralPath (Join-Path $root 'esp-mqtt.dpapi.xml')).GetNetworkCredential().Password
$env:ANTAM_BENCH_STOP_NAME = $StopFile
$env:ANTAM_BENCH_HYBRID = if($Hybrid){'true'}else{'false'}
$env:ANTAM_BENCH_CLOCK_OFFSET_SECONDS = "$ClockOffsetSeconds"
$env:ANTAM_BENCH_PRIVATE = $root
$env:ANTAM_TEST_DEPS = (Resolve-Path -LiteralPath $TestDependencies).Path
node (Join-Path $PSScriptRoot 'bench.mjs')
exit $LASTEXITCODE
