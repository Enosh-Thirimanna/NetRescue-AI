"""First local storage increment. Running this file uses a temporary database only."""
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing


def open_database(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf8"))
    return db


def smoke_test():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "test.sqlite"
        with closing(open_database(path)) as db, db:
            query = "INSERT INTO endpoints(name,host,category,interval_s) VALUES(?,?,?,?)"
            db.execute(query, ("Fixture", "test.invalid", "Test", 30))
            for sql, args in [
                (query, ("Duplicate", "TEST.invalid", "Test", 30)),
                ("INSERT INTO measurements(endpoint_id,observed_utc,sent,replies) VALUES(?,?,?,?)",
                 (1, "fixture", 5, 6)),
            ]:
                try:
                    db.execute(sql, args)
                except sqlite3.IntegrityError:
                    continue
                raise RuntimeError("Invalid record accepted")
        with closing(open_database(path)) as db:
            if db.execute("SELECT COUNT(*) FROM endpoints").fetchone()[0] != 1:
                raise RuntimeError("Persistence check failed")
    print("PASS: duplicate prevention, invalid measurement rejection, restart persistence")


if __name__ == "__main__":
    smoke_test()
