using IotFire.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Services;

public sealed class TelemetryRetentionService(
    IServiceScopeFactory scopeFactory,
    IConfiguration configuration,
    ILogger<TelemetryRetentionService> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!configuration.GetValue("TelemetryRetention:Enabled", false))
        {
            logger.LogInformation("Telemetry retention is disabled");
            return;
        }

        var rawDays = configuration.GetValue("TelemetryRetention:RawDays", 30);
        if (rawDays < 1)
            throw new InvalidOperationException("TelemetryRetention:RawDays must be at least 1.");

        // Let startup migrations and MQTT initialization settle before the first daily pass.
        await Task.Delay(TimeSpan.FromMinutes(2), stoppingToken);
        using var timer = new PeriodicTimer(TimeSpan.FromDays(1));
        do
        {
            try
            {
                await using var scope = scopeFactory.CreateAsyncScope();
                var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
                var cutoff = DateTime.UtcNow.AddDays(-rawDays);
                var deleted = await db.SensorReadings
                    .Where(x => x.ReceivedAt < cutoff)
                    .ExecuteDeleteAsync(stoppingToken);
                logger.LogInformation(
                    "Telemetry retention deleted {DeletedRows} raw row(s) older than {CutoffUtc} ({RawDays} days)",
                    deleted, cutoff, rawDays);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                logger.LogError(ex, "Daily telemetry retention pass failed; it will retry tomorrow");
            }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}
