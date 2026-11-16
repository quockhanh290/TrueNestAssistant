from contextlib import closing
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import db

pytestmark = __import__("pytest").mark.real_init_db

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "migrate_listing_codes.py"


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _db(path, parsed):
    db.init_db(str(path))
    db.get_or_create_broker(101, "test", path=str(path))
    listing_id = db.create_listing(101, parsed=parsed, status="submitted", path=str(path))
    return listing_id


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                          cwd=ROOT, text=True, encoding="utf-8", capture_output=True,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})  # child prints Vietnamese; Windows default is cp1252


def _parsed(path, listing_id):
    with closing(sqlite3.connect(path)) as conn, conn:
        raw = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone()[0]
    return json.loads(raw)


def test_dry_run_does_not_change_file(tmp_path):
    path = tmp_path / "source.sqlite"
    _db(path, {"amenities": ["Hồ bơi"], "view": "view biển"})
    before = _hash(path)
    result = _run(path, "--report", tmp_path / "report.md")
    assert result.returncode == 0, result.stderr
    assert _hash(path) == before


def test_apply_refuses_broker_bot_name(tmp_path):
    path = tmp_path / "broker_bot.db"
    path.write_bytes(b"not opened")
    result = _run(path, "--apply", "--out", tmp_path / "copy.sqlite")
    assert result.returncode != 0
    assert "broker_bot.db" in result.stderr


def test_valid_code_is_untouched(tmp_path):
    path, out = tmp_path / "source.sqlite", tmp_path / "copy.sqlite"
    lid = _db(path, {"amenities": ["pool"], "view": "sea", "pet_policy": "allowed"})
    assert _run(path, "--apply", "--out", out, "--report", tmp_path / "r.md").returncode == 0
    assert _parsed(out, lid) == {"amenities": ["pool"], "view": "sea", "pet_policy": "allowed"}


def test_unknown_free_text_is_kept(tmp_path):
    path, out = tmp_path / "source.sqlite", tmp_path / "copy.sqlite"
    lid = _db(path, {"amenities": ["Bàn bi lắc hiếm"]})
    # Legacy free text predates today's enum validator, so seed it directly.
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?",
                     (json.dumps({"amenities": ["Bàn bi lắc hiếm"],
                                  "lease_type": "thoả thuận riêng"}, ensure_ascii=False), lid))
    assert _run(path, "--apply", "--out", out, "--report", tmp_path / "r.md").returncode == 0
    got = _parsed(out, lid)
    assert got["amenities"] == ["Bàn bi lắc hiếm"]
    assert got["lease_type"] == "thoả thuận riêng"


def test_second_apply_is_idempotent(tmp_path):
    path, first, second = tmp_path / "source.sqlite", tmp_path / "first.sqlite", tmp_path / "second.sqlite"
    _db(path, {"amenities": ["Hồ bơi", "máy giặt"], "view": "sea and mountain view"})
    assert _run(path, "--apply", "--out", first, "--report", tmp_path / "a.md").returncode == 0
    assert _run(first, "--apply", "--out", second, "--report", tmp_path / "b.md").returncode == 0
    assert _hash(first) == _hash(second)


def test_codes_match_real_write_validation(tmp_path, monkeypatch):
    """The migrated payload is accepted unchanged by the production DB writer."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import migrate_listing_codes
    old = {"amenities": ["Hồ bơi"], "furnishing": "full nội thất", "pet_friendly": True,
           "view": "view biển", "lease_type": "minimum lease: 6 months"}
    migrated, _, _ = migrate_listing_codes.migrate_parsed(old, "submitted")
    destination = tmp_path / "write-path.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(destination))
    db.init_db(str(destination)); db.get_or_create_broker(202, "writer", path=str(destination))
    listing_id = db.create_listing(202, parsed=migrated, status="submitted", path=str(destination))
    assert db.get_listing(listing_id, path=str(destination))["parsed"] == migrated


def _raw_text(path, listing_id, text, description=None):
    with closing(sqlite3.connect(path)) as conn, conn:
        parsed = _parsed(path, listing_id)
        if description is not None:
            parsed["description"] = description
        conn.execute("UPDATE tg_listings SET raw_text=?, parsed=? WHERE id=?",
                     (text, json.dumps(parsed, ensure_ascii=False), listing_id))


def test_empty_field_gets_code_from_text_and_review(tmp_path):
    path = tmp_path / "source.sqlite"
    listing_id = _db(path, {})
    _raw_text(path, listing_id, "Can ho co ho boi, pets allowed, sea view")
    review = tmp_path / "review.md"
    assert _run(path, "--report", tmp_path / "report.md", "--review", review).returncode == 0
    text = review.read_text(encoding="utf-8")
    assert listing_id in text and "amenities" in text and "pool" in text and "Hồ bơi" in text


def test_filled_field_is_never_overwritten_by_text(tmp_path):
    path = tmp_path / "source.sqlite"
    listing_id = _db(path, {"view": "city"})
    _raw_text(path, listing_id, "sea view")
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    migrated, _, fills = migrate_listing_codes.migrate_parsed(_parsed(path, listing_id), "submitted", "sea view")
    assert migrated["view"] == "city"
    assert not [fill for fill in fills if fill["field"] == "view"]


def test_structured_value_wins_over_text(tmp_path):
    path = tmp_path / "source.sqlite"
    listing_id = _db(path, {"lease_type": "long_term"})
    _raw_text(path, listing_id, "short-term rental")
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    migrated, _, _ = migrate_listing_codes.migrate_parsed(_parsed(path, listing_id), "submitted", "short-term rental")
    assert migrated["lease_type"] == "long_term"


def test_apply_without_approved_does_not_fill_text(tmp_path):
    path, out = tmp_path / "source.sqlite", tmp_path / "copy.sqlite"
    listing_id = _db(path, {})
    _raw_text(path, listing_id, "sea view")
    assert _run(path, "--apply", "--out", out, "--report", tmp_path / "r.md").returncode == 0
    assert "view" not in _parsed(out, listing_id)


def test_apply_only_approved_text_rows_and_idempotent(tmp_path):
    path, first, second = tmp_path / "source.sqlite", tmp_path / "first.sqlite", tmp_path / "second.sqlite"
    one, two = _db(path, {}), _db(path, {})
    _raw_text(path, one, "sea view")
    _raw_text(path, two, "city view")
    approved = tmp_path / "approved.txt"
    approved.write_text(f"{one} view\n", encoding="utf-8")
    assert _run(path, "--apply", "--out", first, "--approved", approved, "--report", tmp_path / "a.md").returncode == 0
    assert _parsed(first, one)["view"] == "sea"
    assert "view" not in _parsed(first, two)
    assert _run(first, "--apply", "--out", second, "--approved", approved, "--report", tmp_path / "b.md").returncode == 0
    assert _hash(first) == _hash(second)


def test_text_hits_are_never_silently_skipped(monkeypatch):
    """Every ordinary match_field hit for an empty field becomes a proposal."""
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    from listings.listing_codes import match_field
    fixture = {
        "amenities": "pool and gym", "furnishing": "Fully furnished",
        "pet_policy": "pets allowed", "lease_type": "short-term rental",
        "electricity_unit": "electricity 3.5k/kwh",
        "water_unit": "water 100k/person/month", "view": "sea view",
    }
    for field, text in fixture.items():
        assert match_field(field, text), field
        _after, _outcomes, fills = migrate_listing_codes.migrate_parsed({}, "submitted", text)
        assert any(fill["field"] == field for fill in fills), field


def test_explicit_deposit_months_are_filled_from_raw_text():
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    after, _outcomes, fills = migrate_listing_codes.migrate_parsed({}, "submitted", "1 month deposit")
    deposit_fills = [fill for fill in fills if fill["field"] == "deposit_months"]
    assert after["deposit_months"] == 1
    assert deposit_fills == [{"field": "deposit_months", "code": 1,
                              "snippet": "1 month deposit", "source": "raw_text"}]


def test_deposit_without_number_is_not_invented():
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    for text in ("deposit required", "cọc trước khi nhận nhà"):
        after, _outcomes, fills = migrate_listing_codes.migrate_parsed({}, "submitted", text)
        assert "deposit_months" not in after
        assert not [fill for fill in fills if fill["field"] == "deposit_months"]


def test_existing_deposit_is_never_overwritten_by_text():
    sys.path.insert(0, str(ROOT / "scripts")); import migrate_listing_codes
    after, _outcomes, fills = migrate_listing_codes.migrate_parsed(
        {"deposit_months": 2}, "submitted", "1 month deposit")
    assert after["deposit_months"] == 2
    assert not [fill for fill in fills if fill["field"] == "deposit_months"]


def test_coordinator_furnishing_rows_appear_in_review(tmp_path):
    source = tmp_path / "source.sqlite"
    with closing(sqlite3.connect(source)) as conn, conn:
        # This is the complete subset of tg_listings read by inspect().
        conn.execute("""CREATE TABLE tg_listings (
            id TEXT PRIMARY KEY, status TEXT NOT NULL, raw_text TEXT NOT NULL,
            parsed TEXT NOT NULL
        )""")
        conn.executemany("INSERT INTO tg_listings (id, status, raw_text, parsed) VALUES (?, ?, ?, ?)", [
            (listing_id, "submitted", "Fully furnished apartment", "{}")
            for listing_id in ("tg:aadf51f73452", "tg:45a4794a2c00",
                               "tg:b87c80d65484", "tg:f66d94f86148")
        ])
    review = tmp_path / "review.md"
    result = _run(source, "--report", tmp_path / "report.md", "--review", review)
    assert result.returncode == 0, result.stderr
    text = review.read_text(encoding="utf-8")
    for listing_id in ("tg:aadf51f73452", "tg:45a4794a2c00",
                       "tg:b87c80d65484", "tg:f66d94f86148"):
        assert f"| {listing_id} | furnishing |" in text
    assert "| full |" in text
