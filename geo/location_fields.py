"""LOCFORM: one shared rule set for the "Vị trí" fields of a listing (bot = web).

Street / building names are stored with the catalog spelling when they match, else as typed;
the ward must belong to the district; the alley is a code (frontage / car_alley / moto_alley).
Callers must go through this module's attributes (e.g. ``location_fields.canonical_street``)
so both the bot path (listing_rules.edit_listing_field) and the web path decide the same way.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import re

import db
import listing_codes
import locations

_PREFIX_WORDS = {"so", "kiet", "k", "hem", "ngo"}
_STREET_KINDS = ("street", "building")
SUGGEST_LIMIT = 5


def _clean(text):
    return " ".join(str(text).split()) if text is not None else ""


def _split_prefix(text):
    """(house-number prefix as typed, rest). Prefix tokens hold a digit or are so/kiet/k/hem/ngo."""
    tokens = _clean(text).split()
    cut = 0
    for token in tokens:
        key = locations._norm(token)
        if re.search(r"\d", token) or key in _PREFIX_WORDS:
            cut += 1
        else:
            break
    return " ".join(tokens[:cut]), " ".join(tokens[cut:])


def _street_key(text):
    return locations._strip_road_prefix(locations._norm(text).strip())


def _street_lookup(text):
    """Catalog street name for a whole phrase, or None."""
    if not _street_key(text):
        return None
    # DOANFIX: written accents pick the road; a folded key shared by differently accented roads
    # that the text does not settle answers None (never one of them silently).
    return locations.resolve_street(text)[0]


def _street_yi_lookup(text):
    key = _street_key(text).replace("y", "i")
    if not key:
        return None
    ambiguous = locations._load().get("street_ambiguous", {})
    matches = {display for catalog_key, display
               in locations._load()["street_by_norm"].items()
               if catalog_key.replace("y", "i") == key and catalog_key not in ambiguous}
    return next(iter(matches)) if len(matches) == 1 else None


def _street_numeric_lookup(text):
    aliases = {"2/9": "2 thang 9", "02/09": "2 thang 9"}
    key = aliases.get(_street_key(text))
    return locations.resolve_street(key)[0] if key else None


def street_match(text):
    """Canonical catalog street when matched, preserving a typed house prefix."""
    clean = _clean(text)
    if not clean:
        return None
    prefix, rest = _split_prefix(clean)
    phrases = [(clean, "")]
    if prefix and rest:
        phrases.append((rest, prefix))
    for lookup in (_street_lookup, _street_yi_lookup, _street_numeric_lookup):
        for phrase, kept_prefix in phrases:
            name = lookup(phrase)
            if name:
                return (kept_prefix + " " + name) if kept_prefix else name
    return None


def canonical_street(text):
    if text is not None and not isinstance(text, str):
        return text
    clean = _clean(text)
    if not clean:
        return None
    return street_match(clean) or clean


def _building_match(text):
    import buildings
    key = buildings._norm(_clean(text)).strip()
    if not key:
        return None
    for entry in buildings.load_catalog():
        if key in entry.get("_keys", ()):
            return entry.get("name") or None
    return None


def canonical_building(text):
    if text is not None and not isinstance(text, str):
        return text   # non-string values are kept as they came (multicity1)
    clean = _clean(text)
    if not clean:
        return None
    return _building_match(clean) or clean


def in_catalog(field, value):
    """True when the stored street / building name is a catalog name (prefix allowed)."""
    if not _clean(value):
        return False
    if field == "street":
        return street_match(value) is not None
    if field == "building_name":
        return _building_match(value) is not None
    return False


def ward_fits(district, ward):
    """Whether a (canonical) ward unit still belongs to the district; unknown pairs fit."""
    if not district or not ward:
        return True
    old = locations._district_name(district)
    if not old:
        return True
    entry = locations._load()["unit_map"].get(locations._norm(ward))
    districts = (entry or {}).get("old_districts") or ()
    return not districts or old in districts


def check_area(district, ward):
    """Catalog-check the ward, then require it to belong to the district."""
    from db.validate import catalog_location
    ward = catalog_location(ward, "ward") if ward else None
    levels = locations.area_levels(district, ward)
    unit, old = levels.get("ward"), levels.get("district")
    if unit and district and not ward_fits(district, unit):
        raise db.FieldError("ward", "ward_not_in_district")
    return {"district": old, "ward": unit}


def canonical_alley(value):
    if value is None:
        return None
    text = _clean(value)
    if not text:
        return None
    table = listing_codes.CODE_TABLE.get("alley_info", {})
    if text.lower() in table:
        return text.lower()
    folded = locations._norm(text)
    for code, labels in table.items():
        if locations._norm(labels.get("vi", "")) == folded:
            return code
    return text


def normalize_edit(field, value):
    """Apply the street / building / alley rules to one edit_listing_field call."""
    if field == "location" and isinstance(value, dict):
        out = dict(value)
        if "street" in out:
            out["street"] = canonical_street(out["street"])
        if "building_name" in out:
            out["building_name"] = canonical_building(out["building_name"])
        return out
    if field == "street":
        return canonical_street(value)
    if field == "building_name":
        return canonical_building(value)
    if field == "alley_info":
        return canonical_alley(value)
    return value


def suggest(kind, query):
    """Up to 5 {"name", "value"} catalog suggestions; ValueError for an unknown kind."""
    if kind not in _STREET_KINDS:
        raise ValueError(kind)
    query = _clean(query)
    if kind == "street":
        prefix, rest = _split_prefix(query)
        if len(rest) < 2:
            return []
        names = locations.search_streets(rest, SUGGEST_LIMIT)
        return [{"name": n, "value": (prefix + " " + n) if prefix else n}
                for n in names[:SUGGEST_LIMIT]]
    import buildings
    if len(query) < 2:
        return []
    return [{"name": e["name"], "value": e["name"]}
            for e in buildings.search_buildings(query, SUGGEST_LIMIT)[:SUGGEST_LIMIT] if e.get("name")]
