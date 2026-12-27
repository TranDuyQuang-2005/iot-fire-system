// Exercise the generated migration with synthetic legacy rows on an isolated PostgreSQL.
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { mkdtemp, readFile } from 'node:fs/promises';
import { createServer } from 'node:net';
import { createRequire } from 'node:module';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [dependencyDir, baselineSql, upgradeSql] = process.argv.slice(2);
const require = createRequire(path.resolve(dependencyDir, 'package.json'));
const { default: EmbeddedPostgres } = await import(pathToFileURL(require.resolve('embedded-postgres')));
const temp = await mkdtemp(path.join(os.tmpdir(), 'antam-release-audit-'));
const socket = createServer();
await new Promise(resolve => socket.listen(0, '127.0.0.1', resolve));
const port = socket.address().port;
await new Promise(resolve => socket.close(resolve));
const postgres = new EmbeddedPostgres({ databaseDir: path.join(temp,'pg'), port,
  user: 'check_admin', password: randomBytes(24).toString('hex'),
  postgresFlags: ['-c','listen_addresses=127.0.0.1'], onLog:()=>{}, onError:()=>{} });
let db, started = false;
const readSql = async file => (await readFile(file, 'utf8')).replace(/^\uFEFF/, '');

try {
  await postgres.initialise();
  await postgres.start();
  started = true;
  await postgres.createDatabase('antam_release_audit');
  db = postgres.getPgClient('antam_release_audit');
  await db.connect();
  await db.query('CREATE ROLE service_role BYPASSRLS; CREATE ROLE anon; CREATE ROLE authenticated');
  await db.query(await readSql(baselineSql));
  await db.query(`INSERT INTO "Devices" ("DeviceCode","Name","Status","CurrentState","CurrentMode","CreatedAt","UpdatedAt")
    VALUES ('FIXTURE-RELEASE','Fixture release','OFFLINE','NORMAL','AUTO',now(),now())`);
  await db.query(`INSERT INTO "Events" ("DeviceId","EventType","Severity","State","Message","CreatedAt")
    VALUES (1,'LEGACY_EVENT','INFO','NORMAL','synthetic fixture',now())`);
  await db.query(`INSERT INTO "Commands" ("CommandId","DeviceId","CommandType","Status","RequestedBy","RequestedAt")
    VALUES ('ffffffffffffffffffffffffffffffff',1,'RESET_ALARM','FAILED','synthetic',now())`);

  const upgrade = await readSql(upgradeSql);
  await db.query(upgrade);
  await db.query(upgrade);
  const version = (await db.query('SHOW server_version')).rows[0].server_version;
  console.log('PASS additive migration applied to legacy-shaped PostgreSQL and reran idempotently (' + version + ')');
  const preserved = await db.query(`SELECT "Historical", "SourceEventId" FROM "Events" WHERE "EventType"='LEGACY_EVENT'`);
  assert.deepEqual(preserved.rows, [{Historical:false,SourceEventId:null}]);
  assert.equal((await db.query(`SELECT "VerifiedOnSite" AS valid FROM "Commands" WHERE "Id"=1`)).rows[0].valid,false);
  const schema = await db.query(`SELECT is_nullable FROM information_schema.columns
    WHERE table_schema='public' AND table_name='SensorReadings' AND column_name='TemperatureRate'`);
  assert.deepEqual(schema.rows,[{is_nullable:'YES'}]);
  console.log('PASS legacy event and command preserved; unavailable temperature rate is nullable');

  const signature = 'public.ingest_iot_fire_event(integer,text,text,text,text,text,bigint,timestamptz,boolean,boolean,boolean,timestamptz)';
  for (const role of ['anon','authenticated','service_role']) {
    const result = await db.query(`SELECT has_function_privilege($1,$2,'EXECUTE') AS allowed`, [role,signature]);
    assert.equal(result.rows[0].allowed,role==='service_role');
  }
  const watermarkRls = await db.query(`SELECT relrowsecurity FROM pg_class WHERE oid='public."TelemetryWatermarks"'::regclass`);
  assert.deepEqual(watermarkRls.rows,[{relrowsecurity:true}]);
  console.log('PASS service-role RPC EXECUTE, no anon/authenticated EXECUTE, watermark RLS enabled');

  await db.query(`GRANT SELECT, INSERT, UPDATE ON "Events","Alerts" TO service_role;
    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role`);
  await db.query('SET ROLE service_role');
  const ingest = `SELECT event_id,inserted FROM public.ingest_iot_fire_event(
    1,'FIXTURE-RELEASE:bench:1','FIRE_DETECTED','CRITICAL','FIRE','synthetic',1000,
    '2026-12-20T00:00:00Z',true,false,false,'2026-12-20T00:00:04Z')`;
  const first = (await db.query(ingest)).rows[0];
  const replay = (await db.query(ingest)).rows[0];
  assert.equal(first.inserted,true);
  assert.equal(replay.inserted,false);
  assert.equal(first.event_id,replay.event_id);
  const fields = await db.query(`SELECT "Historical" AS historical,
    extract(epoch FROM ("SentAt"-"OccurredAt"))::integer AS seconds FROM "Events" WHERE "Id"=$1`,[first.event_id]);
  assert.deepEqual(fields.rows,[{historical:true,seconds:4}]);
  const deduplicatedAlerts = await db.query(`SELECT COUNT(*)::int AS n FROM "Alerts" WHERE "Type"='FIRE_DETECTED'`);
  assert.deepEqual(deduplicatedAlerts.rows,[{n:1}]);
  console.log('PASS real PostgreSQL event RPC preserves provenance and deduplicates event and alert');
} finally {
  if (db) await db.end();
  if (started) await postgres.stop();
}
