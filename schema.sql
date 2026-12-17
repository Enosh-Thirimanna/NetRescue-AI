CREATE TABLE IF NOT EXISTS endpoints(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, host TEXT NOT NULL COLLATE NOCASE,
 port INTEGER NOT NULL DEFAULT 0 CHECK(port BETWEEN 0 AND 65535),
 category TEXT NOT NULL, interval_s INTEGER NOT NULL CHECK(interval_s>=1),
 paused INTEGER NOT NULL DEFAULT 0 CHECK(paused IN (0,1)),
 UNIQUE(host,port)
);
CREATE TABLE IF NOT EXISTS measurements(
 id INTEGER PRIMARY KEY, endpoint_id INTEGER NOT NULL REFERENCES endpoints(id),
 observed_utc TEXT NOT NULL, sent INTEGER NOT NULL CHECK(sent>=0),
 replies INTEGER NOT NULL CHECK(replies BETWEEN 0 AND sent),
 mean_ms REAL CHECK(mean_ms>=0), tcp_ok INTEGER CHECK(tcp_ok IN (0,1)),
 CHECK((replies=0 AND mean_ms IS NULL) OR (replies>0 AND mean_ms IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS history ON measurements(endpoint_id,observed_utc);

CREATE TABLE IF NOT EXISTS alert_limits(
 id INTEGER PRIMARY KEY CHECK(id=1), latency INTEGER CHECK(latency BETWEEN 1 AND 60000),
 loss INTEGER CHECK(loss BETWEEN 1 AND 80));
INSERT OR IGNORE INTO alert_limits VALUES(1,150,20);
CREATE TABLE IF NOT EXISTS incidents(
 id INTEGER PRIMARY KEY, endpoint INTEGER NOT NULL REFERENCES endpoints(id),
 kind TEXT NOT NULL, severity TEXT NOT NULL, threshold INTEGER NOT NULL,
 opened TEXT NOT NULL, recovered TEXT, first_sample INTEGER REFERENCES measurements(id),
 latest INTEGER REFERENCES measurements(id), failures INTEGER NOT NULL DEFAULT 2);
CREATE UNIQUE INDEX IF NOT EXISTS ongoing ON incidents(endpoint,kind) WHERE recovered IS NULL;
CREATE TABLE IF NOT EXISTS streaks(
 endpoint INTEGER REFERENCES endpoints(id), kind TEXT, previous INTEGER REFERENCES measurements(id),
 PRIMARY KEY(endpoint,kind));
CREATE TABLE IF NOT EXISTS skipped_checks(
 sample INTEGER REFERENCES measurements(id), check_name TEXT, reason TEXT,
 PRIMARY KEY(sample,check_name));

CREATE TABLE IF NOT EXISTS diagnoses(
 id INTEGER PRIMARY KEY, device INTEGER NOT NULL REFERENCES endpoints(id),
 incident INTEGER REFERENCES incidents(id), checked TEXT NOT NULL, operator TEXT NOT NULL,
 evidence TEXT NOT NULL, result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reviews(
 id INTEGER PRIMARY KEY, diagnosis INTEGER NOT NULL REFERENCES diagnoses(id),
 reviewed TEXT NOT NULL, operator TEXT NOT NULL, decision TEXT NOT NULL, note TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS incident_actions(
 id INTEGER PRIMARY KEY,
 incident INTEGER NOT NULL REFERENCES incidents(id),
 action TEXT NOT NULL CHECK(action IN ('Acknowledge','Note','Close')),
 operator TEXT NOT NULL, stamp TEXT NOT NULL, note TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS once_per_incident ON incident_actions(incident,action)
 WHERE action!='Note';
CREATE INDEX IF NOT EXISTS diagnosis_incident ON diagnoses(incident);
CREATE INDEX IF NOT EXISTS review_run ON reviews(diagnosis);
