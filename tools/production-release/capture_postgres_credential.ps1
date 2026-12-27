$ErrorActionPreference = 'Stop'
$vault = 'E:\iot-fire-secrets\supabase'
$result = Join-Path $vault 'production-postgres.dpapi.xml'
$pending = Join-Path $vault 'production-postgres.dpapi.pending'
$username = 'postgres.lmmqianbtgivdobqouwr'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$form = New-Object System.Windows.Forms.Form
$form.Text = 'An Tam | Supabase Iots'
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MinimizeBox = $false
$form.MaximizeBox = $false
$form.TopMost = $true
$form.ClientSize = New-Object System.Drawing.Size(420, 137)
$label = New-Object System.Windows.Forms.Label
$label.Text = 'Nhap mat khau PostgreSQL moi cua du an Iots'
$label.SetBounds(18, 15, 380, 22)
$password = New-Object System.Windows.Forms.TextBox
$password.UseSystemPasswordChar = $true
$password.SetBounds(18, 44, 384, 25)
$save = New-Object System.Windows.Forms.Button
$save.Text = 'Luu cuc bo'
$save.SetBounds(210, 87, 90, 30)
$save.DialogResult = [Windows.Forms.DialogResult]::OK
$cancel = New-Object System.Windows.Forms.Button
$cancel.Text = 'Huy'
$cancel.SetBounds(310, 87, 90, 30)
$cancel.DialogResult = [Windows.Forms.DialogResult]::Cancel
$form.Controls.AddRange(@($label, $password, $save, $cancel))
$form.AcceptButton = $save
$form.CancelButton = $cancel
$form.ActiveControl = $password
try {
    if ($form.ShowDialog() -ne [Windows.Forms.DialogResult]::OK -or !$password.TextLength) { exit 2 }
    $secure = New-Object Security.SecureString
    foreach ($letter in $password.Text.ToCharArray()) { $secure.AppendChar($letter) }
    $password.Clear()
    $secure.MakeReadOnly()
    $credential = New-Object Management.Automation.PSCredential($username, $secure)
    Export-Clixml -InputObject $credential -LiteralPath $pending
    if (Test-Path -LiteralPath $result) { [IO.File]::Replace($pending, $result, [NullString]::Value) }
    else { [IO.File]::Move($pending, $result) }
} finally {
    $form.Dispose()
    if ($null -ne $secure) { $secure.Dispose() }
}
