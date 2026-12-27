param(
    [string]$PortName = 'COM7',
    [Parameter(Mandatory)][string]$Ssid,
    [switch]$Temporary
)

$ErrorActionPreference = 'Stop'
if ($PortName -notmatch '^COM[1-9][0-9]*$') { throw 'Specify the exact ESP32 USB serial port' }
if ([Text.Encoding]::UTF8.GetByteCount($Ssid) -notin (1..32)) { throw 'SSID must be 1 to 32 UTF-8 bytes' }
$secret = Read-Host 'Wi-Fi password (leave blank for an open network)' -AsSecureString
$serial = New-Object IO.Ports.SerialPort($PortName, 115200)
$serial.DtrEnable = $false
$serial.RtsEnable = $false
$serial.Encoding = [Text.Encoding]::UTF8
$serial.ReadTimeout = 400
$serial.WriteTimeout = 1000
$serial.NewLine = "`n"

function Read-SetupResponse([int]$TimeoutMs) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.ElapsedMilliseconds -lt $TimeoutMs) {
        try { $line = $serial.ReadLine().TrimEnd("`r") }
        catch [TimeoutException] { continue }
        if ($line -match '^\[WIFI_SETUP\] (opened|unavailable|busy|closed)$') { return $Matches[1] }
        if ($line -match '^\[WIFI_SETUP\] (\{.*\})$') { return ($Matches[1] | ConvertFrom-Json) }
    }
    throw 'Timed out waiting for ESP32 setup status'
}

try {
    $serial.Open()
    $serial.DiscardInBuffer()
    $serial.WriteLine('WIFI USB')
    if ((Read-SetupResponse 2500) -ne 'opened') { throw 'ESP32 setup is unavailable in its current state' }
    $network = [Management.Automation.PSCredential]::new('wifi', $secret)
    $command = @{ op='connect'; ssid=$Ssid; password=$network.GetNetworkCredential().Password; remember=(!$Temporary.IsPresent) }
    try { $serial.WriteLine('WIFI JSON ' + ($command | ConvertTo-Json -Compress)) }
    finally { $command.password = $null; $network = $null }
    $ack = Read-SetupResponse 2500
    if ($ack.phase -ne 'accepted') { throw 'ESP32 declined the network request' }
    for ($poll = 0; $poll -lt 27; $poll++) {
        Start-Sleep -Milliseconds 700
        $serial.WriteLine('WIFI JSON {"op":"state"}')
        $state = Read-SetupResponse 2500
        if ($state.phase -in 'connected','temporary','failed','storage','full') {
            [pscustomobject]@{ Wifi=$state.wifi; Mqtt=$state.mqtt; Phase=$state.phase }
            if ($state.phase -notin 'connected','temporary') { exit 2 }
            return
        }
    }
    throw 'ESP32 did not complete the connection trial'
} finally {
    if ($serial.IsOpen) {
        try { $serial.WriteLine('WIFI STOP') } catch [IO.IOException] { }
    }
    $serial.Dispose()
    $secret.Dispose()
}
