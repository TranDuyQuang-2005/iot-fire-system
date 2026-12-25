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

    public bool Accept(TelemetryDto reading, DateTime receivedAt)
    {
        if (!IsValidSource(reading)) return false;
        var stream = _streams.GetOrAdd(reading.DeviceId, _ => new DeviceStream());
        lock (stream)
        {
            var previous = stream.Latest?.Reading;
            if (previous?.BootId is not null)
            {
                if (reading.BootId is null) return false;
                if (previous.BootId == reading.BootId && reading.Sequence <= previous.Sequence) return false;
                if (previous.BootId != reading.BootId)
                {
                    if (stream.RetiredBoots.Contains(reading.BootId) ||
                        (previous.BootStartedAtUnix is long oldStart && reading.BootStartedAtUnix is long newStart &&
                         newStart < oldStart)) return false;

                    if (stream.RetiredBoots.Count == 16) stream.RetiredBoots.Dequeue();
                    stream.RetiredBoots.Enqueue(previous.BootId);
                }
            }
            stream.Latest = new LiveTelemetry(reading, receivedAt);
            return true;
        }
    }

    private static bool IsValidSource(TelemetryDto reading) =>
        reading.BootId is null
            ? reading.Sequence is null && reading.BootStartedAtUnix is null
            : reading.BootId.Length == 16 && reading.BootId.All(Uri.IsHexDigit) &&
              reading.Sequence is > 0 and <= uint.MaxValue &&
              reading.BootStartedAtUnix is null or (>= 1700000000 and <= 253402300799L);

    private sealed class DeviceStream
    {
        public LiveTelemetry? Latest { get; set; }
        public Queue<string> RetiredBoots { get; } = new();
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
