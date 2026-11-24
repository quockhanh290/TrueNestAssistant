"""Broker defaults for the four terms every post must carry (BRIDGEQA round 2, spec M1-M5).

One source of truth shared by the bot (keyboards, /macdinh, the one-time offer) and the
mini app API. Pure rules: nothing here imports telegram or webapp code.
"""
from __future__ import annotations

import time
from contextlib import closing

from .core import connect
from .validate import FieldError

FIELDS = ("deposit_months", "min_lease_months", "pet_policy", "available_from")

FIELD_LABELS = {
    "deposit_months": "Cọc",
    "min_lease_months": "Thuê tối thiểu",
    "pet_policy": "Thú cưng",
    "available_from": "Ngày trống",
}


def migrate(conn) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS broker_listing_defaults (
            broker_id INTEGER NOT NULL,
            field TEXT NOT NULL,
            value TEXT NOT NULL,
            updated_at REAL NOT NULL,
            PRIMARY KEY (broker_id, field)
        );
        CREATE TABLE IF NOT EXISTS broker_listing_default_offers (
            broker_id INTEGER NOT NULL,
            field TEXT NOT NULL,
            offered_at REAL NOT NULL,
            PRIMARY KEY (broker_id, field)
        );
        """
    )


def choices(field: str) -> list[tuple[str, str]]:
    """[(value, label)] for one of the four fields; [] for any other field."""
    if field == "deposit_months":
        return [("0", "Không cọc")] + [(str(n), f"Cọc {n} tháng") for n in (1, 2, 3)]
    if field == "min_lease_months":
        return [(str(n), f"Thuê tối thiểu {n} tháng") for n in (1, 3, 6, 12)]
    if field == "pet_policy":
        from listings.listing_codes import options
        return [(x["code"], x["label"]) for x in options("pet_policy")]
    if field == "available_from":
        return [("now", "Trống ngay")]
    return []


def _norm(value) -> str:
    """'1', 1, 1.0 and '1.0' are the same choice."""
    text = str(value).strip()
    try:
        number = float(text)
    except ValueError:
        return text
    return str(int(number)) if number == int(number) else text


def _label(field: str, value) -> str | None:
    value = _norm(value)
    for code, label in choices(field):
        if code == value:
            return label
    return None


def get_defaults(broker_id: int) -> dict:
    with closing(connect()) as conn:
        migrate(conn)
        rows = conn.execute(
            "SELECT field, value FROM broker_listing_defaults WHERE broker_id = ?",
            (int(broker_id),)).fetchall()
    found = {row["field"]: row["value"] for row in rows}
    return {field: found[field] for field in FIELDS if field in found}


def set_default(broker_id: int, field: str, value) -> None:
    if field not in FIELDS:
        raise FieldError(field, "bad_field")
    if value is None or _label(field, value) is None:
        raise FieldError(field, "bad_value")
    with closing(connect()) as conn:
        migrate(conn)
        conn.execute(
            "INSERT OR REPLACE INTO broker_listing_defaults(broker_id, field, value, updated_at)"
            " VALUES (?,?,?,?)", (int(broker_id), field, _norm(value), time.time()))
        conn.commit()


def clear_default(broker_id: int, field: str) -> None:
    if field not in FIELDS:
        raise FieldError(field, "bad_field")
    with closing(connect()) as conn:
        migrate(conn)
        conn.execute("DELETE FROM broker_listing_defaults WHERE broker_id = ? AND field = ?",
                     (int(broker_id), field))
        conn.commit()


def _stored(field: str, value: str) -> dict:
    """What the bot writes into parsed when the broker taps this answer button."""
    if field in ("deposit_months", "min_lease_months"):
        return {field: float(value)}
    if field == "pet_policy":
        from listings.listing_codes import pet_friendly_from_policy
        return {"pet_policy": value, "pet_friendly": pet_friendly_from_policy(value)}
    if field == "available_from":
        from db.listings import _check_parsed_value
        from db.listing_rules import normalize_available_from
        return {field: _check_parsed_value(field, normalize_available_from(value))}
    return {}


def _is_empty(field: str, parsed: dict) -> bool:
    if field == "pet_policy" and parsed.get("pet_friendly") is not None:
        return False
    return parsed.get(field) in (None, "", [])


def apply_defaults(broker_id: int, parsed: dict) -> list[str]:
    """Fill the still-empty fields from the broker's defaults; never overwrite the post."""
    defaults = get_defaults(broker_id)
    filled = []
    for field in FIELDS:
        value = defaults.get(field)
        if value is None or not _is_empty(field, parsed):
            continue
        try:
            parsed.update(_stored(field, value))
        except (FieldError, ValueError):
            continue
        filled.append(field)
    if filled:
        parsed["defaulted_fields"] = list(filled)
    return filled


def defaulted_labels(broker_id: int, parsed: dict) -> list[str]:
    """Labels of the fields still holding the value a default wrote (an edited field drops out)."""
    defaults = get_defaults(broker_id)
    out = []
    for field in (parsed.get("defaulted_fields") or []):
        if field not in FIELDS:
            continue
        value = defaults.get(field)
        label = _label(field, value) if value is not None else None
        if label is None:
            continue
        try:
            written = _stored(field, value)
        except (FieldError, ValueError):
            continue
        if all(parsed.get(key) == val for key, val in written.items()):
            out.append(label)
    return out


def _offerable(field: str, value, defaults: dict) -> bool:
    """The one rule: a real field, a valid choice, no default yet."""
    return field in FIELDS and _label(field, value) is not None and field not in defaults


def offer_candidates(broker_id: int, pairs) -> list[list[str]]:
    """Read-only: [[field, value_norm]] in FIELDS order, one per field, that could still be offered
    (valid choice, no default, never offered). Never writes."""
    defaults = get_defaults(broker_id)
    wanted = {}
    for field, value in pairs or []:
        if _offerable(field, value, defaults):
            wanted[field] = _norm(value)
    if not wanted:
        return []
    with closing(connect()) as conn:
        migrate(conn)
        offered = {r["field"] for r in conn.execute(
            "SELECT field FROM broker_listing_default_offers WHERE broker_id = ?", (int(broker_id),))}
    return [[f, wanted[f]] for f in FIELDS if f in wanted and f not in offered]


def offer_after_answer(broker_id: int, field: str, value) -> dict | None:
    """First answer to one of the four questions: offer it as a default, once per field."""
    if not _offerable(field, value, get_defaults(broker_id)):
        return None
    label = _label(field, value)
    with closing(connect()) as conn:
        migrate(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO broker_listing_default_offers(broker_id, field, offered_at)"
            " VALUES (?,?,?)", (int(broker_id), field, time.time()))
        conn.commit()
        if cur.rowcount == 0:
            return None
    value = _norm(value)
    return {
        "text": f"Dùng «{label}» làm mặc định cho các tin sau? Lần sau em tự điền và ghi rõ "
                "trên thẻ, vẫn sửa được. Đổi lại bất cứ lúc nào bằng /macdinh.",
        "options": [("Dùng làm mặc định", f"ldef:set:{field}:{value}"),
                    ("Không", f"ldef:no:{field}")],
    }
