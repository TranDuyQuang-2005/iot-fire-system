using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IotFire.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class DurableReliability : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<DateTime>(
                name: "SentAt",
                table: "Events",
                type: "datetime2",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "VerifiedOnSite",
                table: "Commands",
                type: "bit",
                nullable: false,
                defaultValue: false);

            migrationBuilder.CreateTable(
                name: "TelemetryWatermarks",
                columns: table => new
                {
                    DeviceCode = table.Column<string>(type: "nvarchar(100)", maxLength: 100, nullable: false),
                    Revision = table.Column<long>(type: "bigint", nullable: false),
                    BootId = table.Column<string>(type: "nvarchar(16)", maxLength: 16, nullable: true),
                    BootEpoch = table.Column<long>(type: "bigint", nullable: true),
                    Sequence = table.Column<long>(type: "bigint", nullable: true),
                    BootStartedAtUnix = table.Column<long>(type: "bigint", nullable: true),
                    AcceptedAt = table.Column<DateTime>(type: "datetime2", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_TelemetryWatermarks", x => x.DeviceCode);
                });
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "TelemetryWatermarks");

            migrationBuilder.DropColumn(
                name: "SentAt",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "VerifiedOnSite",
                table: "Commands");
        }
    }
}
