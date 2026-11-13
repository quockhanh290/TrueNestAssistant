"""GEOLITE item 5: the velocity_flag migration (db/core.py:1302-1309) runs ALTER TABLE every time and
swallows "duplicate column name: velocity_flag"; the load tool (scripts/dev/concur_load.py:96-100) and any
execute hook count it as an op_error. A second run must raise no SQLite error at all (check the column
first, as _migrate_broker_notify_prefs does at db/core.py:1241-1248). Spec: .coord/geolite/spec.md section 5.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Every test uses its own temporary SQLite file (never broker_bot.db).
"""
import sqlite3
from contextlib import closing

import pytest

from core import config
import db
from db import core


class RecordingConn(sqlite3.Connection):
    errors = []

    def execute(self, *a, **k):
        try:
            return super().execute(*a, **k)
        except sqlite3.OperationalError as e:
            RecordingConn.errors.append(str(e))
            raise


@pytest.fixture
def recorded(monkeypatch, tmp_path):
    path = str(tmp_path / "geolite_migrate.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    real = sqlite3.connect

    def connect(p, *a, **k):
        k.setdefault("factory", RecordingConn)
        return real(p, *a, **k)
    monkeypatch.setattr(sqlite3, "connect", connect)
    RecordingConn.errors = []
    return path


def _columns(path):
    with closing(sqlite3.connect(path)) as conn:
        return [r[1] for r in conn.execute("PRAGMA table_info(listing_refresh_log)")]


def test_gl5_refresh_log_migration_twice_raises_nothing(recorded):
    # blocks: the unconditional ALTER TABLE ... ADD COLUMN velocity_flag (db/core.py:1303-1309).
    with closing(sqlite3.connect(recorded)) as conn:
        core._migrate_refresh_log(conn)
        core._migrate_refresh_log(conn)
    assert RecordingConn.errors == [], RecordingConn.errors
    assert _columns(recorded).count("velocity_flag") == 1


def test_gl5_init_db_twice_has_no_duplicate_velocity_column_error(recorded):
    # blocks: the same ALTER reached through init_db -> _migrate_refresh_log (db/core.py:623) on restart.
    db.init_db()
    db.init_db()
    dup = [e for e in RecordingConn.errors if "duplicate column" in e and "velocity_flag" in e]
    assert dup == [], RecordingConn.errors


def test_gl5_old_table_without_the_column_still_gains_it(recorded):
    # edge (green on main): a database made before velocity_flag existed still gets the column, once,
    # with default 0 for old rows. blocks: a fix that skips the ALTER altogether.
    with closing(sqlite3.connect(recorded)) as conn:
        conn.execute("CREATE TABLE listing_refresh_log (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                     " listing_id TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                     " claimed_status TEXT NOT NULL, created_at TEXT NOT NULL)")
        conn.execute("INSERT INTO listing_refresh_log (listing_id, broker_id, claimed_status, created_at)"
                     " VALUES ('L1', 1, 'available', '2026-11-10')")
        conn.commit()
        core._migrate_refresh_log(conn)
        conn.commit()
        row = conn.execute("SELECT velocity_flag FROM listing_refresh_log WHERE listing_id='L1'").fetchone()
    assert row[0] == 0
    assert _columns(recorded).count("velocity_flag") == 1
