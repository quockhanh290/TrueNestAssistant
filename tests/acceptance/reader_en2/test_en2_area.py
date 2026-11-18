"""READER-EN2 acceptance, part A: a client area written as an English place
name on one unit ("in the An Thuong area", "near Marble Mountains", "in FPT
City") is read on the bot paste and lands on a unit of the Da Nang catalog
(gate round 0, rules G1/G9). Places on two units and the beach are in
test_en2_two_areas.py.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Why (measured 23/10 on 0f503be, read only, counts in _spec_reader_en2.md
section 1): of the 979 RentInDanang tenant leads, 697 get no area from the
broker reader (feat_clients.parse_client_freetext -> locations.guess_area);
140 of those name a place that the renter reader client_request._area maps to
a catalog unit through data/client_landmarks.json (My Khe 66, An Thuong 55,
Dragon Bridge 19 ...). guess_area reads only catalog unit names.

"city centre" is not tested: the renter reader already reads it as Hải Châu
(owner decision 20/10/2026, client_request.py:277-350); spec Q3. An Thuong is
read by HOIAN as a district-only name (HOIAN spec 4.1); the An Thuong case
accepts either ward value.

Refreshed on 3d84d4a (24/10/2026, main after HOIAN, MULTI, SMALLFIX,
UISTATES, REQSPECS-CLEAN2, DESCFROMPOST, ERR1-CLEAN):
- the An Thuong pair is green on main (HOIAN 2ad27e8 reads An Thượng into Ngũ
  Hành Sơn), so it is a GUARD with no xfail and no proof value;
- a new GUARD pins HOIAN's Hội An rule against the beach rule of this lane;
- the "unit wins" case expects ward None for a bare "Hai Chau" (owner ruling
  24/10 on the name clash, HOIAN).
The xfail is now on each test instead of the module, so the guards run plain.

Rule R17: every must-read text is paired in the same test with a
must-stay-empty text that names no catalog place.
"""
import json
import os

import pytest

from geo import locations
from en2_harness import OWNER, Harness, row_areas


BASE = "Khách {name} {phone}: looking for a 2PN apartment {tail}"
ST, HC, NHS = "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn"
NOTHING = (None, None, frozenset())
# Cập nhật 17/11 theo V6.5 981e8846 (Khanh 17/11 e/h): địa danh đứng riêng (không phải tên quận/phường)
# đọc theo luật 5 km (3 km khi có "near/close to"): district và ward trống, accepted_areas = các phường
# trong bán kính (đo trên danh mục hiện tại, 17/11).
HX, AH, HCU, TK = "Hòa Xuân", "An Hải", "Hòa Cường", "Thanh Khê"
AROUND_AN_THUONG = (None, None, frozenset({HX, NHS}))          # An Thượng / FPT City, 5 km
NEAR_MY_KHE = (None, None, frozenset({AH, HC, NHS}))            # "near My Khe", 3 km
NEAR_HAN_RIVER = (None, None, frozenset({AH, HCU, HC, TK}))     # "close to Han river", 3 km

# (id, must-read tail, expected district, accepted wards), must-stay-empty tail
AN_THUONG = (("an_thuong", "in the An Thuong area", AROUND_AN_THUONG, None), "in a quiet area")
PAIRS = [
    (("marble_mountains", "near Marble Mountains", NHS, {NHS}), "near the mountains"),
    (("fpt_city", "in FPT City", AROUND_AN_THUONG, None), "in a nice neighbourhood"),
]
IDS = [p[0][0] for p in PAIRS]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _phone(n):
    return f"0905222{n:03d}"


def _read_pair(h, pair):
    (_id, tail, district, wards), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Anna", phone=_phone(101), tail=tail))
    assert saved is not None, "paste flow saved nothing"
    got = row_areas(saved)
    if isinstance(district, tuple):     # V6.5: a landmark alone -> exact wards within the radius
        assert got == district, (tail, got)
    else:
        assert got[0] == district and got[1] in wards and got[2] <= {district}, (tail, got)
    other = h.paste_client(BASE.format(name="Ben", phone=_phone(102), tail=empty_tail))
    assert other is not None
    assert row_areas(other) == NOTHING, (empty_tail, row_areas(other))
    assert other.get("bedrooms") == 2                     # the rest is still read


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_bot_paste_reads_an_english_place_and_ignores_plain_words(h, pair):
    """Cập nhật 17/11 theo V6.5 981e8846: "in FPT City" là địa danh đứng riêng -> phường trong 5 km."""
    _read_pair(h, pair)


def test_guard_bot_paste_reads_an_thuong_and_ignores_plain_words(h):
    """GUARD (no xfail, refreshed on 3d84d4a): green on main since HOIAN
    (2ad27e8). READER-EN2 must keep it green; it is not proof for the lane.
    Cập nhật 17/11 theo V6.5 981e8846: An Thượng đứng riêng -> các phường trong 5 km."""
    _read_pair(h, AN_THUONG)


def test_guard_hoi_an_beach_stays_without_an_area(h):
    """GUARD (no xfail, refreshed on 3d84d4a). HOIAN (2ad27e8, owner Q9)
    saves a Hội An client with no area and shows the shared notice. The beach
    rule of this lane runs only when the catalog reader finds nothing, and a
    place outside the catalog counts as found: "near the beach in Hội An"
    keeps no area, no beach districts and the notice (spec 2 and 3.1). The
    other half of the R17 pair (the beach with no place stores the two beach
    districts) is test_en2_two_areas.py::test_the_beach_stores_..."""
    import db
    for n, (name, tail) in enumerate((("Hoa", "near the beach in Hội An"),
                                      ("Hong", "in Hoi An near the beach"))):
        phone = _phone(150 + n)
        text = BASE.format(name=name, phone=phone, tail=tail)
        shown = h.paste_confirm(text)
        assert "Hội An chưa có trong danh mục khu vực" in shown, shown
        h.tap(OWNER, "clients:pasteok")
        rows = [c for c in db.list_clients(OWNER, limit=100) if c.get("phone") == phone]
        assert len(rows) == 1, rows
        assert row_areas(rows[0]) == NOTHING, (tail, row_areas(rows[0]))
        web = h.web_requirements(text)
        assert not web.get("district") and not (web.get("accepted_areas") or []), (tail, web)


def test_bot_paste_an_excluded_place_is_not_the_area(h):
    """"anywhere except My Khe beach" names My Khe (and the beach) to avoid
    it: no area and no beach districts are stored (client_request.py:305
    _exclusion_spans already separates it). The same place wanted is read.
    Cập nhật 17/11 theo V6.5 981e8846: "near My Khe" -> các phường trong 3 km."""
    avoid = h.paste_client(BASE.format(name="Cara", phone=_phone(110), tail="anywhere except My Khe beach"))
    assert avoid is not None
    assert row_areas(avoid) == NOTHING, row_areas(avoid)
    want = h.paste_client(BASE.format(name="Dan", phone=_phone(111), tail="ideally near My Khe beach"))
    assert row_areas(want) == NEAR_MY_KHE, row_areas(want)


def test_bot_paste_a_catalog_unit_wins_over_a_landmark_and_the_beach(h):
    """Spec section 3.1: the English place reader runs only when the catalog
    reader (db.client_rules.client_area since HOIAN) reads nothing. "near My
    Khe beach but in Hai Chau district" reads Hải Châu and "near the beach in
    Ngu Hanh Son" reads Ngũ Hành Sơn; both must stay one district, while a
    landmark-only text is now read. Refreshed on 3d84d4a: owner ruling 24/10
    (HOIAN name clash) stores a bare "Hai Chau" as the district with no ward,
    so the expected ward is None (it was Hải Châu at 0f503be).
    Cập nhật 17/11 theo V6.5 981e8846: "close to Han river" đứng riêng -> phường trong 3 km."""
    both = h.paste_client(BASE.format(name="Eve", phone=_phone(120),
                                      tail="near My Khe beach but in Hai Chau district"))
    assert both is not None
    assert row_areas(both)[:2] == (HC, None) and row_areas(both)[2] <= {HC}, row_areas(both)
    beach_unit = h.paste_client(BASE.format(name="Fio", phone=_phone(122),
                                            tail="near the beach in Ngu Hanh Son"))
    assert row_areas(beach_unit)[0] == NHS and row_areas(beach_unit)[2] <= {NHS}, row_areas(beach_unit)
    only = h.paste_client(BASE.format(name="Fay", phone=_phone(121), tail="close to Han river"))
    assert row_areas(only) == NEAR_HAN_RIVER, row_areas(only)


def test_every_sourced_landmark_lands_on_catalog_units(h):
    """Owner rule (coordinator 23/10): an area name must map into the 94-unit
    catalog. Every key of data/client_landmarks.json, pasted alone, saves
    either one old district with a catalog ward (or none), or (owner Q1,
    23/10) two or more old districts with no district and no ward
    (measured: the "fpt" entry names Hòa Hải, which is not a catalog unit).
    Cập nhật 17/11 theo V6.5 981e8846: địa danh đứng riêng nay lưu các phường trong bán kính
    (không còn là quận cũ), nên nhánh "nhiều khu" kiểm accepted_areas nằm trong danh mục 94 đơn vị."""
    path = os.path.join(os.path.dirname(os.path.dirname(locations.__file__)), "data", "client_landmarks.json")
    keys = sorted(json.load(open(path, encoding="utf-8")))
    assert len(keys) >= 10, keys
    units = {u if isinstance(u, str) else u.get("name")
             for u in list(locations.get_wards()) + list(locations.get_communes())}
    assert len(units) >= 90, len(units)
    old = set(locations.OLD_DISTRICTS)
    bad = []
    for n, key in enumerate(keys):
        saved = h.paste_client(BASE.format(name=f"Gus{n}", phone=_phone(130 + n), tail=f"near {key}"))
        district, ward, accepted = row_areas(saved)
        one = district in old and (ward is None or ward in units) and accepted <= {district}
        two = district is None and ward is None and len(accepted) >= 2 and accepted <= units
        if not (one or two):
            bad.append((key, district, ward, sorted(accepted)))
    assert not bad, bad
