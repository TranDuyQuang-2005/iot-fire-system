param(
    [string]$Vault = 'E:\iot-fire-secrets\supabase',
    [string]$Toolchain = 'E:\iot-fire-secrets\supabase\pg17-portable\pgsql\bin',
    [string]$RestoreProtectedFile,
    [string]$ExpectedSha256,
    [string]$RehearseSqlFile,
    [switch]$ManagementLogin,
    [switch]$BackupReader
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$project = 'lmmqianbtgivdobqouwr'
$productionUser = "postgres.$project"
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
        $null = $stdout.GetAwaiter().GetResult()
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

if ($RehearseSqlFile -and !$RestoreProtectedFile) { throw 'REHEARSAL_REQUIRES_ISOLATED_RESTORE' }
if ($ManagementLogin -and $BackupReader) { throw 'SELECT_ONE_PRODUCTION_CREDENTIAL' }
if ($RestoreProtectedFile) {
    if ($ManagementLogin -or $BackupReader) { throw 'RESTORE_IS_LOCAL_ONLY' }
    $vaultPath = (Resolve-Path -LiteralPath $Vault).Path
    if ([IO.Path]::GetFileName($RestoreProtectedFile) -ne $RestoreProtectedFile -or
        $RestoreProtectedFile -notmatch '^an-tam-(public|fixture)-[0-9TZ]+\.dump\.dpapi$' -or
        $ExpectedSha256 -notmatch '^[a-f0-9]{64}$') { throw 'INVALID_RESTORE_INPUT' }
    $protectedPath = (Resolve-Path -LiteralPath (Join-Path $vaultPath $RestoreProtectedFile)).Path
    if ([IO.Path]::GetDirectoryName($protectedPath) -ne $vaultPath) { throw 'INVALID_RESTORE_PATH' }
    $raw = [Security.Cryptography.ProtectedData]::Unprotect(
        [IO.File]::ReadAllBytes($protectedPath), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
    $root = Join-Path $vaultPath ('restore-test-' + [guid]::NewGuid().ToString('N'))
    $data = Join-Path $root 'cluster'
    $keyFile = Join-Path $root 'init-password'
    $started = $false
    try {
        if (([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw))) -ne $ExpectedSha256) {
            throw 'RESTORE_SHA256_MISMATCH'
        }
        New-Item -ItemType Directory -Path $root | Out-Null
        $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        $permission = '*' + $sid + ':(OI)(CI)F'
        & icacls.exe $root /inheritance:r /grant:r $permission *> $null
        if ($LASTEXITCODE -ne 0) { throw 'CANNOT_RESTRICT_RESTORE_DIRECTORY' }
        $localPassword = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
        try {
            [IO.File]::WriteAllText($keyFile, $localPassword, [Text.Encoding]::ASCII)
            $null = Invoke-PgTool initdb @('-D',$data,'-U','restore_owner','--encoding=UTF8','--locale=C',
                '--auth-host=scram-sha-256','--auth-local=scram-sha-256',"--pwfile=$keyFile") -Stage 'local restore cluster'
        } finally {
            if (Test-Path -LiteralPath $keyFile -PathType Leaf) { Remove-Item -LiteralPath $keyFile -Force }
        }
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        $listener.Start()
        try { $port = $listener.LocalEndpoint.Port } finally { $listener.Stop() }
        $options = "-h 127.0.0.1 -p $port -c log_min_error_statement=panic -c log_statement=none"
        $startup = '-D "' + $data + '" -o "' + $options + '" -l "' + (Join-Path $root 'pg.log') + '" -w start'
        $launcher = @{
            FilePath = (Join-Path $Toolchain 'pg_ctl.exe')
            ArgumentList = $startup
            WindowStyle = 'Hidden'
            PassThru = $true
            RedirectStandardOutput = (Join-Path $root 'start.out')
            RedirectStandardError = (Join-Path $root 'start.err')
        }
        $starter = Start-Process @launcher
        if (!$starter.WaitForExit(20000) -or $starter.ExitCode -ne 0) { throw 'ISOLATED_POSTGRES_START_FAILED' }
        $started = $true
        $local = @{ PGPASSWORD=$localPassword; PGHOST='127.0.0.1'; PGPORT="$port"; PGUSER='restore_owner';
                    PGDATABASE='postgres'; PGSSLMODE='disable'; PGCONNECT_TIMEOUT='5' }
        $null = Invoke-PgTool createdb @('-w','antam_restore_check') $local -Stage 'isolated restore database'
        $null = Invoke-PgTool pg_restore @('-w','--clean','--if-exists','--single-transaction','--no-owner',
            '--no-privileges','-d','antam_restore_check') $local -InputBytes $raw -Stage 'isolated logical restore'
        $local.PGDATABASE = 'antam_restore_check'
        $read = "select count(*) from information_schema.tables where table_schema='public' and table_type='BASE TABLE'"
        $bytes = Invoke-PgTool psql @('-X','-w','-At','-v','ON_ERROR_STOP=1','-c',$read) $local -Stage 'restore catalogue'
        $tables = [int]([Text.Encoding]::UTF8.GetString($bytes).Trim())
        if ($tables -lt 8) { throw 'EXPECTED_RESTORED_TABLES_MISSING' }
        $rehearsalHash = $null
        if ($RehearseSqlFile) {
            $sql = [IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $RehearseSqlFile).Path)
            $null = Invoke-PgTool psql @('-X','-w','-q','-v','ON_ERROR_STOP=1','-f','-') $local -InputBytes $sql -Stage 'isolated migration rehearsal'
            $rehearsalHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($sql)).ToLowerInvariant()
        }
        [pscustomobject]@{Restored=$true;ApplicationTables=$tables;PlainSha256=$ExpectedSha256;
                          RehearsalSqlSha256=$rehearsalHash;
                          Scope='isolated loopback PostgreSQL, public application schema'} | ConvertTo-Json
    } finally {
        if ($started) {
            $local.PGDATABASE = 'postgres'
            try { $null = Invoke-PgTool dropdb @('-w','--if-exists','antam_restore_check') $local -Stage 'remove isolated test data' }
            catch { 'Isolated database cleanup needs review.' }
            finally {
                $local.PGPASSWORD = $null
                $null = Invoke-PgTool pg_ctl @('-D',$data,'-m','fast','-w','stop') -Stage 'stop isolated cluster'
            }
        }
        [Array]::Clear($raw, 0, $raw.Length)
    }
    return
}

$production = @{
    PGHOST = $pgEndpoint
    PGPORT = '5432'
    PGUSER = $productionUser
    PGDATABASE = 'postgres'
    PGSSLMODE = 'verify-full'
    PGSSLROOTCERT = $rootCert
    PGCONNECT_TIMEOUT = '12'
    PGAPPNAME = 'antam-production-backup'
}
$credential = $null
$role = $null
$token = $null
if ($ManagementLogin) {
    $credentialPath = Join-Path $Vault 'production-management.dpapi.xml'
    if (!(Test-Path -LiteralPath $credentialPath -PathType Leaf)) { throw 'MANAGEMENT_CREDENTIAL_PENDING' }
    $credential = Import-Clixml -LiteralPath $credentialPath
    if ($credential.UserName -ne "supabase-management.$project") { throw 'LOCAL_CREDENTIAL_WRONG_PROJECT' }
    $token = $credential.GetNetworkCredential().Password
    if ($token -notmatch '^sbp_[a-zA-Z0-9_-]+$') { throw 'INVALID_MANAGEMENT_CREDENTIAL' }
    try {
        $request = @{
            Uri = "https://api.supabase.com/v1/projects/$project/cli/login-role"
            Method = 'Post'
            Headers = @{ Authorization = "Bearer $token" }
            ContentType = 'application/json'
            Body = '{"read_only":true}'
            SkipHttpErrorCheck = $true
            TimeoutSec = 15
        }
        $response = Invoke-WebRequest @request
        if ($response.StatusCode -ne 201) { throw "MANAGEMENT_LOGIN_HTTP_$($response.StatusCode)" }
        $role = $response.Content | ConvertFrom-Json
    } catch {
        if ($_.Exception.Message -match '^MANAGEMENT_LOGIN_HTTP_\d{3}$') { throw $_.Exception.Message }
        throw 'MANAGEMENT_LOGIN_CONNECTION_FAILED'
    } finally {
        $token = $null
        $request = $null
        $response = $null
    }
    if ($role.role -notmatch '^cli_login_supabase_read_only_user$' -or !$role.password -or $role.ttl_seconds -le 0) {
        throw 'UNEXPECTED_MANAGEMENT_LOGIN_ROLE'
    }
    $production.PGUSER = "$($role.role).$project"
    $production.PGPASSWORD = $role.password
    $role = $null
} else {
    if ($BackupReader) {
        $credentialPath = Join-Path $Vault 'production-backup-reader.dpapi.xml'
        $production.PGUSER = "antam_rollout_backup.$project"
    } else {
        $credentialPath = Join-Path $Vault 'production-postgres.dpapi.xml'
    }
    if (!(Test-Path -LiteralPath $credentialPath -PathType Leaf)) { throw 'LOCAL_CREDENTIAL_PENDING' }
    $credential = Import-Clixml -LiteralPath $credentialPath
    if ($credential.UserName -ne $production.PGUSER) { throw 'LOCAL_CREDENTIAL_WRONG_PROJECT' }
    $production.PGPASSWORD = $credential.GetNetworkCredential().Password
}

$catalog = @'
select jsonb_build_object(
  'version', current_setting('server_version'),
  'database', current_database(),
  'effective_role', current_user,
  'read_only', current_setting('transaction_read_only') = 'on',
  'baseline', to_regclass('public."SensorReadings"') is not null,
  'history', to_regclass('public."__EFMigrationsHistory"') is not null
);
'@
$checkArgs = @('-X','-w','-q','-At','-v','ON_ERROR_STOP=1')
$dumpArgs = @('-w','-Fc','--schema=public','--lock-wait-timeout=5000')
if ($ManagementLogin) {
    $checkArgs += @('-c','SET ROLE supabase_read_only_user','-c','SET default_transaction_read_only = on')
    $dumpArgs += '--role=supabase_read_only_user'
}
$checkArgs += @('-c',$catalog)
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
    if ($ManagementLogin -and ($identity.effective_role -ne 'supabase_read_only_user' -or !$identity.read_only)) {
        throw 'MANAGEMENT_READ_ONLY_NOT_VERIFIED'
    }
    if ($BackupReader -and ($identity.effective_role -ne 'antam_rollout_backup' -or !$identity.read_only)) {
        throw 'BACKUP_READER_NOT_VERIFIED'
    }
    'Connected to the expected production schema using TLS verify-full.'
    $raw = Invoke-PgTool pg_dump $dumpArgs $production -Stage 'public schema dump'
} finally {
    $production.PGPASSWORD = $null
    if ($null -ne $credential) { $credential.Password.Dispose() }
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
        Authentication = if ($ManagementLogin -or $BackupReader) { 'Supabase temporary read-only role' } else { 'PostgreSQL session pooler credential' }
        Bytes = $raw.Length
        PlainSha256 = $plainHash.ToLowerInvariant()
        ProtectedSha256 = (Get-FileHash -LiteralPath $backupPath).Hash.ToLowerInvariant()
        TableOfContentsVerified = $true
    } | ConvertTo-Json
} finally {
    [Array]::Clear($raw,0,$raw.Length)
    if ($null -ne (Get-Variable verified -ErrorAction SilentlyContinue)) { [Array]::Clear($verified,0,$verified.Length) }
}
