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
        CREATE TABLE IF NOT EXISTS broker_listing_default_offer_optout (
            broker_id INTEGER PRIMARY KEY,
            opted_out_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS broker_listing_default_onboarding (
            broker_id INTEGER PRIMARY KEY,
            outcome TEXT NOT NULL,
            asked_at REAL,
            answered_at REAL
        );
        """
    )
    cols = {row[1] for row in conn.execute("PRAGMA table_info(broker_listing_default_onboarding)")}
    if "listing_id" not in cols:   # DEFAULTS1 fix: which listing the open question belongs to
        conn.execute("ALTER TABLE broker_listing_default_onboarding ADD COLUMN listing_id TEXT")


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


def defaulted_fields(broker_id: int, parsed: dict) -> list[str]:
    """Fields still holding the value a default wrote (an edited field drops out), in write order."""
    defaults = get_defaults(broker_id)
    out = []
    for field in (parsed.get("defaulted_fields") or []):
        if field not in FIELDS:
            continue
        value = defaults.get(field)
        if value is None or _label(field, value) is None:
            continue
        try:
            written = _stored(field, value)
        except (FieldError, ValueError):
            continue
        if all(parsed.get(key) == val for key, val in written.items()):
            out.append(field)
    return out


def defaulted_labels(broker_id: int, parsed: dict) -> list[str]:
    """Labels of the fields still holding the value a default wrote (an edited field drops out)."""
    defaults = get_defaults(broker_id)
    return [_label(field, defaults[field]) for field in defaulted_fields(broker_id, parsed)]


def _offerable(field: str, value, defaults: dict) -> bool:
    """The one rule: a real field, a valid choice, no default yet."""
    return field in FIELDS and _label(field, value) is not None and field not in defaults


# LDEFSKIP (Khanh 06/12): "Không hỏi nữa" turns every default offer off for this broker, for good.
# /macdinh still sets a default. Copy below is the proposal in review-06-12/ldefskip-cau-cho-duyet.md.
COPY = {
    "yes": {"vi": "Dùng làm mặc định", "en": "Use as default"},
    "no": {"vi": "Không", "en": "No"},
    "stop": {"vi": "Không hỏi nữa", "en": "Don't ask again"},
    "said_no": {
        "vi": "Ok, em vẫn hỏi «{field}» như cũ. Muốn đặt mặc định lúc nào cũng được bằng /macdinh.",
        "en": "Ok, I'll keep asking about \"{field}\". You can set a default any time with /macdinh."},
    "said_stop": {
        "vi": "Ok, em không mời đặt mặc định nữa. Muốn đặt lúc nào cũng được bằng /macdinh.",
        "en": "Ok, I won't offer defaults any more. You can set one any time with /macdinh."},
}


def copy(key: str, lang: str = "vi", **kw) -> str:
    return COPY[key]["en" if lang == "en" else "vi"].format(**kw)


def offers_disabled(broker_id: int) -> bool:
    with closing(connect()) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT 1 FROM broker_listing_default_offer_optout WHERE broker_id = ?",
            (int(broker_id),)).fetchone()
    return row is not None


def disable_offers(broker_id: int) -> None:
    with closing(connect()) as conn:
        migrate(conn)
        conn.execute(
            "INSERT OR IGNORE INTO broker_listing_default_offer_optout(broker_id, opted_out_at)"
            " VALUES (?,?)", (int(broker_id), time.time()))
        conn.commit()


def offer_candidates(broker_id: int, pairs) -> list[list[str]]:
    """Read-only: [[field, value_norm]] in FIELDS order, one per field, that could still be offered
    (valid choice, no default, never offered). Never writes."""
    if onboarding_outcome(broker_id) is not None or offers_disabled(broker_id):   # DEFAULTS1 L3/L4 / LDEFSKIP
        return []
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
    if onboarding_outcome(broker_id) is not None or offers_disabled(broker_id):   # DEFAULTS1 L3/L4 / LDEFSKIP
        return None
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
        "options": [(copy("yes"), f"ldef:set:{field}:{value}"),
                    (copy("no"), f"ldef:no:{field}"),
                    (copy("stop"), f"ldef:stop:{field}")],
    }


# ---------------------------------------------------------------- DEFAULTS1: ask once, at the first save
ONBOARDING_OUTCOMES = ("asked", "set", "declined")
SKIP = "-"   # one step answered "Hỏi từng căn" (no default for that field)


def onboarding_outcome(broker_id: int) -> str | None:
    """None = never asked; else 'asked' (question sent), 'set' or 'declined'. Never reset."""
    with closing(connect()) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT outcome FROM broker_listing_default_onboarding WHERE broker_id = ?",
            (int(broker_id),)).fetchone()
    return row["outcome"] if row else None


def mark_onboarding(broker_id: int, outcome: str, listing_id: str | None = None) -> None:
    """listing_id: the listing the question was sent for ('asked' only); kept as it was otherwise."""
    if outcome not in ONBOARDING_OUTCOMES:
        raise ValueError(outcome)
    now = time.time()
    answered = None if outcome == "asked" else now
    with closing(connect()) as conn:
        migrate(conn)
        conn.execute(
            "INSERT INTO broker_listing_default_onboarding(broker_id, outcome, asked_at, answered_at, listing_id)"
            " VALUES (?,?,?,?,?) ON CONFLICT(broker_id) DO UPDATE SET outcome = excluded.outcome,"
            " answered_at = excluded.answered_at,"
            " asked_at = CASE WHEN excluded.outcome = 'asked' THEN excluded.asked_at ELSE asked_at END,"
            " listing_id = CASE WHEN excluded.outcome = 'asked' THEN excluded.listing_id ELSE listing_id END",
            (int(broker_id), outcome, now, answered, listing_id))
        conn.commit()


def open_question_listing(broker_id: int) -> str | None:
    """The listing whose defaults question is still unanswered ('asked'), else None."""
    with closing(connect()) as conn:
        migrate(conn)
        row = conn.execute(
            "SELECT outcome, listing_id FROM broker_listing_default_onboarding WHERE broker_id = ?",
            (int(broker_id),)).fetchone()
    return row["listing_id"] if row and row["outcome"] == "asked" else None


def should_ask_onboarding(broker_id: int, parsed: dict) -> bool:
    """L1.1-L1.3: never asked, no default yet, and this listing lacks at least one of the four terms.
    (The open Zalo/WA bridge, L6, is the caller's check.)"""
    if onboarding_outcome(broker_id) is not None or get_defaults(broker_id):
        return False
    parsed = parsed or {}
    return any(_is_empty(field, parsed) for field in FIELDS)


def onboarding_steps() -> list[tuple[str, list[tuple[str, str]]]]:
    """[(field, [(value, label)])] in FIELDS order, from the one `choices` source."""
    return [(field, choices(field)) for field in FIELDS]


def parse_picks(text: str) -> list[str] | None:
    """'2,6,-,now' -> ['2','6','-','now']; None when a pick is not a valid choice of its step
    or there are more picks than steps."""
    parts = [x for x in (text or "").split(",") if x != ""]
    if not parts or len(parts) > len(FIELDS):
        return None
    for field, pick in zip(FIELDS, parts):
        if pick != SKIP and _label(field, pick) is None:
            return None
    return parts


def finish_onboarding(broker_id: int, picks: list[str]) -> list[str]:
    """L4: store the chosen defaults (SKIP = none for that field), mark 'set'. Returns their labels."""
    labels = []
    for field, pick in zip(FIELDS, picks):
        if pick == SKIP:
            continue
        set_default(broker_id, field, pick)
        labels.append(_label(field, pick))
    mark_onboarding(broker_id, "set")
    return labels


def decline_onboarding(broker_id: int) -> None:
    """L3: 'Không dùng mặc định' - nothing stored, never asked again, offers off."""
    mark_onboarding(broker_id, "declined")
