"""Tests for the bot's scheduled, verified daily database backup."""
from contextlib import closing
import asyncio
import datetime
import sqlite3

import bot
from core import config
from account import feat_backup
from db import vntime
from scripts import backup_db


def make_database(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE brokers (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO brokers (name) VALUES ('Lan')")


def test_register_jobs_adds_daily_backup_at_0300_vietnam_time():
    class FakeJobQueue:
        def __init__(self):
            self.daily = []

        def run_repeating(self, *args, **kwargs):
            pass

        def run_daily(self, callback, **kwargs):
            self.daily.append((callback, kwargs))

    class FakeApp:
        job_queue = FakeJobQueue()

    app = FakeApp()
    bot.register_jobs(app)

    callback, kwargs = next(
        job for job in app.job_queue.daily if job[1]["name"] == "daily_backup"
    )
    assert callback is feat_backup.daily_backup_job
    assert kwargs["time"] == datetime.time(3, 0, tzinfo=vntime.VN_TZ)


def test_daily_backup_job_creates_verified_backup_and_retains_14(tmp_path, monkeypatch):
    source = tmp_path / "scheduled.db"
    make_database(source)
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    (photo_dir / ("a" * 32 + ".jpg")).write_bytes(b"photo")
    folder = tmp_path / "backups"
    folder.mkdir()
    for day in range(1, 17):
        (folder / f"broker_bot.daily-202601{day:02d}-000000.db").write_bytes(b"old")
    monkeypatch.setattr(config, "DB_PATH", str(source))

    asyncio.run(feat_backup.daily_backup_job())

    daily = backup_db.daily_files(str(folder))
    assert len(daily) == 14
    destination = daily[-1]
    with closing(sqlite3.connect(source)) as conn, conn:
        expected_counts = backup_db.table_row_counts(conn)
    assert backup_db.verify_backup(destination, expected_counts) == expected_counts
    assert (folder / "photos" / ("a" * 32 + ".jpg")).read_bytes() == b"photo"


def test_daily_backup_job_logs_warning_and_returns_when_backup_fails(monkeypatch, caplog):
    def fail_backup(*args, **kwargs):
        raise RuntimeError("simulated backup failure")

    monkeypatch.setattr(feat_backup.backup_db, "backup_database", fail_backup)

    with caplog.at_level("WARNING", logger="linh"):
        assert asyncio.run(feat_backup.daily_backup_job()) is None

    assert "daily backup failed" in caplog.text
    assert "simulated backup failure" in caplog.text
