"""Da Nang location catalog: wards, streets, buildings, neighborhoods.

Source: data/danang_locations.json (post-merger catalog, effective 2025-07-01).
- 94 commune-level admin units (23 wards, 70 communes, 1 special zone)
- 3682 streets, 2237 alleys, 210 neighborhoods, 952 projects/buildings
- 26 legacy district names kept for search compatibility

Loaded once at startup; all search is accent-insensitive.
"""
import collections
import functools
import json
import os
import re
import threading
import unicodedata

from geo import cities

# The seven districts offered by the current client form.  These are the
# matching level, distinct from the 2025 commune-level administrative units.
OLD_DISTRICTS = cities.districts()

_DATA_BY_CITY = {}
# Backward-compatible alias for callers/tests that inject the default catalogue.
_DATA = None

# This road occurs in source records from more than one former district;
# never turn the road name alone into a district answer.
AMBIGUOUS_STREET_DISTRICTS = {"nguyen tri phuong"}
def _norm(s):
    nfkd = unicodedata.normalize("NFD", s or "")
    stripped = "".join(c for c in nfkd if unicodedata.category(c) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D").lower()


_TONES = {"̀", "́", "̃", "̉", "̣"}
# DOANFIX R3: one road written two ways that no general rule can merge (OSM lost the accents).
# folded key -> display name that wins.
SAME_ROAD = {"huyen tran cong chua": "Đường Huyền Trân Công Chúa"}


def accent_token(token):
    """Lower-case NFC syllable with the tone mark moved after the letters (Tuy == Tuy; Doan != Doan)."""
    nfd = unicodedata.normalize("NFD", token.lower())
    tone = "".join(c for c in nfd if c in _TONES)
    return unicodedata.normalize("NFC", "".join(c for c in nfd if c not in _TONES)) + tone


def accent_key(value, strip_house=True):
    """Accent-aware key of a street name: road prefix (and leading house number) dropped."""
    tokens = str(value or "").strip().split()
    while strip_house and tokens and any(ch.isdigit() for ch in tokens[0]):
        tokens.pop(0)
    if len(tokens) > 1 and _norm(tokens[0]) in ("duong", "street", "st"):
        tokens.pop(0)
    return " ".join(accent_token(t) for t in tokens)


def has_accents(value):
    return any(ord(ch) > 127 for ch in unicodedata.normalize("NFC", str(value or "")))


def normalize_location_name(value):
    """Return the accent-insensitive key used by the location catalog."""
    return _norm(value)


def _strip_road_prefix(norm_name):
    """Remove leading duong/street markers for cleaner matching."""
    return re.sub(r"^(duong|street|st)\s+", "", norm_name).strip()


def _is_junk_name(name):
    """Filter OSM artifacts: purely numeric or <3 chars."""
    n = (name or "").strip()
    if len(n) < 3:
        return True
    return not re.search(r"[a-zA-ZÀ-ỹ]", n)


def _load(city=cities.DEFAULT_CITY):
    global _DATA
    cities.city_info(city)
    if city == cities.DEFAULT_CITY and _DATA is not None:
        return _DATA
    if city in _DATA_BY_CITY:
        return _DATA_BY_CITY[city]
    city_districts = cities.city_info(city)["districts"]
    with open(cities.catalog_path("locations", city), encoding="utf-8") as f:
        raw = json.load(f)
    with open(cities.catalog_path("ward_map", city), encoding="utf-8") as f:
        ward_map = json.load(f)
    with open(cities.catalog_path("ward_aliases", city), encoding="utf-8") as f:
        ward_aliases = json.load(f)
    legacy_catalog_path = cities.catalog_path("legacy_catalog", city)
    try:
        with open(legacy_catalog_path, encoding="utf-8") as f:
            legacy_catalog = json.load(f)
    except (OSError, ValueError):
        legacy_catalog = {}
    street_districts = {}
    for district in legacy_catalog.get("districts", []):
        district_name = district.get("name")
        if district_name not in city_districts:
            continue
        for area in district.get("areas", []):
            for street in area.get("streets", []):
                key = _strip_road_prefix(_norm(street))
                if key:
                    street_districts.setdefault(key, set()).add(district_name)
    street_districts = {
        key: next(iter(values))
        for key, values in street_districts.items() if len(values) == 1
    }
    try:
        with open(cities.catalog_path("street_conflicts", city), encoding="utf-8") as f:
            street_conflicts = json.load(f)
    except (OSError, ValueError):
        street_conflicts = {}
    street_districts = {
        key: district for key, district in street_districts.items()
        if key not in street_conflicts and key not in AMBIGUOUS_STREET_DISTRICTS
    }
    # GEOSEG: the street segment table settles streets that cross old districts (street_segment_area).
    for key in list(_segment_table(city)):
        hit = street_segment_area(key, city=city)
        if not hit:
            continue
        if hit["status"] == "dominant" and hit["district"]:
            street_districts[key] = hit["district"]
        elif hit["status"] == "single" and key in street_districts:
            street_districts[key] = hit["district"]      # boundaries beat the old catalogue (>= 2 samples)
        elif hit["status"] == "ambiguous":
            street_districts.pop(key, None)
    building_districts = {}
    try:
        with open(cities.catalog_path("building_catalog", city), encoding="utf-8") as f:
            building_catalog = json.load(f)
    except (OSError, ValueError):
        building_catalog = {}
    for building in building_catalog.get("buildings", []):
        district_name = building.get("district")
        if district_name not in city_districts:
            continue
        for name in [building.get("name")] + list(building.get("aliases", [])):
            key = _norm(name)
            if key:
                building_districts.setdefault(key, set()).add(district_name)
    building_districts = {
        key: next(iter(values))
        for key, values in building_districts.items() if len(values) == 1
    }

    admin_units = raw.get("admin_units", [])
    wards = [u for u in admin_units if u.get("type") == "ward"]
    communes = [u for u in admin_units
                if u.get("type") in ("commune", "special_zone")]

    # name -> entry indexes
    ward_by_norm = {}
    for u in admin_units:
        ward_by_norm[_norm(u["name"])] = u

    legacy = [d["name"] for d in raw.get("legacy_districts", [])]
    legacy_by_norm = {_norm(n): n for n in legacy}

    # New unit -> former districts, plus names which brokers still type.
    # A reverse old-unit entry can have more than one target after a split.
    unit_map = {_norm(e["new_unit"]): e for e in ward_map}
    old_unit_by_norm = {}
    for entry in ward_map:
        for old in entry.get("old_units", []):
            old_unit_by_norm.setdefault(_norm(old.get("name")), []).append(entry)
    alias_by_norm = {_norm(a["alias"]): a for a in ward_aliases}

    # Derive current old-district/new-unit homonyms from the catalogs.
    clashing_names = {
        key for key in legacy_by_norm
        if key in unit_map and legacy_by_norm[key] in city_districts
    }
    old_district_ward_counts = {
        district: sum(1 for entry in ward_map
                      if district in (entry.get("old_districts") or []))
        for district in city_districts
    }
    split_old_districts = {
        _norm(district) for district, count in old_district_ward_counts.items()
        if count > 1
    }

    # streets: keep name + norm keys for search
    streets = []
    street_by_norm = {}
    street_groups = {}      # folded key -> {accent key: display name} (DOANFIX)
    street_by_accent = {}
    for s in raw.get("streets", []):
        name = s.get("name", "").strip()
        if not name:
            continue
        key = _strip_road_prefix(_norm(name))
        entry = {"name": name, "_key": key}
        streets.append(entry)
        if key:
            display = SAME_ROAD.get(key, name)
            akey = accent_key(display, strip_house=False)
            street_groups.setdefault(key, {}).setdefault(akey, display)
            street_by_accent.setdefault(akey, display)
        # first wins on key collision (prefer shorter/cleaner names)
        if key and key not in street_by_norm:
            street_by_norm[key] = SAME_ROAD.get(key, name)
    # folded keys shared by differently accented roads: never answered by one of them silently
    street_ambiguous = {k: list(v.values()) for k, v in street_groups.items() if len(v) > 1}
    street_search = [(k, ak, disp) for k, v in street_groups.items() for ak, disp in v.items()]

    # buildings: filter junk, keep name + norm key
    buildings = []
    for p in raw.get("projects_buildings", []):
        name = (p.get("name") or "").strip()
        if _is_junk_name(name):
            continue
        aliases = [a for a in p.get("aliases", []) if a and a != name]
        keys = [_norm(name)] + [_norm(a) for a in aliases]
        buildings.append({"name": name, "_keys": [k for k in keys if k]})

    neighborhoods = []
    for n in raw.get("neighborhoods", []):
        name = (n.get("name") or "").strip()
        if _is_junk_name(name):
            continue
        neighborhoods.append({"name": name, "_key": _norm(name)})

    # alleys kept for text search only (not button UI)
    alleys = []
    for a in raw.get("alleys", []):
        name = (a.get("name") or "").strip()
        if _is_junk_name(name):
            continue
        alleys.append({"name": name, "_key": _norm(name)})

    data = {
        "districts": tuple(city_districts),
        "wards": wards,
        "communes": communes,
        "admin_units": admin_units,
        "ward_by_norm": ward_by_norm,
        "legacy_districts": legacy,
        "legacy_by_norm": legacy_by_norm,
        "unit_map": unit_map,
        "old_unit_by_norm": old_unit_by_norm,
        "alias_by_norm": alias_by_norm,
        "clashing_names": clashing_names,
        "split_old_districts": split_old_districts,
        "streets": streets,
        "street_by_norm": street_by_norm,
        "street_by_accent": street_by_accent,
        "street_ambiguous": street_ambiguous,
        "street_search": street_search,
        "buildings": buildings,
        "neighborhoods": neighborhoods,
        "alleys": alleys,
        "street_districts": street_districts,
        "building_districts": building_districts,
    }
    _DATA_BY_CITY[city] = data
    if city == cities.DEFAULT_CITY:
        _DATA = data
    return data


def reload():
    global _DATA
    _DATA_BY_CITY.clear()
    _SEGMENT_TABLE.clear()
    _DATA = None
    return _load()


def city_catalog(city=cities.DEFAULT_CITY):
    return _load(city)


def districts(city=cities.DEFAULT_CITY):
    return _load(city)["districts"]


def client_area_options(city=cities.DEFAULT_CITY):
    """Return catalog-backed district and current ward choices for clients."""
    data = _load(city)
    wards = []
    for entry in data["unit_map"].values():
        if entry.get("origin") != cities.ward_origin(city):
            continue
        districts = [d for d in cities.districts(city) if d in (entry.get("old_districts") or [])]
        if districts:
            name = entry["new_unit"]
            wards.append({"name": name, "districts": districts,
                          "type": entry.get("catalog_type", entry.get("type", "ward"))})
    return {"districts": list(cities.districts(city)), "wards": wards}


def client_unit_type(ward_name):
    """Return the catalog unit type used for a client ward label."""
    entry = _load()["unit_map"].get(_norm(ward_name), {})
    return entry.get("catalog_type", entry.get("type", "ward"))


# ------------------------------------------------------------------ wards

def get_wards():
    """The 23 urban wards (for button UI)."""
    return _load()["wards"]


def get_communes():
    """The 70 communes + Hoang Sa special zone."""
    return _load()["communes"]


def search_wards(query, limit=5):
    """Search all 94 admin units + legacy district names.

    Legacy names map to themselves (for brokers thinking in old districts);
    callers can display them as-is for backward compatibility.
    """
    q = _norm(query).strip()
    if not q:
        return []
    d = _load()
    scored = []
    seen = set()
    # admin units
    for u in d["admin_units"]:
        key = _norm(u["name"])
        if key.startswith(q):
            s = 3
        elif q in key:
            s = 2
        else:
            tokens = q.split()
            s = 1 if (tokens and all(t in key for t in tokens)) else -1
        if s >= 0 and key not in seen:
            seen.add(key)
            # wards rank above communes on ties
            bonus = 0.5 if u.get("type") == "ward" else 0
            scored.append((s + bonus, u["name"],
                           {"name": u["name"], "type": u.get("type")}))
    # legacy district names (search compatibility)
    for norm_name, disp_name in d["legacy_by_norm"].items():
        if norm_name in seen:
            continue
        if norm_name.startswith(q):
            s = 2.5  # slightly below exact ward match
        elif q in norm_name:
            s = 1.5
        else:
            continue
        seen.add(norm_name)
        scored.append((s, disp_name,
                       {"name": disp_name, "type": "legacy_district"}))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [e for _, _, e in scored[:limit]]


def find_ward(text):
    """Best current ward/commune match inside free text, or None.

    Kept as the public compatibility wrapper; new writers should use
    :func:`guess_area` so they get both administrative levels.
    """
    return (guess_area(text).get("ward") or None)


@functools.lru_cache(maxsize=None)
def _whole_phrase_re(key):
    # CONCUR2 07/11: one pattern per place name (~300 per post) used to go
    # through re's 512-entry cache, flushing it, so every parser regex was
    # compiled again on each post (16.8 s of 82 s with 50 brokers at once).
    return re.compile(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])")


def _whole_phrase(key, text):
    return bool(_whole_phrase_re(key).search(text))


def _shape_ok(key):
    generic = {"so", "kiet", "hem", "ngo", "khu", "duong", "k", "to", "lo", "pho"}
    return sum(1 for w in key.split()
               if w.isalpha() and len(w) >= 2 and w not in generic) >= 2


_TONE_MARKS = {"̀", "́", "̃", "̉", "̣"}


def _letter_shape(s):
    """Lowercase without tone marks; keeps ă â ê ô ơ ư đ ("Hoà" == "Hòa")."""
    nfd = unicodedata.normalize("NFD", (s or "").lower())
    return unicodedata.normalize(
        "NFC", "".join(c for c in nfd if c not in _TONE_MARKS))


def _accents_contradict(key, name, text):
    """True when every accented mention of ``key`` spells another word.

    "12tr/tháng An Thượng" folds to "thang an", the key of Thăng An; the
    writer typed "tháng", so the letters themselves say it is not the place.
    Mentions typed without accents still count as the place.
    """
    original = unicodedata.normalize("NFC", text or "")
    folded = _norm(original)
    if len(folded) != len(original):
        return False
    want = _letter_shape(name)
    found = False
    for match in re.finditer(r"(?<![a-z0-9])" + re.escape(key) +
                             r"(?![a-z0-9])", folded):
        found = True
        typed = original[match.start():match.end()]
        if typed.isascii() or _letter_shape(typed) == want:
            return False
    return found


def _district_name(value, city=cities.DEFAULT_CITY):
    key = _norm(value).strip()
    # User input often says "Quận X, Đà Nẵng".  It is a district, never a ward.
    key = re.sub(r"^(quan|huyen)\s+", "", key)
    for form in sorted(cities.city_name_forms(city), key=len, reverse=True):
        key = re.sub(r",?\s*" + re.escape(form) + r"$", "", key).strip()
    for name in districts(city):
        if _norm(name) == key:
            return name
    return None


def _levels_from_names(district=None, ward=None, *, city=cities.DEFAULT_CITY):
    """Canonicalise two area levels without inventing an ambiguous level."""
    d = _load(city)
    old = _district_name(district, city)
    ward_name = None
    ward_input = ward
    key = _norm(ward).strip() if ward else ""
    if key in d["ward_by_norm"]:
        ward_name = d["ward_by_norm"][key]["name"]
    elif key in d["alias_by_norm"]:
        alias = d["alias_by_norm"][key]
        ward_name, old = alias["new_unit"], old or alias["old_district"]
    elif key in d["old_unit_by_norm"]:
        choices = d["old_unit_by_norm"][key]
        # Owner decisions for former wards affected by a split / minor move.
        # Their old-district value remains useful, but no speculative target
        # ward is stored for Hòa Liên.
        main_units = cities.ward_history(city)
        no_target = cities.ward_history_no_target(city)
        if key in no_target:
            return {"district": old or no_target[key], "ward": None}
        if key in main_units:
            return _levels_from_names(district=old, ward=main_units[key], city=city)
        # Old unit split: retain its known former district, no new ward.
        # These historical names have one unambiguous former Da Nang home even
        # though the merger catalogue also contains a Quang Nam homonym.
        home_old = [e for e in choices if e.get("origin") == cities.ward_origin(city)]
        if len(home_old) == 1:
            choice = home_old[0]
            old = old or (choice.get("old_districts") or [None])[0]
            if choice.get("new_unit"):
                ward_name = choice["new_unit"]
        old_districts = {x for e in choices for x in e.get("old_districts", [])}
        old = old or (next(iter(old_districts)) if len(old_districts) == 1 else None)
        if len(choices) == 1:
            ward_name = choices[0]["new_unit"]
    elif district and not old:
        # A legacy old ward/district passed through the old district field.
        return _levels_from_names(ward=district, city=city)
    if ward_name:
        entry = d["unit_map"].get(_norm(ward_name))
        districts = (entry or {}).get("old_districts", [])
        if not old and len(districts) == 1 and districts[0] in d["districts"]:
            old = districts[0]
    elif ward_input:
        # Valid historical spellings which are not in the supplied merger map
        # are broker-entered data: retain them rather than clearing a value.
        ward_name = ward_input
    return {"district": old, "ward": ward_name}


def is_clashing_area_name(ward, district):
    """Whether a ward name is also an old district name in the catalog."""
    if not ward or not district:
        return False
    d = _load()
    key = _norm(ward)
    return key in d["clashing_names"] and key == _norm(district)


def _short_phuong(text):
    """"P. Thanh Khê" is the usual short form of "phường Thanh Khê"."""
    return re.sub(r"(?<!\w)p\.\s*(?=[^\W\d_])", "phường ", str(text or "").lower())


def explicit_ward_phrase(text, ward):
    """Whether text explicitly labels the named area as a phuong."""
    key = _norm(ward).strip()
    return bool(key and re.search(r"(?<![a-z0-9])phuong\s+" + re.escape(key)
                                  + r"(?![a-z0-9])", _norm(_short_phuong(text))))


def _client_prescrub(text):
    """Lowercase text and its folded form, with client-only rewrites."""
    original = _short_phuong(text)
    t = _norm(original)
    # Bà Nà Hills is a sight / view, not the area the client wants to live in.
    t = re.sub(r"\b(?:view\s+)?ba na hills\b|\bview\s+(?:nui\s+)?ba na\b", " ", t)
    return original, t


_STREET_EVIDENCE = {}
# A street counts as having a real district when the crawled listings that name it
# (data/street_district_counts.json) number at least STREET_MIN_LISTINGS and
# at least STREET_MIN_SHARE of them sit in one district, and it is not in
# street_district_conflicts.json.  Measured 09/11: of 1330 street names, 123+76+56+230
# are pure with >=3 listings; 2-listing names (180 pure) are too thin.
STREET_MIN_LISTINGS = 3
STREET_MIN_SHARE = 0.9
STREET_WARD_MIN_LISTINGS = 5


def _street_evidence(city=cities.DEFAULT_CITY):
    if city in _STREET_EVIDENCE:
        return _STREET_EVIDENCE[city]

    def load(name):
        try:
            with open(cities.catalog_path(name, city), encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    _STREET_EVIDENCE[city] = (load("street_district_counts"), load("street_conflicts"),
                              load("street_ward_learned"))
    return _STREET_EVIDENCE[city]


# GEOSEG (Khanh 10/11/2026): a street can lie in several old districts.  data/street_segments.json
# (built once by scripts/geo/build_street_segments.py; the data file carries the credit and licence) lists the segments of each street;
# at run time the readers only look it up, through street_segments / street_segment_area.
STREET_SEGMENT_KEEP_MIN_LISTINGS = 10
STREET_SEGMENT_KEEP_MIN_SHARE = 0.9
# GEOSEG 15/11 (Khanh): from this share up to KEEP_MIN_SHARE the district is kept too, but only when it
# is also the district with the most OSM samples of the street.
STREET_SEGMENT_KEEP_MIN_SHARE_OSM_TOP = 0.85
STREET_GEO_MIN_POINTS = 2
_GENERIC_STREET = re.compile(r"^(so|khu|lo|duong so)\s*[a-z]?\d+[a-z]?$|^[a-z]{0,2}-?\d+[a-z]?$")
_SEGMENT_TABLE = {}
# GEOLITE (tests/acceptance/geolite/test_gl1_hoason.py, "must-stay") pins "Hoa Son 5" to Hai Chau on the rule
# parser; the OSM geometry has it at 3 Hai Chau / 2 Ngu Hanh Son samples.  Main's behaviour wins: today's tables decide.
STREET_SEGMENT_MAIN_WINS = frozenset({"hoa son 5"})


def _segment_table(city=cities.DEFAULT_CITY):
    if city not in _SEGMENT_TABLE:
        try:
            with open(cities.catalog_path("street_segments", city), encoding="utf-8") as fh:
                data = json.load(fh)
            entries = data.get("entries") if isinstance(data, dict) else None
        except (OSError, ValueError):
            entries = None
        _SEGMENT_TABLE[city] = entries if isinstance(entries, dict) else {}
    return _SEGMENT_TABLE[city]


def street_segments(street_key, city=cities.DEFAULT_CITY):
    """Segments [{district, wards, points}] of a street key, or None when the table does not know it.
    Every other reader goes through this function (tests replace it)."""
    entry = _segment_table(city).get(street_key)
    return list(entry["segments"]) if isinstance(entry, dict) and entry.get("segments") else None


def street_segment_area(street_key, text="", city=cities.DEFAULT_CITY):
    """R4 for a street named alone: {"district", "ward": None, "status", "districts"} or None when the
    street is not in the table.  status: single (one district, enough measured points -> the boundaries'
    district), table (one district, too few points -> today's tables decide), dominant (several
    districts but Nha Tot posts overwhelmingly in one), ambiguous (several districts or a generic
    numbered name -> district None)."""
    if street_key in STREET_SEGMENT_MAIN_WINS:
        return {"district": None, "ward": None, "status": "table", "districts": []}
    segments = street_segments(street_key, city)   # text: reserved (accent-variant names are source typos, not roads)
    if not segments:
        return None
    firm = [s for s in segments if int(s.get("points", STREET_GEO_MIN_POINTS)) >= STREET_GEO_MIN_POINTS]
    districts = [d for d in OLD_DISTRICTS if d in {s.get("district") for s in firm}]
    generic = bool(_GENERIC_STREET.match(street_key))
    if not firm:
        return {"district": None, "ward": None, "status": "table",
                "districts": [d for d in OLD_DISTRICTS if d in {s.get("district") for s in segments}]}
    if len(districts) == 1 and not generic:
        return {"district": districts[0], "ward": None, "status": "single", "districts": districts}
    counts = _street_evidence(city)[0].get(street_key)
    counts = counts if isinstance(counts, dict) else {}
    total = sum(v for v in counts.values() if isinstance(v, int))
    if not generic and total >= STREET_SEGMENT_KEEP_MIN_LISTINGS:
        top = max(counts, key=lambda k: counts[k] if isinstance(counts[k], int) else 0)
        share = counts[top] / total if top in districts else 0
        osm_top = max(firm, key=lambda s: int(s.get("points", 0)))["district"]
        if share >= STREET_SEGMENT_KEEP_MIN_SHARE or (
                share >= STREET_SEGMENT_KEEP_MIN_SHARE_OSM_TOP and top == osm_top):
            return {"district": top, "ward": None, "status": "dominant", "districts": districts}
    return {"district": None, "ward": None, "status": "ambiguous", "districts": districts}


def street_district_for_ward(street_key, ward, city=cities.DEFAULT_CITY):
    """GEOSEG R3: the district of the one segment of a multi-district street that a written ward picks
    (old ward named in the segment, else the one district shared with the ward's former districts)."""
    hit = street_segment_area(street_key, city=city)
    if not hit or not ward or hit["status"] not in ("ambiguous", "single"):
        return None
    wanted = _norm(ward)
    named = {s["district"] for s in street_segments(street_key, city) or []
             if wanted in {_norm(w) for w in s.get("wards") or []}}
    if len(named) == 1:
        return next(iter(named))
    shared = [d for d in hit["districts"] if d in old_districts_for_ward(ward)]
    return shared[0] if len(shared) == 1 else None


def street_district_options(street, city=cities.DEFAULT_CITY):
    """Districts to offer as buttons when the district of a multi-district street is asked again."""
    key = _strip_road_prefix(_norm(street))
    hit = street_segment_area(key, str(street or ""), city) if key else None
    if not hit or hit["status"] != "ambiguous" or _GENERIC_STREET.match(key):
        return []
    return list(hit["districts"])


def street_table_area(street_key, city=cities.DEFAULT_CITY):
    """District of a numbered street from the segment table (GEOSEG), else the count tables."""
    hit = street_segment_area(street_key, city=city)
    if hit is not None and hit["status"] != "table":
        return {"district": hit["district"], "ward": None} if hit["district"] else None
    return _street_counts_area(street_key, city)


# STREETGATE (29/11, ON by default after Khanh approval): the learned street table (data/street_district_learned.json) that the
# AI reader uses, offered to the rule reader for a post that names no district.  Never guesses: a street the
# tables call ambiguous / conflicting / generic, one the segment table places in another district, or one whose
# written ward cannot lie in the learned district answers None.
LEARNED_STREET_MIN_COUNT = 3
LEARNED_STREET_MIN_RATIO = 0.9
_LEARNED_TABLE = {}


def learned_streets_enabled():
    """The flag: ON by default (Khanh 29/11); env RULE_LEARNED_STREETS=0 turns it off."""
    return os.environ.get("RULE_LEARNED_STREETS", "1") != "0"


def _learned_table(city=cities.DEFAULT_CITY):
    if city not in _LEARNED_TABLE:
        try:
            with open(cities.catalog_path("street_district_learned", city), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        _LEARNED_TABLE[city] = data if isinstance(data, dict) else {}
    return _LEARNED_TABLE[city]


def learned_street_district(street, ward=None, city=cities.DEFAULT_CITY,
                            min_count=LEARNED_STREET_MIN_COUNT, min_ratio=LEARNED_STREET_MIN_RATIO):
    """District of a written street from the learned street table, or None when it must not be guessed."""
    if not street:
        return None
    folded = _norm(street)
    bare = re.sub(r"^(?:duong|street|st|kiet|hem|alley)\s+", "", _strip_road_prefix(folded))
    keys = []
    for cand in (folded, bare, re.sub(r"^\d+(?:\s*[/.-]\s*\d+)*\s+", "", bare)):
        cand = _strip_road_prefix(cand)
        if cand and cand not in keys:
            keys.append(cand)
    counts, conflicts, _wards = _street_evidence(city)
    table = _learned_table(city)
    for key in keys:
        entry = table.get(key)
        if not isinstance(entry, dict) or not entry.get("district"):
            continue
        if key in AMBIGUOUS_STREET_DISTRICTS or key in conflicts or _GENERIC_STREET.match(key):
            return None
        try:
            if int(entry.get("count", 0)) < min_count or float(entry.get("ratio", 0)) < min_ratio:
                return None
        except (TypeError, ValueError):
            return None
        seg = street_segment_area(key, city=city)
        if seg is not None:
            if seg["status"] in ("ambiguous", "dominant"):   # a street on several old districts is never guessed
                return None
            if seg["district"] and seg["district"] != entry["district"]:
                return None
        if ward:
            olds = old_districts_for_ward(ward)
            if olds and entry["district"] not in olds:
                return None
        return entry["district"]
    return None


def _street_counts_area(street_key, city=cities.DEFAULT_CITY):
    """HOASON2c: district of a numbered street ("hoa son 8") from the street tables, for listings.
    (a) the exact key passes the usual thresholds; or (b) fall back to the root key ("hoa son")
    only when at least one numbered key "root k" is in the table and every one has the same top district as the root,
    so a numbered street is never assumed to share the district of its root (An Mỹ 2 differs).
    Never falls back to a shorter first word ("hoa")."""
    counts, conflicts, _wards = _street_evidence(city)

    def top(key):
        entry = counts.get(key)
        if key in conflicts or not isinstance(entry, dict):
            return None
        total = sum(v for v in entry.values() if isinstance(v, int))
        if not total:
            return None
        district, best = max(entry.items(), key=lambda kv: kv[1])
        return district, total, best / total

    exact = top(street_key)
    if exact and exact[1] >= STREET_MIN_LISTINGS and exact[2] >= STREET_MIN_SHARE:
        return {"district": exact[0], "ward": None}
    match = re.match(r"^(.+?)\s+\d+$", street_key)
    root = top(match.group(1)) if match else None
    if not root or root[1] < STREET_MIN_LISTINGS or root[2] < STREET_MIN_SHARE:
        return None
    numbered = 0
    for other in counts:
        if re.fullmatch(re.escape(match.group(1)) + r"\s+\d+", other):
            seen = top(other)
            if seen:
                numbered += 1
                if seen[0] != root[0]:
                    return None
    if not numbered:      # no numbered street of this root is in the table: nothing to lean on
        return None
    return {"district": root[0], "ward": None}


def street_catalog_area(marked_norm, min_tokens=1, city=cities.DEFAULT_CITY):
    """District (and a firm ward) of a street named at the start of marked_norm.

    Longest token prefix present in the street tables wins, so "hoa son 7 duoi
    10tr" finds "hoa son 7".  None when the street is unknown, thin or contested.
    """
    counts, conflicts, wards = _street_evidence(city)
    tokens = marked_norm.split()
    for n in range(min(len(tokens), 6), max(min_tokens, 1) - 1, -1):
        key = " ".join(tokens[:n])
        # HOASON2d: no back-off to a one-word key ("hoa") while more words follow that are not a number.
        if n == 1 and len(tokens) > 1 and not tokens[1].isdigit():
            continue
        found = street_table_area(key, city)
        if found is None:
            if (street_segment_area(key, city=city) is not None
                    or isinstance(counts.get(key), dict) or key in conflicts):
                return None
            continue
        ward = None
        wentry = wards.get(key)
        if (isinstance(wentry, dict) and wentry.get("ratio") == 1.0
                and wentry.get("count", 0) >= STREET_WARD_MIN_LISTINGS):
            ward = wentry.get("ward")
        return {"district": found["district"], "ward": ward}
    return None


def _strip_street_places(original, t):
    """Drop area names that follow a street marker when the street is a known
    street (street tables give it a real district).  Returns (text, area) where
    area is the street's own district, or None."""
    d = _load()
    street_area = None
    # Names of current wards were always streets after a marker.  Other
    # area-like names (old unit, old district, alias) are only dropped when
    # the street tables prove a real street with a district.
    ward_keys = set(d["ward_by_norm"])
    other_keys = (set(d["old_unit_by_norm"]) | set(d["legacy_by_norm"])
                  | set(d["alias_by_norm"])) - ward_keys
    for marker in re.finditer(r"(?<!\w)(đường|street|duong)(?!\w)\s+([^,;]+)", original):
        if marker.group(1) == "duong" and marker.group(1) != marker.group(1).lower():
            continue
        marked = _norm(marker.group(2)).strip()
        for keys, always in ((ward_keys, True), (other_keys, False)):
            hit = next((key for key in sorted(keys, key=len, reverse=True)
                        if re.match(r"^" + re.escape(key) + r"(?:\b|\s)", marked)), None)
            if hit is None:
                continue
            found = street_catalog_area(marked, len(hit.split()))
            if always or found:
                t = re.sub(r"\b(?:duong|street)\s+" + re.escape(hit) + r"\b", " ", t)
                street_area = street_area or found
            break
    return t, street_area


def client_area_scrub(text):
    """Folded client text without non-area places: "P. X" is a ward and a
    Bà Nà view is a sight."""
    return _client_prescrub(text)[1]


def client_street_ambiguous(text, city=cities.DEFAULT_CITY):
    """GEOSEG: True when the client text names, after a street marker, a street on several old districts
    that Nha Tot does not settle (its district stays open; no place-name fallback may fill it)."""
    original, _t = _client_prescrub(text)
    for marker in re.finditer(r"(?<!\w)(đường|street|duong)(?!\w)\s+([^,;]+)", original):
        tokens = _norm(marker.group(2)).split()
        for n in range(min(len(tokens), 6), 0, -1):
            hit = street_segment_area(" ".join(tokens[:n]), city=city)
            if hit is not None:
                if hit["status"] == "ambiguous":
                    return True
                break
    return False


def client_street_district(text):
    """District of a known street named after a street marker whose name is also
    an area name (e.g. "đường Hóa Sơn 7" -> Hải Châu), else None."""
    original, t = _client_prescrub(text)
    street_area = _strip_street_places(original, t)[1]
    return street_area["district"] if street_area else None


def guess_client_area(text, city=cities.DEFAULT_CITY):
    """Read a client area using client-specific street and merger rules.

    ``guess_area`` remains the listing reader.  Client needs also recognize
    legacy/non-ward names and must not treat a street named after a former
    Quang Nam unit as an administrative area.
    """
    original, t = _client_prescrub(text)
    if not t.strip():
        return {"district": None, "ward": None}
    for place in cities.neighbour_places(city):
        for alias in cities.city_info(city)["aliases"]:
            pair = (re.escape(_norm(place)), re.escape(alias))
            if re.search(r"\b%s\s+(?:hoac|or)\s+%s\b" % pair, t) or re.search(
                    r"\b%s\s+(?:hoac|or)\s+%s\b" % pair[::-1], t):
                return {"district": None, "ward": None}
    for place, target in cities.fixed_places(city).items():
        if re.search(r"\b" + re.escape(place) + r"\b", t):
            named = [d for d in cities.districts(city) if _whole_phrase(_norm(d), t)]
            if named:
                return {"district": named[0], "ward": None}
            return {"district": target["district"], "ward": target["ward"]}
    unstripped = t
    t, street_area = _strip_street_places(original, t)
    area = guess_area(t, accent_text=original)
    if area.get("district") or area.get("ward"):
        return area
    if street_area:
        # The street's own district.  When the plain reading already agrees on
        # that district, keep it (it may carry a ward the street tables lack).
        plain = guess_area(unstripped, accent_text=original)
        if plain.get("district") == street_area["district"]:
            return plain
        # A plain ward whose old districts include the street's district keeps
        # the ward and gains the street's district (Hòa Minh -> Liên Chiểu / Hòa Khánh).
        if (not plain.get("district") and plain.get("ward")
                and street_area["district"] in old_districts_for_ward(plain["ward"])):
            return {"district": street_area["district"], "ward": plain["ward"]}
        return street_area
    # The old client catalogue contains useful named neighbourhoods that are
    # not wards in the merger reader.
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "data", "locations.json"), encoding="utf-8") as fh:
            catalog = json.load(fh)
    except (OSError, ValueError):
        catalog = {}
    for item in catalog.get("non_ward_areas", []):
        key = _norm(item.get("name"))
        person_prefix = r"(?:tran|nguyen|le|pham|vo|do)\s+"
        # PRICEVI2: unaccented "ngo" before a place is the alley word, not the surname Ngo (accented Ngô keeps the person reading).
        ngo_person = re.search(r"ngô\s+" + re.escape(str(item.get("name") or "").lower()),
                               unicodedata.normalize("NFC", str(original or "").lower()))
        if key and _whole_phrase(key, t) and not ngo_person and not re.search(
                r"\b" + person_prefix + re.escape(key) + r"\b", t):
            return {"district": item.get("district"), "ward": None}
    return {"district": None, "ward": None}


# PERF5 13/12: area_levels is a pure function of the two strings and the loaded catalog, yet each home/client
# pair of a match count re-folded every district name again (Today with 302 homes: 22k _norm calls).
# Remembered per (district, ward, city); the entries belong to one loaded catalog object and are dropped when
# that object is replaced (reload(), tests swapping _DATA). Size-bounded; callers get a fresh dict each time.
_AREA_LEVELS_CACHE = collections.OrderedDict()
_AREA_LEVELS_CACHE_MAX = 8192
_AREA_LEVELS_OWNER = {}
_AREA_LEVELS_LOCK = threading.Lock()


def area_levels(district=None, ward=None, *, city=cities.DEFAULT_CITY):
    """Return canonical ``{'district', 'ward'}`` from stored/user values."""
    try:
        data = _load(city)
        key = (district, ward, city)
        hash(key)
    except TypeError:
        return _levels_from_names(district, ward, city=city)
    with _AREA_LEVELS_LOCK:
        if _AREA_LEVELS_OWNER.get(city) is not data:
            for k in [k for k in _AREA_LEVELS_CACHE if k[2] == city]:
                del _AREA_LEVELS_CACHE[k]
            _AREA_LEVELS_OWNER[city] = data
        hit = _AREA_LEVELS_CACHE.get(key)
        if hit is not None:
            _AREA_LEVELS_CACHE.move_to_end(key)
            return dict(hit)
    found = _levels_from_names(district, ward, city=city)
    with _AREA_LEVELS_LOCK:
        if _AREA_LEVELS_OWNER.get(city) is data:
            _AREA_LEVELS_CACHE[key] = dict(found)
            while len(_AREA_LEVELS_CACHE) > _AREA_LEVELS_CACHE_MAX:
                _AREA_LEVELS_CACHE.popitem(last=False)
    return found


# HOASON2: a numbered street named like an old unit ("Hóa Sơn 2" / unit "Hòa Sơn") is not that unit
# when every known point of the street lies farther than this (same figure as map_geo
# CLUSTER_PICK_MAX_M, MAPFIX2) from the unit's ward point(s).  Unknown points -> no decision.
STREET_SHADOW_MAX_M = 6000


def _shadowed_key(key, t, d, shadowed, city):
    if _street_shadows_unit(key, t, d, city):
        shadowed.append(key)
        return True
    return False


def street_table_district(t, shadowed=(), city=cities.DEFAULT_CITY):
    """District the street tables give for a street whose name is also an old unit's name
    (shadowed keys, found in folded text t).  The same lookup the client branch uses
    (street_catalog_area); a street the tables do not settle gives None."""
    found = set()
    for key in shadowed:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", t):
            follow = re.match(r"(?:[a-z0-9 ]*?)(" + re.escape(key) + r"\s+\d{1,2})(?![a-z0-9])", t[m.start():])
            hit = street_table_area(follow.group(1), city=city) if follow else None
            if hit and hit.get("district"):
                found.add(hit["district"])
    return next(iter(found)) if len(found) == 1 else None


def _unit_ward_names(key, d):
    names = set()
    unit = d["ward_by_norm"].get(key)
    if isinstance(unit, dict) and unit.get("name"):
        names.add(unit["name"])
    for entry in d["old_unit_by_norm"].get(key) or []:
        if isinstance(entry, dict) and entry.get("new_unit"):
            names.add(entry["new_unit"])
    return names


def _street_shadows_unit(key, t, d, city=cities.DEFAULT_CITY):
    """True when every written "key" in folded text t is the start of a catalogued numbered street
    ("key N") and all known points of those streets are far from the unit(s) named key."""
    numbers = set()
    for match in re.finditer(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", t):
        if re.search(r"(?<![a-z0-9])(?:phuong|p\.?|xa|quan|q\.?)\s*$", t[:match.start()]):
            return False      # written as a stated ward / commune / district
        follow = re.match(r"\s+(\d{1,2})(?![a-z0-9])", t[match.end():])
        if not follow or (key + " " + follow.group(1) not in d["street_by_norm"]
                          and not street_table_area(key + " " + follow.group(1), city=city)):
            return False
        before = t[:match.start()].split()
        for size in (1, 2, 3):
            if len(before) >= size and " ".join(before[-size:] + [key, follow.group(1)]) in d["street_by_norm"]:
                return False  # the written street is a longer catalogue name ("nhon hoa phuoc 1")
        numbers.add(follow.group(1))
    if not numbers:
        return False
    try:
        from geo import map_geo
        catalog = map_geo.load_catalog()
        wanted = {_norm(n) for n in _unit_ward_names(key, d)}
        refs = [map_geo._point(u) for u in catalog.get("admin_units", [])
                if u.get("type") == "ward" and _norm(u.get("name")) in wanted and map_geo._point(u)]
        if not refs:
            return False
        spread = map_geo.load_street_spread()
        for entry in catalog.get("streets", []):
            if map_geo._street_key(entry.get("name")) not in {key + " " + n for n in numbers}:
                continue
            points = [map_geo._point(entry)]
            for cl in (spread.get(entry.get("name")) or {}).get("clusters") or []:
                points.append((cl.get("lat"), cl.get("lon")))
            for pt in points:
                if pt and None not in pt and min(map_geo._distance(pt, r) for r in refs) <= STREET_SHADOW_MAX_M:
                    return False
            if not any(points):
                return False
        if any(map_geo._street_key(e.get("name")) in {key + " " + n for n in numbers}
               for e in catalog.get("streets", [])):
            return True
        # No catalogue point (e.g. Hóa Sơn 8): the street tables decide.  The street shadows the
        # unit when they give a district that is none of the unit's former districts.
        unit_districts = {_norm(x) for n in _unit_ward_names(key, d)
                          for x in catalog.get("ward_districts", {}).get(n, [])}
        found = [street_table_area(key + " " + n, city=city) for n in numbers]
        return bool(unit_districts) and all(
            f and _norm(f["district"]) not in unit_districts for f in found)
    except Exception:
        return False



_BRIDGE_MARK = {"cau", "bridge"}
_ALLEY_TOKEN = re.compile(r"^(?:\d+[a-z]?(?:/\d+[a-z]?)+|[a-z]\d{1,4}[a-z]?)$")
_ROAD_WORD = {"duong", "street", "st"}


def _text_without_bridge(text, street):
    """GEOFIX: text with every "cau <street>" / "<street> bridge" removed when each written mention of the
    street is a bridge; None when the street is also written as a road (or not as a bridge at all)."""
    words = re.findall(r"\S+", text or "")
    folded = [re.sub(r"[^\w/-]", "", _norm(w)) for w in words]
    key = _strip_road_prefix(_norm(street)).split()
    if not key:
        return None
    size, mentions, drop = len(key), 0, set()
    for i in range(len(folded) - size + 1):
        if folded[i:i + size] != key:
            continue
        mentions += 1
        if i > 0 and folded[i - 1] in _BRIDGE_MARK:
            drop.update(range(i - 1, i + size))
        elif i + size < len(folded) and folded[i + size] in _BRIDGE_MARK:
            drop.update(range(i, i + size + 1))
    if not mentions or len(drop) != mentions * (size + 1):
        return None
    return " ".join(w for i, w in enumerate(words) if i not in drop)


def _building_beats_street(street_key, building_districts, city=cities.DEFAULT_CITY):
    """GEOFIX: a known building naming one district beats a street that spans districts and was settled
    only by Nha Tot's counts (status dominant)."""
    if len(building_districts) != 1:
        return False
    hit = street_segment_area(street_key, city=city)
    return bool(hit and hit["status"] == "dominant")


def alley_segment_district(t, city=cities.DEFAULT_CITY):
    """GEOFIX: district of an alley written as "<number/number> [duong] <road>" or "K391 <road>" when the
    segment table has that exact alley key with one firm district (folded text t).  None otherwise."""
    tokens = re.findall(r"[a-z0-9/-]+", t)
    found = set()
    for i, token in enumerate(tokens):
        if not _ALLEY_TOKEN.match(token):
            continue
        rest = tokens[i + 1:i + 8]
        if rest and rest[0] in _ROAD_WORD:
            rest = rest[1:]
        for n in range(min(len(rest), 6), 0, -1):
            name = " ".join(rest[:n])
            hits = [street_segment_area(key, city=city)
                    for key in (token + " " + name, token + " duong " + name)]
            districts = {h["district"] for h in hits if h and h["status"] == "single"}
            if len(districts) == 1:
                found |= districts
                break
    return next(iter(found)) if len(found) == 1 else None


def guess_area(text, *, city=cities.DEFAULT_CITY, accent_text=None):
    """Guess both area levels from free text.

    Only whole phrases count.  Matches from the former Da Nang province win
    before former Quang Nam names, then the longest phrase wins.  This makes
    street names such as Đông Giang and Núi Thành stop overriding a stated
    inner-city location.
    """
    t = _norm(text)
    if not t:
        return {"district": None, "ward": None}
    # These are landmarks, not area mentions, when they are the only use of
    # the unit name in a listing.  Keep this deliberately small: an explicit
    # unit mention elsewhere in the same text must still win.
    landmark_only_phrases = {
        "thuan phuoc": "thuan phuoc bay",
        "thu bon": "song thu bon",
        "ba na": "ba na hills",
    }

    def is_landmark_only(key):
        landmark = landmark_only_phrases.get(key)
        if not landmark:
            return False
        key_count = len(re.findall(r"(?<![a-z0-9])" + re.escape(key) +
                                   r"(?![a-z0-9])", t))
        landmark_count = len(re.findall(r"(?<![a-z0-9])" + re.escape(landmark) +
                                        r"(?![a-z0-9])", t))
        return key_count and key_count == landmark_count

    d = _load(city)
    # A district marker disambiguates names shared by an old district and a
    # current ward (notably Liên Chiểu).  Keep the ward guess, but make the
    # explicitly stated legacy district authoritative.
    explicit_district = None
    marker = r"(?:quan|q\.|district|dist)"
    proximity = (r"(?:giap(?:\s+voi)?|gan(?:\s+voi)?|canh|sat|"
                 r"near(?:\s+the)?|bordering|next\s+to|close\s+to|cach)")
    marked_districts = set()
    for name in d["districts"]:
        key = _norm(name)
        patterns = (
            r"(?<![a-z0-9])" + marker + r"\s*" + re.escape(key) + r"(?![a-z0-9])",
            r"(?<![a-z0-9])" + re.escape(key) + r"\s*" + marker + r"(?![a-z0-9])",
        )
        for pattern in patterns:
            for match in re.finditer(pattern, t):
                before = t[:match.start()]
                if re.search(proximity + r"\s*$", before):
                    continue
                marked_districts.add(name)
                break
    if len(marked_districts) == 1:
        explicit_district = next(iter(marked_districts))
    stated_legacy_districts = {
        _district_name(name, city) for key, name in d["legacy_by_norm"].items()
        if _shape_ok(key) and _whole_phrase(key, t) and _district_name(name, city)
    }
    hits = []
    shadowed = []
    for key, unit in d["ward_by_norm"].items():
        entry = d["unit_map"].get(key, {})
        if (_shape_ok(key) and _whole_phrase(key, t) and not is_landmark_only(key)
                and not _shadowed_key(key, t, d, shadowed, city)
                and not _accents_contradict(
                    key, unit["name"], text if accent_text is None else accent_text)):
            # A former district name is not the current ward of that name
            # when the merger split the district.  An explicit "phường X"
            # still names the current ward and is accepted.
            if (key in d["split_old_districts"] and
                    not re.search(r"(?<![a-z0-9])phuong\s+" + re.escape(key) +
                                  r"(?![a-z0-9])", t)):
                continue
            hits.append((entry.get("origin") != cities.ward_origin(city), -len(key),
                         unit["name"], None))
    if not hits:
        legacy_hits = sorted(
            ((match.start(), name) for key, name in d["legacy_by_norm"].items()
             if _shape_ok(key) for match in re.finditer(
                 r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", t)),
            key=lambda item: item[0])
        old_district = next((_district_name(name, city) for _, name in legacy_hits
                             if _district_name(name, city)), None)
        if old_district:
            return {"district": old_district, "ward": None}
        # Historical ward names are a fallback.  They must not steal a
        # current-unit phrase in the same address (several are street names).
        for key, aliases in d["old_unit_by_norm"].items():
            if _shape_ok(key) and _whole_phrase(key, t):
                if is_landmark_only(key) or _shadowed_key(key, t, d, shadowed, city):
                    continue
                for entry in aliases:
                    if entry.get("origin") != cities.ward_origin(city):
                        continue
                    hits.append((entry.get("origin") != cities.ward_origin(city), -len(key),
                                 entry["new_unit"], key))
        for key, alias in d["alias_by_norm"].items():
            if _shape_ok(key) and _whole_phrase(key, t):
                hits.append((False, -len(key), alias["new_unit"], key))
    if not hits:
        # Roads can cross old district boundaries.  Keep only catalog roads
        # that are unique and not known to be ambiguous in source records.
        d = _load(city)
        # GEOFIX: an alley key of the segment table (one district) beats the multi-district road it leaves.
        alley = alley_segment_district(t, city)
        if alley:
            return {"district": alley, "ward": None}
        candidates = set()
        street = find_street_in_text(text, city=city)
        # GEOFIX: "cau X" is a landmark, not the address "duong X": a bridge-only street counts last.
        bridge_street = None
        if street:
            rest = _text_without_bridge(text, street)
            if rest is not None:
                bridge_street, street = street, find_street_in_text(rest, city=city)
        street_key = _strip_road_prefix(_norm(street)) if street else ""
        street_district = None
        if street_key and street_key not in AMBIGUOUS_STREET_DISTRICTS:
            street_district = d["street_districts"].get(street_key)
        folded = _norm(text)
        building_districts = {district for key, district in d["building_districts"].items()
                              if _whole_phrase(key, folded)}
        if street_district and not _building_beats_street(street_key, building_districts, city):
            candidates.add(street_district)
        candidates |= building_districts
        if not candidates and bridge_street:
            bridge_key = _strip_road_prefix(_norm(bridge_street))
            if bridge_key not in AMBIGUOUS_STREET_DISTRICTS and d["street_districts"].get(bridge_key):
                candidates.add(d["street_districts"][bridge_key])
        if not candidates:
            table = street_table_district(t, shadowed, city)
            if table:
                return {"district": table, "ward": None}
        if len(candidates) == 1:
            return {"district": next(iter(candidates)), "ward": None}
        return {"district": None, "ward": None}
    if (not explicit_district and len(stated_legacy_districts) == 1 and
            not re.search(r"(?<![a-z0-9])phuong\s+" + re.escape(
                _norm(next(iter(stated_legacy_districts)))) + r"(?![a-z0-9])", t) and
            all(hit[0] for hit in hits)):
        explicit_district = next(iter(stated_legacy_districts))
    hits.sort(key=lambda x: (x[0], x[1], x[2]))
    _rural, _length, ward_name, source_key = hits[0]
    result = _levels_from_names(ward=source_key or ward_name, city=city)
    if explicit_district:
        result["district"] = explicit_district
        if result.get("ward"):
            entry = d["unit_map"].get(_norm(result["ward"]), {})
            if explicit_district not in (entry.get("old_districts") or []):
                result["ward"] = None
    if result.get("ward") and not result.get("district"):
        # GEOSEG R3: a written ward that spans several old districts picks the segment of a
        # multi-district street when exactly one of the street's districts is among the ward's.
        street = find_street_in_text(text, city=city)
        key = _strip_road_prefix(_norm(street)) if street else ""
        hit = street_segment_area(key, city=city) if key else None
        if hit and len(hit["districts"]) >= 2:
            shared = [x for x in hit["districts"] if x in old_districts_for_ward(result["ward"])]
            if len(shared) == 1:
                result["district"] = shared[0]
    return result


def infer_city(parsed=None, raw_text="", default_city=cities.DEFAULT_CITY):
    """Infer a row's city without adding city data to the parsed payload."""
    default_city = cities.clean_city(default_city)
    raw_clue = raw_text if isinstance(raw_text, str) and raw_text.strip() else ""
    named = cities.cities_named_in(raw_clue)
    if len(named) == 1:
        return {"city": named[0], "source": "explicit", "candidates": list(named)}
    if len(named) > 1:
        return {"city": default_city, "source": "ambiguous", "candidates": list(named)}

    fields = parsed or {}
    for source in ("ward", "district", "building", "street"):
        field = "building_name" if source == "building" else source
        value = fields.get(field)
        clue = value if isinstance(value, str) and value.strip() else ""
        found = []
        for city in cities.known_cities():
            catalog = city_catalog(city)
            if source == "ward":
                key = _norm(clue).strip()
                matched = bool(key and (key in catalog["ward_by_norm"]
                                        or key in catalog["alias_by_norm"]
                                        or key in catalog["old_unit_by_norm"]))
            elif source == "district":
                key = re.sub(r"^(quan|huyen)\s+", "",
                             _norm(clue).strip())
                matched = any(_norm(name) == key for name in catalog["districts"])
            elif source == "building":
                key = _norm(clue).strip()
                matched = bool(key and (key in catalog["building_districts"] or any(
                    key in building.get("_keys", ()) for building in catalog["buildings"])))
            else:
                matched = find_street_in_text(clue, city=city) is not None
            if matched:
                found.append(city)
        if len(found) == 1:
            return {"city": found[0], "source": source, "candidates": found}
        if len(found) > 1:
            return {"city": default_city, "source": "ambiguous", "candidates": found}
    return {"city": default_city, "source": "default", "candidates": []}


def areas_match(left, right, *, city=cities.DEFAULT_CITY):
    """Whether two listing/client area payloads satisfy the shared rule."""
    a = area_levels((left or {}).get("district"), (left or {}).get("ward"), city=city)
    b = area_levels((right or {}).get("district"), (right or {}).get("ward"), city=city)
    if not b["district"] and not b["ward"]:
        return True
    a_districts = {a["district"]} if a["district"] else set()
    for ward in (a["ward"],):
        entry = _load(city)["unit_map"].get(_norm(ward)) if ward else None
        a_districts.update((entry or {}).get("old_districts", ()))
    b_districts = {b["district"]} if b["district"] else set()
    for ward in (b["ward"],):
        entry = _load(city)["unit_map"].get(_norm(ward)) if ward else None
        b_districts.update((entry or {}).get("old_districts", ()))
    return bool(a_districts.intersection(b_districts)) or bool(
                (a["ward"] and a["ward"] == b["ward"]))


def old_districts_for_ward(ward):
    """All former districts represented by a current unit (read-only)."""
    entry = _load()["unit_map"].get(_norm(ward)) if ward else None
    return tuple((entry or {}).get("old_districts", ()))


# ----------------------------------------------------------------- streets

def _score_key(key, q):
    if key.startswith(q):
        return 3
    if q in key:
        return 2
    tokens = q.split()
    if tokens and all(tok in key for tok in tokens):
        return 1
    return -1


def resolve_street(phrase, city=cities.DEFAULT_CITY):
    """(catalog name, []) for a phrase naming one road; (None, names) when differently accented
    roads share its folded key and the phrase does not match one of them by accents; (None, [])
    when it is not a catalog street. DOANFIX R1/R2: shared by every reader."""
    d = _load(city)
    key = _strip_road_prefix(_norm(phrase).strip())
    name = d["street_by_norm"].get(key)
    if name is None:
        return None, []
    names = d.get("street_ambiguous", {}).get(key)
    if not names:
        return name, []
    core = re.sub(r"^(đường|duong|street|st)\s+", "", str(phrase).strip().lower())
    if has_accents(core):
        hit = d["street_by_accent"].get(accent_key(phrase, strip_house=False))
        if hit in names:
            return hit, []
    return None, list(names)


def search_streets(query, limit=5):
    """Top-N street matches for a partial query (accent-insensitive; exact accents first)."""
    q = _strip_road_prefix(_norm(query).strip())
    if len(q) < 2:
        return []
    d = _load()
    typed = accent_key(query, strip_house=False) if has_accents(query) else None
    scored = []
    for key, akey, name in d["street_search"]:
        sc = _score_key(key, q)
        if sc < 0:
            continue
        if key in d["street_ambiguous"]:
            if key == q:
                sc += 1
            if typed and akey == typed:
                sc += 2
        scored.append((sc, name))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [name for _, name in scored[:limit]]


def find_street_in_text(text, *, city=cities.DEFAULT_CITY):
    """Find a real catalog street name mentioned in free text.

    Extracts candidate phrases (1-4 capitalized words) and checks them
    against the street index. Returns the display name or None (also None
    when the text names a road shared by differently accented roads).
    """
    t = text or ""
    if not t:
        return None
    d = _load(city)
    # candidate phrases: sequences of capitalized words (VN or ASCII)
    words = re.findall(r"[A-ZÀ-Ỹ][a-zà-ỹ]*|\d+", t)
    cands = {}
    for n in (4, 3, 2, 1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i:i + n])
            if len(phrase) >= 2:
                candidate = _strip_road_prefix(_norm(phrase))
                cands.setdefault(candidate, (i, phrase))
    # Longest first for the most-specific match; textual order breaks ties.
    for c in sorted(cands, key=lambda candidate: (-len(candidate), cands[candidate][0])):
        if c in d["street_by_norm"]:
            return resolve_street(cands[c][1], city)[0]   # None when the road is ambiguous
    return None


def search_alleys(query, limit=5):
    """Text search over alleys (not for button UI)."""
    q = _norm(query).strip()
    if len(q) < 2:
        return []
    scored = []
    seen = set()
    for a in _load()["alleys"]:
        sc = _score_key(a["_key"], q)
        if sc >= 0 and a["_key"] not in seen:
            seen.add(a["_key"])
            scored.append((sc, a["name"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [name for _, name in scored[:limit]]


def search_neighborhoods(query, limit=5):
    q = _norm(query).strip()
    if len(q) < 2:
        return []
    scored = []
    seen = set()
    for n in _load()["neighborhoods"]:
        sc = _score_key(n["_key"], q)
        if sc >= 0 and n["_key"] not in seen:
            seen.add(n["_key"])
            scored.append((sc, n["name"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [name for _, name in scored[:limit]]


# --------------------------------------------------------------- buildings

def catalog_buildings():
    """The 952 catalog buildings (junk-filtered) for merging."""
    return _load()["buildings"]


def stats():
    d = _load()
    return {
        "wards": len(d["wards"]),
        "communes": len(d["communes"]),
        "streets": len(d["streets"]),
        "alleys": len(d["alleys"]),
        "neighborhoods": len(d["neighborhoods"]),
        "buildings": len(d["buildings"]),
        "legacy_districts": len(d["legacy_districts"]),
    }
