using IotFire.Api.Data;
using IotFire.Api.Models;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using System.Data.Common;
using System.Text.RegularExpressions;

const string ProductionProjectRef = "lmmqianbtgivdobqouwr";

var sqlServerConnection = Environment.GetEnvironmentVariable("SOURCE_SQLSERVER_CONNECTION");
var supabaseConnection = Environment.GetEnvironmentVariable("DESTINATION_SUPABASE_CONNECTION");
var postgresConnection = supabaseConnection
    ?? Environment.GetEnvironmentVariable("DESTINATION_POSTGRES_CONNECTION");
var verifyOnly = args.Contains("--verify-only", StringComparer.OrdinalIgnoreCase);
var reportOnly = args.Contains("--report-only", StringComparer.OrdinalIgnoreCase);
var grantServiceRole = args.Contains("--grant-service-role", StringComparer.OrdinalIgnoreCase);
if (string.IsNullOrWhiteSpace(postgresConnection) || (!verifyOnly && !grantServiceRole && string.IsNullOrWhiteSpace(sqlServerConnection)))
{
    Console.Error.WriteLine("Set SOURCE_SQLSERVER_CONNECTION and DESTINATION_SUPABASE_CONNECTION. No data was changed.");
    return 2;
}

if (supabaseConnection is not null)
{
    NpgsqlConnectionStringBuilder destinationBuilder;
    try
    {
        destinationBuilder = ParsePostgresConnection(supabaseConnection);
    }
    catch (Exception ex) when (ex is ArgumentException or FormatException or UriFormatException)
    {
        Console.Error.WriteLine("DESTINATION_SUPABASE_CONNECTION is not a valid PostgreSQL URI or Npgsql connection string.");
        return 2;
    }

    var rootCertificate = Environment.GetEnvironmentVariable("SUPABASE_ROOT_CERT");
    if (!string.IsNullOrWhiteSpace(rootCertificate))
    {
        destinationBuilder.RootCertificate = rootCertificate;
        destinationBuilder.SslMode = SslMode.VerifyFull;
    }

    if (destinationBuilder.SslMode != SslMode.VerifyFull ||
        string.IsNullOrWhiteSpace(destinationBuilder.RootCertificate) ||
        !File.Exists(destinationBuilder.RootCertificate))
    {
        Console.Error.WriteLine("Supabase migration requires SSL Mode=VerifyFull and an existing Root Certificate file.");
        return 2;
    }

    if (destinationBuilder.Port != 5432 ||
        string.IsNullOrWhiteSpace(destinationBuilder.Host) ||
        !destinationBuilder.Host.EndsWith(".pooler.supabase.com", StringComparison.OrdinalIgnoreCase))
    {
        Console.Error.WriteLine("Supabase migration requires the Shared Session Pooler on port 5432.");
        return 2;
    }

    var expectedUsername = $"postgres.{ProductionProjectRef}";
    if (!string.Equals(destinationBuilder.Username, expectedUsername, StringComparison.Ordinal))
    {
        Console.Error.WriteLine($"Destination project mismatch. Expected production project ref {ProductionProjectRef}; no data was changed.");
        return 2;
    }

    postgresConnection = destinationBuilder.ConnectionString;
    Console.WriteLine($"Destination: project={ProductionProjectRef}; mode=Shared Session Pooler; port=5432; SSL=VerifyFull");
}

if (verifyOnly)
{
    try
    {
        await using var verifyConnection = new NpgsqlConnection(postgresConnection);
        await verifyConnection.OpenAsync();
        await using var verifyCommand = new NpgsqlCommand("SELECT current_database(), current_user, now()", verifyConnection);
        await using var verifyReader = await verifyCommand.ExecuteReaderAsync();
        await verifyReader.ReadAsync();
        if (!string.Equals(verifyReader.GetString(0), "postgres", StringComparison.Ordinal))
            throw new InvalidOperationException("Connected to an unexpected database.");
        Console.WriteLine($"VERIFYFULL PASS; database=postgres; current_user={verifyReader.GetString(1)}; server_now={verifyReader.GetDateTime(2):O}");
        return 0;
    }
    catch (Exception ex)
    {
        var sqlState = ex is PostgresException postgresException
            ? $"; SQLSTATE={postgresException.SqlState}"
            : string.Empty;
        var serverReason = ex is PostgresException serverException
            ? $"; server_reason={SanitizeError(serverException.MessageText)}"
            : string.Empty;
        Console.Error.WriteLine($"VERIFYFULL FAIL ({ex.GetType().Name}{sqlState}{serverReason}); no data was changed.");
        return 5;
    }
}

if (grantServiceRole)
{
    const string grantSql = """
        GRANT USAGE ON SCHEMA public TO service_role;
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
            public."Users", public."Devices", public."SensorReadings", public."Events",
            public."Alerts", public."Commands", public."UserPushTokens", public."AuditLogs"
        TO service_role;
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;
        """;
    try
    {
        await using var connection = new NpgsqlConnection(postgresConnection);
        await connection.OpenAsync();
        await using var grantTransaction = await connection.BeginTransactionAsync();
        await using (var command = new NpgsqlCommand(grantSql, connection, grantTransaction))
            await command.ExecuteNonQueryAsync();
        await grantTransaction.CommitAsync();

        const string verifyGrantSql = """
            SELECT COUNT(*)
            FROM information_schema.role_table_grants
            WHERE grantee = 'service_role'
              AND table_schema = 'public'
              AND table_name IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')
              AND privilege_type IN ('SELECT','INSERT','UPDATE','DELETE');
            """;
        await using var verifyGrantCommand = new NpgsqlCommand(verifyGrantSql, connection);
        var privilegeCount = Convert.ToInt32(await verifyGrantCommand.ExecuteScalarAsync());
        if (privilegeCount != 32)
            throw new InvalidOperationException($"Expected 32 service_role table privileges, found {privilegeCount}.");
        Console.WriteLine("SERVICE_ROLE GRANTS PASS; application_tables=8; table_privileges=32; sequence_usage=granted");
        return 0;
    }
    catch (Exception ex)
    {
        var sqlState = ex is PostgresException postgresException ? $"; SQLSTATE={postgresException.SqlState}" : string.Empty;
        Console.Error.WriteLine($"SERVICE_ROLE GRANTS FAIL ({ex.GetType().Name}{sqlState}); no schema or data was deleted.");
        return 5;
    }
}

await using var source = new AppDbContext(new DbContextOptionsBuilder<AppDbContext>()
    .UseSqlServer(sqlServerConnection).Options);
await using var destination = new PostgresAppDbContext(new DbContextOptionsBuilder<PostgresAppDbContext>()
    .UseNpgsql(postgresConnection).Options);

try
{
    await source.Database.OpenConnectionAsync();
    await source.Database.CloseConnectionAsync();
}
catch (Exception ex)
{
    var sqlError = ex is Microsoft.Data.SqlClient.SqlException sqlException
        ? $"; SQL_ERROR={sqlException.Number}"
        : string.Empty;
    Console.Error.WriteLine($"Source SQL Server connection failed ({ex.GetType().Name}{sqlError}); no production data was changed.");
    return 5;
}
if (!await destination.Database.CanConnectAsync())
    throw new InvalidOperationException("Cannot connect to the destination PostgreSQL database.");

if (reportOnly)
{
    var sourceReportCounts = await CountAllAsync(source);
    var destinationReportCounts = await CountAllAsync(destination);
    PrintCounts(sourceReportCounts, destinationReportCounts);
    var countsPass = sourceReportCounts.All(x => destinationReportCounts[x.Key] == x.Value);
    var schemaPass = await PrintSchemaAndMigrationReportAsync(postgresConnection);
    var orphanReportCount = await PrintOrphanChecksAsync(postgresConnection);
    var sequenceReportErrors = await PrintSequenceChecksAsync(postgresConnection);
    var timestampsPass = await PrintTimestampChecksAsync(source, destination);
    var smokePass = await PrintSmokeQueriesAsync(postgresConnection);
    await PrintSizeReportAsync(postgresConnection);
    return countsPass && schemaPass && orphanReportCount == 0 && sequenceReportErrors == 0 && timestampsPass && smokePass ? 0 : 4;
}

await destination.Database.MigrateAsync();
var destinationRows = await CountAllAsync(destination);
if (destinationRows.Values.Any(count => count != 0))
{
    Console.Error.WriteLine("Destination contains application data; migration aborted to prevent duplicate or overwritten rows.");
    PrintCounts(await CountAllAsync(source), destinationRows);
    return 3;
}

await using var transaction = await destination.Database.BeginTransactionAsync();
try
{
    destination.Users.AddRange(source.Users.AsNoTracking().AsEnumerable().Select(x => new User
    {
        Id = x.Id, Username = x.Username, PasswordHash = x.PasswordHash, Role = x.Role, CreatedAt = Utc(x.CreatedAt)
    }).ToList());
    await destination.SaveChangesAsync();

    destination.Devices.AddRange(source.Devices.AsNoTracking().AsEnumerable().Select(x => new Device
    {
        Id = x.Id, DeviceCode = x.DeviceCode, Name = x.Name, Status = x.Status,
        CurrentState = x.CurrentState, CurrentMode = x.CurrentMode, LastSeen = UtcNullable(x.LastSeen),
        CreatedAt = Utc(x.CreatedAt), UpdatedAt = Utc(x.UpdatedAt)
    }).ToList());
    await destination.SaveChangesAsync();

    destination.SensorReadings.AddRange(source.SensorReadings.AsNoTracking().AsEnumerable().Select(x => new SensorReading
    {
        Id = x.Id, DeviceId = x.DeviceId, Temperature = x.Temperature, Humidity = x.Humidity,
        TemperatureRate = x.TemperatureRate, SmokeRaw = x.SmokeRaw, SmokeLevel = x.SmokeLevel,
        FlameDetected = x.FlameDetected, FlameConfirmed = x.FlameConfirmed, SystemState = x.SystemState,
        Mode = x.Mode, FanOn = x.FanOn, PumpOn = x.PumpOn, BuzzerOn = x.BuzzerOn, DhtOk = x.DhtOk,
        WifiRssi = x.WifiRssi, UptimeMs = x.UptimeMs, ReceivedAt = Utc(x.ReceivedAt)
    }).ToList());
    destination.Events.AddRange(source.Events.AsNoTracking().AsEnumerable().Select(x => new EventRecord
    {
        Id = x.Id, DeviceId = x.DeviceId, EventType = x.EventType, Severity = x.Severity,
        State = x.State, Message = x.Message, CreatedAt = Utc(x.CreatedAt)
    }).ToList());
    destination.Alerts.AddRange(source.Alerts.AsNoTracking().AsEnumerable().Select(x => new Alert
    {
        Id = x.Id, DeviceId = x.DeviceId, Type = x.Type, Severity = x.Severity, Message = x.Message,
        IsAcknowledged = x.IsAcknowledged, CreatedAt = Utc(x.CreatedAt),
        AcknowledgedAt = UtcNullable(x.AcknowledgedAt), AcknowledgedBy = x.AcknowledgedBy
    }).ToList());
    destination.Commands.AddRange(source.Commands.AsNoTracking().AsEnumerable().Select(x => new CommandRecord
    {
        Id = x.Id, CommandId = x.CommandId, DeviceId = x.DeviceId, CommandType = x.CommandType,
        Status = x.Status, Reason = x.Reason, RequestedBy = x.RequestedBy,
        RequestedAt = Utc(x.RequestedAt), ExecutedAt = UtcNullable(x.ExecutedAt)
    }).ToList());
    await destination.SaveChangesAsync();

    destination.UserPushTokens.AddRange(source.UserPushTokens.AsNoTracking().AsEnumerable().Select(x => new UserPushToken
    {
        Id = x.Id, UserId = x.UserId, Token = x.Token, Platform = x.Platform, DeviceName = x.DeviceName,
        IsActive = x.IsActive, CreatedAt = Utc(x.CreatedAt), UpdatedAt = Utc(x.UpdatedAt), LastSeenAt = Utc(x.LastSeenAt)
    }).ToList());
    destination.AuditLogs.AddRange(source.AuditLogs.AsNoTracking().AsEnumerable().Select(x => new AuditLog
    {
        Id = x.Id, Actor = x.Actor, Action = x.Action, Detail = x.Detail, CreatedAt = Utc(x.CreatedAt)
    }).ToList());
    await destination.SaveChangesAsync();

    await ResetSequencesAsync(destination);
    await destination.Database.ExecuteSqlRawAsync("SET CONSTRAINTS ALL IMMEDIATE");
    await transaction.CommitAsync();
}
catch
{
    await transaction.RollbackAsync();
    throw;
}

destination.ChangeTracker.Clear();
var sourceCounts = await CountAllAsync(source);
var destinationCounts = await CountAllAsync(destination);
PrintCounts(sourceCounts, destinationCounts);

var orphanCount = await PrintOrphanChecksAsync(postgresConnection);
Console.WriteLine($"Foreign key integrity: {(orphanCount == 0 ? "PASS" : "FAIL")} ({orphanCount} orphan rows)");
var sequenceErrors = await PrintSequenceChecksAsync(postgresConnection);
Console.WriteLine($"PostgreSQL sequences: {(sequenceErrors == 0 ? "PASS" : "FAIL")} ({sequenceErrors} invalid sequence(s))");
return sourceCounts.All(x => destinationCounts[x.Key] == x.Value) && orphanCount == 0 && sequenceErrors == 0 ? 0 : 4;

static async Task<Dictionary<string, long>> CountAllAsync(AppDbContext db) => new()
{
    ["Users"] = await db.Users.LongCountAsync(),
    ["Devices"] = await db.Devices.LongCountAsync(),
    ["SensorReadings"] = await db.SensorReadings.LongCountAsync(),
    ["Events"] = await db.Events.LongCountAsync(),
    ["Alerts"] = await db.Alerts.LongCountAsync(),
    ["Commands"] = await db.Commands.LongCountAsync(),
    ["UserPushTokens"] = await db.UserPushTokens.LongCountAsync(),
    ["AuditLogs"] = await db.AuditLogs.LongCountAsync()
};

static void PrintCounts(IReadOnlyDictionary<string, long> source, IReadOnlyDictionary<string, long> destination)
{
    Console.WriteLine("Table\tSQL Server rows\tSupabase rows\tResult");
    foreach (var (table, sourceCount) in source)
    {
        var destinationCount = destination[table];
        Console.WriteLine($"{table}\t{sourceCount}\t{destinationCount}\t{(sourceCount == destinationCount ? "PASS" : "FAIL")}");
    }
}

static async Task ResetSequencesAsync(PostgresAppDbContext destination)
{
    var tables = new[] { "Users", "Devices", "SensorReadings", "Events", "Alerts", "Commands", "UserPushTokens", "AuditLogs" };
    foreach (var table in tables)
    {
        var sql = $"SELECT setval(pg_get_serial_sequence('\"{table}\"', 'Id'), GREATEST(COALESCE(MAX(\"Id\"), 1), 1), EXISTS(SELECT 1 FROM \"{table}\")) FROM \"{table}\";";
        await destination.Database.ExecuteSqlRawAsync(sql);
    }
}

static async Task<long> PrintOrphanChecksAsync(string connectionString)
{
    var checks = new (string Relationship, string Sql)[]
    {
        ("SensorReadings.DeviceId -> Devices.Id", "SELECT COUNT(*) FROM \"SensorReadings\" x LEFT JOIN \"Devices\" p ON p.\"Id\" = x.\"DeviceId\" WHERE p.\"Id\" IS NULL"),
        ("Events.DeviceId -> Devices.Id", "SELECT COUNT(*) FROM \"Events\" x LEFT JOIN \"Devices\" p ON p.\"Id\" = x.\"DeviceId\" WHERE p.\"Id\" IS NULL"),
        ("Alerts.DeviceId -> Devices.Id", "SELECT COUNT(*) FROM \"Alerts\" x LEFT JOIN \"Devices\" p ON p.\"Id\" = x.\"DeviceId\" WHERE p.\"Id\" IS NULL"),
        ("Commands.DeviceId -> Devices.Id", "SELECT COUNT(*) FROM \"Commands\" x LEFT JOIN \"Devices\" p ON p.\"Id\" = x.\"DeviceId\" WHERE p.\"Id\" IS NULL"),
        ("UserPushTokens.UserId -> Users.Id", "SELECT COUNT(*) FROM \"UserPushTokens\" x LEFT JOIN \"Users\" p ON p.\"Id\" = x.\"UserId\" WHERE p.\"Id\" IS NULL")
    };

    await using var connection = new NpgsqlConnection(connectionString);
    await connection.OpenAsync();
    long total = 0;
    Console.WriteLine("Foreign key\tOrphan rows\tResult");
    foreach (var (relationship, sql) in checks)
    {
        await using var command = new NpgsqlCommand(sql, connection);
        var count = Convert.ToInt64(await command.ExecuteScalarAsync());
        total += count;
        Console.WriteLine($"{relationship}\t{count}\t{(count == 0 ? "PASS" : "FAIL")}");
    }
    return total;
}

static async Task<int> PrintSequenceChecksAsync(string connectionString)
{
    var tables = new[] { "Users", "Devices", "SensorReadings", "Events", "Alerts", "Commands", "UserPushTokens", "AuditLogs" };
    var errors = 0;
    await using var connection = new NpgsqlConnection(connectionString);
    await connection.OpenAsync();
    Console.WriteLine("Table\tMax ID\tSequence current\tNext expected\tResult");
    foreach (var table in tables)
    {
        var sql = $"SELECT COALESCE((SELECT MAX(\"Id\") FROM \"{table}\"), 0), last_value, is_called FROM \"{table}_Id_seq\";";
        await using var command = new NpgsqlCommand(sql, connection);
        await using var reader = await command.ExecuteReaderAsync();
        await reader.ReadAsync();
        var maxId = Convert.ToInt64(reader.GetValue(0));
        var current = Convert.ToInt64(reader.GetValue(1));
        var isCalled = reader.GetBoolean(2);
        var next = isCalled ? checked(current + 1) : current;
        var pass = next > maxId;
        if (!pass) errors++;
        Console.WriteLine($"{table}\t{maxId}\t{current}\t{next}\t{(pass ? "PASS" : "FAIL")}");
    }
    return errors;
}

static DateTime Utc(DateTime value) => value.Kind switch
{
    DateTimeKind.Utc => value,
    DateTimeKind.Local => value.ToUniversalTime(),
    _ => DateTime.SpecifyKind(value, DateTimeKind.Utc)
};

static DateTime? UtcNullable(DateTime? value) => value.HasValue ? Utc(value.Value) : null;

static async Task<bool> PrintSchemaAndMigrationReportAsync(string connectionString)
{
    const string sql = """
        SELECT
          (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS tables,
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE table_schema = 'public' AND constraint_type = 'PRIMARY KEY' AND table_name IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS primary_keys,
          (SELECT COUNT(*) FROM information_schema.table_constraints WHERE table_schema = 'public' AND constraint_type = 'FOREIGN KEY' AND table_name IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS foreign_keys,
          (SELECT COUNT(*) FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='public' AND t.relname IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS indexes,
          (SELECT COUNT(*) FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='public' AND i.indisunique AND t.relname IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS unique_indexes,
          (SELECT COUNT(*) FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname='public' AND t.relrowsecurity AND t.relname IN ('Users','Devices','SensorReadings','Events','Alerts','Commands','UserPushTokens','AuditLogs')) AS rls_tables;
        """;
    await using var connection = new NpgsqlConnection(connectionString);
    await connection.OpenAsync();
    await using var command = new NpgsqlCommand(sql, connection);
    await using var reader = await command.ExecuteReaderAsync();
    await reader.ReadAsync();
    var tableCount = reader.GetInt64(0);
    var primaryKeys = reader.GetInt64(1);
    var foreignKeys = reader.GetInt64(2);
    var indexes = reader.GetInt64(3);
    var uniqueIndexes = reader.GetInt64(4);
    var rlsTables = reader.GetInt64(5);
    await reader.CloseAsync();

    var shapePass = tableCount == 8 && primaryKeys == 8 && foreignKeys == 5 && indexes == 17 && uniqueIndexes == 12 && rlsTables == 8;
    Console.WriteLine("Schema item\tActual\tExpected\tResult");
    Console.WriteLine($"Application tables\t{tableCount}\t8\t{(tableCount == 8 ? "PASS" : "FAIL")}");
    Console.WriteLine($"Primary keys\t{primaryKeys}\t8\t{(primaryKeys == 8 ? "PASS" : "FAIL")}");
    Console.WriteLine($"Foreign keys\t{foreignKeys}\t5\t{(foreignKeys == 5 ? "PASS" : "FAIL")}");
    Console.WriteLine($"Indexes (including PK)\t{indexes}\t17\t{(indexes == 17 ? "PASS" : "FAIL")}");
    Console.WriteLine($"Unique indexes (including PK)\t{uniqueIndexes}\t12\t{(uniqueIndexes == 12 ? "PASS" : "FAIL")}");
    Console.WriteLine($"RLS-enabled tables\t{rlsTables}\t8\t{(rlsTables == 8 ? "PASS" : "FAIL")}");

    const string migrationSql = "SELECT \"MigrationId\" FROM \"__EFMigrationsHistory\" ORDER BY \"MigrationId\"";
    await using var migrationCommand = new NpgsqlCommand(migrationSql, connection);
    await using var migrationReader = await migrationCommand.ExecuteReaderAsync();
    var migrations = new List<string>();
    while (await migrationReader.ReadAsync()) migrations.Add(migrationReader.GetString(0));
    var expectedMigrations = new[] { "20261118024308_PostgresInitial", "20261118090000_EnableSupabaseRls" };
    var migrationPass = migrations.SequenceEqual(expectedMigrations, StringComparer.Ordinal);
    Console.WriteLine($"Postgres migration history\t{string.Join(",", migrations)}\t{(migrationPass ? "PASS" : "FAIL")}");
    return shapePass && migrationPass;
}

static async Task<bool> PrintTimestampChecksAsync(AppDbContext source, PostgresAppDbContext destination)
{
    var checks = new (string Table, string SourceSql, string DestinationSql)[]
    {
        ("Users", "SELECT TOP (1) [Id],[CreatedAt] FROM [Users] ORDER BY [Id] DESC", "SELECT \"Id\",\"CreatedAt\" FROM \"Users\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("Devices", "SELECT TOP (1) [Id],[UpdatedAt] FROM [Devices] ORDER BY [Id] DESC", "SELECT \"Id\",\"UpdatedAt\" FROM \"Devices\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("SensorReadings", "SELECT TOP (1) [Id],[ReceivedAt] FROM [SensorReadings] ORDER BY [Id] DESC", "SELECT \"Id\",\"ReceivedAt\" FROM \"SensorReadings\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("Events", "SELECT TOP (1) [Id],[CreatedAt] FROM [Events] ORDER BY [Id] DESC", "SELECT \"Id\",\"CreatedAt\" FROM \"Events\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("Alerts", "SELECT TOP (1) [Id],[CreatedAt] FROM [Alerts] ORDER BY [Id] DESC", "SELECT \"Id\",\"CreatedAt\" FROM \"Alerts\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("Commands", "SELECT TOP (1) [Id],[RequestedAt] FROM [Commands] ORDER BY [Id] DESC", "SELECT \"Id\",\"RequestedAt\" FROM \"Commands\" ORDER BY \"Id\" DESC LIMIT 1"),
        ("UserPushTokens", "SELECT TOP (1) [Id],[UpdatedAt] FROM [UserPushTokens] ORDER BY [Id] DESC", "SELECT \"Id\",\"UpdatedAt\" FROM \"UserPushTokens\" ORDER BY \"Id\" DESC LIMIT 1")
    };
    var sourceConnection = source.Database.GetDbConnection();
    var destinationConnection = destination.Database.GetDbConnection();
    await sourceConnection.OpenAsync();
    await destinationConnection.OpenAsync();
    var allPass = true;
    Console.WriteLine("Timestamp sample\tID\tSource UTC\tSupabase UTC\tDelta microseconds\tResult");
    try
    {
        foreach (var check in checks)
        {
            var sourceSample = await ReadTimestampSampleAsync(sourceConnection, check.SourceSql);
            var destinationSample = await ReadTimestampSampleAsync(destinationConnection, check.DestinationSql);
            var sourceUtc = Utc(sourceSample.Timestamp);
            var destinationUtc = Utc(destinationSample.Timestamp);
            var deltaTicks = Math.Abs((sourceUtc - destinationUtc).Ticks);
            var pass = sourceSample.Id == destinationSample.Id && deltaTicks <= TimeSpan.TicksPerMicrosecond;
            allPass &= pass;
            Console.WriteLine($"{check.Table}\t{sourceSample.Id}\t{sourceUtc:O}\t{destinationUtc:O}\t{deltaTicks / (double)TimeSpan.TicksPerMicrosecond:F1}\t{(pass ? "PASS" : "FAIL")}");
        }
    }
    finally
    {
        await sourceConnection.CloseAsync();
        await destinationConnection.CloseAsync();
    }
    return allPass;
}

static async Task<(long Id, DateTime Timestamp)> ReadTimestampSampleAsync(DbConnection connection, string sql)
{
    await using var command = connection.CreateCommand();
    command.CommandText = sql;
    await using var reader = await command.ExecuteReaderAsync();
    if (!await reader.ReadAsync()) throw new InvalidOperationException("Expected timestamp sample row was missing.");
    return (Convert.ToInt64(reader.GetValue(0)), reader.GetDateTime(1));
}

static async Task<bool> PrintSmokeQueriesAsync(string connectionString)
{
    var checks = new (string Table, string OrderColumn)[]
    {
        ("Users", "Id"), ("Devices", "Id"), ("SensorReadings", "ReceivedAt"), ("Events", "CreatedAt"),
        ("Alerts", "CreatedAt"), ("Commands", "RequestedAt"), ("UserPushTokens", "LastSeenAt")
    };
    await using var connection = new NpgsqlConnection(connectionString);
    await connection.OpenAsync();
    var allPass = true;
    Console.WriteLine("Smoke query\tLatest ID\tResult");
    foreach (var (table, orderColumn) in checks)
    {
        var sql = $"SELECT \"Id\" FROM \"{table}\" ORDER BY \"{orderColumn}\" DESC LIMIT 1";
        await using var command = new NpgsqlCommand(sql, connection);
        var value = await command.ExecuteScalarAsync();
        var pass = value is not null && value is not DBNull;
        allPass &= pass;
        Console.WriteLine($"{table}\t{(pass ? Convert.ToInt64(value) : 0)}\t{(pass ? "PASS" : "FAIL")}");
    }
    return allPass;
}

static async Task PrintSizeReportAsync(string connectionString)
{
    var tables = new[] { "Users", "Devices", "SensorReadings", "Events", "Alerts", "Commands", "UserPushTokens", "AuditLogs" };
    await using var connection = new NpgsqlConnection(connectionString);
    await connection.OpenAsync();
    await using var databaseSizeCommand = new NpgsqlCommand("SELECT pg_database_size(current_database())", connection);
    var databaseBytes = Convert.ToInt64(await databaseSizeCommand.ExecuteScalarAsync());
    const double quotaBytes = 500d * 1024 * 1024;
    Console.WriteLine($"Database total\t{databaseBytes / 1024d / 1024d:F2} MB\t{databaseBytes / quotaBytes * 100d:F2}% of 500 MB");
    Console.WriteLine("Table\tHeap MB\tIndexes MB\tTotal MB");
    foreach (var table in tables)
    {
        const string sql = "SELECT pg_relation_size(@table::regclass), pg_indexes_size(@table::regclass), pg_total_relation_size(@table::regclass)";
        await using var command = new NpgsqlCommand(sql, connection);
        command.Parameters.AddWithValue("table", $"\"{table}\"");
        await using var reader = await command.ExecuteReaderAsync();
        await reader.ReadAsync();
        Console.WriteLine($"{table}\t{reader.GetInt64(0) / 1024d / 1024d:F2}\t{reader.GetInt64(1) / 1024d / 1024d:F2}\t{reader.GetInt64(2) / 1024d / 1024d:F2}");
    }
}

static NpgsqlConnectionStringBuilder ParsePostgresConnection(string value)
{
    if (!value.StartsWith("postgres://", StringComparison.OrdinalIgnoreCase) &&
        !value.StartsWith("postgresql://", StringComparison.OrdinalIgnoreCase))
        return new NpgsqlConnectionStringBuilder(value);

    // Supabase dashboard connection strings may contain an unescaped database
    // password. Parse around the final @host:port/database portion so reserved
    // password characters never get mistaken for URI structure.
    var match = Regex.Match(value,
        "^postgres(?:ql)?://(?<user>[^:]+):(?<password>.+)@(?<host>[^/:?#]+):(?<port>\\d+)/(?<database>[^?/#]+)(?:\\?.*)?$",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
    if (!match.Success)
        throw new FormatException("PostgreSQL URI has an unsupported format.");

    return new NpgsqlConnectionStringBuilder
    {
        Host = match.Groups["host"].Value,
        Port = int.Parse(match.Groups["port"].Value),
        Database = Uri.UnescapeDataString(match.Groups["database"].Value),
        Username = Uri.UnescapeDataString(match.Groups["user"].Value),
        Password = Uri.UnescapeDataString(match.Groups["password"].Value)
    };
}

static string SanitizeError(string value)
{
    var withoutUris = Regex.Replace(value, "postgres(?:ql)?://\\S+", "[REDACTED_CONNECTION]", RegexOptions.IgnoreCase);
    return Regex.Replace(withoutUris, "(?i)(password|pwd)\\s*[=:]\\s*\\S+", "$1=[REDACTED]");
}
