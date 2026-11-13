"""ADDRFIX acceptance (4/11, bug seen twice on real Telegram).

Post "...đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn..." made the
pre-save card say "Địa chỉ: Võ Nguyên Giáp, Ngũ Hành Sơn, Ngũ Hành Sơn".

Root cause (see .coord/addrfix/rootcause.md):
  1. Storing "Mỹ An" as ward = "Ngũ Hành Sơn" is BY DESIGN (WARD1 table
     data/danang_ward_map.json: old ward Mỹ An -> new ward Ngũ Hành Sơn;
     DISTFIX test C: Ngũ Hành Sơn became one ward). Pinned by test_design_*.
  2. utils._confirm_summary appends district then ward with no dedupe ->
     the same name twice. That is a display bug (owner decision 19/10:
     one area line, same name only once; webapp/share.py already does this).
Tests: *_card_* fail on main and pass when the card dedupes.
"""
import re

import pytest

from ai import listing_ai
from geo import locations
from core import utils

POST = ("Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, phường Mỹ An, "
        "quận Ngũ Hành Sơn. Giá 12tr/tháng")


def _card(parsed):
    text, _kb = utils._confirm_summary({"id": 1, "broker_id": 1, "parsed": parsed,
                                        "photo_file_ids": ["x"]}, pn="chị")
    return text


def _address_line(text):
    for line in text.splitlines():
        if line.startswith("📍 Địa chỉ:"):
            return line
    return ""


def _bits(line):
    return [b.strip() for b in line.split(":", 1)[1].split(",") if b.strip()]


def _no_adjacent_repeat(line):
    bits = [re.sub(r"\s*\(em đoán\)", "", b).lower() for b in _bits(line)]
    return all(a != b for a, b in zip(bits, bits[1:])), bits


# ---- (2) display: never the same name twice in a row ----------------------

@pytest.mark.parametrize("district, ward", [
    ("Ngũ Hành Sơn", "Ngũ Hành Sơn"),
    ("Liên Chiểu", "Liên Chiểu"),
    ("Sơn Trà", "Sơn Trà"),
])
def test_card_never_repeats_a_name(district, ward):
    line = _address_line(_card({"street": "Võ Nguyên Giáp", "district": district,
                                "ward": ward, "price_vnd": 12_000_000.0}))
    assert line, "no address line"
    ok, bits = _no_adjacent_repeat(line)
    assert ok, line
    assert bits.count(district.lower()) == 1, line   # name still shown, once


def test_card_guessed_duplicate_also_collapses():
    line = _address_line(_card({"street": "Võ Nguyên Giáp",
                                "district": "Ngũ Hành Sơn", "ward": "Ngũ Hành Sơn",
                                "guessed_fields": ["district", "ward"]}))
    ok, bits = _no_adjacent_repeat(line)
    assert ok, line


def test_card_keeps_two_different_levels():
    # GUARD: different names stay both (passes on main, must stay green).
    line = _address_line(_card({"street": "Bạch Đằng", "district": "Hải Châu",
                                "ward": "Thạch Thang"}))
    assert _bits(line) == ["Bạch Đằng", "Hải Châu", "Thạch Thang"], line


def test_card_for_the_real_post_via_reader(monkeypatch):
    ai = {"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn", "ward": "Mỹ An",
          "price_vnd": 12_000_000, "bedrooms": 2}
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: dict(ai))
    listing_ai._CACHE.clear()
    fields = listing_ai.read_listing(POST)["fields"]
    line = _address_line(_card(fields))
    ok, bits = _no_adjacent_repeat(line)
    assert ok, (fields.get("district"), fields.get("ward"), line)


# ---- (1) design pin: old ward Mỹ An -> new ward Ngũ Hành Sơn ---------------
# GUARD, passes on main. If the owner picks option B/C of the open question
# (keep the ward the broker wrote), these two are the ones to change.

def test_design_my_an_maps_to_new_ward_ngu_hanh_son():
    lv = locations.area_levels("Ngũ Hành Sơn", "Mỹ An")
    assert lv == {"district": "Ngũ Hành Sơn", "ward": "Ngũ Hành Sơn"}


def test_design_guess_area_from_post_text():
    lv = locations.guess_area(POST)
    assert lv["district"] == "Ngũ Hành Sơn" and lv["ward"] == "Ngũ Hành Sơn"


# =====================================================================
# Owner decision B (4/11): keep ward = new ward (design 18/10) AND store the
# old ward name the broker wrote in a new parsed field `ward_written`
# (value "Mỹ An"; only set when the written name differs from the stored
# new ward; absent otherwise). Card: "Võ Nguyên Giáp, Ngũ Hành Sơn (Mỹ An)".
# Matching still uses `ward` only.
# =====================================================================
import db  # noqa: E402
from listings import post_template  # noqa: E402


def test_reader_keeps_the_written_old_ward(monkeypatch):
    ai = {"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn", "ward": "Mỹ An",
          "price_vnd": 12_000_000}
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: dict(ai))
    listing_ai._CACHE.clear()
    fields = listing_ai.read_listing(POST)["fields"]
    assert fields.get("ward") == "Ngũ Hành Sơn"
    assert fields.get("ward_written") == "Mỹ An"


def test_reader_without_old_ward_has_no_written_field(monkeypatch):
    ai = {"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn",
          "price_vnd": 12_000_000}
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: dict(ai))
    listing_ai._CACHE.clear()
    fields = listing_ai.read_listing(
        "Cho thuê căn hộ đường Võ Nguyên Giáp, quận Ngũ Hành Sơn. Giá 12tr")["fields"]
    assert not fields.get("ward_written")


@pytest.fixture
def tdb(tmp_path, monkeypatch):
    from core import config
    path = str(tmp_path / "addrfix.db")
    for mod in (config, db):
        for attr in ("DB_PATH", "DATABASE_PATH"):
            if hasattr(mod, attr):
                monkeypatch.setattr(mod, attr, path, raising=False)
    db.init_db(path) if "path" in db.init_db.__code__.co_varnames else db.init_db()
    return path


def _make(tdb, parsed):
    db.upsert_broker(7001, "t", "T") if hasattr(db, "upsert_broker") else None
    lid = db.create_listing(7001, status="submitted", photo_file_ids=["p"],
                            raw_text="x", parsed=parsed, missing_fields=[], path=tdb)
    return db.get_listing(lid, path=tdb)


def test_db_stores_ward_written_through_create_listing(tdb):
    row = _make(tdb, {"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn",
                      "ward": "Mỹ An", "price_vnd": 12_000_000.0})
    p = row["parsed"]
    assert p["ward"] == "Ngũ Hành Sơn"
    assert p["ward_written"] == "Mỹ An"


def test_db_no_written_field_when_same_name(tdb):
    row = _make(tdb, {"street": "X", "district": "Ngũ Hành Sơn",
                      "ward": "Ngũ Hành Sơn", "price_vnd": 12_000_000.0})
    assert not row["parsed"].get("ward_written")


def test_card_shows_written_old_ward_in_brackets():
    line = _address_line(_card({"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn",
                                "ward": "Ngũ Hành Sơn", "ward_written": "Mỹ An"}))
    assert line.endswith("Võ Nguyên Giáp, Ngũ Hành Sơn (Mỹ An)"), line


def test_card_hides_written_when_equal_to_ward():
    line = _address_line(_card({"street": "X", "district": "Ngũ Hành Sơn",
                                "ward": "Ngũ Hành Sơn",
                                "ward_written": "Ngũ Hành Sơn"}))
    assert "(" not in line and line.endswith("X, Ngũ Hành Sơn"), line


def test_card_different_district_and_ward_with_written():
    line = _address_line(_card({"street": "Bạch Đằng", "district": "Hải Châu",
                                "ward": "Hải Châu 1", "ward_written": "Thạch Thang"}))
    ok, _ = _no_adjacent_repeat(line)
    assert ok and "Hải Châu 1 (Thạch Thang)" in line, line


# ---- other bot address builders: client post must not repeat either -------

@pytest.mark.parametrize("lang", ["vi", "en"])
def test_post_template_never_repeats_a_name(lang):
    p = {"street": "Võ Nguyên Giáp", "district": "Ngũ Hành Sơn",
         "ward": "Ngũ Hành Sơn", "price_vnd": 12e6, "bedrooms": 2,
         "property_type": "apartment"}
    out = post_template.build_post(p, lang)
    for line in out.splitlines():
        # title uses " — a, b", address line uses "📍 a, b, c"
        part = line.split("—")[-1] if "—" in line else line.lstrip("📍 ")
        bits = [b.strip().lower() for b in part.split(",")]
        assert all(a != b for a, b in zip(bits, bits[1:])), line
