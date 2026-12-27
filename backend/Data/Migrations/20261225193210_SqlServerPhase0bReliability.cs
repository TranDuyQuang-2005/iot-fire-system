using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IotFire.Api.Data.Migrations
{
    /// <inheritdoc />
    public partial class SqlServerPhase0bReliability : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AlterColumn<double>(
                name: "TemperatureRate",
                table: "SensorReadings",
                type: "float",
                nullable: true,
                oldClrType: typeof(double),
                oldType: "float");

            migrationBuilder.AddColumn<string>(
                name: "DhtQuality",
                table: "SensorReadings",
                type: "nvarchar(10)",
                maxLength: 10,
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "PumpLimitReason",
                table: "SensorReadings",
                type: "nvarchar(40)",
                maxLength: 40,
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpLimited",
                table: "SensorReadings",
                type: "bit",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "Historical",
                table: "Events",
                type: "bit",
                nullable: false,
                defaultValue: false);

            migrationBuilder.AddColumn<DateTime>(
                name: "OccurredAt",
                table: "Events",
                type: "datetime2",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpLimited",
                table: "Events",
                type: "bit",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpOn",
                table: "Events",
                type: "bit",
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "SourceEventId",
                table: "Events",
                type: "nvarchar(150)",
                maxLength: 150,
                nullable: true);

            migrationBuilder.AddColumn<long>(
                name: "SourceUptimeMs",
                table: "Events",
                type: "bigint",
                nullable: true);

            migrationBuilder.CreateIndex(
                name: "IX_Events_SourceEventId",
                table: "Events",
                column: "SourceEventId",
                unique: true,
                filter: "[SourceEventId] IS NOT NULL");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_Events_SourceEventId",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "DhtQuality",
                table: "SensorReadings");

            migrationBuilder.DropColumn(
                name: "PumpLimitReason",
                table: "SensorReadings");

            migrationBuilder.DropColumn(
                name: "PumpLimited",
                table: "SensorReadings");

            migrationBuilder.DropColumn(
                name: "Historical",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "OccurredAt",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "PumpLimited",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "PumpOn",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "SourceEventId",
                table: "Events");

            migrationBuilder.DropColumn(
                name: "SourceUptimeMs",
                table: "Events");

            migrationBuilder.AlterColumn<double>(
                name: "TemperatureRate",
                table: "SensorReadings",
                type: "float",
                nullable: false,
                defaultValue: 0.0,
                oldClrType: typeof(double),
                oldType: "float",
                oldNullable: true);
        }
    }
}
