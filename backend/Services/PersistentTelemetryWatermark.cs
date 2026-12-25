using IotFire.Api.Data;
using IotFire.Api.DTOs;
using IotFire.Api.Models;
using Microsoft.EntityFrameworkCore;
using Microsoft.Data.SqlClient;
using Npgsql;

namespace IotFire.Api.Services;

public sealed class PersistentTelemetryWatermark(IServiceScopeFactory scopeFactory)
{
    public async Task<DateTime?> AcceptAsync(TelemetryDto reading, DateTime receivedAt)
    {
        if (!DeviceTelemetryState.IsValidSource(reading)) return null;
        await using var scope = scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        for (var attempt = 0; attempt < 5; ++attempt)
        {
            var row = await db.TelemetryWatermarks.AsNoTracking()
                .SingleOrDefaultAsync(x => x.DeviceCode == reading.DeviceId);
            if (row is null)
            {
                db.TelemetryWatermarks.Add(new TelemetryWatermark
                {
                    DeviceCode = reading.DeviceId, BootId = reading.BootId, Sequence = reading.Sequence,
                    BootEpoch = reading.BootEpoch, BootStartedAtUnix = reading.BootStartedAtUnix,
                    AcceptedAt = receivedAt, Revision = 1
                });
                try
                {
                    await db.SaveChangesAsync();
                    return receivedAt;
                }
                catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" }
                    or SqlException { Number: 2601 or 2627 })
                {
                    db.ChangeTracker.Clear();
                    continue;
                }
            }

            if (!CanAdvance(row, reading)) return null;
            // SQL timestamps can round to microseconds; ensure browser arrival order advances as well.
            var acceptedAt = receivedAt > row.AcceptedAt.AddMilliseconds(1) ? receivedAt : row.AcceptedAt.AddMilliseconds(1);
            var bootTime = reading.BootStartedAtUnix ??
                (row.BootId == reading.BootId ? row.BootStartedAtUnix : null);
            var applied = await db.TelemetryWatermarks
                .Where(x => x.DeviceCode == reading.DeviceId && x.Revision == row.Revision)
                .ExecuteUpdateAsync(set => set.SetProperty(x => x.Revision, row.Revision + 1)
                    .SetProperty(x => x.BootId, reading.BootId).SetProperty(x => x.Sequence, reading.Sequence)
                    .SetProperty(x => x.BootEpoch, reading.BootEpoch).SetProperty(x => x.BootStartedAtUnix, bootTime)
                    .SetProperty(x => x.AcceptedAt, acceptedAt));
            if (applied == 1) return acceptedAt;
        }
        return null;
    }

    public static bool CanAdvance(TelemetryWatermark row, TelemetryDto incoming)
    {
        if (row.BootId is null) return true; // Legacy arrival order only, until versioned traffic exists.
        if (incoming.BootId is null) return false;
        if (row.BootId == incoming.BootId)
            return incoming.BootEpoch == row.BootEpoch && incoming.Sequence > row.Sequence;
        if (row.BootEpoch.HasValue)
            return incoming.BootEpoch > row.BootEpoch;
        // First v3 packet may upgrade a v2 stream; sequence still applies thereafter.
        if (incoming.BootEpoch.HasValue) return true;
        // An unseen v2 boot must carry strictly newer clock evidence.
        return row.BootStartedAtUnix.HasValue && incoming.BootStartedAtUnix > row.BootStartedAtUnix;
    }
}
