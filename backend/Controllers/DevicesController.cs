using System.Security.Claims;
using IotFire.Api.Data;
using IotFire.Api.DTOs;
using IotFire.Api.Models;
using IotFire.Api.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Controllers;

[ApiController]
[Route("api/devices")]
[Authorize]
public sealed class DevicesController(
    AppDbContext db,
    IIotCommandPublisher publisher,
    DeviceTelemetryState runtime,
    StagingTenancy tenancy,
    IConfiguration configuration,
    ILogger<DevicesController> logger) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetDevices()
    {
        var q = db.Devices.AsQueryable();
        if (tenancy.Enabled)
        {
            var allowed = tenancy.Codes(User);
            q = q.Where(x => allowed.Contains(x.DeviceCode));
        }
        var devices = await q.OrderBy(x => x.DeviceCode).ToListAsync();
        if (tenancy.Enabled)
        {
            Response.Headers.Append("X-AnTam-Staging", "tenancy");
            Response.Headers.Append("X-AnTam-Server-Time", DateTimeOffset.UtcNow.ToUnixTimeMilliseconds().ToString());
        }
        return Ok(devices);
    }

    [HttpGet("{deviceCode}")]
    public async Task<IActionResult> GetDevice(string deviceCode)
    {
        if (!await tenancy.Allows(User, deviceCode)) return NotFound();
        var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode);
        return device is null ? NotFound() : Ok(device);
    }

    [HttpGet("{deviceCode}/latest")]
    public async Task<IActionResult> GetLatest(string deviceCode)
    {
        if (!await tenancy.Allows(User, deviceCode)) return NotFound();
        var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode);
        if (device is null) return NotFound();

        var live = runtime.Latest(deviceCode);
        if (live is not null && live.ReceivedAt >= DateTime.UtcNow.AddSeconds(-OfflineSeconds))
        {
            device.Status = "ONLINE";
            device.LastSeen = live.ReceivedAt;
            var readingDto = live.Reading;
            return Ok(new { device, reading = new
            {
                readingDto.DeviceId, readingDto.Temperature, readingDto.Humidity, readingDto.TemperatureRate,
                readingDto.SmokeRaw, readingDto.SmokeLevel, readingDto.FlameDetected, readingDto.FlameConfirmed,
                systemState = readingDto.State, readingDto.Mode, readingDto.FanOn, readingDto.PumpOn,
                readingDto.BuzzerOn, readingDto.DhtOk, readingDto.DhtQuality, readingDto.PumpLimited,
                readingDto.PumpLimitReason, readingDto.OutboxHealth, readingDto.OutboxCorrupt, readingDto.DroppedEvents, readingDto.WifiRssi, readingDto.UptimeMs, receivedAt = live.ReceivedAt
            } });
        }
        var reading = await db.SensorReadings
            .Where(x => x.DeviceId == device.Id)
            .OrderByDescending(x => x.ReceivedAt)
            .FirstOrDefaultAsync();

        return Ok(new { device, reading });
    }

    [HttpGet("{deviceCode}/readings")]
    public async Task<IActionResult> GetReadings(
        string deviceCode,
        [FromQuery] DateTime? from,
        [FromQuery] DateTime? to,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 100)
    {
        if (!await tenancy.Allows(User, deviceCode)) return NotFound();
        page = Math.Max(1, page);
        pageSize = Math.Clamp(pageSize, 1, 500);
        var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode);
        if (device is null) return NotFound();

        var q = db.SensorReadings.Where(x => x.DeviceId == device.Id);
        if (from.HasValue) q = q.Where(x => x.ReceivedAt >= from.Value);
        if (to.HasValue) q = q.Where(x => x.ReceivedAt <= to.Value);

        var total = await q.CountAsync();
        var items = await q.OrderByDescending(x => x.ReceivedAt)
            .Skip((page - 1) * pageSize)
            .Take(pageSize)
            .ToListAsync();
        return Ok(new { total, page, pageSize, items });
    }

    [HttpPost("{deviceCode}/commands")]
    public async Task<IActionResult> SendCommand(string deviceCode, CommandRequest request, CancellationToken ct)
    {
        var allowed = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "FAN_ON", "FAN_OFF", "PUMP_ON", "PUMP_OFF", "BUZZER_ON", "BUZZER_OFF",
            "SET_AUTO_MODE", "SET_MANUAL_MODE", "RESET_ALARM"
        };
        var commandType = request.Command?.Trim().ToUpperInvariant() ?? string.Empty;
        if ((!tenancy.Enabled || commandType == "RESET_ALARM") && !User.IsInRole("ADMIN")) return Forbid();
        if (!allowed.Contains(commandType)) return BadRequest(new { message = "Command không hợp lệ" });
        if (!await tenancy.Allows(User, deviceCode, mutate: true, ct)) return NotFound();
        if (tenancy.Enabled && !deviceCode.StartsWith("SIM-", StringComparison.Ordinal)) return NotFound();

        var device = await db.Devices.SingleOrDefaultAsync(x => x.DeviceCode == deviceCode, ct);
        if (device is null) return NotFound();

        var live = runtime.Latest(deviceCode);
        if (live is null || live.ReceivedAt < DateTime.UtcNow.AddSeconds(-OfflineSeconds))
            return Conflict(new { code = "DEVICE_OFFLINE", message = "Không thể điều khiển khi thiết bị offline" });

        if (commandType == "RESET_ALARM" && (!request.VerifiedOnSite || live.Reading.BootId is null))
            return Conflict(new { code = "RESET_VERIFICATION_REQUIRED" });
        var state = live.Reading.State;
        var mode = live.Reading.Mode;
        if (commandType == "FAN_ON" && state is "FIRE" or "SUPPRESSING" or "HIGH_RISK" or "WARNING" or "POST_FIRE")
            return Conflict(new { code = "FAN_ON_NOT_ALLOWED_DURING_SAFETY_STATE" });
        if (commandType == "PUMP_OFF" && state is "FIRE" or "SUPPRESSING")
            return Conflict(new { code = "PUMP_OFF_NOT_ALLOWED_DURING_FIRE" });
        if (commandType == "PUMP_ON" && live.Reading.PumpLimited == true)
            return Conflict(new { code = live.Reading.PumpLimitReason ?? "PUMP_MAX_RUNTIME" });
        if (commandType == "PUMP_ON" && state != "NORMAL")
            return Conflict(new { code = "PUMP_ON_ONLY_ALLOWED_IN_NORMAL" });
        if ((commandType is "BUZZER_ON" or "BUZZER_OFF") && mode != "MANUAL")
            return Conflict(new
            {
                code = "BUZZER_MANUAL_MODE_REQUIRED",
                message = "Chuyển sang MANUAL để điều khiển còi"
            });
        if (commandType == "BUZZER_OFF" && state is "HIGH_RISK" or "FIRE" or "SUPPRESSING")
            return Conflict(new
            {
                code = "BUZZER_OFF_NOT_ALLOWED_DURING_SAFETY_STATE",
                message = $"Cannot disable buzzer during {state}"
            });
        if (commandType == "BUZZER_OFF" && state == "POST_FIRE")
            return Conflict(new
            {
                code = "BUZZER_OFF_NOT_ALLOWED_DURING_POST_FIRE",
                message = "Cannot disable buzzer during POST_FIRE; RESET_ALARM is required"
            });

        var record = new CommandRecord
        {
            DeviceId = device.Id,
            CommandType = commandType,
            Status = "SENT",
            RequestedBy = User.Identity?.Name ?? "unknown",
            VerifiedOnSite = commandType == "RESET_ALARM" && request.VerifiedOnSite
        };
        db.Commands.Add(record);
        await db.SaveChangesAsync(ct);

        try
        {
            var deadline = record.RequestedAt.AddSeconds(configuration.GetValue("CommandTimeoutSeconds", 15));
            await publisher.PublishCommandAsync(deviceCode, record.CommandId, record.CommandType, live.Reading.BootId, deadline, record.VerifiedOnSite, ct);
            return Accepted(new { record.CommandId, record.Status, record.CommandType });
        }
        catch (Exception ex)
        {
            await db.Commands.Where(x => x.Id == record.Id && x.Status == "SENT")
                .ExecuteUpdateAsync(set => set.SetProperty(x => x.Status, "FAILED")
                    .SetProperty(x => x.Reason, "MQTT broker is unavailable"), ct);
            logger.LogError(ex, "Failed to publish command {CommandId} to {DeviceCode}", record.CommandId, deviceCode);
            return StatusCode(503, new { message = "MQTT unavailable", record.CommandId });
        }
    }

    private int OfflineSeconds => configuration.GetValue("DeviceOfflineSeconds", 10);

    [HttpGet("{deviceCode}/commands/{commandId}")]
    public async Task<IActionResult> GetCommand(string deviceCode, string commandId, CancellationToken ct)
    {
        if (!tenancy.Enabled && !User.IsInRole("ADMIN")) return Forbid();
        if (!await tenancy.Allows(User, deviceCode, ct: ct)) return NotFound();
        var record = await db.Commands.AsNoTracking().SingleOrDefaultAsync(
            item => item.CommandId == commandId && item.Device!.DeviceCode == deviceCode, ct);
        return record is null ? NotFound() : Ok(new
        {
            deviceId = deviceCode, record.CommandId, command = record.CommandType, record.Status, record.Reason
        });
    }

    [HttpPut("{deviceCode}/mode")]
    public Task<IActionResult> SetMode(string deviceCode, ModeRequest request, CancellationToken ct)
    {
        var command = request.Mode.Equals("AUTO", StringComparison.OrdinalIgnoreCase)
            ? "SET_AUTO_MODE"
            : request.Mode.Equals("MANUAL", StringComparison.OrdinalIgnoreCase)
                ? "SET_MANUAL_MODE"
                : string.Empty;

        if (string.IsNullOrEmpty(command)) return Task.FromResult<IActionResult>(BadRequest(new { message = "Mode phải là AUTO hoặc MANUAL" }));
        return SendCommand(deviceCode, new CommandRequest { Command = command }, ct);
    }

    [HttpPost("{deviceCode}/reset-alarm")]
    [Authorize(Roles = "ADMIN")]
    public Task<IActionResult> ResetAlarm(string deviceCode, ResetRequest request, CancellationToken ct) =>
        SendCommand(deviceCode, new CommandRequest { Command = "RESET_ALARM", VerifiedOnSite = request.VerifiedOnSite }, ct);
}
