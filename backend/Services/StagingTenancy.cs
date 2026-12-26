using System.Security.Claims;
using IotFire.Api.Data;
using IotFire.Api.Hubs;
using Microsoft.AspNetCore.SignalR;
using Microsoft.EntityFrameworkCore;

namespace IotFire.Api.Services;

public sealed record StageDevice(string Code, string RoomId, string Room, string HomeId, string Home, string Origin, string Role);

public sealed class StagingTenancy(AppDbContext db, IConfiguration config)
{
    public bool Enabled => config.GetValue<bool>("Staging:Tenancy");

    public IQueryable<StageDevice> Devices(ClaimsPrincipal user) =>
        db.Database.SqlQuery<StageDevice>($"""
            SELECT d.code AS "Code", r.id AS "RoomId", r.name AS "Room", h.id AS "HomeId",
                   h.name AS "Home", d.origin AS "Origin", m.role AS "Role"
            FROM antam_stage.device d JOIN antam_stage.room r ON r.id=d.room_id
            JOIN antam_stage.home h ON h.id=r.home_id JOIN antam_stage.member m ON m.home_id=h.id
            JOIN public."Users" u ON u."Id"=m.user_id WHERE u."Username"={user.Identity?.Name}
            """);

    public IQueryable<string> Codes(ClaimsPrincipal user, bool mutate = false)
    {
        var owned = Devices(user);
        if (mutate) owned = owned.Where(x => x.Role == "Owner" || x.Role == "Operator");
        return owned.Select(x => x.Code);
    }

    public Task<bool> Allows(ClaimsPrincipal user, string code, bool mutate = false, CancellationToken ct = default) =>
        Enabled ? Codes(user, mutate).ContainsAsync(code, ct) : Task.FromResult(true);

    public Task<bool> AcceptsIngress(string code)
    {
        var source = code.StartsWith("SIM-", StringComparison.Ordinal)
            ? "SIMULATED"
            : code == config["Staging:BenchDevice"] ? "REAL_DEVICE" : null;
        if (source is null) return Task.FromResult(false);
        return db.Database.SqlQuery<int>($"""
        SELECT 1 AS "Value" FROM antam_stage.device WHERE code={code} AND origin={source}
        """).AnyAsync();
    }

    public Task<int> Move(ClaimsPrincipal user, string device, string room, CancellationToken ct) =>
        db.Database.ExecuteSqlInterpolatedAsync($"""
            WITH allowed AS (
                SELECT d.code, d.room_id FROM antam_stage.device d JOIN antam_stage.room old ON old.id=d.room_id
                JOIN antam_stage.room target ON target.id={room} AND target.home_id=old.home_id
                JOIN antam_stage.member m ON m.home_id=old.home_id AND m.role='Owner'
                JOIN public."Users" u ON u."Id"=m.user_id
                WHERE d.code={device} AND u."Username"={user.Identity?.Name} AND d.room_id<>target.id
                FOR UPDATE OF d
            ), moved AS (
                UPDATE antam_stage.device d SET room_id={room} FROM allowed a WHERE d.code=a.code
                RETURNING d.code, a.room_id
            )
            INSERT INTO antam_stage.device_audit(code,from_room,to_room,actor)
            SELECT code,room_id,{room},{user.Identity?.Name} FROM moved
            """, ct);
}

public sealed class DeviceRealtime(IHubContext<IotHub> hub, IServiceScopeFactory scopes, IConfiguration config)
{
    public async Task SendAsync(string? device, string method, object payload, CancellationToken ct = default)
    {
        if (!config.GetValue<bool>("Staging:Tenancy"))
        {
            await hub.Clients.All.SendAsync(method, payload, ct);
            return;
        }
        if (device is null) return;
        await using var scope = scopes.CreateAsyncScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        var users = await db.Database.SqlQuery<string>($"""
            SELECT u."Username" AS "Value" FROM antam_stage.device d JOIN antam_stage.room r ON r.id=d.room_id
            JOIN antam_stage.member m ON m.home_id=r.home_id JOIN public."Users" u ON u."Id"=m.user_id
            WHERE d.code={device}
            """).ToArrayAsync(ct);
        if (users.Length > 0)
            await hub.Clients.Users(users).SendAsync(method, payload, ct);
    }
}

public sealed class UsernameHubIdentity : IUserIdProvider
{
    public string? GetUserId(HubConnectionContext connection) => connection.User?.Identity?.Name;
}
