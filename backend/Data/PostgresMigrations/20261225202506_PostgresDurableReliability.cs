using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IotFire.Api.Data.PostgresMigrations
{
    /// <inheritdoc />
    public partial class PostgresDurableReliability : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.AddColumn<DateTime>(
                name: "SentAt",
                table: "Events",
                type: "timestamp with time zone",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "VerifiedOnSite",
                table: "Commands",
                type: "boolean",
                nullable: false,
                defaultValue: false);

            migrationBuilder.CreateTable(
                name: "TelemetryWatermarks",
                columns: table => new
                {
                    DeviceCode = table.Column<string>(type: "character varying(100)", maxLength: 100, nullable: false),
                    Revision = table.Column<long>(type: "bigint", nullable: false),
                    BootId = table.Column<string>(type: "character varying(16)", maxLength: 16, nullable: true),
                    BootEpoch = table.Column<long>(type: "bigint", nullable: true),
                    Sequence = table.Column<long>(type: "bigint", nullable: true),
                    BootStartedAtUnix = table.Column<long>(type: "bigint", nullable: true),
                    AcceptedAt = table.Column<DateTime>(type: "timestamp with time zone", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_TelemetryWatermarks", x => x.DeviceCode);
                });

            migrationBuilder.Sql("""
                ALTER TABLE public."TelemetryWatermarks" ENABLE ROW LEVEL SECURITY;
                CREATE FUNCTION public.ingest_iot_fire_event(
                    p_device_id integer, p_source_id text, p_event_type text, p_severity text,
                    p_state text, p_message text, p_uptime bigint, p_occurred_at timestamptz,
                    p_historical boolean, p_pump_on boolean, p_pump_limited boolean, p_sent_at timestamptz
                ) RETURNS TABLE (event_id bigint, inserted boolean) LANGUAGE plpgsql
                SET search_path = public, pg_temp AS $$
                DECLARE result_id bigint; is_new boolean;
                BEGIN
                    SELECT e.event_id, e.inserted INTO result_id, is_new
                    FROM public.ingest_iot_fire_event(p_device_id, p_source_id, p_event_type,
                        p_severity, p_state, p_message, p_uptime, p_occurred_at, p_historical,
                        p_pump_on, p_pump_limited) e;
                    IF is_new THEN
                        UPDATE public."Events" SET "SentAt" = p_sent_at WHERE "Id" = result_id;
                    END IF;
                    RETURN QUERY SELECT result_id, is_new;
                END;
                $$;
                REVOKE ALL ON FUNCTION public.ingest_iot_fire_event(
                    integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean, timestamptz) FROM PUBLIC;
                DO $$ BEGIN
                    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'service_role') THEN
                        GRANT EXECUTE ON FUNCTION public.ingest_iot_fire_event(
                            integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean, timestamptz) TO service_role;
                    END IF;
                END $$;
                """);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.Sql("DROP FUNCTION public.ingest_iot_fire_event(integer, text, text, text, text, text, bigint, timestamptz, boolean, boolean, boolean, timestamptz);");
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
