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
