using IotFire.Api.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Controllers;

[ApiController]
[Authorize]
[Route("api/staging")]
public sealed class StagingController(StagingTenancy tenancy) : ControllerBase
{
    [HttpGet("devices")]
    public async Task<IActionResult> Devices(CancellationToken ct) =>
        tenancy.Enabled ? Ok(await tenancy.Devices(User).OrderBy(x => x.Home).ThenBy(x => x.Room).ThenBy(x => x.Code).ToListAsync(ct)) : NotFound();

    [HttpPut("devices/{device}/room/{room}")]
    public async Task<IActionResult> Move(string device, string room, CancellationToken ct) =>
        tenancy.Enabled && await tenancy.Move(User, device, room, ct) == 1 ? NoContent() : NotFound();
}
