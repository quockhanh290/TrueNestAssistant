"""Tests for the standalone daily SQLite backup command."""
from contextlib import closing
import os
import sqlite3

import pytest

from scripts import backup_db


def make_database(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE brokers (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("CREATE TABLE listings (id INTEGER PRIMARY KEY, broker_id INTEGER)")
        conn.executemany("INSERT INTO brokers (name) VALUES (?)", [("A",), ("B",)])
        conn.executemany("INSERT INTO listings (broker_id) VALUES (?)", [(1,), (1,), (2,)])


def test_backup_has_matching_row_counts_and_integrity(tmp_path):
    source = tmp_path / "broker_bot.db"
    make_database(source)

    destination, counts, total_rows, removed, photo_copied, photo_total = backup_db.backup_database(str(source))

    assert counts == {"brokers": 2, "listings": 3}
    assert total_rows == 5
    assert removed == 0
    assert (photo_copied, photo_total) == (0, 0)
    assert backup_db.verify_backup(destination, counts) == counts


def test_backup_with_open_write_transaction_contains_only_committed_rows(tmp_path):
    source = tmp_path / "broker_bot.db"
    make_database(source)
    writer = sqlite3.connect(source)
    try:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("INSERT INTO brokers (name) VALUES ('not committed')")

        destination, counts, _, _, _, _ = backup_db.backup_database(str(source))

        assert counts["brokers"] == 2
        with closing(sqlite3.connect(destination)) as copy, copy:
            assert copy.execute("SELECT COUNT(*) FROM brokers").fetchone()[0] == 2
    finally:
        writer.rollback()
        writer.close()


def test_retention_keeps_14_daily_files_and_preserves_pre_migrate(tmp_path):
    folder = tmp_path / "backups"
    folder.mkdir()
    for day in range(1, 17):
        (folder / f"broker_bot.daily-202601{day:02d}-000000.db").write_bytes(b"")
    pre_migrate = folder / "broker_bot.pre-migrate-20260101-000000.db"
    pre_migrate.write_bytes(b"keep")

    removed = backup_db.remove_old_daily_backups(str(folder), keep=14)

    assert removed == 2
    remaining = backup_db.daily_files(str(folder))
    assert len(remaining) == 14
    assert os.path.basename(remaining[0]) == "broker_bot.daily-20260103-000000.db"
    assert pre_migrate.read_bytes() == b"keep"


def test_failed_verification_deletes_bad_copy_and_returns_exit_1(tmp_path, monkeypatch):
    source = tmp_path / "broker_bot.db"
    make_database(source)
    monkeypatch.setattr(backup_db.config, "DB_PATH", str(source))

    def corrupt_verification(_path, _counts):
        raise backup_db.VerificationError("simulated corruption")

    monkeypatch.setattr(backup_db, "verify_backup", corrupt_verification)

    assert backup_db.main([]) == 1
    assert backup_db.daily_files(str(tmp_path / "backups")) == []


def test_dry_run_writes_nothing(tmp_path):
    source = tmp_path / "broker_bot.db"
    make_database(source)

    destination, counts, total_rows, removed, photo_copied, photo_total = backup_db.backup_database(
        str(source), dry_run=True
    )

    assert counts == {"brokers": 2, "listings": 3}
    assert total_rows == 5
    assert removed == 0
    assert (photo_copied, photo_total) == (0, 0)
    assert not os.path.exists(destination)
    assert not (tmp_path / "backups").exists()


def test_verify_backup_rejects_row_count_mismatch(tmp_path):
    db = tmp_path / "copy.db"
    make_database(db)
    with closing(sqlite3.connect(db)) as conn, conn:
        counts = backup_db.table_row_counts(conn)
    wrong_counts = dict(counts, listings=counts["listings"] + 1)

    with pytest.raises(backup_db.VerificationError):
        backup_db.verify_backup(str(db), wrong_counts)

    assert backup_db.verify_backup(str(db), counts) == counts


def test_main_deletes_copy_when_real_verification_sees_missing_rows(tmp_path, monkeypatch):
    source = tmp_path / "broker_bot.db"
    make_database(source)
    monkeypatch.setattr(backup_db.config, "DB_PATH", str(source))

    real_counts = backup_db.table_row_counts
    calls = {"n": 0}

    def skewed_first_read(conn):
        counts = real_counts(conn)
        calls["n"] += 1
        if calls["n"] == 1:
            # First call reads the source snapshot: pretend listings has one extra row.
            counts["listings"] += 1
        return counts

    monkeypatch.setattr(backup_db, "table_row_counts", skewed_first_read)

    assert backup_db.main([]) == 1
    assert calls["n"] >= 2
    assert backup_db.daily_files(str(tmp_path / "backups")) == []
