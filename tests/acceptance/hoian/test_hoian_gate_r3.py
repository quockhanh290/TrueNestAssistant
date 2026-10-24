"""HOIAN acceptance, gate round 3 (24/10/2026). Codex must not edit this file (R21).
Synthetic texts only.

Owner ruling 24/10 (name clash): a name that is both an old district and a new
ward (or commune), written without the word "phường", is the district only, with
no ward; it is the ward only when written "phường <name>". The ruling applies to
every clashing name: Hải Châu, Thanh Khê, Sơn Trà, Ngũ Hành Sơn, Liên Chiểu,
Cẩm Lệ, Hòa Vang (all seven are both an old district and a unit of the new
catalog, measured by the gate in locations._load()).

C1: "khu vực <name>" stores (name, no ward), bot and web.
C2: "phường <name>" keeps the ward <name>, bot and web. The district is not
    pinned (the ruling says ward only; the stored district is the shared
    write path's business).
"""
import pytest

import db
from decided_harness import set_pronoun, strings, web_paste_decided
from hoian_harness import PHONE, UID, bot_paste, fold, fresh_db

WEB = UID + 1500
CLASH = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]
WARDS = [n for n in CLASH if n != "Hòa Vang"]   # Hòa Vang is a commune, not a phường
C1_CASES = CLASH
C2_CASES = WARDS


def _stored(path, text, monkeypatch):
    if path == "bot":
        set_pronoun(UID)
        _c, reply, errors, rows = bot_paste(UID, text, monkeypatch)
        assert rows, (reply, errors)
        row = db.get_client(rows[0]["id"])
    else:
        _p, status, created = web_paste_decided(WEB, text)
        assert status == 201, created
        row = db.get_client(created["id"])
    return row.get("district"), row.get("ward")


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("name", C1_CASES)
def test_hoian_c1_clashing_name_without_phuong_is_district_only(name, path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN khu vực {name} dưới 10tr", monkeypatch)
    assert got == (name, None), got  # PINNED: owner ruling 24/10


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("name", C2_CASES)
def test_hoian_c2_phuong_name_keeps_the_ward(name, path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN ở phường {name} dưới 10tr", monkeypatch)
    assert got[1] == name, got  # PINNED: owner ruling 24/10

@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("place", ["Hội An hoặc Đà Nẵng", "Đà Nẵng hoặc Hội An"], ids=["ha_dn", "dn_ha"])
def test_hoian_g2_guard_hoi_an_or_da_nang_no_outside_sentence(place, path, fresh_db, monkeypatch):
    # Guard (Q2, 23/10): the client accepts all of Đà Nẵng, so nothing outside the
    # catalog is lost: saved with no area filter and no "chưa có trong danh mục"
    # sentence. Green on the round 3 lane; kills the gate mutation G2.
    text = f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr"
    if path == "bot":
        set_pronoun(UID)
        confirm, reply, errors, rows = bot_paste(UID, text, monkeypatch)
        assert rows, (reply, errors)
        said = [l for l in (confirm + "\n" + reply).splitlines() if "danh muc" in fold(l)]
        row = db.get_client(rows[0]["id"])
    else:
        parsed, status, created = web_paste_decided(WEB, text)
        assert status == 201, created
        said = [s for s in strings([parsed, created]) if "danh muc" in fold(s)]
        row = db.get_client(created["id"])
    assert (row.get("district"), row.get("ward")) == (None, None), row
    assert said == [], said

@pytest.mark.parametrize("ward, district", [("An Hải", "Sơn Trà"), ("Phước Mỹ", "Sơn Trà")])
def test_hoian_i7_guard_direct_ward_keeps_its_ward(ward, district, fresh_db):
    # Guard (R17, round 2 item 7): a ward picked directly on the mini app keeps the
    # ward and gets its district, as on 0db6ccc for An Hải. Green on round 3.
    from parity_helpers import web_call
    set_pronoun(WEB)
    status, created = web_call("POST", "/api/clients",
                               {"name": "Minh", "ward": ward, "bedrooms": 2, "budget_max": 10_000_000}, WEB)
    assert status == 201, created
    row = db.get_client(created["id"])
    assert row.get("district") == district and row.get("ward"), row
