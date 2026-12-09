using System.Diagnostics;
using IotFire.Api.Services;

var failures = new List<string>();
var frequency = Stopwatch.Frequency;
var start = frequency;

var normalGate = new TelemetryPersistenceGate(10);
var signalRSends = 0;
var normalInserts = 0;
for (var index = 0; index < 15; index++)
{
    signalRSends++;
    var timestamp = start + index * 2L * frequency;
    if (!normalGate.TryBeginPersistence("ESP32_001", "NORMAL", timestamp, out var lease)) continue;
    normalInserts++;
    normalGate.CompletePersistence(lease, succeeded: true);
}
Check(signalRSends == 15, $"Expected 15 realtime sends, got {signalRSends}");
Check(normalInserts == 3, $"Expected 3 normal DB inserts in 30 seconds, got {normalInserts}");

var fireGate = new TelemetryPersistenceGate(10);
Check(fireGate.TryBeginPersistence("ESP32_001", "NORMAL", start, out var first), "Initial NORMAL must persist");
fireGate.CompletePersistence(first, succeeded: true);
Check(!fireGate.TryBeginPersistence("ESP32_001", "NORMAL", start + 2L * frequency, out _),
    "NORMAL at +2 seconds must be sampled out");
Check(fireGate.TryBeginPersistence("ESP32_001", "FIRE", start + 7L * frequency, out var fire),
    "FIRE at +7 seconds must persist immediately");
fireGate.CompletePersistence(fire, succeeded: true);

var transitionGate = new TelemetryPersistenceGate(10);
Check(transitionGate.TryBeginPersistence("ESP32_001", "NORMAL", start, out var normal), "Initial state must persist");
transitionGate.CompletePersistence(normal, succeeded: true);
Check(transitionGate.TryBeginPersistence("ESP32_001", "HOT", start + 3L * frequency, out var hot),
    "NORMAL -> HOT transition must persist immediately");
transitionGate.CompletePersistence(hot, succeeded: true);

var deviceGate = new TelemetryPersistenceGate(10);
Check(deviceGate.TryBeginPersistence("ESP32_001", "NORMAL", start, out var deviceOne), "Device one must persist independently");
Check(deviceGate.TryBeginPersistence("ESP32_002", "NORMAL", start, out var deviceTwo), "Device two must persist independently");
deviceGate.CompletePersistence(deviceOne, succeeded: true);
deviceGate.CompletePersistence(deviceTwo, succeeded: true);

var concurrentGate = new TelemetryPersistenceGate(10);
var concurrentInserts = 0;
Parallel.For(0, 100, _ =>
{
    if (!concurrentGate.TryBeginPersistence("ESP32_001", "NORMAL", start, out var lease)) return;
    Interlocked.Increment(ref concurrentInserts);
    concurrentGate.CompletePersistence(lease, succeeded: true);
});
Check(concurrentInserts == 1, $"Expected one concurrent claim, got {concurrentInserts}");

if (failures.Count > 0)
{
    foreach (var failure in failures) Console.Error.WriteLine($"FAIL: {failure}");
    return 1;
}

Console.WriteLine("PASS: 15 telemetry / 30s -> 15 SignalR sends, 3 normal DB inserts");
Console.WriteLine("PASS: FIRE at +7s bypasses the 10s sampling interval");
Console.WriteLine("PASS: state transitions, per-device isolation, and concurrent single-claim gate");
return 0;

void Check(bool condition, string message)
{
    if (!condition) failures.Add(message);
}
