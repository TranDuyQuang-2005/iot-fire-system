CREATE SCHEMA antam_stage;
        CREATE TABLE antam_stage.home(id text PRIMARY KEY, name text NOT NULL);
        CREATE TABLE antam_stage.room(id text PRIMARY KEY, home_id text NOT NULL REFERENCES antam_stage.home, name text NOT NULL);
        CREATE TABLE antam_stage.member(
            home_id text REFERENCES antam_stage.home, user_id integer REFERENCES public."Users"("Id") ON DELETE CASCADE,
            role text NOT NULL CHECK (role IN ('Owner','Operator','Viewer')), PRIMARY KEY(home_id,user_id));
        CREATE TABLE antam_stage.device(
            code text PRIMARY KEY, room_id text NOT NULL REFERENCES antam_stage.room,
            origin text NOT NULL CHECK (origin IN ('SIMULATED','REAL_DEVICE')),
            CHECK ((code LIKE 'SIM-%') = (origin = 'SIMULATED')));
        CREATE TABLE antam_stage.device_audit(
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, code text NOT NULL,
            from_room text NOT NULL, to_room text NOT NULL, actor text NOT NULL, moved_at timestamptz NOT NULL DEFAULT now());
        REVOKE ALL ON SCHEMA antam_stage FROM PUBLIC;
