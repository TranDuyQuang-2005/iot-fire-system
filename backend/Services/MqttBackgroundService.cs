using System.Net.Security;
using System.Collections.Concurrent;
using System.Text;
using System.Text.Json;
using IotFire.Api.Data;
using IotFire.Api.DTOs;
using IotFire.Api.Models;
using Microsoft.EntityFrameworkCore;
using MQTTnet;
using MQTTnet.Client;

namespace IotFire.Api.Services;

public interface IIotCommandPublisher
{
    Task PublishCommandAsync(string deviceCode, string commandId, string command, string? bootId, DateTime deadline, bool verifiedOnSite, CancellationToken ct = default);
}

public sealed class MqttBackgroundService : BackgroundService, IIotCommandPublisher
{
    private readonly IServiceScopeFactory _scopeFactory;
    private readonly DeviceRealtime _realtime;
    private readonly IConfiguration _config;
    private readonly ILogger<MqttBackgroundService> _logger;
    private readonly IPushNotificationService _push;
    private readonly TelemetryPersistenceGate _persistenceGate;
    private readonly DeviceTelemetryState _telemetryState;
    private readonly PersistentTelemetryWatermark _watermark;
    private readonly IMqttClient _client;
    private readonly ConcurrentDictionary<string, DateTime> _lastTelemetryReceivedAt = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, byte> _onlineDevices = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, DateTime> _lastPersistenceErrorLoggedAt = new(StringComparer.Ordinal);
    private int _reconnectAttempt;

    public bool IsConnected => _client.IsConnected;
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };
    private static readonly HashSet<string> ValidStates = new(StringComparer.Ordinal)
    {
        "NORMAL", "HOT", "WARNING", "HIGH_RISK", "FIRE", "SUPPRESSING", "POST_FIRE"
    };
    private static readonly HashSet<string> ValidSmokeLevels = new(StringComparer.Ordinal)
    {
        "NORMAL", "WARNING", "CRITICAL"
    };

    public MqttBackgroundService(
        IServiceScopeFactory scopeFactory,
        DeviceRealtime realtime,
        IConfiguration config,
        IPushNotificationService push,
        TelemetryPersistenceGate persistenceGate,
        DeviceTelemetryState telemetryState,
        PersistentTelemetryWatermark watermark,
        ILogger<MqttBackgroundService> logger)
    {
        _scopeFactory = scopeFactory;
        _realtime = realtime;
        _config = config;
        _push = push;
        _persistenceGate = persistenceGate;
        _telemetryState = telemetryState;
        _watermark = watermark;
        _logger = logger;
        _client = new MqttFactory().CreateMqttClient();

        _logger.LogInformation("Raw telemetry persistence interval is {IntervalSeconds} seconds per device",
            _persistenceGate.IntervalSeconds);

        _client.ApplicationMessageReceivedAsync += HandleMessageAsync;
        _client.DisconnectedAsync += args =>
        {
            _logger.LogWarning("MQTT disconnected: {Reason}", args.Reason);
            return Task.CompletedTask;
        };
    }

    protected override Task ExecuteAsync(CancellationToken stoppingToken) =>
        Task.WhenAll(ConnectLoopAsync(stoppingToken), MonitorLoopAsync(stoppingToken));

    private async Task MonitorLoopAsync(CancellationToken ct)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(3));
        while (await timer.WaitForNextTickAsync(ct))
        {
            try
            {
                await MarkOfflineDevicesAsync(ct);
                await MarkTimedOutCommandsAsync(ct);
            }
            catch (Exception ex) when (!ct.IsCancellationRequested)
            {
                _logger.LogWarning(ex, "Monitoring sweep failed");
            }
        }
    }

    private async Task ConnectLoopAsync(CancellationToken stoppingToken)
    {
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                if (!_client.IsConnected)
                    await ConnectAsync(stoppingToken);

                _reconnectAttempt = 0;
                await Task.Delay(TimeSpan.FromSeconds(3), stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                _reconnectAttempt = Math.Min(_reconnectAttempt + 1, 6);
                var delay = TimeSpan.FromSeconds(Math.Min(60, Math.Pow(2, _reconnectAttempt)));
                _logger.LogError(ex, "MQTT/monitoring iteration failed; retrying in {DelaySeconds}s", delay.TotalSeconds);
                await Task.Delay(delay, stoppingToken);
            }
        }
    }

    private async Task ConnectAsync(CancellationToken ct)
    {
        var mode = _config["Mqtt:Mode"] ?? "local";
        var host = _config["Mqtt:Host"] ?? "localhost";
        var port = int.TryParse(_config["Mqtt:Port"], out var p) ? p : 1883;
        var useTls = bool.TryParse(_config["Mqtt:UseTls"], out var tls) && tls;
        var user = _config["Mqtt:Username"];
        var pass = _config["Mqtt:Password"];

        if (mode.Equals("cloud", StringComparison.OrdinalIgnoreCase) && !useTls)
            throw new InvalidOperationException("MQTT cloud mode requires TLS");

        var builder = new MqttClientOptionsBuilder()
            .WithClientId("iot-fire-backend")
            .WithTcpServer(host, port)
            .WithCleanSession();

        if (!string.IsNullOrWhiteSpace(user)) builder.WithCredentials(user, pass);

        if (useTls)
        {
            builder.WithTlsOptions(options =>
            {
                options.UseTls();
                // Keep certificate and hostname validation strict. Public cloud brokers
                // are validated against the container operating system trust store.
                options.WithCertificateValidationHandler(context =>
                    context.SslPolicyErrors == SslPolicyErrors.None);
            });
        }

        await _client.ConnectAsync(builder.Build(), ct);
        await _client.SubscribeAsync("iot/fire/device/+/telemetry", cancellationToken: ct);
        await _client.SubscribeAsync("iot/fire/device/+/event", cancellationToken: ct);
        await _client.SubscribeAsync("iot/fire/device/+/command-response", cancellationToken: ct);
        _logger.LogInformation("MQTT connected to {Host}:{Port} (mode: {Mode}, TLS: {UseTls})", host, port, mode, useTls);
        _logger.LogInformation("MQTT subscribed to telemetry, event and command-response topics");
    }

    private async Task HandleMessageAsync(MqttApplicationMessageReceivedEventArgs args)
    {
        try
        {
            var topic = args.ApplicationMessage.Topic;
            var seg = args.ApplicationMessage.PayloadSegment;
            var payload = seg.Array is null ? string.Empty : Encoding.UTF8.GetString(seg.Array, seg.Offset, seg.Count);

            // Telemetry, events and command responses are transient. Replaying a retained
            // payload would make an offline device appear online and could duplicate alerts.
            if (args.ApplicationMessage.Retain)
            {
                _logger.LogWarning("Ignored retained transient MQTT message on {Topic}", topic);
                return;
            }

            var topicDeviceCode = GetTopicDeviceCode(topic);
            if (topicDeviceCode is null)
            {
                _logger.LogWarning("Ignored MQTT message with invalid topic {Topic}", topic);
                return;
            }

            if (_config.GetValue<bool>("Staging:Tenancy"))
            {
                await using var scope = _scopeFactory.CreateAsyncScope();
                var tenancy = scope.ServiceProvider.GetRequiredService<StagingTenancy>();
                if (!await tenancy.AcceptsIngress(topicDeviceCode)) return;
            }
            else if (topicDeviceCode.StartsWith("SIM-", StringComparison.OrdinalIgnoreCase)) return;

            if (topic.EndsWith("/telemetry", StringComparison.Ordinal))
                await HandleTelemetryAsync(topicDeviceCode, payload);
            else if (topic.EndsWith("/event", StringComparison.Ordinal))
                await HandleEventAsync(topicDeviceCode, payload);
            else if (topic.EndsWith("/command-response", StringComparison.Ordinal))
                await HandleCommandResponseAsync(topicDeviceCode, payload);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed processing MQTT message on {Topic}", args.ApplicationMessage.Topic);
        }
    }

    private static string? GetTopicDeviceCode(string topic)
    {
        var parts = topic.Split('/', StringSplitOptions.RemoveEmptyEntries);
        return parts.Length == 5 && parts[0] == "iot" && parts[1] == "fire" && parts[2] == "device"
            ? parts[3]
            : null;
    }

    private async Task<Device> UpsertDeviceAsync(AppDbContext db, string deviceCode)
    {
        var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode);
        if (device is null)
        {
            device = new Device { DeviceCode = deviceCode, Name = deviceCode, Status = "OFFLINE" };
            db.Devices.Add(device);
            await db.SaveChangesAsync();
        }
        return device;
    }

    private async Task HandleTelemetryAsync(string topicDeviceCode, string payload)
    {
        var dto = JsonSerializer.Deserialize<TelemetryDto>(payload, JsonOptions);
        if (dto is null || string.IsNullOrWhiteSpace(dto.DeviceId))
        {
            _logger.LogWarning("Ignored telemetry without deviceId on {DeviceCode}", topicDeviceCode);
            return;
        }
        if (!string.Equals(dto.DeviceId, topicDeviceCode, StringComparison.Ordinal))
        {
            _logger.LogWarning("Ignored telemetry: topic device {TopicDevice} differs from payload device {PayloadDevice}", topicDeviceCode, dto.DeviceId);
            return;
        }
        if (dto.DeviceId.Length > 100 || !ValidStates.Contains(dto.State) ||
            dto.Mode is not ("AUTO" or "MANUAL") || !ValidSmokeLevels.Contains(dto.SmokeLevel))
        {
            _logger.LogWarning("Ignored telemetry with invalid contract values from {DeviceCode}", topicDeviceCode);
            return;
        }

        var receivedAt = DateTime.UtcNow;
        SensorQuality.Normalize(dto);
        if (dto.SampledAtUnix is long sampledAt)
        {
            if (sampledAt is < 1700000000 or > 253402300799L) return;
            var receiveUnix = new DateTimeOffset(receivedAt).ToUnixTimeSeconds();
            if (_config.GetValue<bool>("Staging:Tenancy") && topicDeviceCode == _config["Staging:BenchDevice"])
                receiveUnix += _config.GetValue("Staging:BenchClockOffsetSeconds", 0);
            if (Math.Abs(receiveUnix - sampledAt) >
                _config.GetValue("DeviceOfflineSeconds", 10)) return;
        }
        var acceptedAt = await _watermark.AcceptAsync(dto, receivedAt);
        if (!acceptedAt.HasValue) return;
        receivedAt = acceptedAt.Value;
        _telemetryState.PublishAccepted(dto, receivedAt);
        var monotonicTimestamp = TelemetryPersistenceGate.GetTimestamp();
        _lastTelemetryReceivedAt[dto.DeviceId] = receivedAt;
        var becameOnline = _onlineDevices.TryAdd(dto.DeviceId, 0);

        // Realtime depends on the durable ordering fence but not the sampled history gate.
        // A non-persisted packet has no database Id; the UI deduplicates it by time/uptime.
        try
        {
            await _realtime.SendAsync(dto.DeviceId, "TelemetryUpdated", new
            {
                id = (long?)null,
                dto.DeviceId,
                dto.Temperature,
                dto.Humidity,
                dto.TemperatureRate,
                dto.SmokeRaw,
                dto.SmokeLevel,
                dto.FlameDetected,
                dto.FlameConfirmed,
                dto.State,
                systemState = dto.State,
                dto.Mode,
                dto.FanOn,
                dto.PumpOn,
                dto.BuzzerOn,
                dto.DhtOk,
                dto.DhtQuality,
                dto.PumpLimited,
                dto.PumpLimitReason,
                dto.DroppedEvents,
                dto.BootId,
                dto.BootEpoch,
                dto.OutboxHealth,
                dto.OutboxCorrupt,
                dto.Sequence,
                dto.BootStartedAtUnix,
                dto.SampledAtUnix,
                dto.WifiRssi,
                dto.UptimeMs,
                receivedAt,
                lastSeen = receivedAt,
                status = "ONLINE"
            });
        }
        catch (Exception ex)
        {
            _logger.LogWarning(ex, "SignalR telemetry broadcast failed for {DeviceCode}; persistence can continue", dto.DeviceId);
        }

        if (becameOnline)
        {
            _logger.LogInformation("Device {DeviceCode} is ONLINE", dto.DeviceId);
            try
            {
                await _realtime.SendAsync(dto.DeviceId, "DeviceConnectionChanged", new
                {
                    deviceId = dto.DeviceId,
                    status = "ONLINE",
                    online = true,
                    lastSeen = receivedAt
                });
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "SignalR online notification failed for {DeviceCode}", dto.DeviceId);
            }
            await _push.SendEventAsync("DEVICE_ONLINE", $"online-{dto.DeviceId}-{receivedAt.Ticks}");
        }

        if (!_persistenceGate.TryBeginPersistence(dto.DeviceId, dto.State, monotonicTimestamp, out var lease))
            return;

        var persisted = false;
        try
        {
            await using var scope = _scopeFactory.CreateAsyncScope();
            var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
            var device = await UpsertDeviceAsync(db, dto.DeviceId);
            await db.Devices.Where(x => x.Id == device.Id && (x.LastSeen == null || x.LastSeen < receivedAt))
                .ExecuteUpdateAsync(set => set.SetProperty(x => x.Status, "ONLINE")
                    .SetProperty(x => x.LastSeen, receivedAt).SetProperty(x => x.CurrentState, dto.State)
                    .SetProperty(x => x.CurrentMode, dto.Mode).SetProperty(x => x.UpdatedAt, receivedAt));
            db.SensorReadings.Add(new SensorReading
            {
                DeviceId = device.Id,
                Temperature = dto.Temperature,
                Humidity = dto.Humidity,
                TemperatureRate = dto.TemperatureRate,
                SmokeRaw = dto.SmokeRaw,
                SmokeLevel = dto.SmokeLevel,
                FlameDetected = dto.FlameDetected,
                FlameConfirmed = dto.FlameConfirmed,
                SystemState = dto.State,
                Mode = dto.Mode,
                FanOn = dto.FanOn,
                PumpOn = dto.PumpOn,
                BuzzerOn = dto.BuzzerOn,
                DhtOk = dto.DhtOk,
                DhtQuality = dto.DhtQuality,
                PumpLimited = dto.PumpLimited,
                PumpLimitReason = dto.PumpLimitReason,
                WifiRssi = dto.WifiRssi,
                UptimeMs = dto.UptimeMs,
                ReceivedAt = receivedAt
            });
            await db.SaveChangesAsync();
            persisted = true;
            _logger.LogDebug("Persisted sampled telemetry for {DeviceCode} in state {State}", dto.DeviceId, dto.State);
        }
        catch (Exception ex)
        {
            LogPersistenceFailure(dto.DeviceId, ex);
        }
        finally
        {
            _persistenceGate.CompletePersistence(lease, persisted);
        }
    }

    private async Task HandleEventAsync(string topicDeviceCode, string payload)
    {
        var dto = JsonSerializer.Deserialize<EventDto>(payload, JsonOptions);
        if (dto is null || string.IsNullOrWhiteSpace(dto.DeviceId)) return;
        if (!string.Equals(dto.DeviceId, topicDeviceCode, StringComparison.Ordinal))
        {
            _logger.LogWarning("Ignored event with mismatched deviceId on {DeviceCode}", topicDeviceCode);
            return;
        }

        if (dto.SourceEventId is not null &&
            (dto.SourceEventId.Length > 150 || !dto.SourceEventId.StartsWith(dto.DeviceId + ":", StringComparison.Ordinal)))
            return;

        await using var scope = _scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        if (dto.SourceEventId is not null &&
            await db.Events.AnyAsync(x => x.SourceEventId == dto.SourceEventId))
        {
            await AcknowledgeEventAsync(dto.DeviceId, dto.SourceEventId);
            return;
        }

        var device = await UpsertDeviceAsync(db, dto.DeviceId);
        var previousEventType = await db.Events
            .Where(x => x.DeviceId == device.Id)
            .OrderByDescending(x => x.Id)
            .Select(x => x.EventType)
            .FirstOrDefaultAsync();

        var receivedAt = DateTime.UtcNow;
        var occurredAt = dto.OccurredAtUnix is >= 1700000000 and <= 253402300799L
            ? DateTimeOffset.FromUnixTimeSeconds(dto.OccurredAtUnix.Value).UtcDateTime : (DateTime?)null;
        var record = new EventRecord
        {
            DeviceId = device.Id,
            EventType = dto.EventType,
            Severity = dto.Severity,
            State = dto.State,
            Message = dto.Message,
            SourceEventId = dto.SourceEventId,
            SourceUptimeMs = dto.UptimeMs,
            SentAt = dto.SentAtUnix is >= 1700000000 and <= 253402300799L
                ? DateTimeOffset.FromUnixTimeSeconds(dto.SentAtUnix.Value).UtcDateTime : null,
            Historical = dto.Historical || (occurredAt.HasValue &&
                receivedAt - occurredAt.Value >= TimeSpan.FromSeconds(_config.GetValue("DeviceOfflineSeconds", 10))),
            PumpOn = dto.PumpOn,
            PumpLimited = dto.PumpLimited,
            CreatedAt = receivedAt,
            OccurredAt = occurredAt
        };
        db.Events.Add(record);
        if (dto.Severity is "CRITICAL" or "HIGH" or "WARNING")
            db.Alerts.Add(new Alert { DeviceId = device.Id, Type = dto.EventType, Severity = dto.Severity, Message = dto.Message });
        try
        {
            await db.SaveChangesAsync();
        }
        catch (DbUpdateException) when (dto.SourceEventId is not null)
        {
            // A competing ingest is allowed to win the unique key. ACK only persisted events.
            db.ChangeTracker.Clear();
            if (!await db.Events.AnyAsync(x => x.SourceEventId == dto.SourceEventId)) throw;
            await AcknowledgeEventAsync(dto.DeviceId, dto.SourceEventId);
            return;
        }

        var realtimeEvent = new
        {
            eventId = record.Id.ToString(),
            dto.SourceEventId,
            dto.DeviceId,
            dto.EventType,
            dto.Severity,
            dto.State,
            dto.Message,
            dto.UptimeMs,
            record.CreatedAt,
            record.OccurredAt,
            record.SentAt,
            record.Historical,
            dto.PumpOn,
            dto.PumpLimited
        };
        try
        {
            await _realtime.SendAsync(dto.DeviceId, "DeviceStateChanged", realtimeEvent);
            await _realtime.SendAsync(dto.DeviceId, "AlertCreated", realtimeEvent);
            if (record.Historical) return;
            if (dto.EventType == "FIRE_DETECTED")
                await _realtime.SendAsync(dto.DeviceId, "FireDetected", realtimeEvent);
            var pushEventType = dto.EventType switch
            {
                "SMOKE_WARNING" => "WARNING",
                "HIGH_RISK" => "HIGH_RISK",
                "FIRE_DETECTED" => "FIRE",
                "FIRE_SUPPRESSING" => "SUPPRESSING",
                "FIRE_CLEARED" => "POST_FIRE",
                "PUMP_RUNTIME_LIMIT" => "PUMP_RUNTIME_LIMIT",
                _ => null
            };
            if (pushEventType is not null && previousEventType != dto.EventType)
                await _push.SendEventAsync(pushEventType, record.Id.ToString());
        }
        finally
        {
            if (dto.SourceEventId is not null)
                await AcknowledgeEventAsync(dto.DeviceId, dto.SourceEventId);
        }
    }

    private async Task AcknowledgeEventAsync(string deviceId, string sourceEventId)
    {
        if (!_client.IsConnected) return;
        var message = new MqttApplicationMessageBuilder()
            .WithTopic($"iot/fire/device/{deviceId}/event-ack")
            .WithPayload(sourceEventId)
            .WithQualityOfServiceLevel(MQTTnet.Protocol.MqttQualityOfServiceLevel.AtMostOnce)
            .Build();
        await _client.PublishAsync(message);
    }

    private async Task HandleCommandResponseAsync(string topicDeviceCode, string payload)
    {
        var dto = JsonSerializer.Deserialize<CommandResponseDto>(payload, JsonOptions);
        if (dto is null || string.IsNullOrWhiteSpace(dto.CommandId)) return;
        if (!string.Equals(dto.DeviceId, topicDeviceCode, StringComparison.Ordinal))
        {
            _logger.LogWarning("Ignored command response with mismatched deviceId on {DeviceCode}", topicDeviceCode);
            return;
        }

        await using var scope = _scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var normalizedStatus = dto.Status.Equals("EXECUTED", StringComparison.OrdinalIgnoreCase)
            ? "ACKNOWLEDGED"
            : dto.Status.ToUpperInvariant();
        if (normalizedStatus is not ("ACKNOWLEDGED" or "APPLIED" or "REJECTED" or "FAILED")) return;
        var responseReason = dto.Reason ?? dto.Message;
        var now = DateTime.UtcNow;
        var timeoutSeconds = _config.GetValue("CommandTimeoutSeconds", 15);
        var cutoff = now.AddSeconds(-timeoutSeconds);
        var updated = await db.Commands
            .Where(x => x.CommandId == dto.CommandId && x.Device!.DeviceCode == topicDeviceCode &&
                        x.CommandType == dto.Command && x.RequestedAt >= cutoff &&
                        (x.Status == "SENT" || x.Status == "PENDING"))
            .ExecuteUpdateAsync(changes => changes.SetProperty(x => x.Status, normalizedStatus)
                .SetProperty(x => x.Reason, responseReason).SetProperty(x => x.ExecutedAt, now));
        if (updated == 0) return;
        await _realtime.SendAsync(dto.DeviceId, "CommandStatusChanged", new
        {
            dto.DeviceId,
            dto.CommandId,
            dto.Command,
            status = normalizedStatus,
            reason = responseReason
        });
    }

    private async Task MarkOfflineDevicesAsync(CancellationToken ct)
    {
        var timeoutSeconds = int.TryParse(_config["DeviceOfflineSeconds"], out var s) ? s : 10;
        var cutoff = DateTime.UtcNow.AddSeconds(-timeoutSeconds);

        await using var scope = _scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var candidates = await db.Devices.Where(x => x.Status == "ONLINE" && x.LastSeen < cutoff).ToListAsync(ct);
        var devices = candidates.Where(device =>
            !_lastTelemetryReceivedAt.TryGetValue(device.DeviceCode, out var runtimeLastSeen) || runtimeLastSeen < cutoff).ToList();
        var offlineEvents = new Dictionary<int, EventRecord>();
        foreach (var d in devices)
        {
            _onlineDevices.TryRemove(d.DeviceCode, out _);
            d.Status = "OFFLINE";
            d.UpdatedAt = DateTime.UtcNow;
            var offlineEvent = new EventRecord
            {
                DeviceId = d.Id,
                EventType = "DEVICE_OFFLINE",
                Severity = "WARNING",
                State = d.CurrentState,
                Message = "No telemetry within timeout"
            };
            db.Events.Add(offlineEvent);
            offlineEvents[d.Id] = offlineEvent;
        }
        if (devices.Count > 0)
        {
            await db.SaveChangesAsync(ct);
            foreach (var d in devices)
            {
                _logger.LogWarning("Device {DeviceCode} is OFFLINE; last seen {LastSeen}", d.DeviceCode, d.LastSeen);
                await _realtime.SendAsync(d.DeviceCode, "DeviceConnectionChanged", new
                {
                    deviceId = d.DeviceCode,
                    status = "OFFLINE",
                    online = false,
                    lastSeen = d.LastSeen
                }, ct);
                await _push.SendEventAsync("DEVICE_OFFLINE", offlineEvents[d.Id].Id.ToString(), ct);
            }
        }
    }

    private void LogPersistenceFailure(string deviceId, Exception exception)
    {
        var now = DateTime.UtcNow;
        var logAtErrorLevel = false;
        _lastPersistenceErrorLoggedAt.AddOrUpdate(deviceId,
            _ => { logAtErrorLevel = true; return now; },
            (_, previous) =>
            {
                if (now - previous < TimeSpan.FromMinutes(1)) return previous;
                logAtErrorLevel = true;
                return now;
            });

        if (logAtErrorLevel)
            _logger.LogError(exception,
                "Telemetry persistence failed for {DeviceCode}; MQTT and SignalR continue, and persistence will retry",
                deviceId);
        else
            _logger.LogDebug("Telemetry persistence still unavailable for {DeviceCode}: {Message}",
                deviceId, exception.Message);
    }

    private async Task MarkTimedOutCommandsAsync(CancellationToken ct)
    {
        var timeoutSeconds = int.TryParse(_config["CommandTimeoutSeconds"], out var s) ? s : 15;
        var cutoff = DateTime.UtcNow.AddSeconds(-timeoutSeconds);

        await using var scope = _scopeFactory.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var commands = await db.Commands
            .Include(x => x.Device)
            .Where(x => (x.Status == "SENT" || x.Status == "PENDING") && x.RequestedAt < cutoff)
            .ToListAsync(ct);

        foreach (var command in commands)
        {
            const string reason = "No command response received before timeout";
            var now = DateTime.UtcNow;
            var changed = await db.Commands
                .Where(x => x.Id == command.Id && (x.Status == "SENT" || x.Status == "PENDING"))
                .ExecuteUpdateAsync(set => set.SetProperty(x => x.Status, "TIMEOUT")
                    .SetProperty(x => x.Reason, reason).SetProperty(x => x.ExecutedAt, now), ct);
            if (changed == 0) continue;
            await _realtime.SendAsync(command.Device?.DeviceCode, "CommandStatusChanged", new
            {
                deviceId = command.Device?.DeviceCode,
                commandId = command.CommandId,
                command = command.CommandType,
                status = "TIMEOUT",
                reason
            }, ct);
        }
    }

    public async Task PublishCommandAsync(string deviceCode, string commandId, string command, string? bootId, DateTime deadline, bool verifiedOnSite,
        CancellationToken ct = default)
    {
        if (!_client.IsConnected) throw new InvalidOperationException("MQTT broker is offline");

        var expiresAt = new DateTimeOffset(deadline).ToUnixTimeSeconds();
        var payload = JsonSerializer.Serialize(new { commandId, command, bootId, expiresAt, verifiedOnSite });
        var message = new MqttApplicationMessageBuilder()
            .WithTopic($"iot/fire/device/{deviceCode}/command")
            .WithPayload(payload)
            .WithQualityOfServiceLevel(MQTTnet.Protocol.MqttQualityOfServiceLevel.AtLeastOnce)
            .Build();

        await _client.PublishAsync(message, ct);
        _logger.LogInformation("Command {CommandId} ({Command}) sent to {DeviceCode}", commandId, command, deviceCode);
    }
}
