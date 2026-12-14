"""Type checks for values the db layer stores.

The db layer is the one place that knows each column's type, so every
create_*/update_* that takes a number, a time, a list, a status or a switch
runs the value through here. A value that cannot be read is refused with
FieldError (the webapp turns it into HTTP 400 with the field name); it is
never stored as text in a REAL column or silently turned into 0.

SQLite triggers (core._migrate_type_triggers) are the second wall: they
catch writes that bypass this module (scripts, DB Browser).
"""
import math
import datetime as _dt
import re
import json
import os
import unicodedata
from geo import cities
from db import vntime

# epoch seconds between 2000-01-01 and 2100-01-01: a millisecond timestamp
# or a bare small number is a bug, not a time
_EPOCH_MIN = 946684800.0
_EPOCH_MAX = 4102444800.0

_TRUE = {"true", "1", "yes", "on"}
_FALSE = {"false", "0", "no", "off"}


class FieldError(ValueError):
    """A value for `field` cannot be stored. reason: short machine word."""

    def __init__(self, field, reason="bad_type", suggested_value=None,
                 fields=None):
        super().__init__(f"{field}: {reason}")
        self.field = field
        self.reason = reason
        self.suggested_value = suggested_value
        # Keep the original single-field attributes for bot callers, while
        # allowing HTTP to report every independently-invalid form control.
        self.fields = fields or [{"field": field, "reason": reason}]


def combined_field_error(errors):
    """Turn several FieldErrors into the backwards-compatible first error."""
    first = errors[0]
    return FieldError(first.field, first.reason, first.suggested_value,
                      [{"field": e.field, "reason": e.reason}
                       for e in errors])


def client_money(value, field):
    amount = to_number(value, field, money=True)
    if amount is None:
        return None
    if 0 < amount < 1_000:
        raise FieldError(field, "price_maybe_millions", int(amount * 1_000_000))
    if not 1_000_000 <= amount <= 200_000_000:
        raise FieldError(field, "out_of_range")
    return amount


def commission_money(value, field="commission_vnd", *, optional=False):
    """optional=True (NOCOMM 13/12: fee on rent switched on) lets an empty commission through as None."""
    amount = to_number(value, field, money=True)
    if amount is None:
        if optional:
            return None
        raise FieldError(field, "required")
    if amount <= 0:
        raise FieldError(field, "must_be_positive")
    if amount < 1_000:
        raise FieldError(field, "price_maybe_millions", int(amount * 1_000_000))
    if not 100_000 <= amount <= 5_000_000_000:
        raise FieldError(field, "out_of_range")
    return amount


def iso_date(value, field):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise FieldError(field, "bad_date")
    try:
        _dt.date.fromisoformat(value)
    except ValueError:
        raise FieldError(field, "bad_date") from None
    return value


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def to_number(value, field, money=False):
    """None / "" -> None. int/float -> float. Text: a plain number
    ("2", "2.5", "2,5"); with money=True also broker shorthand ("15tr",
    "500k") through db.money.parse_money. Anything else -> FieldError."""
    if value is None or value == "":
        return None
    if _is_num(value):
        v = float(value)
    elif isinstance(value, str):
        s = value.strip()
        v = None
        try:
            v = float(s.replace(",", ".") if s.count(",") == 1
                      and "." not in s else s)
        except ValueError:
            if money:
                from .money import parse_money
                v = parse_money(s)
        if v is None:
            raise FieldError(field, "not_a_number")
    else:
        raise FieldError(field, "not_a_number")
    if math.isnan(v) or math.isinf(v) or v < 0:
        raise FieldError(field, "out_of_range")
    return v


def to_epoch(value, field, allow_none=True):
    """Epoch seconds (int/float, or a numeric string). Text dates like
    "2026-10-18 15:00" are refused: the caller converts Vietnam wall time
    with db.vntime first."""
    if value is None or value == "":
        if allow_none:
            return None
        raise FieldError(field, "required")
    if _is_num(value):
        v = float(value)
    elif isinstance(value, str):
        try:
            v = float(value.strip())
        except ValueError:
            raise FieldError(field, "not_epoch_seconds") from None
    else:
        raise FieldError(field, "not_epoch_seconds")
    if not (_EPOCH_MIN <= v <= _EPOCH_MAX):
        raise FieldError(field, "not_epoch_seconds")
    return v


def to_bool(value, field):
    """True/False, 1/0, or the words true/false/1/0/yes/no/on/off.
    "false" is False (bool("false") would be True)."""
    if isinstance(value, bool):
        return value
    if _is_num(value) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        s = value.strip().lower()
        if s in _TRUE:
            return True
        if s in _FALSE:
            return False
    raise FieldError(field, "not_a_boolean")


def to_id_list(value, field):
    """A JSON list of id strings. A bare string is refused (list("tg:ab")
    used to store one id per character)."""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise FieldError(field, "not_a_list")
    out = []
    for v in value:
        if not isinstance(v, str) or not v:
            raise FieldError(field, "not_a_list_of_ids")
        out.append(v)
    return out


def choice(value, field, allowed):
    if value not in allowed:
        raise FieldError(field, "not_allowed")
    return value


def catalog_location(value, field):
    """Return the catalog spelling for a district/ward, or reject it.

    The small, versioned locations catalog is deliberately used here instead
    of the parser: structured writes from both the bot and web must obey the
    same rule.
    """
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise FieldError(field, "not_in_catalog")
    try:
        table = _catalog_names()
    except (OSError, ValueError):
        table = {}
    name = table.get(_norm_location(value))
    if name is None:
        raise FieldError(field, "not_in_catalog")
    return name


def _norm_location(text):
    text = unicodedata.normalize("NFD", text.strip())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").lower()


# OFFERSPEED 28/11: catalog_location read and parsed the catalogue file on every call (the kho scores every listing
# several times: 1080 reads for 272 listings, ~1.3 s of the offers page). The table is rebuilt when the file changes.
_CATALOG_NAMES = {}


def _catalog_names():
    """{normalized spelling: catalog spelling (the first one in catalogue order)} of the legacy catalogue."""
    path = cities.catalog_path("legacy_catalog")
    st = os.stat(path)
    stamp = (st.st_mtime_ns, st.st_size)
    hit = _CATALOG_NAMES.get(path)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    with open(path, encoding="utf-8") as fh:
        catalog = json.load(fh)
    names = []
    for district in catalog.get("districts", []):
        names.append(district.get("name", ""))
        names.extend(area.get("name", "") for area in district.get("areas", []))
    names.extend(area.get("name", "") for area in catalog.get("new_wards_2025", []))
    for ward in catalog.get("new_wards_2025", []):
        names.extend(item.get("name", "")
                     for item in ward.get("absorbed", []))
    names.extend(area.get("name", "") for area in catalog.get("non_ward_areas", []))
    # 1/1/2025 merger names are intentionally accepted as historical
    # spellings, even when they occur only in the catalogue notes.
    for district in catalog.get("districts", []):
        for area in district.get("areas", []):
            note = area.get("status_2024", "")
            names.extend(re.findall(
                r"(?:phường|xã)\s+(.+?)(?=\s+(?:từ|lập|còn)\b|\s*\(|$)",
                note, flags=re.IGNORECASE))
    # A few transition spellings occur only in these metadata notes.
    for ward in catalog.get("new_wards_2025", []):
        for item in ward.get("absorbed", []):
            note = item.get("note", "")
            names.extend(re.findall(
                r"(?:phường|xã)\s+(.+?)(?=\s+(?:từ|lập|còn)\b|\s*\(|$)",
                note, flags=re.IGNORECASE))
    table = {}
    for name in names:
        table.setdefault(_norm_location(name), name)
    _CATALOG_NAMES[path] = (stamp, table)
    return table


def listing_value(field, value, *, property_types, furnishing_values,
                  balcony_directions):
    """Validate and normalize one canonical listing value.

    ``None``/empty string clears an optional field.  All failures use the
    reason codes approved by listing-quality v5.
    """
    if value is None or value == "":
        return None

    def number(reason="out_of_range", money=False):
        try:
            return to_number(value, field, money=money)
        except FieldError:
            raise FieldError(field, reason) from None

    if field == "price_vnd":
        if isinstance(value, str):
            from . import money
            amount = money.parse_price_answer(value)
            if amount is None:
                try:
                    amount = float(value.strip().replace(",", "."))
                except (AttributeError, ValueError):
                    raise FieldError(field, "not_a_number") from None
        else:
            amount = number(money=True)
        if 0 <= amount < 1_000:
            raise FieldError(field, "price_maybe_millions", int(amount * 1_000_000))
        if not 1_000_000 <= amount <= 200_000_000:
            raise FieldError(field, "out_of_range")
        return amount

    if field in ("district", "ward"):
        return catalog_location(value, field)

    if field in ("bedrooms", "bathrooms"):
        amount = number("not_an_integer")
        if not amount.is_integer():
            raise FieldError(field, "not_an_integer")
        if not 0 <= amount <= 10:
            raise FieldError(field, "out_of_range")
        return amount

    if field == "area_m2":
        amount = number()
        if not 10 <= amount <= 2_000:
            raise FieldError(field, "out_of_range")
        return amount

    if field in ("land_area_m2", "floor_area_m2"):     # PARSEVILLA: a villa plot can pass 2,000 m2
        amount = number()
        if not 10 <= amount <= 20_000:
            raise FieldError(field, "out_of_range")
        return amount

    integer_ranges = {
        "floor_number": (0, 80),
        "house_floors": (1, 10),
        "min_lease_months": (1, 60),
    }
    if field in integer_ranges:
        amount = number()
        low, high = integer_ranges[field]
        if field != "min_lease_months" and not amount.is_integer():
            raise FieldError(field, "out_of_range")
        if not low <= amount <= high:
            raise FieldError(field, "out_of_range")
        return amount

    if field == "deposit_months":
        raw = value
        if isinstance(raw, str):
            match = re.fullmatch(
                r"\s*(\d+(?:[.,]\d+)?)\s*(?:tháng|thang|th)\s*", raw,
                flags=re.IGNORECASE)
            if match:
                raw = match.group(1)
        try:
            amount = to_number(raw, field)
        except FieldError:
            raise FieldError(field, "out_of_range") from None
        if not 0 <= amount <= 12:
            raise FieldError(field, "out_of_range")
        return amount

    if field == "management_fee":
        if isinstance(value, str):
            from . import money
            amount = money.parse_money(value)
            if amount is None:
                amount = number(money=True)
            if 0 < amount <= 20:
                raise FieldError(field, "price_maybe_millions", int(amount * 1_000_000))
            if 20 < amount < 1_000:
                raise FieldError(field, "price_maybe_thousands", int(amount * 1_000))
        else:
            amount = number(money=True)
        if not 0 <= amount <= 20_000_000:
            raise FieldError(field, "out_of_range")
        return amount

    if field == "house_number":
        text = " ".join(str(value).split())
        if len(text) > 20:
            raise FieldError(field, "out_of_range")
        return text or None

    if field in ("primary_phone", "landlord_phone"):
        from intake.normalize import normalize_phone
        phones = normalize_phone(str(value))
        if not phones:
            raise FieldError(field, "bad_phone")
        return phones[0]

    allowed_values = {
        "property_type": property_types,
        "furnishing": furnishing_values,
        "balcony_direction": balcony_directions,
    }
    enum_fields = {"property_subtype", "pet_policy", "lease_type", "electricity_unit",
                   "water_unit", "foreigner_ok", "ev_policy", "area_landmark"}
    if field in enum_fields:
        from listings.listing_codes import codes
        if not isinstance(value, str) or value.strip().lower() not in codes(field):
            raise FieldError(field, "not_allowed")
        return value.strip().lower()
    if field == "pay_months":
        amount = number("not_an_integer")
        if not amount.is_integer() or int(amount) not in (1, 3, 6, 12):
            raise FieldError(field, "out_of_range")
        return int(amount)
    if field == "view":
        from listings.listing_codes import codes
        # Old rows carry human-readable view text; NORM2 migrates them.
        if isinstance(value, str):
            return value
        if not isinstance(value, list) or any(str(v).strip().lower() not in codes("view") for v in value):
            raise FieldError(field, "not_allowed")
        return list(dict.fromkeys(str(v).strip().lower() for v in value))
    if field in allowed_values:
        if not isinstance(value, str):
            raise FieldError(field, "not_allowed")
        normalized = value.strip().lower()
        if field == "furnishing" and normalized not in allowed_values[field]:
            from listings.listing_labels import furnishing_code     # FURNFULL 13/12: "fully_furnished" -> "full"
            normalized = furnishing_code(normalized) or normalized
        if normalized not in allowed_values[field]:
            raise FieldError(field, "not_allowed")
        return normalized

    if field == "available_from":
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise FieldError(field, "bad_date")
        try:
            day = _dt.date.fromisoformat(value)
        except ValueError:
            raise FieldError(field, "bad_date") from None
        today = vntime.today()
        try:
            earliest = today.replace(year=today.year - 1)
        except ValueError:  # 29 February -> 28 February in prior year
            earliest = today.replace(year=today.year - 1, day=28)
        if day < earliest:
            raise FieldError(field, "bad_date")
        return value

    if field in ("electricity_price", "water_price"):
        if isinstance(value, str) and value.strip().lower() == "giá nhà nước":
            return "giá nhà nước"
        try:
            amount = to_number(value, field)
        except FieldError as exc:
            reason = "out_of_range" if exc.reason == "out_of_range" else "not_allowed"
            raise FieldError(field, reason) from None
        maximum = 10_000 if field == "electricity_price" else 200_000
        if not 0 <= amount <= maximum:
            raise FieldError(field, "out_of_range")
        return amount

    return value
