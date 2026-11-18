"""LF0: tests for tools/kho_label (pair suggester + label app helpers). Temp DB only; never the real one."""
import json
import os
import sqlite3
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from db import core  # noqa: E402
from tools.kho_label import label_app, suggest_pairs as sp  # noqa: E402

H1, H2, H3, H4, H5 = ("0000000000000000", "ffffffffffffffff", "0f0f0f0f0f0f0f0f", "f0f0f0f0f0f0f0f0",
                      "5555555555555555")


def _parsed(district="Sơn Trà", bedrooms=2, area=50, price=12000000, **extra):
    base = {"price_vnd": price, "primary_phone": "0900000000", "district": district, "bedrooms": bedrooms,
            "bathrooms": 1, "property_type": "apartment", "furnishing": "full", "available_from": "2026-12-01",
            "min_lease_months": 6, "deposit_months": 1, "pet_policy": "allowed", "area_m2": area}
    base.update(extra)
    return base


def _row(conn, lid, broker, parsed, hashes, status="submitted"):
    photos = [{"id": f"p{i}", "telegram_file_id": f"f{lid}{i}", "web_url": f"https://x.test/{lid}/{i}.jpg"}
              for i in range(len(hashes))]
    conn.execute("INSERT INTO tg_listings (id, broker_id, raw_text, photos, parsed, status, photo_hashes,"
                 " created_at, updated_at) VALUES (?,?,?,?,?,?,?,1,1)",
                 (lid, broker, "mô tả " + lid, json.dumps(photos), json.dumps(parsed), status,
                  json.dumps({f"u{lid}{i}": h for i, h in enumerate(hashes)})))


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = str(tmp_path / "t.db")
    core.init_db(path)
    conn = sqlite3.connect(path)
    _row(conn, "L1", 1, _parsed(), [H1])
    _row(conn, "L2", 2, _parsed(district="Hải Châu"), [H1])              # 1 shared photo, other district
    _row(conn, "L3", 1, _parsed(district="Ngũ Hành Sơn", area=60), [H2])
    _row(conn, "L4", 2, _parsed(district="Ngũ Hành Sơn", area=62), [H3])  # same specs, no photo
    _row(conn, "L5", 1, _parsed(district="Liên Chiểu", area=30, bedrooms=1), [H4, H5])
    _row(conn, "L6", 1, _parsed(district="Cẩm Lệ", area=90, bedrooms=3), [H4])  # same broker, shared photo
    _row(conn, "L7", 2, _parsed(price=None), [H1])                       # missing price: not eligible
    _row(conn, "L8", 2, _parsed(lowq=True), [H1])                        # low quality: not eligible
    _row(conn, "L9", 2, _parsed(), [H1], status="deleted")               # deleted: not eligible
    conn.commit()
    conn.close()
    monkeypatch.setattr(sp.schema, "quality_score",
                        lambda parsed, n=0: (10, []) if parsed.get("lowq") else (80, []))
    return path


def _run(path, seed=sp.SEED):
    conn = sp.connect_ro(path)
    try:
        return sp.build_pairs(conn, seed)
    finally:
        conn.close()


def test_ineligible_listings_never_appear(db):
    pairs, n = _run(db)
    ids = {x for p in pairs for x in (p["a"], p["b"])}
    assert n == 6
    assert not ids & {"L7", "L8", "L9"}


def test_never_self_pair_or_reversed_duplicate(db):
    pairs, _ = _run(db)
    assert pairs
    seen = set()
    for p in pairs:
        assert p["a"] != p["b"]
        key = frozenset((p["a"], p["b"]))
        assert key not in seen
        seen.add(key)
        assert p["a"] < p["b"]


def test_same_broker_flag_and_group(db):
    pairs, _ = _run(db)
    by = {p["pair_id"]: p for p in pairs}
    assert by["L1|L2"]["same_broker"] is False and by["L1|L2"]["group"] == "cross_broker"
    assert by["L1|L2"]["kind"] == "one_photo_rule_no"
    assert by["L3|L4"]["kind"] == "same_specs_no_photo" and by["L3|L4"]["same_broker"] is False
    assert by["L5|L6"]["same_broker"] is True and by["L5|L6"]["group"] == "same_broker"
    assert all(p["same_broker"] == (p["group"] == "same_broker") for p in pairs)


def test_split_is_stable_across_runs_and_order_independent(db):
    first, _ = _run(db)
    second, _ = _run(db)
    assert {p["pair_id"]: p["split"] for p in first} == {p["pair_id"]: p["split"] for p in second}
    assert sp.split_for("L1", "L2") == sp.split_for("L2", "L1")
    assert {p["split"] for p in first} <= {"held_out", "train"}


def test_held_out_share_is_about_30_percent():
    held = sum(1 for i in range(4000) if sp.split_for(f"a{i}", f"b{i}") == "held_out")
    assert 0.27 < held / 4000 < 0.33


def test_certain_same_pairs_are_not_suggested(db):
    conn = sqlite3.connect(db)
    _row(conn, "M1", 1, _parsed(district="Thanh Khê", area=70), [H2, H3])
    _row(conn, "M2", 2, _parsed(district="Thanh Khê", area=70), [H2, H3])  # 2 shared photos: rule F certain
    conn.commit()
    conn.close()
    pairs, _ = _run(db)
    assert "M1|M2" not in {p["pair_id"] for p in pairs}


def test_main_writes_jsonl_and_reads_db_readonly(db, tmp_path, capsys):
    out = tmp_path / "pairs.jsonl"
    before = os.path.getmtime(db)
    sp.main(["--db", db, "--out", str(out)])
    lines = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
    assert lines and os.path.getmtime(db) == before
    assert [p["priority"] for p in lines] == sorted((p["priority"] for p in lines), reverse=True)
    assert "THIEU" in capsys.readouterr().out  # honest shortfall report, nothing invented


def test_label_app_appends_and_skips_done(db, tmp_path):
    pairs, _ = _run(db)
    pp, lp = tmp_path / "pairs.jsonl", tmp_path / "labels.jsonl"
    sp.write_pairs(pairs, str(pp))
    loaded, done = label_app.load_state(str(pp), str(lp))
    first = label_app.next_pair(loaded, done)
    label_app.append_label(str(lp), first, "same")
    loaded, done = label_app.load_state(str(pp), str(lp))
    assert done == {first["pair_id"]: "same"}
    assert label_app.next_pair(loaded, done)["pair_id"] != first["pair_id"]
    with pytest.raises(ValueError):
        label_app.append_label(str(lp), first, "maybe")
    page = label_app.render_page(db, loaded, done, label_app.next_pair(loaded, done))
    assert "Khác căn" in page and "Đúng cùng căn" in page and "Bỏ qua" in page
