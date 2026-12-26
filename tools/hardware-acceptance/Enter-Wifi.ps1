param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$dialog = [Windows.Forms.Form]::new()
$dialog.Text = 'An Tam - Wi-Fi cho ESP32 staging'
$dialog.StartPosition = 'CenterScreen'
$dialog.TopMost = $true
$dialog.AutoSize = $true
$dialog.AutoSizeMode = 'GrowAndShrink'
$layout = [Windows.Forms.TableLayoutPanel]::new()
$layout.AutoSize = $true
$layout.Padding = [Windows.Forms.Padding]::new(12)
$dialog.Controls.Add($layout)
$name = [Windows.Forms.TextBox]::new()
$secret = [Windows.Forms.TextBox]::new()
$name.Width = $secret.Width = 340
$secret.UseSystemPasswordChar = $true
foreach ($item in @(@('SSID 2.4 GHz ESP32 dang dung hoac se dung', $name), @('Mat khau Wi-Fi', $secret))) {
    $label = [Windows.Forms.Label]::new()
    $label.Text = $item[0]
    $label.AutoSize = $true
    $layout.Controls.Add($label)
    $layout.Controls.Add($item[1])
}
$submit = [Windows.Forms.Button]::new()
$submit.Text = 'Luu cuc bo'
$submit.AutoSize = $true
$layout.Controls.Add($submit)
$dialog.AcceptButton = $submit
$submit.Add_Click({
    $ssid = $name.Text
    $pass = $secret.Text
    if ([Text.Encoding]::UTF8.GetByteCount($ssid) -notin 1..32 -or
        ([Text.Encoding]::UTF8.GetByteCount($pass) -ne 0 -and [Text.Encoding]::UTF8.GetByteCount($pass) -notin 8..63)) {
        [void][Windows.Forms.MessageBox]::Show('SSID phai tu 1 den 32 byte. Mat khau WPA tu 8 den 63 byte. Chi de trong cho mang mo.')
        return
    }
    $value = [Security.SecureString]::new()
    foreach ($character in $pass.ToCharArray()) { $value.AppendChar($character) }
    $value.MakeReadOnly()
    [pscredential]::new($ssid,$value) | Export-Clixml -LiteralPath $Destination
    $secret.Clear()
    $dialog.Close()
})
[void]$dialog.ShowDialog()
