param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
$Host.UI.RawUI.WindowTitle = 'An Tam - Wi-Fi ESP32 staging'
try {
    Write-Host 'Enter the existing or intended 2.4 GHz Wi-Fi for the ESP32 only.'
    Write-Host 'The password is masked and saved under your Windows account.'
    do { $ssid = Read-Host 'SSID' } until ([Text.Encoding]::UTF8.GetByteCount($ssid) -in 1..32)
    do {
        $password = Read-Host 'Wi-Fi password (hidden)' -AsSecureString
    } until ($password.Length -eq 0 -or $password.Length -in 8..63)
    if ($password.Length -eq 0 -and (Read-Host 'For an open network type OPEN; otherwise close this console') -ne 'OPEN') { return }
    [pscredential]::new($ssid,$password) | Export-Clixml -LiteralPath $Destination
    Write-Host 'Saved locally. You can close this console.'
} finally {
    [void](Read-Host 'Enter to close')
}
