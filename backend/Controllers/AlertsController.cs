using IotFire.Api.Data;
using IotFire.Api.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Controllers;

[ApiController]
[Route("api/alerts")]
[Authorize]
public sealed class AlertsController(AppDbContext db, StagingTenancy tenancy) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Get(
        [FromQuery] string? deviceId,
        [FromQuery] string? severity,
        [FromQuery] bool? acknowledged,
        [FromQuery] DateTime? from,
        [FromQuery] DateTime? to,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 100)
    {
        page = Math.Max(1, page);
        pageSize = Math.Clamp(pageSize, 1, 500);
        var q = db.Alerts.Include(x => x.Device).AsQueryable();
        if (tenancy.Enabled)
        {
            var allowed = tenancy.Codes(User);
            q = q.Where(x => allowed.Contains(x.Device!.DeviceCode));
        }
        if (!string.IsNullOrWhiteSpace(deviceId)) q = q.Where(x => x.Device!.DeviceCode == deviceId);
        if (!string.IsNullOrWhiteSpace(severity)) q = q.Where(x => x.Severity == severity);
        if (acknowledged.HasValue) q = q.Where(x => x.IsAcknowledged == acknowledged.Value);
        if (from.HasValue) q = q.Where(x => x.CreatedAt >= from.Value);
        if (to.HasValue) q = q.Where(x => x.CreatedAt <= to.Value);
        Response.Headers.Append("X-Total-Count", (await q.CountAsync()).ToString());
        return Ok(await q.OrderByDescending(x => x.CreatedAt)
            .Skip((page - 1) * pageSize).Take(pageSize).ToListAsync());
    }

    [HttpPost("{id:long}/acknowledge")]
    public async Task<IActionResult> Acknowledge(long id)
    {
        var q = db.Alerts.AsQueryable();
        if (tenancy.Enabled)
        {
            var allowed = tenancy.Codes(User, mutate: true);
            q = q.Where(x => allowed.Contains(x.Device!.DeviceCode));
        }
        var alert = await q.SingleOrDefaultAsync(x => x.Id == id);
        if (alert is null) return NotFound();
        alert.IsAcknowledged = true;
        alert.AcknowledgedAt = DateTime.UtcNow;
        alert.AcknowledgedBy = User.Identity?.Name;
        await db.SaveChangesAsync();
        return Ok(alert);
    }

    [HttpPut("{id:long}/acknowledge")]
    [ApiExplorerSettings(IgnoreApi = true)]
    public Task<IActionResult> AcknowledgeLegacy(long id) => Acknowledge(id);
}
