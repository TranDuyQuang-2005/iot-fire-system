using System.Collections.Concurrent;
using System.Diagnostics;

namespace IotFire.Api.Services;

public sealed class TelemetryPersistenceGate
{
    private static readonly HashSet<string> CriticalStates = new(StringComparer.Ordinal)
    {
        "WARNING", "HIGH_RISK", "FIRE", "SUPPRESSING", "POST_FIRE"
    };
    private readonly ConcurrentDictionary<string, DeviceGate> _devices = new(StringComparer.Ordinal);
    private readonly TimeSpan _interval;

    public TelemetryPersistenceGate(IConfiguration configuration)
        : this(configuration.GetValue<int?>("TelemetryPersistence:IntervalSeconds")
               ?? throw new InvalidOperationException("TelemetryPersistence:IntervalSeconds must be configured.")) { }

    public TelemetryPersistenceGate(int intervalSeconds)
    {
        if (intervalSeconds is < 1 or > 3600)
            throw new InvalidOperationException("TelemetryPersistence:IntervalSeconds must be between 1 and 3600.");
        _interval = TimeSpan.FromSeconds(intervalSeconds);
    }

    public int IntervalSeconds => (int)_interval.TotalSeconds;

    public bool TryBeginPersistence(string deviceId, string state, long monotonicTimestamp,
        out TelemetryPersistenceLease lease)
    {
        var gate = _devices.GetOrAdd(deviceId, static _ => new DeviceGate());
        lock (gate.Sync)
        {
            var stateChanged = gate.LastObservedState is not null &&
                               !string.Equals(gate.LastObservedState, state, StringComparison.Ordinal);
            gate.LastObservedState = state;
            var forceImmediate = stateChanged || CriticalStates.Contains(state) || gate.PendingImmediate;

            if (gate.InFlight)
            {
                if (forceImmediate) gate.PendingImmediate = true;
                lease = default;
                return false;
            }

            var baseline = Math.Max(gate.LastPersistedTimestamp, gate.LastAttemptTimestamp);
            var intervalElapsed = baseline == 0 ||
                                  Stopwatch.GetElapsedTime(baseline, monotonicTimestamp) >= _interval;
            if (!forceImmediate && !intervalElapsed)
            {
                lease = default;
                return false;
            }

            gate.InFlight = true;
            gate.PendingImmediate = false;
            gate.LastAttemptTimestamp = monotonicTimestamp;
            lease = new TelemetryPersistenceLease(gate, monotonicTimestamp);
            return true;
        }
    }

    public void CompletePersistence(TelemetryPersistenceLease lease, bool succeeded)
    {
        if (lease.Gate is null) return;
        lock (lease.Gate.Sync)
        {
            if (succeeded) lease.Gate.LastPersistedTimestamp = lease.MonotonicTimestamp;
            lease.Gate.InFlight = false;
        }
    }

    public static long GetTimestamp() => Stopwatch.GetTimestamp();

    internal sealed class DeviceGate
    {
        public object Sync { get; } = new();
        public string? LastObservedState { get; set; }
        public long LastPersistedTimestamp { get; set; }
        public long LastAttemptTimestamp { get; set; }
        public bool InFlight { get; set; }
        public bool PendingImmediate { get; set; }
    }

    public readonly struct TelemetryPersistenceLease
    {
        private readonly DeviceGate? _gate;
        internal TelemetryPersistenceLease(DeviceGate gate, long monotonicTimestamp)
        {
            _gate = gate;
            MonotonicTimestamp = monotonicTimestamp;
        }
        internal DeviceGate? Gate => _gate;
        internal long MonotonicTimestamp { get; }
    }
}
