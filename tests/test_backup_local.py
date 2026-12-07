"""BACKUP 07/12: deploy/vps/backup_local.py — sao luu 6 gio, giu 14 ban, khoi phuc kiem integrity + so hang."""
import gzip
import importlib.util
import os
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("backup_local_t", ROOT / "deploy" / "vps" / "backup_local.py")
bl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bl)


def _make_env(tmp_path, brokers=3, listings=5, wal_rows=2):
    var = tmp_path / "var"
    base = var / "staging"
    (base / "photos").mkdir(parents=True)
    (base / "bridge").mkdir()
    (base / "bridge" / "session.json").write_text("bi mat", encoding="utf-8")
    db = base / "broker_bot.db"
    c = sqlite3.connect(db)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA wal_autocheckpoint=0")
    c.execute("CREATE TABLE brokers (id INTEGER PRIMARY KEY, name TEXT)")
    c.execute("CREATE TABLE tg_listings (id INTEGER PRIMARY KEY, broker_id INTEGER, title TEXT)")
    c.executemany("INSERT INTO brokers(name) VALUES (?)", [("mg%d" % i,) for i in range(brokers)])
    c.executemany("INSERT INTO tg_listings(broker_id, title) VALUES (1, ?)", [("can %d" % i,) for i in range(listings)])
    c.commit()
    # hang nam trong -wal chua checkpoint: ban sao luu phai co ca phan nay
    c.executemany("INSERT INTO tg_listings(broker_id, title) VALUES (2, ?)", [("wal %d" % i,) for i in range(wal_rows)])
    c.commit()
    (base / "photos" / "a.jpg").write_bytes(b"x" * 10)
    (base / "photos" / "a.jpg.thumb.jpg").write_bytes(b"y" * 4)
    return var, base, db, c


def _run(var, tmp_path, *extra):
    return bl.main(["--env", "staging", "--var", str(var), "--etc", str(tmp_path / "etc"), *extra])


def _periodic(base):
    return sorted((base / "backups" / "periodic").glob("broker_bot.periodic-*.db.gz"))


def test_backup_then_restore_integrity_and_counts_match_source(tmp_path):
    var, base, db, writer = _make_env(tmp_path)
    assert (base / "broker_bot.db-wal").stat().st_size > 0  # du lieu dang nam trong WAL
    assert _run(var, tmp_path) == 0
    files = _periodic(base)
    assert len(files) == 1
    out = tmp_path / "restored.db"
    bl.restore(str(files[0]), str(out))
    r = sqlite3.connect(out)
    assert r.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert r.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    got = {t: r.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("brokers", "tg_listings")}
    r.close()
    src = {t: writer.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("brokers", "tg_listings")}
    assert got == src == {"brokers": 3, "tg_listings": 7}
    writer.close()
    log = (base / "logs" / "backup_local.log").read_text(encoding="utf-8")
    assert "backup_local OK env=staging" in log and "brokers=3 tg_listings=7" in log
    assert "chua cau hinh R2" in log
    last = (base / "logs" / "backup_local.last_ok").read_text(encoding="utf-8").splitlines()
    assert last[1].endswith(files[0].name)


def test_keeps_newest_14(tmp_path):
    var, base, db, writer = _make_env(tmp_path)
    writer.close()
    pdir = base / "backups" / "periodic"
    pdir.mkdir(parents=True)
    for i in range(15):
        (pdir / ("broker_bot.periodic-2020010%d-%02d0000.db.gz" % (1 + i // 10, i % 10))).write_bytes(b"cu")
    other = pdir.parent / "broker_bot.daily-20200101-030000.db"
    other.write_bytes(b"ban hang ngay cua bot")
    assert _run(var, tmp_path) == 0
    files = _periodic(base)
    assert len(files) == 14
    assert not files[-1].name.startswith("broker_bot.periodic-2020")  # ban vua tao con
    assert other.exists()  # khong dong toi ban daily cua bot
    assert not list(pdir.glob(".work-*"))


def test_photos_mirror_incremental_never_deletes_and_skips_bridge(tmp_path):
    var, base, db, writer = _make_env(tmp_path)
    writer.close()
    assert _run(var, tmp_path, "--no-r2") == 0
    mirror = base / "backups" / "photos"
    assert sorted(p.name for p in mirror.iterdir()) == ["a.jpg", "a.jpg.thumb.jpg"]
    assert bl.mirror_photos(str(base / "photos"), str(mirror)) == (0, 2)  # khong chep lai
    (base / "photos" / "a.jpg").unlink()
    (base / "photos" / "b.jpg").write_bytes(b"z")
    assert bl.mirror_photos(str(base / "photos"), str(mirror)) == (1, 2)
    assert (mirror / "a.jpg").exists()  # anh da xoa o nguon van con trong guong
    for f in _periodic(base):
        with gzip.open(f, "rb") as g:
            assert b"bi mat" not in g.read()
    assert not (base / "backups" / "bridge").exists()


def test_source_db_not_modified(tmp_path):
    var, base, db, writer = _make_env(tmp_path)
    writer.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    writer.execute("PRAGMA journal_mode=DELETE")
    writer.close()
    before = (db.read_bytes(), sorted(p.name for p in base.iterdir()))
    assert _run(var, tmp_path, "--no-r2") == 0
    after_names = sorted(p.name for p in base.iterdir())
    assert db.read_bytes() == before[0]
    assert set(after_names) - set(before[1]) <= {"logs", "backups"}


def test_missing_db_fails_with_log(tmp_path):
    var = tmp_path / "var"
    (var / "staging").mkdir(parents=True)
    assert _run(var, tmp_path) == 1
    assert "THAT BAI" in (var / "staging" / "logs" / "backup_local.log").read_text(encoding="utf-8")


def test_check_db_rejects_count_mismatch_and_corruption(tmp_path):
    var, base, db, writer = _make_env(tmp_path)
    writer.close()
    with pytest.raises(bl.BackupError):
        bl.check_db(str(db), {"brokers": 99, "tg_listings": 7})
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"SQLite format 3\x00" + b"\xff" * 4000)
    with pytest.raises((bl.BackupError, sqlite3.DatabaseError)):
        bl.check_db(str(bad))


def test_r2_called_only_when_configured(tmp_path, monkeypatch):
    var, base, db, writer = _make_env(tmp_path)
    writer.close()
    calls = []

    class P:
        returncode = 0
        stdout = "backup_r2 THANH CONG\n"

    monkeypatch.setattr(bl.subprocess, "run", lambda cmd, **kw: calls.append(cmd) or P())
    fake = tmp_path / "backup_r2.sh"
    fake.write_text("#!/bin/bash\n", encoding="utf-8")
    assert _run(var, tmp_path, "--r2-script", str(fake)) == 0
    assert calls == []
    etc = tmp_path / "etc"
    etc.mkdir()
    (etc / "r2.env").write_text("R2_BUCKET=x\n", encoding="utf-8")
    (etc / "backup.key").write_text("k\n", encoding="utf-8")
    assert _run(var, tmp_path, "--r2-script", str(fake)) == 0
    assert calls and calls[-1][1:] == [str(fake), "staging", "--own-snapshot"]
    P.returncode = 1
    assert _run(var, tmp_path, "--r2-script", str(fake)) == 3  # cuc bo xong, R2 hong -> ma 3
    assert len(_periodic(base)) >= 1
