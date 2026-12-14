"""DUPROOT 13/12: the duplicate rule re-read every stored post with the whole reader.

Mechanism: _old_parsed re-reads the post whenever the stored street holds no digit (that is nearly
every street: "Lê Duẩn"), and the web app has no parse cache, so each check ran the full reader
(price, phone, area, the 868-building scan) once per stored home. Fix: (1) only the street rule
runs (intake.parser.street_from_text, same value as parse_listing's street); the building scan
folds each name once; (2) scripts/duproot_backfill_street.py puts a lost street number back;
(3) the AI merge no longer throws away a numbered street it completed from the rule parser.
"""
import _layout  # noqa: F401
import json
import os
import sqlite3
import tempfile

import pytest

import db
from core import config
from db import listings as L
from intake import parser

B = 931301

TEXTS = [
    "Cho thuê studio đường An Thượng 4, Mỹ An, giá 7tr",
    "Studio An Thượng 38 Street, 1PN, 8tr/tháng",
    "Room at An Thuong 38 street, 8 million",
    "Căn hộ Monarchy 2PN view sông 15tr",
    "Cho thuê căn hộ 2PN tại Fpt City, giá 9 triệu",
    "Nhà 45 Lê Duẩn 3PN 20tr",
    "Nhà kiệt 12 An Thượng 4 giá 7tr",
    "Phòng mặt tiền An Thượng 26 - 6tr",
    "Studio AT4 gần biển 7tr",
    "Bath House 2 bedrooms near My Khe beach 12tr",
    "Studio Mỹ An 19, 1PN, giá 6tr",
    "Cho thuê nhà nguyên căn Cồn Dầu 14, Hòa Xuân, 3PN 10tr",
    "Căn hộ 1PN Sơn Trà Ocean View tầng 12, 11 triệu",
    "Apartment 2BR on Trần Hưng Đạo, river view, 900 USD",
    "Nhà 3 tầng gần cầu Rồng, 4PN 25tr",
    "Nhà Cồn Dầu 18, 3PN, 10tr",
    "Studio full nội thất, giá 5tr, LH 0905 000 000",
    "",
]


def _full_reader_street(text):
    return (parser.parse_listing(text).get("fields") or {}).get("street")


# ---- (1) only the street rule runs
def test_street_from_text_equals_the_full_reader():
    seen = [t for t in TEXTS if _full_reader_street(t)]
    assert len(seen) >= 10                       # the list really exercises streets and buildings
    assert any(not parser.parse_street(t)[0] and _full_reader_street(t) for t in TEXTS)  # building path
    for text in TEXTS:
        assert parser.street_from_text(text) == _full_reader_street(text), text


def test_old_parsed_never_runs_the_full_reader(monkeypatch):
    calls = []
    real = parser.parse_listing
    monkeypatch.setattr(parser, "parse_listing", lambda *a, **k: calls.append(a) or real(*a, **k))
    homes = [{"parsed": {"street": "An Thượng", "bedrooms": 1}, "raw_text": TEXTS[0]},
             {"parsed": json.dumps({"street": None}), "raw_text": TEXTS[1]},
             {"parsed": {"street": "Lê Duẩn"}, "raw_text": TEXTS[5]},
             {"parsed": {}, "raw_text": TEXTS[3]}]
    out = [L._old_parsed(h)["street"] if "street" in L._old_parsed(h) else None for h in homes]
    assert calls == []
    assert out == ["Đường An Thượng 4", "Đường An Thượng 38", "Lê Duẩn", "Trần Hưng Đạo"]


def test_building_scan_result_unchanged_without_per_search_fold(monkeypatch):
    from geo import buildings
    want = {t: (buildings.find_home_building(t) or {}).get("name") for t in TEXTS}
    assert all(e["_norm_name"] == buildings._norm(e.get("name")) for e in buildings.load_catalog())
    for entry in buildings.load_catalog():
        monkeypatch.delitem(entry, "_norm_name", raising=False)
    assert {t: (buildings.find_home_building(t) or {}).get("name") for t in TEXTS} == want
    assert any(want.values())


# ---- shared fixture: one broker, homes whose duplicate answer depends on the street read back
def _make_db(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_duproot_")
    path = os.path.join(tmp, "duproot.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(B, "duproot", "Dup Root")
    homes = [("Studio 1PN đường An Thượng 4, giá 7tr", {"street": "An Thượng"}),
             ("Studio 1PN An Thượng 38 Street, 7tr", {"street": None}),
             ("Studio 1PN Lê Duẩn, giá 7tr", {"street": "Lê Duẩn"}),
             ("Căn hộ Monarchy 1PN 7tr", {"building_name": "Monarchy"})]
    ids = []
    for text, extra in homes:
        out = db.create_listing(B, raw_text=text, status="submitted", lenient=True,
                                parsed=dict({"bedrooms": 1, "price_vnd": 7_000_000}, **extra))
        ids.append(out[0] if isinstance(out, tuple) else out)
    # the stored street is what the old save lost (create_listing canonicalises, so set it as found)
    with sqlite3.connect(path) as conn:
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?", (ids[0],)).fetchone()
        p = json.loads(row[0])
        p["street"] = "An Thượng"
        conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?", (json.dumps(p, ensure_ascii=False), ids[0]))
    return path, ids


PROBES = [{"bedrooms": 1, "price_vnd": 7_000_000, "street": "An Thượng 4"},
          {"bedrooms": 1, "price_vnd": 7_200_000, "street": "Đường An Thượng 38"},
          {"bedrooms": 1, "price_vnd": 7_000_000, "street": "An Thượng 5"},
          {"bedrooms": 1, "price_vnd": 7_000_000, "street": "Lê Duẩn"},
          {"bedrooms": 1, "price_vnd": 7_000_000, "building_name": "Monarchy"}]


def _answers(path):
    out = []
    for probe in PROBES:
        found = L.find_duplicate_listing(B, parsed=probe, raw_text="", path=path)
        out.append(None if not found else sorted(c["id"] for c in found.get("candidates") or [found]))
    return out


def test_duplicate_answers_unchanged(monkeypatch):
    path, ids = _make_db(monkeypatch)
    new = _answers(path)
    monkeypatch.setattr(parser, "street_from_text", _full_reader_street)     # the code before DUPROOT
    old = _answers(path)
    assert new == old
    assert new[0] == [ids[0]] and new[1] == [ids[1]] and new[2] is None      # the street rule really decides


# ---- (2) one-off script
def _script():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "duproot_backfill_street",
        os.path.join(os.path.dirname(__file__), "..", "scripts", "duproot_backfill_street.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _streets(path):
    with sqlite3.connect(path) as conn:
        return {r[0]: json.loads(r[1]).get("street") for r in conn.execute("SELECT id, parsed FROM tg_listings")}


def test_script_dry_run_writes_nothing(monkeypatch, capsys):
    path, ids = _make_db(monkeypatch)
    before = open(path, "rb").read()
    assert _script().main(["--db", path]) == 0
    out = capsys.readouterr().out
    assert "homes to change: 1" in out and "'An Thượng' -> 'Đường An Thượng 4'" in out
    assert open(path, "rb").read() == before
    assert not os.path.exists(os.path.join(os.path.dirname(path), "backups"))


def test_script_apply_backs_up_is_idempotent_and_keeps_answers(monkeypatch, capsys):
    path, ids = _make_db(monkeypatch)
    answers_before = _answers(path)
    script = _script()
    assert script.main(["--db", path, "--apply"]) == 0
    backups = os.listdir(os.path.join(os.path.dirname(path), "backups"))
    assert len(backups) == 1
    streets = _streets(path)
    assert streets[ids[0]] == "Đường An Thượng 4"
    assert streets[ids[1]] is None and streets[ids[2]] == "Lê Duẩn"    # no stored street: left alone
    assert _streets(os.path.join(os.path.dirname(path), "backups", backups[0]))[ids[0]] == "An Thượng"
    assert _answers(path) == answers_before
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM listing_changes WHERE listing_id = ? AND field = 'parsed.street'"
                            " AND source = 'system'", (ids[0],)).fetchone()[0] == 1
    capsys.readouterr()
    assert script.main(["--db", path, "--apply"]) == 0
    assert "homes to change: 0" in capsys.readouterr().out
    assert _streets(path) == streets


# ---- (3) a new home keeps its numbered street
def test_new_home_saved_with_its_street_number(monkeypatch):
    from ai import listing_ai
    path, _ = _make_db(monkeypatch)
    text = "Studio An Thượng 38 Street, 1PN, gần biển, 8tr/tháng"
    monkeypatch.setattr(listing_ai, "_model_answer",
                        lambda t: {"street": "An Thượng", "bedrooms": 1, "price_vnd": 8_000_000})
    fields = listing_ai.read_listing(text)["fields"]
    assert fields.get("street") == "Đường An Thượng 38"
    out = db.create_listing(B, raw_text=text, status="submitted", lenient=True,
                            parsed={k: fields[k] for k in ("street", "bedrooms", "price_vnd")})
    new_id = out[0] if isinstance(out, tuple) else out
    assert _streets(path)[new_id] == "Đường An Thượng 38"


def test_ai_street_not_in_text_is_still_dropped(monkeypatch):
    """The grounding rule stays for a street the rule parser did not read (Vòng 3)."""
    from ai import listing_ai
    monkeypatch.setattr(listing_ai, "_model_answer",
                        lambda t: {"street": "Nguyễn Văn Linh", "bedrooms": 1, "price_vnd": 8_000_000})
    assert listing_ai.read_listing("Studio 1PN gần biển, 8tr/tháng")["fields"].get("street") is None
