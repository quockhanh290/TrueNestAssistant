from contextlib import closing
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import db

pytestmark = __import__("pytest").mark.real_init_db


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "migrate_listing_photos.py"


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=ROOT,
                          text=True, encoding="utf-8", capture_output=True)


def _fixture(path):
    db.init_db(str(path))
    db.get_or_create_broker(1, "one", path=str(path))
    ids = [db.create_listing(1, path=str(path)) for _ in range(3)]
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photo_file_ids=?, photo_urls=? WHERE id=?",
                     (json.dumps(["a"]), json.dumps(["https://x/a"]), ids[0]))
        conn.execute("UPDATE tg_listings SET photo_file_ids=?, photo_urls=? WHERE id=?",
                     (json.dumps(["b", "c"]), json.dumps(["https://x/b"]), ids[1]))
        conn.execute("UPDATE tg_listings SET photo_file_ids=?, photo_urls=? WHERE id=?",
                     ("not-json", "[]", ids[2]))
    return ids


def test_dry_run_is_read_only_and_reports_invalid_and_misaligned(tmp_path, monkeypatch):
    path = tmp_path / "source.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    _fixture(path)
    before = _hash(path)
    result = _run(path)
    assert result.returncode == 0, result.stderr
    assert _hash(path) == before
    assert "misaligned=1" in result.stdout
    assert "invalid=1" in result.stdout
    assert "tg:" not in result.stdout  # only shortened IDs are printed


def test_dry_run_counts_legacy_telegram_keys(tmp_path, monkeypatch):
    path = tmp_path / "source.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    ids = _fixture(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photo_urls=? WHERE id=?",
                     (json.dumps(["telegram:legacy-file"]), ids[0]))
    result = _run(path)
    assert result.returncode == 0, result.stderr
    assert "legacy_telegram_keys=1" in result.stdout


def test_apply_requires_approval_takes_backup_and_round_trips(tmp_path, monkeypatch):
    path = tmp_path / "source.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    ids = _fixture(path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photo_file_ids=? WHERE id=?",
                     ("[]", ids[2]))
    refused = _run(path, "--apply")
    assert refused.returncode != 0
    result = _run(path, "--apply", "--owner-approved", "PHOTOSYNC-1")
    assert result.returncode == 0, result.stderr
    assert list((tmp_path / "backups").glob("*.db"))
    with closing(sqlite3.connect(path)) as conn, conn:
        raw = conn.execute("SELECT photos FROM tg_listings WHERE id=?", (ids[1],)).fetchone()[0]
    entries = json.loads(raw)
    assert [(e.get("telegram_file_id"), e.get("web_url"), e.get("legacy_pairing")) for e in entries] == [
        ("b", "https://x/b", True), ("c", None, None)]


def test_apply_refuses_broker_bot_db_without_exact_owner_approval(tmp_path):
    path = tmp_path / "broker_bot.db"
    path.write_bytes(b"must not be opened")
    result = _run(path, "--apply", "--owner-approved", "wrong")
    assert result.returncode != 0
    assert "broker_bot.db" in result.stderr
