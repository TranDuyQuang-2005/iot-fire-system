using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IotFire.Api.Data.PostgresMigrations;

[DbContext(typeof(PostgresAppDbContext))]
[Migration("20261118090000_EnableSupabaseRls")]
public sealed class EnableSupabaseRls : Migration
{
    private static readonly string[] Tables =
    [
        "Users", "Devices", "SensorReadings", "Events", "Alerts", "Commands",
        "UserPushTokens", "AuditLogs"
    ];

    protected override void Up(MigrationBuilder migrationBuilder)
    {
        foreach (var table in Tables)
            migrationBuilder.Sql($"ALTER TABLE \"{table}\" ENABLE ROW LEVEL SECURITY;");
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        foreach (var table in Tables)
            migrationBuilder.Sql($"ALTER TABLE \"{table}\" DISABLE ROW LEVEL SECURITY;");
    }
}

