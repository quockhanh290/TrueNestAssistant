"""Presentation adapters for listing code labels.

Readers use this module for legacy shapes; label text usually comes from
``listing_codes`` and therefore from ``data/listing_codes.json``.  The short
broker furnishing table is the one label set that does not come from that
file.
"""
from listings.listing_codes import CODE_TABLE, availability, label, pet_policy

_LEGACY_AMENITY_VIEWS = {"seaview": "sea", "cityview": "city"}
FURNISHING_SHORT_VI = {"full": "Đầy đủ", "basic": "Cơ bản", "empty": "Trống"}
# FURNFULL 13/12: the spec tile is narrow (4 cells in a row), so English shows one word, not the long catalogue text.
FURNISHING_SHORT_EN = {"full": "Full", "basic": "Basic", "empty": "Unfurnished"}


def furnishing_code(raw):
    """FURNFULL 13/12: free furnishing text ("Fully furnished", "fully_furnished", "nội thất đầy đủ",
    "Full nội thất", "semi furnished", "unfurnished") -> 'full' / 'basic' / 'empty'; None if unrecognised."""
    import re
    import unicodedata
    text = str(raw or "").strip().lower()
    if not text:
        return None
    if text in FURNISHING_SHORT_VI:
        return text
    text = text.replace("đ", "d")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    text = re.sub(r"[_\-]+", " ", text)
    if re.search(r"unfurnish|khong noi that|noi that trong|\bno furniture|\bnone\b|\bempty\b|\btrong\b|\bbare\b|ban giao tho", text):
        return "empty"
    if re.search(r"semi|\bbasic|partial|co ban|mot phan", text):
        return "basic"
    if re.search(r"\bfull|day du|cao cap|hoan thien", text):
        return "full"
    return None


def furnishing_short(raw, lang="vi"):
    """Return the shared short broker label for a stored furnishing value.

    A coded value or any recognisable free text gives the short label; text nobody can read is shown as is."""
    text = str(raw or "").strip()
    code = furnishing_code(text)
    if code:
        if lang == "vi":
            return FURNISHING_SHORT_VI[code]
        if lang == "en":
            return FURNISHING_SHORT_EN[code]
        return label("furnishing", code, lang)
    if lang == "vi":
        return text
    return label("furnishing", text, lang)


def value(field, raw, lang="vi"):
    if field == "pet_policy":
        raw = pet_policy(raw)
    localized = label(field, raw, lang)
    if lang == "vi" or localized != raw or not isinstance(raw, str):
        return localized
    # Some legacy rows stored the old Vietnamese display label instead of its
    # code.  Resolve that label through the catalogue before rendering another
    # language; unknown broker-authored values remain untouched.
    wanted = raw.strip().casefold()
    for code, entry in CODE_TABLE.get(field, {}).items():
        if any(str(text).strip().casefold() == wanted for text in entry.values()):
            return label(field, code, lang)
    return localized


def amenities(parsed, lang="vi"):
    """Return ordinary amenities and legacy amenity views separately."""
    normal, views = [], []
    for raw in (parsed.get("amenities") or []):
        if not isinstance(raw, str):
            continue
        code = str(raw).strip().lower()
        if code in _LEGACY_AMENITY_VIEWS:
            # The table owns the translated object ("Biển"/"Sea"); this
            # surface adds the field context for old amenity storage.
            object_label = value("view", _LEGACY_AMENITY_VIEWS[code], lang)
            views.append("View " + (object_label.lower() if lang == "vi" else object_label))
        elif code:
            normal.append(value("amenities", raw, lang))
    # Card tag surfaces have no separate view slot; retain the contextual view
    # tag there while also exposing it through ``view_values`` for details.
    return views + normal, views


def view_values(parsed, lang="vi"):
    raw = parsed.get("view")
    values = raw if isinstance(raw, list) else ([raw] if raw not in (None, "") else [])
    _, legacy = amenities(parsed, lang)
    return [value("view", item, lang) for item in values if str(item).strip()] + legacy


def fields(parsed, status=None, lang="vi"):
    out = {field: "" for field in (
        "property_type", "property_subtype", "pet_policy", "lease_type",
        "electricity_unit", "water_unit", "foreigner_ok", "ev_policy",
        "area_landmark")}
    out.update({field: value(field, parsed.get(field), lang) for field in (
        "property_type", "property_subtype", "pet_policy", "lease_type",
        "electricity_unit", "water_unit", "foreigner_ok", "ev_policy",
        "area_landmark") if parsed.get(field) not in (None, "")})
    out["pet_policy"] = value("pet_policy", parsed.get("pet_policy",
                                      parsed.get("pet_friendly")), lang)
    out["furnishing"] = furnishing_short(parsed.get("furnishing"), lang)
    shown_amenities, _ = amenities(parsed, lang)
    out["amenities"] = shown_amenities
    out["view"] = view_values(parsed, lang)
    out["availability"] = availability(parsed, status or parsed.get("status"))
    return out
