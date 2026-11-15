"""RIDSEED: scripts/dev/rid_import_broker.py (no network, no real AI)."""
import json
import sqlite3
import sys
from pathlib import Path

import pytest

from core import config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import rid_import_broker as rib  # noqa: E402

BROKER = 9119079238
PHOTO_COUNTER = [0]


def _make_source(path, n=40):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE listings (id TEXT, full_text TEXT, excerpt TEXT, district_std TEXT,"
        " image_urls TEXT, dup_of TEXT, price_vnd INTEGER)")
    imgs = json.dumps([f"https://x.r2.dev/{i}.jpg" for i in range(8)])
    for i in range(n):
        district = ["Hải Châu", "Hai Chau", "Sơn Trà", "Cẩm Lệ"][i % 4] if i < 36 else "Liên Chiểu"
        text = (f"Cho thuê căn hộ 2PN {i} đường Nguyễn Văn Linh {district}, giá 12 triệu/tháng, "
                f"full nội thất, LH 090512{i:04d}")
        conn.execute("INSERT INTO listings VALUES (?,?,?,?,?,?,?)",
                     (f"RID-{i}", text, "", district, imgs, None, 12000000))
    # rows that must never be picked
    conn.execute("INSERT INTO listings VALUES ('dup','Cho thuê căn hộ 2PN','', 'Hải Châu',?,'RID-1',1)", (imgs,))
    conn.execute("INSERT INTO listings VALUES ('noimg','Cho thuê căn hộ 2PN','', 'Hải Châu','[]',NULL,1)")
    conn.execute("INSERT INTO listings VALUES ('noprice','Cho thuê căn hộ 2PN','', 'Hải Châu',?,NULL,NULL)", (imgs,))
    conn.commit()
    conn.close()


@pytest.fixture
def env(tmp_path, monkeypatch):
    from db import migrate
    import db
    from ai import listing_ai
    from media import photos

    monkeypatch.setattr(config, "DB_PATH", config.DB_PATH)
    monkeypatch.setenv("BOT_DB_PATH", config.DB_PATH)
    src = tmp_path / "rental.db"
    _make_source(str(src))
    monkeypatch.setattr(rib, "SOURCE_DB", src)
    monkeypatch.setattr(rib, "load_ai_env", lambda: True)
    monkeypatch.setattr(rib, "_fetch_image", lambda url: (b"x", "image/jpeg"))

    def fake_store(data, ctype):
        PHOTO_COUNTER[0] += 1
        return f"/media/fake{PHOTO_COUNTER[0]}.jpg", f"d{PHOTO_COUNTER[0]}", f"p{PHOTO_COUNTER[0]}"
    monkeypatch.setattr(photos, "store_photo_bytes", fake_store)

    def fake_read(text, photo_count=0):
        return {"fields": {"price_vnd": 12000000, "district": "Hải Châu", "bedrooms": 2,
                           "property_type": "apartment"},
                "missing": [], "confidence": {}}
    monkeypatch.setattr(listing_ai, "read_listing", fake_read)

    def make_db(name, with_broker=True):
        path = tmp_path / name
        migrate.main(str(path))
        if with_broker:
            db.get_or_create_broker(BROKER, display_name="Kevin", path=str(path))
        return path
    return make_db


def _rows(path):
    conn = sqlite3.connect(str(path))
    try:
        return conn.execute("SELECT id, broker_id, status FROM tg_listings ORDER BY id").fetchall()
    finally:
        conn.close()


def _run(path, manifest, *extra, limit="8"):
    return rib.main(["--db", str(path), "--broker", str(BROKER), "--limit", limit,
                     "--seed", "7", "--manifest", str(manifest), *extra])


# ---------------------------------------------------------------- selection
def test_selection_is_spread_over_districts_and_seeded():
    cands = ([{"rid": f"a{i}", "district": "a"} for i in range(60)]
             + [{"rid": f"b{i}", "district": "b"} for i in range(30)]
             + [{"rid": f"c{i}", "district": "c"} for i in range(8)]
             + [{"rid": "d0", "district": "d"}])
    pick = rib.select_posts(cands, 20, 5)
    counts = {k: sum(1 for p in pick if p["district"] == k) for k in "abcd"}
    assert sum(counts.values()) == 20
    assert all(v >= 1 for v in counts.values())
    assert counts["a"] > counts["b"] > counts["c"] >= 1
    assert [p["rid"] for p in pick] == [p["rid"] for p in rib.select_posts(cands, 20, 5)]
    assert [p["rid"] for p in pick] != [p["rid"] for p in rib.select_posts(cands, 20, 6)]


def test_read_candidates_filters_and_merges_accent_variants(env):
    rows = rib.read_candidates()
    ids = {r["rid"] for r in rows}
    assert not ({"dup", "noimg", "noprice"} & ids)
    assert len(ids) == 40
    assert {r["district"] for r in rows} == {"hai chau", "son tra", "cam le", "lien chieu"}


# ------------------------------------------------------------ broker checks
def _check_unknown_broker_refused(make_db, tmp_path):
    path = make_db("other.db", with_broker=False)
    code = _run(path, tmp_path / "m.json", "--yes")
    assert code == 2
    assert _rows(path) == []
    assert not (tmp_path / "m.json").exists()


def test_unknown_broker_is_refused(env, tmp_path):
    _check_unknown_broker_refused(env, tmp_path)


def test_mutation_without_broker_check_is_caught(env, tmp_path, monkeypatch):
    monkeypatch.setattr(rib, "_require_broker", lambda broker_id, db: True)
    with pytest.raises(AssertionError):
        _check_unknown_broker_refused(env, tmp_path)


# ------------------------------------------------------ real-name DB safety
def test_real_named_db_without_yes_writes_nothing(env, tmp_path):
    path = env("broker_bot.db")
    before = _rows(path)
    assert _run(path, tmp_path / "m.json") == 0
    assert _rows(path) == before
    assert not list(tmp_path.glob("broker_bot.db.bak-rid-*"))
    assert not (tmp_path / "m.json").exists()


def _check_backup_before_write(make_db, tmp_path, monkeypatch):
    path = make_db("broker_bot.db")
    before = len(_rows(path))
    order = []
    real_submit = rib.attach_and_submit

    def spy(*a, **k):
        order.append(len(list(tmp_path.glob("broker_bot.db.bak-rid-*"))))
        return real_submit(*a, **k)
    monkeypatch.setattr(rib, "attach_and_submit", spy)
    assert _run(path, tmp_path / "m.json", "--yes") == 0
    backups = list(tmp_path.glob("broker_bot.db.bak-rid-*"))
    assert len(backups) == 1
    assert order and all(n == 1 for n in order)      # backup existed before the first write
    conn = sqlite3.connect(str(backups[0]))
    try:
        assert conn.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0] == before
    finally:
        conn.close()
    assert len(_rows(path)) > before


def test_real_named_db_with_yes_backs_up_first(env, tmp_path, monkeypatch):
    _check_backup_before_write(env, tmp_path, monkeypatch)


def test_mutation_without_backup_is_caught(env, tmp_path, monkeypatch):
    monkeypatch.setattr(rib, "backup_db", lambda p: None)
    with pytest.raises(AssertionError):
        _check_backup_before_write(env, tmp_path, monkeypatch)


# --------------------------------------------------- import + manifest delete
def test_import_photos_status_manifest_and_delete(env, tmp_path):
    import db
    from listings import write_core
    path = env("t.db")
    manifest = tmp_path / "m.json"
    assert _run(path, manifest, "--yes") == 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert data["broker"] == BROKER and data["seed"] == 7
    ids = data["listing_ids"]
    assert len(ids) == len(set(ids)) == 8 and len(data["rid_ids"]) == 8
    for lid in ids:
        listing = db.get_listing(lid, path=str(path))
        assert listing["broker_id"] == BROKER
        assert len(listing["photos"]) == rib.MAX_PHOTOS       # photos went through the shared store
        assert listing["photo_phashes"]
    # an unrelated listing of the same broker must survive the delete
    other = write_core.submit_listing(
        BROKER, raw_text="Cho thuê căn khác", photos=[], parsed={"price_vnd": 9000000},
        missing_fields=[], content_hash="zz", source="bot", duplicate_action="new",
        lenient=True, check_missing=True)
    other_id = other["listing_id"]
    live_before = rib.count_live(path, BROKER)
    # dry run does nothing
    assert rib.main(["--db", str(path), "--broker", str(BROKER),
                     "--delete-manifest", str(manifest)]) == 0
    assert rib.count_live(path, BROKER) == live_before
    assert rib.main(["--db", str(path), "--broker", str(BROKER),
                     "--delete-manifest", str(manifest), "--yes"]) == 0
    status = {r[0]: r[2] for r in _rows(path)}
    assert all(status[i] == "deleted" for i in ids)
    assert status[other_id] != "deleted"
    assert rib.count_live(path, BROKER) == live_before - 8


# ------------------------------------------------------------ --fill-random
def _set_phone(path, phone):
    conn = sqlite3.connect(str(path))
    conn.execute("UPDATE brokers SET phone=? WHERE user_id=?", (phone, BROKER))
    conn.commit()
    conn.close()


def _check_fill_random(make_db, tmp_path, name, seed="7"):
    import db
    from listings import listing_codes
    from geo import locations
    from db import listing_rules
    path = make_db(name)
    _set_phone(path, "0901234567")
    manifest = tmp_path / (name + ".json")
    assert rib.main(["--db", str(path), "--broker", str(BROKER), "--limit", "6", "--seed", seed,
                     "--manifest", str(manifest), "--fill-random", "--yes"]) == 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert len(data["items"]) == 6
    values = []
    for item in data["items"]:
        listing = db.get_listing(item["listing_id"], path=str(path))
        assert listing_rules.missing_required_fields(listing) == []
        assert listing["status"] == "submitted" and item["status"] == "submitted"
        parsed = listing["parsed"]
        assert parsed["pet_policy"] in listing_codes.codes("pet_policy")
        assert parsed["furnishing"] in listing_codes.codes("furnishing")
        assert parsed["deposit_months"] in (1, 2)
        assert parsed["min_lease_months"] in (1, 3, 6, 12)
        assert 1 <= parsed["bathrooms"] <= max(1, parsed["bedrooms"])
        assert parsed["district"] in locations.OLD_DISTRICTS
        assert parsed["primary_phone"] == "0901234567"
        assert "pet_policy" in item["filled_random"]
        values.append(item["filled_random"])
    return values, data["items"]


def test_fill_random_completes_listings_with_valid_values(env, tmp_path):
    _check_fill_random(env, tmp_path, "a.db")


def test_fill_random_same_seed_same_values(env, tmp_path):
    first, _ = _check_fill_random(env, tmp_path, "a.db")
    second, _ = _check_fill_random(env, tmp_path, "b.db")
    assert first == second and first      # same seed -> same values (A.db vs B.db, creation order)
    third, _ = _check_fill_random(env, tmp_path, "c.db", seed="8")
    assert third != first


def test_mutation_without_fill_step_is_caught(env, tmp_path, monkeypatch):
    monkeypatch.setattr(rib, "fill_random", lambda *a, **k: ({}, []))
    with pytest.raises(AssertionError):
        _check_fill_random(env, tmp_path, "m.db")
