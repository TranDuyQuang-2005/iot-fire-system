param(
    [string]$Vault = 'E:\iot-fire-secrets\supabase',
    [string]$Toolchain = 'E:\iot-fire-secrets\supabase\pg17-portable\pgsql\bin'
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$credentialPath = Join-Path $Vault 'production-postgres.dpapi.xml'
if (!(Test-Path -LiteralPath $credentialPath -PathType Leaf)) { throw 'LOCAL_CREDENTIAL_PENDING' }
$credential = Import-Clixml -LiteralPath $credentialPath
$project = 'lmmqianbtgivdobqouwr'
$productionUser = "postgres.$project"
if ($credential.UserName -ne $productionUser) { throw 'LOCAL_CREDENTIAL_WRONG_PROJECT' }
$rootCert = Join-Path $Vault 'prod-ca.crt'
$backupId = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$backupPath = Join-Path $Vault "an-tam-public-$backupId.dump.dpapi"
$pgEndpoint = 'aws-1-ap-southeast-1.pooler.supabase.com'

function Invoke-PgTool {
    param(
        [Parameter(Mandatory)][string]$Name,
        [string[]]$Options,
        [hashtable]$Variables = @{},
        [byte[]]$InputBytes,
        [string]$Stage
    )
    $start = [Diagnostics.ProcessStartInfo]::new((Join-Path $Toolchain ($Name + '.exe')))
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.RedirectStandardInput = $null -ne $InputBytes
    foreach ($option in $Options) { $start.ArgumentList.Add($option) }
    foreach ($key in @($start.Environment.Keys | Where-Object { $_ -match '^PG' })) {
        $null = $start.Environment.Remove($key)
    }
    foreach ($key in $Variables.Keys) { $start.Environment[$key] = $Variables[$key] }
    $process = [Diagnostics.Process]::Start($start)
    $buffer = [IO.MemoryStream]::new()
    try {
        $stdout = $process.StandardOutput.BaseStream.CopyToAsync($buffer)
        $stderr = $process.StandardError.ReadToEndAsync()
        if ($null -ne $InputBytes) {
            try { $process.StandardInput.BaseStream.Write($InputBytes, 0, $InputBytes.Length) }
            catch [IO.IOException] { }
            finally { $process.StandardInput.Close() }
        }
        if (!$process.WaitForExit(240000)) {
            $process.Kill($true)
            throw "PostgreSQL step timed out: $Stage"
        }
        $stdout.GetAwaiter().GetResult()
        $diagnostic = $stderr.GetAwaiter().GetResult()
        if ($process.ExitCode -ne 0) {
            $category = switch -Regex ($diagnostic) {
                'password authentication failed|28P01' { 'authentication'; break }
                'certificate verify failed|root certificate|certificate.*match' { 'TLS verification'; break }
                'permission denied|must be.*owner' { 'database permission'; break }
                'could not connect|connection.*timed out|no such host' { 'connection'; break }
                default { 'process error' }
            }
            throw "PostgreSQL step failed: $Stage ($category)"
        }
        return ,$buffer.ToArray()
    } finally {
        $process.Dispose()
        $buffer.Dispose()
    }
}

$production = @{
    PGPASSWORD = $credential.GetNetworkCredential().Password
    PGHOST = $pgEndpoint
    PGPORT = '5432'
    PGUSER = $productionUser
    PGDATABASE = 'postgres'
    PGSSLMODE = 'verify-full'
    PGSSLROOTCERT = $rootCert
    PGCONNECT_TIMEOUT = '12'
    PGAPPNAME = 'antam-production-backup'
}

$catalog = @'
select jsonb_build_object(
  'version', current_setting('server_version'),
  'database', current_database(),
  'baseline', to_regclass('public."SensorReadings"') is not null,
  'history', to_regclass('public."__EFMigrationsHistory"') is not null
);
'@
$checkArgs = @('-X','-w','-At','-v','ON_ERROR_STOP=1','-c',$catalog)
try {
    try { $catalogBytes = Invoke-PgTool psql $checkArgs $production -Stage 'production identity' }
    catch {
        if ($_.Exception.Message -notmatch '\(TLS verification\)') { throw }
        $production.PGSSLROOTCERT = 'system'
        $catalogBytes = Invoke-PgTool psql $checkArgs $production -Stage 'production identity with system trust'
    }
    $identity = [Text.Encoding]::UTF8.GetString($catalogBytes) | ConvertFrom-Json
    if (!$identity.baseline -or !$identity.history -or $identity.database -ne 'postgres' -or
        $identity.version -notmatch '^17\.') { throw 'PRODUCTION_IDENTITY_NOT_VERIFIED' }
    'Connected to the expected production schema using TLS verify-full.'
    $raw = Invoke-PgTool pg_dump @('-w','-Fc','--schema=public','--lock-wait-timeout=5000') $production -Stage 'public schema dump'
} finally {
    $production.PGPASSWORD = $null
    $credential = $null
}
if ($raw.Length -lt 512 -or [Text.Encoding]::ASCII.GetString($raw,0,5) -ne 'PGDMP') { throw 'INVALID_LOGICAL_BACKUP' }
$plainHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw))
try {
    $protected = [Security.Cryptography.ProtectedData]::Protect($raw, $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
    $stream = [IO.File]::Open($backupPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write)
    try { $stream.Write($protected); $stream.Flush($true) } finally { $stream.Dispose() }
    $verified = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($backupPath), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
    if ($plainHash -ne [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($verified))) {
        throw 'BACKUP_DPAPI_ROUNDTRIP_FAILED'
    }
    $listing = Invoke-PgTool pg_restore @('--list') -InputBytes $verified -Stage 'backup table of contents'
    $entries = [Text.Encoding]::UTF8.GetString($listing)
    foreach ($table in @('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs','__EFMigrationsHistory')) {
        if ($entries -notmatch ('(?m)TABLE DATA public ' + [regex]::Escape($table) + ' ')) { throw 'EXPECTED_APPLICATION_TABLE_MISSING' }
    }
    [pscustomobject]@{
        ServerVersion = $identity.version
        Backup = (Split-Path -Leaf $backupPath)
        Scope = 'public schema, definitions, privileges and rows'
        Bytes = $raw.Length
        PlainSha256 = $plainHash.ToLowerInvariant()
        ProtectedSha256 = (Get-FileHash -LiteralPath $backupPath).Hash.ToLowerInvariant()
        TableOfContentsVerified = $true
    } | ConvertTo-Json
} finally {
    [Array]::Clear($raw,0,$raw.Length)
    if ($null -ne (Get-Variable verified -ErrorAction SilentlyContinue)) { [Array]::Clear($verified,0,$verified.Length) }
}
