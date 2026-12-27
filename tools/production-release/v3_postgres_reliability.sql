START TRANSACTION;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
SET LOCAL search_path = public, pg_temp;
LOCK TABLE public."__EFMigrationsHistory" IN SHARE ROW EXCLUSIVE MODE;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "SensorReadings" ALTER COLUMN "TemperatureRate" DROP NOT NULL;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "SensorReadings" ADD "DhtQuality" character varying(10);
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "SensorReadings" ADD "PumpLimitReason" character varying(40);
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "SensorReadings" ADD "PumpLimited" boolean;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "Historical" boolean NOT NULL DEFAULT FALSE;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "OccurredAt" timestamp with time zone;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "PumpLimited" boolean;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "PumpOn" boolean;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "SourceEventId" character varying(150);
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    ALTER TABLE "Events" ADD "SourceUptimeMs" bigint;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    CREATE UNIQUE INDEX "IX_Events_SourceEventId" ON "Events" ("SourceEventId");
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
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
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225193058_PostgresPhase0bReliability') THEN
    INSERT INTO "__EFMigrationsHistory" ("MigrationId", "ProductVersion")
    VALUES ('20261225193058_PostgresPhase0bReliability', '9.0.23');
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225202506_PostgresDurableReliability') THEN
    ALTER TABLE "Events" ADD "SentAt" timestamp with time zone;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225202506_PostgresDurableReliability') THEN
    ALTER TABLE "Commands" ADD "VerifiedOnSite" boolean NOT NULL DEFAULT FALSE;
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225202506_PostgresDurableReliability') THEN
    CREATE TABLE "TelemetryWatermarks" (
        "DeviceCode" character varying(100) NOT NULL,
        "Revision" bigint NOT NULL,
        "BootId" character varying(16),
        "BootEpoch" bigint,
        "Sequence" bigint,
        "BootStartedAtUnix" bigint,
        "AcceptedAt" timestamp with time zone NOT NULL,
        CONSTRAINT "PK_TelemetryWatermarks" PRIMARY KEY ("DeviceCode")
    );
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225202506_PostgresDurableReliability') THEN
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
    END IF;
END $EF$;

DO $EF$
BEGIN
    IF NOT EXISTS(SELECT 1 FROM "__EFMigrationsHistory" WHERE "MigrationId" = '20261225202506_PostgresDurableReliability') THEN
    INSERT INTO "__EFMigrationsHistory" ("MigrationId", "ProductVersion")
    VALUES ('20261225202506_PostgresDurableReliability', '9.0.23');
    END IF;
END $EF$;
DO $release$
BEGIN
  IF (select count(*) from public."__EFMigrationsHistory" where "MigrationId" in
      ('20261225193058_PostgresPhase0bReliability','20261225202506_PostgresDurableReliability')) <> 2
     OR to_regclass('public."TelemetryWatermarks"') is null
     OR NOT EXISTS (select 1 from pg_index where indexrelid = to_regclass('public."IX_Events_SourceEventId"') and indisunique and indisvalid)
     OR (select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
         where n.nspname='public' and p.proname='ingest_iot_fire_event') <> 2
  THEN RAISE EXCEPTION 'V3 release catalogue verification failed'; END IF;
END $release$;
COMMIT;
