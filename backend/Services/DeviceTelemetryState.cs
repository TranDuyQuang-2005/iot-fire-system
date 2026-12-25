using System.Collections.Concurrent;
using IotFire.Api.DTOs;

namespace IotFire.Api.Services;

public sealed record LiveTelemetry(TelemetryDto Reading, DateTime ReceivedAt);

public sealed class DeviceTelemetryState
{
    private readonly ConcurrentDictionary<string, DeviceStream> _streams = new(StringComparer.Ordinal);

    public LiveTelemetry? Latest(string deviceCode)
    {
        if (!_streams.TryGetValue(deviceCode, out var stream)) return null;
        lock (stream) return stream.Latest;
    }

    public void PublishAccepted(TelemetryDto reading, DateTime receivedAt)
    {
        var stream = _streams.GetOrAdd(reading.DeviceId, _ => new DeviceStream());
        lock (stream)
        {
            if (stream.Latest is null || stream.Latest.ReceivedAt < receivedAt)
                stream.Latest = new LiveTelemetry(reading, receivedAt);
        }
    }

    internal static bool IsValidSource(TelemetryDto reading) =>
        reading.BootId is null
            ? reading.Sequence is null && reading.BootStartedAtUnix is null && reading.BootEpoch is null
            : reading.BootId.Length == 16 && reading.BootId.All(Uri.IsHexDigit) &&
              reading.Sequence is > 0 and <= uint.MaxValue &&
              reading.BootEpoch is null or (> 0 and <= uint.MaxValue) &&
              reading.BootStartedAtUnix is null or (>= 1700000000 and <= 253402300799L);

    private sealed class DeviceStream
    {
        public LiveTelemetry? Latest { get; set; }
    }
}

public static class SensorQuality
{
    public static void Normalize(TelemetryDto reading)
    {
        var quality = reading.DhtQuality;
        if (quality is not ("MISSING" or "STALE" or "INVALID"))
        {
            quality = !reading.DhtOk ? "INVALID"
                : reading.Temperature is null || reading.Humidity is null ? "MISSING"
                : !double.IsFinite(reading.Temperature.Value) || !double.IsFinite(reading.Humidity.Value) ||
                  reading.Humidity is < 0 or > 100 ? "INVALID"
                : "OK";
        }
        reading.DhtQuality = quality;
        reading.DhtOk = quality == "OK";
        if (!reading.DhtOk)
        {
            reading.Temperature = null;
            reading.Humidity = null;
            reading.TemperatureRate = null;
        }
        else if (reading.TemperatureRate is double rate && !double.IsFinite(rate))
        {
            reading.TemperatureRate = null;
        }
    }
}
