"""HOIAN acceptance: the bot paste path never refuses an area it read itself.

Written by the gate (round 0, base f01dfb2). Codex must not edit this file (R21).
These tests hold under every owner option in _spec_hoian.md (save Hội An, save
without area and say so, or say the bot covers Đà Nẵng only): they pin only that
the reader and the validator agree and that the broker sees what is stored.
"""
import pytest

import db
from hoian_harness import (UID, PHONE, BotSession, area_errors, bot_paste,
                           client_text, fold, fresh_db, spy_create_client)

# Former Quảng Nam units that locations.guess_area returns today and
# db/validate.catalog_location refuses (measured: 77 of 94 admin units + Hoàng Sa).
OUTSIDE_OLD_DANANG = ["Hội An", "Hội An Tây", "Điện Bàn", "Tam Kỳ"]


@pytest.mark.parametrize("place", OUTSIDE_OLD_DANANG)
def test_hoian_bot_paste_confirm_does_not_end_in_an_area_refusal(place, fresh_db, monkeypatch):
    confirm, reply, errors, rows = bot_paste(UID, client_text(place), monkeypatch)
    # feat_clients.py:829-832 catches db.FieldError from db.create_client and
    # replies with _client_field_error_message (:70-81). Today: ward not_in_catalog
    # (db/validate.py:177-227 reads data/locations.json, locations.py:284-372
    # reads data/danang_locations.json).
    assert errors == []  # PINNED: red on f01dfb2, [('ward', 'not_in_catalog')]
    # Whatever the owner picks, the broker is told about the place: either the
    # client is saved, or the reply names the place.
    assert rows or fold(place) in fold(reply), reply


@pytest.mark.parametrize("place", OUTSIDE_OLD_DANANG)
def test_hoian_bot_confirm_screen_names_the_place(place, fresh_db, monkeypatch):
    confirm, _reply, _errors, _rows = bot_paste(UID, client_text(place), monkeypatch)
    # feat_clients.py:374-375 shows only requirements.district; today it shows
    # "(chưa rõ)" while requirements.ward holds the place.
    assert fold(place) in fold(confirm), confirm  # PINNED: red on f01dfb2


def test_hoian_bot_confirm_screen_shows_a_ward_only_area(fresh_db, monkeypatch):
    # Hòa Xuân spans two old districts, so locations._levels_from_names keeps
    # ward only (owner 18/10: store both levels when known). It is saved today.
    confirm, _reply, errors, rows = bot_paste(UID, client_text("Hòa Xuân"), monkeypatch)
    assert errors == []
    assert [(r.get("district"), r.get("ward")) for r in rows] == [(None, "Hòa Xuân")]
    # feat_clients.py:374-375: the screen says "(chưa rõ)" for a stored ward.
    assert "hoa xuan" in fold(confirm), confirm  # PINNED: red on f01dfb2


def _paste_then_fix_area(uid, first_text, fix_text, monkeypatch):
    errors = spy_create_client(monkeypatch)
    s = BotSession(uid)
    s.tap("clients:addmode:paste")
    s.text(first_text)
    s.tap("clients:pastefix")          # feat_clients.py:782-787
    s.tap("clients:fix:district")      # feat_clients.py:950-956
    shown = s.text(fix_text)           # feat_clients.py:507-516, then :535-538
    reply = s.tap("clients:pasteok")
    return shown, reply, area_errors(errors), db.list_clients(uid, limit=10)


def test_hoian_bot_area_fix_with_free_words_does_not_block_the_save(fresh_db, monkeypatch):
    # feat_clients.py:514-516 keeps raw text as district "if not in catalog";
    # db/validate.catalog_location then refuses it at save.
    shown, reply, errors, rows = _paste_then_fix_area(
        UID, f"Chị Lan {PHONE} cần thuê 2PN dưới 10tr", "gần biển", monkeypatch)
    assert errors == []  # PINNED: red on f01dfb2, [('district', 'not_in_catalog')]
    assert len(rows) == 1 or "gan bien" in fold(reply), reply


def test_hoian_bot_area_fix_replaces_the_out_of_area_ward(fresh_db, monkeypatch):
    shown, reply, errors, rows = _paste_then_fix_area(
        UID, client_text("Hội An"), "Đà Nẵng", monkeypatch)
    assert errors == []  # PINNED: red on f01dfb2, [('district', 'not_in_catalog')]
    # A correction replaces the area: the old ward must not survive it.
    assert all(fold(r.get("ward")) != "hoi an" for r in rows), rows
    # R17 guard: a readable correction keeps working as today (green on f01dfb2).
    db.get_or_create_broker(UID + 1, "hoian2", "Hoi An Gate 2")
    _shown, _reply, errors2, rows2 = _paste_then_fix_area(
        UID + 1, client_text("Hội An"), "Hải Châu", monkeypatch)
    assert errors2 == []
    # G2 (coordinator 24/10): owner ruling 24/10 (test_hoian_gate_r3.py) - a clashing name written
    # without "phường" is the district only, so the bare fix "Hải Châu" stores no ward.
    assert [(r.get("district"), r.get("ward")) for r in rows2] == [("Hải Châu", None)]


STREETS = [
    # (text, the commune the street name must not become)
    (f"Chị Lan {PHONE} cần 2PN đường Hoàng Sa, Sơn Trà dưới 10tr", "hoang sa"),
    (f"Chị Lan {PHONE} cần 2PN gần đường Núi Thành dưới 10tr", "nui thanh"),
    (f"Chị Lan {PHONE} cần 2PN gần đường Hoàng Sa dưới 10tr", "hoang sa"),
]


@pytest.mark.parametrize("text, commune", STREETS, ids=["hoang_sa_son_tra", "nui_thanh", "hoang_sa"])
def test_hoian_street_names_do_not_become_far_communes(text, commune, fresh_db, monkeypatch):
    # Hoàng Sa, Núi Thành and Đông Giang are Đà Nẵng streets and also names of
    # a special zone / former Quảng Nam communes (owner 18/10 case: Đông Giang
    # street in Sơn Trà must not read as xã Đông Giang).
    _confirm, reply, errors, rows = bot_paste(UID, text, monkeypatch)
    assert errors == []  # PINNED: red on f01dfb2, [('ward', 'not_in_catalog')]
    assert len(rows) == 1, reply
    assert fold(rows[0].get("ward")) != commune, rows[0]
    if "son tra" in fold(text):
        assert rows[0].get("district") == "Sơn Trà", rows[0]


@pytest.mark.parametrize("place, district", [("Phước Mỹ", "Sơn Trà"), ("Phước Ninh", "Hải Châu")])
def test_hoian_old_danang_ward_with_a_quang_nam_homonym_keeps_its_district(place, district,
                                                                           fresh_db, monkeypatch):
    # data/danang_ward_map.json lists Phước Mỹ / Phước Ninh as old units of a
    # Đà Nẵng ward and of a former Quảng Nam commune. guess_area keeps only the
    # Đà Nẵng hit (locations.py:357-361) but _levels_from_names (:246-275) sees two
    # choices, stores the folded key ("phuoc my") and no district. Saved today with
    # district None, so it matches no listing (locations.areas_match :375-390).
    _confirm, reply, errors, rows = bot_paste(UID, client_text(place), monkeypatch)
    assert errors == []
    assert len(rows) == 1, reply
    assert rows[0].get("district") == district, rows[0]  # PINNED: red on f01dfb2 (None)
