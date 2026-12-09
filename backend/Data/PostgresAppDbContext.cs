using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace IotFire.Api.Data;

/// <summary>
/// Uses the same entity model and business repositories as AppDbContext, but owns a
/// separate PostgreSQL migration history so SQL Server migrations are never replayed
/// against PostgreSQL.
/// </summary>
public sealed class PostgresAppDbContext(DbContextOptions<PostgresAppDbContext> options)
    : AppDbContext(options);

public sealed class PostgresDesignTimeDbContextFactory
    : IDesignTimeDbContextFactory<PostgresAppDbContext>
{
    public PostgresAppDbContext CreateDbContext(string[] args)
    {
        var connectionString = Environment.GetEnvironmentVariable("ConnectionStrings__DefaultConnection")
            ?? Environment.GetEnvironmentVariable("ConnectionStrings__Default")
            ?? "Host=localhost;Port=5432;Database=iotfire;Username=iotfire;Password=design-time-only";
        var options = new DbContextOptionsBuilder<PostgresAppDbContext>()
            .UseNpgsql(connectionString)
            .Options;
        return new PostgresAppDbContext(options);
    }
}
