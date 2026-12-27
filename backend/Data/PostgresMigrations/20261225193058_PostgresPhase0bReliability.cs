using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IotFire.Api.Data.PostgresMigrations
{
    /// <inheritdoc />
    public partial class PostgresPhase0bReliability : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AlterColumn<double>(
                name: "TemperatureRate",
                table: "SensorReadings",
                type: "double precision",
                nullable: true,
                oldClrType: typeof(double),
                oldType: "double precision");

            migrationBuilder.AddColumn<string>(
                name: "DhtQuality",
                table: "SensorReadings",
                type: "character varying(10)",
                maxLength: 10,
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "PumpLimitReason",
                table: "SensorReadings",
                type: "character varying(40)",
                maxLength: 40,
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpLimited",
                table: "SensorReadings",
                type: "boolean",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "Historical",
                table: "Events",
                type: "boolean",
                nullable: false,
                defaultValue: false);

            migrationBuilder.AddColumn<DateTime>(
                name: "OccurredAt",
                table: "Events",
                type: "timestamp with time zone",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpLimited",
                table: "Events",
                type: "boolean",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "PumpOn",
                table: "Events",
                type: "boolean",
                nullable: true);

            migrationBuilder.AddColumn<string>(
                name: "SourceEventId",
                table: "Events",
                type: "character varying(150)",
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
                unique: true);


            migrationBuilder.Sql("""
                CREATE FUNCTION public.ingest_iot_fire_event(
                    p_device_id integer, p_source_id text, p_event_type text, p_severity text,
                    p_state text, p_message text, p_uptime bigint, p_occurred_at timestamptz,
                    p_historical boolean, p_pump_on boolean, p_pump_limited boolean
                ) RETURNS TABLE (event_id bigint, inserted boolean) LANGUAGE plpgsql
                SET search_path = public, pg_temp AS $$
                DECLARE stored_id bigint;
                BEGIN
                    INSERT INTO public."Events" ("DeviceId", "SourceEventId", "EventType", "Severity",
                        "State", "Message", "SourceUptimeMs", "OccurredAt", "Historical", "PumpOn",
                        "PumpLimited", "CreatedAt")
                    VALUES (p_device_id, p_source_id, p_event_type, p_severity, p_state, p_message,
                        p_uptime, p_occurred_at, p_historical, p_pump_on, p_pump_limited, now())
                    ON CONFLICT ("SourceEventId") DO NOTHING
                    RETURNING "Id" INTO stored_id;

                    IF stored_id IS NOT NULL THEN
                        IF p_severity IN ('CRITICAL', 'HIGH', 'WARNING') THEN
                            INSERT INTO public."Alerts" ("DeviceId", "Type", "Severity", "Message",
                                "IsAcknowledged", "CreatedAt")
                            VALUES (p_device_id, p_event_type, p_severity, p_message, false, now());
                        END IF;
                        RETURN QUERY SELECT stored_id, true;
                    ELSE
                        RETURN QUERY SELECT "Id", false FROM public."Events"
                            WHERE "SourceEventId" = p_source_id AND "DeviceId" = p_device_id;
                    END IF;
                END;
                $$;
                REVOKE ALL ON FUNCTION public.ingest_iot_fire_event(
                    integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean)
                    FROM PUBLIC;
                DO $$ BEGIN
                    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'service_role') THEN
                        GRANT EXECUTE ON FUNCTION public.ingest_iot_fire_event(
                            integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean)
                            TO service_role;
                    END IF;
                END $$;
                """);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql("DROP FUNCTION public.ingest_iot_fire_event(integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean);");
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
                type: "double precision",
                nullable: false,
                defaultValue: 0.0,
                oldClrType: typeof(double),
                oldType: "double precision",
                oldNullable: true);
        }
    }
}
