"""Registered cities and their data catalogues."""
from pathlib import Path
import re
import unicodedata


DEFAULT_CITY = "danang"


def _fold(value):
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").lower()


_DATA_DIR = Path(__file__).resolve().parent / "data"
CITIES = {
    DEFAULT_CITY: {
        "code": DEFAULT_CITY,
        "name_vi": "Đà Nẵng",
        "name_en": "Da Nang",
        "aliases": ("da nang",),
        "districts": ("Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn",
                      "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"),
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


def register_city(code, *, name_vi, name_en, aliases, districts, data_dir, files):
    if code in CITIES:
        raise ValueError(f"city already registered: {code!r}")
    CITIES[code] = {
        "code": code,
        "name_vi": name_vi,
        "name_en": name_en,
        "aliases": tuple(aliases),
        "districts": tuple(districts),
        "data_dir": str(data_dir),
        "files": dict(files),
    }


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
    plain = _fold(text)
    if not plain:
        return ()
    named = []
    for code, info in CITIES.items():
        if any(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", plain)
               for alias in info["aliases"]):
            named.append(code)
    return tuple(sorted(named))
