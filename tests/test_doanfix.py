"""DOANFIX acceptance (Opus, 08/11/2026; rule R21: the lane must not edit this file).

Spec: .coord/doanfix/spec.md.  Q5 of MAPFIX2: street names that differ only by accents share one
accent-folded key ("doan khue"), and every reader keeps ONE name per key (first wins), so
"Đoàn Khuê" typed or picked becomes "Đường Doãn Khuê" (another road, 1.98 km away).

Measured on e7a5240 (see spec section 1): 13 groups of catalog names whose folded key is equal and
whose accented spelling differs, plus Nguyễn Nho Tuý / Túy (tone mark placed differently only).
find_street_in_text, parse_listing, location_fields.canonical_street and search_streets all answer
the first name of the key; map_geo already honours accents (MAPFIX2) and is not tested here.

Rules (spec section 2, owner approval pending for the parts marked there):
  R1  text written WITH accents that equals a catalog name's accented form -> that name.
  R2  text whose folded key is shared by differently accented names and that matches none of them
      by accents (plain "Doan Khue", or "Thanh Vinh 5") -> never silently one of them; search
      shows every name; a listing's own ward picks the nearest one when that separates them.
  R3  same name written two ways (tone position Tuý/Túy, OSM without accents Huyen Tran Cong
      Chua) -> one road: every reader gives one answer for both spellings.
Public functions only (G10: meaning, not exact sentences).  location_fields.canonical_street is the
function LOCCREATE keeps (it adds street_match underneath; this file does not call street_match).
"""
import os
import re
import unicodedata

import pytest

os.environ.setdefault("LISTING_AI", "0")

from geo import locations  # noqa: E402
from geo import location_fields  # noqa: E402
from intake import parser as listing_parser  # noqa: E402

_TONES = {"̀", "́", "̃", "̉", "̣"}

# (name A, name B) exactly as in data/danang_locations.json; R1/R2 groups.
PAIRS = [
    ("Đường Doãn Khuê", "Đường Đoàn Khuê"),
    ("Hỏa Sơn 1", "Đường Hóa Sơn 1"),
    ("Hỏa Sơn 2", "Đường Hóa Sơn 2"),
    ("Hỏa Sơn 3", "Đường Hóa Sơn 3"),
    ("Hỏa Sơn 4", "Đường Hóa Sơn 4"),
    ("Hỏa Sơn 5", "Đường Hóa Sơn 5"),
    ("Lê Đình Thám", "Đường Lê Đình Thâm"),
    ("Nguyên Bá Phát", "Đường Nguyễn Bá Phát"),
    ("Nguyễn Nghiễm", "Đường Nguyễn Nghiêm"),
    ("Nguyễn Thành Hãn", "Đường Nguyễn Thành Hân"),
    ("Phan Thành Tái", "Đường Phan Thành Tài"),
    ("Thành Vinh 5", "Đường Thanh Vinh 5"),
]
# R3: one road, two spellings.
SAME_ROAD = [
    ("Huyen Tran Cong Chua", "Đường Huyền Trân Công Chúa"),
    ("Nguyễn Nho Tuý", "Đường Nguyễn Nho Túy"),
]


def _core(name):
    return re.sub(r"^(Đường|đường)\s+", "", name)


def _accent_key(name):
    """Lower-case, road prefix dropped, tone mark after the letters (Tuý == Túy, Doãn != Đoàn)."""
    words = re.sub(r"^(đường|duong|street|st)\s+", "", name.strip().lower()).split()
    out = []
    for w in words:
        nfd = unicodedata.normalize("NFD", w)
        tone = "".join(c for c in nfd if c in _TONES)
        out.append(unicodedata.normalize("NFC", "".join(c for c in nfd if c not in _TONES)) + tone)
    return " ".join(out)


def _folded(name):
    return locations._strip_road_prefix(locations.normalize_location_name(name))


def _is_ascii(text):
    return all(ord(c) < 128 for c in text)


def _group(name):
    for pair in PAIRS + SAME_ROAD:
        if name in pair:
            return set(pair)
    raise KeyError(name)


# Names a broker can write unambiguously: accented core (rule R1 applies).
ACCENTED = [n for pair in PAIRS for n in pair if not _is_ascii(_core(n))]
PLAIN_KEYS = [" ".join(w.capitalize() for w in _folded(a).split()) for a, _ in PAIRS]


# ------------------------------------------------------------------ fixture guard (green today)

def test_fixture_catalog_holds_exactly_these_accent_groups():
    groups = {}
    for entry in locations._load()["streets"]:
        groups.setdefault(_folded(entry["name"]), set()).add(entry["name"])
    split = {k: v for k, v in groups.items() if len({_accent_key(n) for n in v}) > 1}
    want = {_folded(a): {a, b} for a, b in PAIRS}
    want[_folded(SAME_ROAD[0][0])] = set(SAME_ROAD[0])     # OSM wrote it without accents
    assert split == want, "catalog accent groups changed; re-measure before trusting this file"
    tuy = groups[_folded(SAME_ROAD[1][0])]
    assert tuy == set(SAME_ROAD[1]) and len({_accent_key(n) for n in tuy}) == 1


# ------------------------------------------------------------------ R1: accents written -> that name

@pytest.mark.parametrize("name", ACCENTED)
def test_r1_find_street_in_text_keeps_written_accents(name):
    assert locations.find_street_in_text(f"Cho thuê nhà {_core(name)}, giá 7tr") == name


@pytest.mark.parametrize("name", ACCENTED)
def test_r1_parse_listing_keeps_written_accents(name):
    fields = listing_parser.parse_listing(f"Cho thuê nhà 12 {_core(name)}, giá 7tr")["fields"]
    assert fields.get("street") == name


@pytest.mark.parametrize("name", ACCENTED)
def test_r1_canonical_street_keeps_picked_name(name):
    # The bot's street buttons and the web store the catalog name; canonical_street (used by edits
    # today and by db.create_listing after LOCCREATE) must not swap it for the other road.
    assert location_fields.canonical_street(name) == name
    assert location_fields.canonical_street("45 " + _core(name)) == "45 " + name


@pytest.mark.parametrize("name", ACCENTED)
def test_r1_search_puts_exact_accented_name_first(name):
    results = locations.search_streets(_core(name), limit=5)
    assert results and results[0] == name


# ------------------------------------------------------------------ R2: no accents -> no silent pick

@pytest.mark.parametrize("pair", PAIRS, ids=[p[0] for p in PAIRS])
def test_r2_search_without_accents_offers_every_name(pair):
    results = locations.search_streets(_folded(pair[0]), limit=5)
    assert set(pair) <= set(results)


@pytest.mark.parametrize("plain", PLAIN_KEYS)
def test_r2_find_street_in_text_does_not_pick_one_of_the_names(plain):
    found = locations.find_street_in_text(f"Cho thuê nhà {plain}, giá 7tr")
    assert found not in _group_by_plain(plain)


@pytest.mark.parametrize("plain", PLAIN_KEYS)
def test_r2_parse_listing_without_area_does_not_pick_one_of_the_names(plain):
    fields = listing_parser.parse_listing(f"Cho thuê nhà 12 {plain}, giá 7tr")["fields"]
    assert fields.get("street") not in _group_by_plain(plain)
    # District is not checked: none of these keys is in street_districts (measured), and
    # "Hoa Son N" is read as the old commune Hòa Sơn -> Liên Chiểu, a separate finding (spec 1.4).


@pytest.mark.parametrize("plain", PLAIN_KEYS)
def test_r2_canonical_street_does_not_pick_one_of_the_names(plain):
    assert location_fields.canonical_street("45 " + plain) not in {
        "45 " + n for n in _group_by_plain(plain)}


# Wards measured on e7a5240: parse_listing reads each ward from these texts; the wanted name is the
# catalog street nearest the ward point (1.1-1.4 km).  Hân/Hãn are 61 km apart, Tài/Tái 45 km,
# Doãn/Đoàn 1.98 km (Doãn 1.4 km from the Hòa Cường point).  Tam Kỳ and Doãn are green today by
# luck of "first name wins"; they guard that the ward rule picks by distance, not by order.
WARD_CASES = [
    ("Nguyen Thanh Han", "Hòa Cường", "Đường Nguyễn Thành Hân"),
    ("Nguyen Thanh Han", "Tam Kỳ", "Nguyễn Thành Hãn"),
    ("Phan Thanh Tai", "Hải Châu", "Đường Phan Thành Tài"),
    ("Doan Khue", "Hòa Cường", "Đường Doãn Khuê"),
]


@pytest.mark.parametrize("plain,ward,want", WARD_CASES, ids=[f"{c[0]}-{c[1]}" for c in WARD_CASES])
def test_r2_listing_ward_picks_the_near_name(plain, ward, want):
    fields = listing_parser.parse_listing(f"Cho thuê nhà 12 {plain}, phường {ward}, giá 7tr")["fields"]
    assert fields.get("ward") == ward          # precondition: the ward itself is read
    assert fields.get("street") == want


def _group_by_plain(plain):
    key = _folded(plain)
    for pair in PAIRS:
        if _folded(pair[0]) == key:
            return set(pair)
    raise KeyError(plain)


# ------------------------------------------------------------------ R3: one road, two spellings (green)

@pytest.mark.parametrize("pair", SAME_ROAD, ids=[p[0] for p in SAME_ROAD])
def test_r3_both_spellings_give_one_answer(pair):
    a, b = (_core(n) for n in pair)
    assert location_fields.canonical_street(a) == location_fields.canonical_street(b) in set(pair)
    assert locations.find_street_in_text(f"Cho thuê nhà {a}") == \
        locations.find_street_in_text(f"Cho thuê nhà {b}") in set(pair)
    for typed in (a, b):
        hits = [n for n in locations.search_streets(typed, limit=5) if n in pair]
        assert len(hits) == 1, (typed, hits)


@pytest.mark.parametrize("pair", SAME_ROAD, ids=[p[0] for p in SAME_ROAD])
def test_r3_parse_listing_keeps_the_road(pair):
    for name in pair:
        fields = listing_parser.parse_listing(f"Cho thuê nhà 12 {_core(name)}, giá 7tr")["fields"]
        assert fields.get("street") in set(pair)


# ------------------------------------------------------------------ guard: unique names unchanged (green)

def _unique_groups():
    groups = {}
    for entry in locations._load()["streets"]:
        groups.setdefault(_folded(entry["name"]), set()).add(entry["name"])
    skip = {_folded(n) for pair in PAIRS + SAME_ROAD for n in pair}
    return {k: v for k, v in groups.items() if k and k not in skip}


def test_guard_canonical_street_unchanged_for_every_other_name():
    by_norm = locations._load()["street_by_norm"]
    # Spaces compared collapsed: a few catalog names hold a double space and today's
    # canonical_street keeps or collapses it depending on the path; that is not this lane.
    wrong = [(n, location_fields.canonical_street(n), by_norm[k])
             for k, names in _unique_groups().items() for n in names
             if " ".join(str(location_fields.canonical_street(n)).split()) != " ".join(by_norm[k].split())]
    assert not wrong, f"{len(wrong)} changed, first: {wrong[:5]}"


def test_guard_search_lists_one_spelling_of_every_other_name():
    # Prefix variants ("Trường Chinh" / "Đường Trường Chinh") stay one suggestion.
    wrong = []
    for k, names in _unique_groups().items():
        if len(names) < 2:
            continue
        hits = [n for n in locations.search_streets(k, limit=10) if n in names]
        if len(hits) != 1:
            wrong.append((k, hits))
    assert not wrong, f"{len(wrong)} groups, first: {wrong[:5]}"


@pytest.mark.parametrize("text,want", [
    ("Cho thuê nhà 12 Lê Duẩn, giá 7tr", "Lê Duẩn"),
    ("Cho thuê nhà 12 Le Duan, giá 7tr", "Lê Duẩn"),
])
def test_guard_plain_and_accented_unique_name(text, want):
    assert locations.find_street_in_text(text) == want
    assert listing_parser.parse_listing(text)["fields"].get("street") == want
    assert locations.search_streets("le duan", limit=5)[0] == want
