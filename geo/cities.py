"""Registered cities and their data catalogues."""
from pathlib import Path
import re
import unicodedata


DEFAULT_CITY = "danang"


def fold(value):
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").lower()


_fold = fold


_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CITIES = {
    DEFAULT_CITY: {
        "code": DEFAULT_CITY,
        "name_vi": "Đà Nẵng",
        "name_en": "Da Nang",
        "aliases": ("da nang",),
        "districts": ("Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn",
                      "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"),
        "district_priority": ("Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Liên Chiểu",
                              "Cẩm Lệ", "Thanh Khê", "Hòa Vang"),
        "district_adjacency": {
            "Sơn Trà": ("Ngũ Hành Sơn", "Hải Châu"),
            "Hải Châu": ("Sơn Trà", "Ngũ Hành Sơn", "Cẩm Lệ", "Thanh Khê", "Liên Chiểu"),
            "Ngũ Hành Sơn": ("Sơn Trà", "Hải Châu", "Cẩm Lệ"),
            "Liên Chiểu": ("Thanh Khê", "Hải Châu"),
            "Cẩm Lệ": ("Hải Châu", "Ngũ Hành Sơn", "Thanh Khê"),
            "Thanh Khê": ("Hải Châu", "Liên Chiểu", "Cẩm Lệ"),
        },
        "district_translit": {
            "Sơn Trà": ("선짜", "손짜", "山茶", "шон тра", "сонча"),
            "Hải Châu": ("하이쩌우", "하이짜우", "海洲", "хайчау", "хай тяу"),
            "Ngũ Hành Sơn": ("응우한선", "오행산", "五行山", "нгу хань шон"),
            "Thanh Khê": ("탄케", "清溪", "тханьке"),
            "Liên Chiểu": ("리엔찌에우", "莲沼", "льен тьеу"),
            "Cẩm Lệ": ("껌레", "锦丽", "кам ле"),
        },
        "district_abbrev": {"st": "Sơn Trà", "hc": "Hải Châu", "nhs": "Ngũ Hành Sơn",
                            "lc": "Liên Chiểu", "cl": "Cẩm Lệ", "tk": "Thanh Khê"},
        "button_districts": ("Hải Châu", "Sơn Trà", "Ngũ Hành Sơn", "Thanh Khê", "Cẩm Lệ"),
        "example_districts": ("Sơn Trà", "Hải Châu"),
        "example_address": "The Monarchy, Sơn Trà",
        "city_center_district": "Hải Châu",
        "beach_districts": ("Sơn Trà", "Ngũ Hành Sơn"),
        "ward_origin": "danang_old",
        "ward_history": {"hoa minh": "Hòa Khánh", "thuan phuoc": "Hải Châu",
                         "tho quang": "Sơn Trà"},
        "ward_history_no_target": {"hoa lien": "Hòa Vang"},
        "neighbour_places": ("Hội An",),
        "fixed_places": {"hoang sa": {"district": "Sơn Trà", "ward": "Sơn Trà"}},
        "data_dir": str(_DATA_DIR),
        "files": {
            "locations": "danang_locations.json",
            "ward_map": "danang_ward_map.json",
            "ward_aliases": "danang_ward_aliases.json",
            "legacy_catalog": "locations.json",
            "street_conflicts": "street_district_conflicts.json",
            "street_district_learned": "street_district_learned.json",
            "street_ward_learned": "street_ward_learned.json",
            "street_district_counts": "street_district_counts.json",
            "street_spread": "street_spread.json",
            "street_segments": "street_segments.json",
            "building_catalog": "building_catalog.json",
            "buildings": "buildings.json",
            "client_landmarks": "client_landmarks.json",
        },
    },
}


def known_cities():
    return tuple(CITIES)


def city_info(city=DEFAULT_CITY):
    try:
        return CITIES[city]
    except KeyError:
        raise ValueError(f"unknown city: {city!r}") from None


_EXTRA_KEYS = ("district_priority", "district_adjacency", "district_translit", "district_abbrev",
               "button_districts", "example_districts", "example_address", "city_center_district",
               "beach_districts", "ward_origin", "ward_history", "ward_history_no_target",
               "neighbour_places", "fixed_places")


def _check_extras(code, own_districts, extras):
    unknown = sorted(set(extras) - set(_EXTRA_KEYS))
    if unknown:
        raise ValueError(f"unknown city keys: {unknown}")
    own = set(own_districts)

    def need_in(name, values):
        bad = [v for v in values if v not in own]
        if bad:
            raise ValueError(f"{code}: {name} names districts outside the city: {bad}")

    if "district_priority" in extras:
        need_in("district_priority", extras["district_priority"])
    if "district_adjacency" in extras:
        for key, vals in extras["district_adjacency"].items():
            need_in("district_adjacency", (key,) + tuple(vals))
    if "district_translit" in extras:
        need_in("district_translit", extras["district_translit"])
    if "district_abbrev" in extras:
        need_in("district_abbrev", extras["district_abbrev"].values())
    for name in ("button_districts", "example_districts", "beach_districts"):
        if name in extras:
            need_in(name, extras[name])
    center = extras.get("city_center_district")
    if center is not None:
        need_in("city_center_district", (center,))


def _freeze(value):
    if isinstance(value, dict):
        return {k: _freeze(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    return value


def register_city(code, *, name_vi, name_en, aliases, districts, data_dir, files, **extras):
    if code in CITIES:
        raise ValueError(f"city already registered: {code!r}")
    _check_extras(code, districts, extras)
    entry = {
        "code": code,
        "name_vi": name_vi,
        "name_en": name_en,
        "aliases": tuple(aliases),
        "districts": tuple(districts),
        "data_dir": str(data_dir),
        "files": dict(files),
    }
    for key, value in extras.items():
        entry[key] = _freeze(value)
    CITIES[code] = entry


def _copy(value):
    if isinstance(value, dict):
        return {k: _copy(v) for k, v in value.items()}
    return value


def _get(city, key, default):
    info = city_info(city)
    return info[key] if key in info else default


def district_slug(name):
    return re.sub(r"[^a-z0-9]+", "_", fold(name)).strip("_")


def districts(city=DEFAULT_CITY):
    return tuple(city_info(city)["districts"])


def district_by_fold(city=DEFAULT_CITY):
    return {fold(d): d for d in districts(city)}


def district_priority(city=DEFAULT_CITY):
    return tuple(_get(city, "district_priority", districts(city)))


def district_adjacency(city=DEFAULT_CITY):
    return _copy(_get(city, "district_adjacency", {}))


def district_translit(city=DEFAULT_CITY):
    return _copy(_get(city, "district_translit", {}))


def district_abbrev(city=DEFAULT_CITY):
    info = city_info(city)
    if "district_abbrev" in info:
        return dict(info["district_abbrev"])
    out = {}
    for name in districts(city):
        base = "".join(w[0] for w in fold(name).split())
        code, n = base, 1
        while code in out:
            n += 1
            code = f"{base}{n}"
        out[code] = name
    return out


def button_districts(city=DEFAULT_CITY):
    return tuple(_get(city, "button_districts", districts(city)))


def example_districts(city=DEFAULT_CITY):
    return tuple(_get(city, "example_districts", districts(city)[:1]))


def example_district(city=DEFAULT_CITY, index=0):
    items = example_districts(city)
    return items[index % len(items)]


def example_address(city=DEFAULT_CITY):
    return _get(city, "example_address", districts(city)[0])


def city_center_district(city=DEFAULT_CITY):
    return _get(city, "city_center_district", None)


def beach_districts(city=DEFAULT_CITY):
    return tuple(_get(city, "beach_districts", ()))


def ward_origin(city=DEFAULT_CITY):
    return _get(city, "ward_origin", f"{city_info(city)['code']}_old")


def ward_history(city=DEFAULT_CITY):
    return dict(_get(city, "ward_history", {}))


def ward_history_no_target(city=DEFAULT_CITY):
    return dict(_get(city, "ward_history_no_target", {}))


def neighbour_places(city=DEFAULT_CITY):
    return tuple(_get(city, "neighbour_places", ()))


def fixed_places(city=DEFAULT_CITY):
    return _copy(_get(city, "fixed_places", {}))


def city_name_forms(city=DEFAULT_CITY):
    aliases = tuple(city_info(city)["aliases"])
    return aliases + tuple("thanh pho " + a for a in aliases)


def all_folded_districts():
    return frozenset(fold(d) for code in tuple(CITIES) for d in districts(code))


def all_folded_place_words():
    words = set(all_folded_districts())
    for code in tuple(CITIES):
        words.update(fold(p) for p in neighbour_places(code))
    return frozenset(words)


def all_district_translit():
    out = []
    for code in tuple(CITIES):
        for forms in district_translit(code).values():
            out.extend(forms)
    return tuple(out)


def all_city_aliases():
    out = []
    for code in tuple(CITIES):
        out.extend(CITIES[code]["aliases"])
    return tuple(out)


def catalog_path(name, city=DEFAULT_CITY):
    info = city_info(city)
    try:
        filename = info["files"][name]
    except KeyError:
        raise ValueError(f"unknown catalogue: {name!r}") from None
    return str(Path(info["data_dir"]) / filename)


def clean_city(value, fallback=DEFAULT_CITY):
    return value if value in CITIES else fallback


def cities_named_in(text):
    plain = fold(text)
    if not plain:
        return ()
    named = []
    for code, info in CITIES.items():
        if any(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", plain)
               for alias in info["aliases"]):
            named.append(code)
    return tuple(sorted(named))
