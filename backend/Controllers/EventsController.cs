using IotFire.Api.Data;
using IotFire.Api.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Controllers;

[ApiController]
[Route("api/events")]
[Authorize]
public sealed class EventsController(AppDbContext db, StagingTenancy tenancy) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Get(
        [FromQuery] string? deviceId,
        [FromQuery] string? eventType,
        [FromQuery] string? severity,
        [FromQuery] DateTime? from,
        [FromQuery] DateTime? to,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 100)
    {
        page = Math.Max(1, page);
        pageSize = Math.Clamp(pageSize, 1, 500);
        var q = db.Events.Include(x => x.Device).AsQueryable();
        if (tenancy.Enabled)
        {
            var allowed = tenancy.Codes(User);
            q = q.Where(x => allowed.Contains(x.Device!.DeviceCode));
        }
        if (!string.IsNullOrWhiteSpace(deviceId)) q = q.Where(x => x.Device!.DeviceCode == deviceId);
        if (!string.IsNullOrWhiteSpace(eventType)) q = q.Where(x => x.EventType == eventType);
        if (!string.IsNullOrWhiteSpace(severity)) q = q.Where(x => x.Severity == severity);
        if (from.HasValue) q = q.Where(x => x.CreatedAt >= from.Value);
        if (to.HasValue) q = q.Where(x => x.CreatedAt <= to.Value);
        Response.Headers.Append("X-Total-Count", (await q.CountAsync()).ToString());
        return Ok(await q.OrderByDescending(x => x.CreatedAt)
            .Skip((page - 1) * pageSize).Take(pageSize).ToListAsync());
    }

    [HttpGet("{id:long}")]
    public async Task<IActionResult> GetById(long id)
    {
        var q = db.Events.Include(x => x.Device).AsQueryable();
        if (tenancy.Enabled)
        {
            var allowed = tenancy.Codes(User);
            q = q.Where(x => allowed.Contains(x.Device!.DeviceCode));
        }
        var item = await q.SingleOrDefaultAsync(x => x.Id == id);
        return item is null ? NotFound() : Ok(item);
    }
}
