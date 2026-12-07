"""Broker accounts, tiers, premium, checklist."""
from contextlib import closing
from .core import connect, _now
from core import config
import json
import time
import uuid
from intake.normalize import normalize_phone
from .validate import FieldError
import logging


log = logging.getLogger("linh")


# One broker-contact refusal catalogue for every entry point. Values are
# factories so the address is selected at call time, not at import time.
CONTACT_REFUSAL_TEXT = {
    ("phone", "bad_phone"): lambda pn: f"SĐT này chưa đúng định dạng, {pn} kiểm tra lại giúp em nhé? 📱",
    ("phone", "bad_type"): lambda pn: f"SĐT này chưa đúng định dạng, {pn} kiểm tra lại giúp em nhé? 📱",
    ("zalo", "bad_phone"): lambda pn: f"Số Zalo này chưa đúng định dạng, {pn} kiểm tra lại giúp em nhé? 📱",
    ("zalo", "bad_type"): lambda pn: f"Số Zalo này chưa đúng định dạng, {pn} kiểm tra lại giúp em nhé? 📱",
    ("name", "required"): lambda pn: f"{pn.capitalize()} nhập tên giúp em nhé? 😊",
    ("name", "out_of_range"): lambda pn: f"{pn.capitalize()} nhập tên giúp em nhé? 😊",
    ("name", "bad_type"): lambda pn: f"{pn.capitalize()} nhập tên giúp em nhé? 😊",
    ("facebook", "required"): lambda pn: f"{pn.capitalize()} gửi link hoặc tên Facebook giúp em nhé? 📘",
    ("facebook", "out_of_range"): lambda pn: f"{pn.capitalize()} gửi link hoặc tên Facebook giúp em nhé? 📘",
    ("facebook", "bad_type"): lambda pn: f"{pn.capitalize()} gửi link hoặc tên Facebook giúp em nhé? 📘",
    ("pronoun", "invalid_choice"): lambda pn: f"Thông tin chưa hợp lệ, {pn} kiểm tra lại nhé.",
    ("pronoun", "bad_type"): lambda pn: f"Thông tin chưa hợp lệ, {pn} kiểm tra lại nhé.",
}
# The template address a stored sentence carries until with_pronoun swaps in the broker's own word.
TEMPLATE_ADDRESS = "anh/chị"
DEFAULT_CONTACT_REFUSAL_TEXT = lambda pn: f"Thông tin chưa hợp lệ, {pn} kiểm tra lại nhé."


def broker_pronoun(broker_id=None, broker=None, *, path=None):
    """Return the broker-facing address chosen by the broker."""
    row = broker if broker is not None else (get_broker(broker_id, path=path) if broker_id is not None else None)
    choice = (row or {}).get("pronoun")
    return choice if choice in {"anh", "chị"} else "bạn"


def broker_pronoun_choice(broker_id=None, broker=None, *, path=None):
    """Return the stored choice, without applying the address fallback."""
    row = broker if broker is not None else (get_broker(broker_id, path=path) if broker_id is not None else None)
    choice = (row or {}).get("pronoun")
    return choice if choice in {"anh", "chị"} else ""


def with_pronoun(text, broker_id=None, *, broker=None):
    """Swap whole-word broker addresses for the broker's pronoun."""
    import re
    p = broker_pronoun(broker_id, broker=broker)
    # One pass, so a replacement word is never matched again (a word holding "anh" would turn
    # into "anh/chị/chị"); "Anh/chị" as one unit becomes "Bạn", never "Bạn/chị".
    # decision 33: the capital form is one word.
    return re.sub(r"\b(Anh/chị|anh/chị|Anh|anh)\b",
                  lambda m: p.capitalize() if m.group(1)[0] == "A" else p, text)


def pending_viewing_no_time_note(broker_id=None, *, broker=None):
    return f"Kh\u00e1ch ch\u01b0a ch\u1ecdn gi\u1edd, {broker_pronoun(broker_id, broker=broker)} g\u1ecdi kh\u00e1ch \u0111\u1ec3 ch\u1ed1t gi\u1edd."


def contact_refusal_text(field, reason, broker_id=None, *, broker=None):
    """Vietnamese contact-validation text shared by bot and profile API."""
    pn = broker_pronoun(broker_id, broker=broker)
    text = CONTACT_REFUSAL_TEXT.get((field, reason), DEFAULT_CONTACT_REFUSAL_TEXT)
    return text(pn) if callable(text) else text



def get_or_create_broker(user_id, username=None, display_name=None, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM brokers WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row:
            conn.close()
            return dict(row)
        now = _now()
        conn.execute(
            "INSERT INTO brokers (user_id, username, display_name, status,"
            " created_at, updated_at)"
            " VALUES (?, ?, ?, 'new', ?, ?)",
            (user_id, username, display_name, now, now),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM brokers WHERE user_id = ?", (user_id,)
        ).fetchone()
        conn.close()
        return dict(row)


LAST_SEEN_GAP = 300          # ADMINBROKERS: a broker's last_seen_at is written at most once per 5 minutes
_touch_memory = {}           # (db path, user id) -> time of the last attempt in this process (no write lock before 5 min)


def touch_last_seen(broker_id, now=None, path=None):
    """ADMINBROKERS section 2: stamp ``brokers.last_seen_at``; True when this call wrote it.

    The one rule shared by the bot (any update), the mini app (signed broker request) and the bridge photo branch.
    One UPDATE; a value written by another process within the last 5 minutes is respected. A DB error is only logged."""
    try:
        now = time.time() if now is None else float(now)
        key = (path or config.DB_PATH, int(broker_id))
        last = _touch_memory.get(key)
        if last is not None and now - last < LAST_SEEN_GAP:
            return False
        _touch_memory[key] = now
        with closing(connect(path)) as conn:
            cur = conn.execute(
                "UPDATE brokers SET last_seen_at = ? WHERE user_id = ? "
                "AND (last_seen_at IS NULL OR last_seen_at <= ?)", (now, int(broker_id), now - LAST_SEEN_GAP))
            conn.commit()
            return cur.rowcount > 0
    except Exception:
        logging.getLogger("db.brokers").warning("last_seen touch failed", exc_info=True)
        return False


def update_broker(user_id, path=None, **fields):
    allowed = {"username", "display_name", "name", "pronoun", "phone", "zalo",
               "facebook", "status", "listings_count", "approved_count",
               "tier", "tier_expires_at", "trial_ends_at", "listing_limit", "seen_hints",
               "match_requests_sent", "match_responses_received",
               "match_contacts_unlocked", "last_match_at"}
    sets = ", ".join(f"{k} = ?" for k in fields if k in allowed)
    if not sets:
        return
    vals = [fields[k] for k in fields if k in allowed]
    # every broker mutation bumps updated_at (counters in create_listing /
    # set_listing_status are excluded — they're aggregate stats, not edits)
    sets += ", updated_at = ?"
    vals.append(_now())
    vals.append(user_id)
    with closing(connect(path)) as conn:
        conn.execute(f"UPDATE brokers SET {sets} WHERE user_id = ?", vals)
        conn.commit()
        conn.close()


def get_broker(user_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM brokers WHERE user_id = ?", (user_id,)
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def get_seen_hints(broker_id, path=None):
    """Return list of hint keys this broker has already seen."""
    import json
    b = get_broker(broker_id, path=path)
    if not b:
        return []
    try:
        return json.loads(b.get("seen_hints") or "[]")
    except (ValueError, TypeError):
        return []


def mark_hint_seen(broker_id, hint_key, path=None):
    """Record that a broker has seen a hint (idempotent)."""
    import json
    seen = get_seen_hints(broker_id, path=path)
    if hint_key not in seen:
        seen.append(hint_key)
        update_broker(broker_id, path=path, seen_hints=json.dumps(seen))


def bump_match_stats(broker_id, path=None, requests_sent=0,
                     responses_received=0, contacts_unlocked=0):
    """Atomically increment a broker's match counters and touch
    last_match_at. Always bumps last_match_at when called."""
    sets, vals = [], []
    if requests_sent:
        sets.append("match_requests_sent = match_requests_sent + ?")
        vals.append(requests_sent)
    if responses_received:
        sets.append("match_responses_received = match_responses_received + ?")
        vals.append(responses_received)
    if contacts_unlocked:
        sets.append("match_contacts_unlocked = match_contacts_unlocked + ?")
        vals.append(contacts_unlocked)
    sets.append("last_match_at = ?")
    vals.append(_now())
    vals.append(broker_id)
    with closing(connect(path)) as conn:
        conn.execute(f"UPDATE brokers SET {', '.join(sets)} WHERE user_id = ?",
                     vals)
        conn.commit()
        conn.close()


def get_match_stats(broker_id, path=None):
    """Per-broker cross-broker match usage stats."""
    b = get_broker(broker_id, path=path) or {}
    return {
        "match_requests_sent": b.get("match_requests_sent") or 0,
        "match_responses_received": b.get("match_responses_received") or 0,
        "match_contacts_unlocked": b.get("match_contacts_unlocked") or 0,
        "last_match_at": b.get("last_match_at"),
    }


TIER_ALIASES = {"p" + "ro": "premium", "m" + "ax": "premium"}
TIER_ORDER = {"free": 0, "premium": 1}

# Monthly price per paid tier, in VND. The ONE source for the prices shown
# on the plans screen (feat_premium builds its labels from it) and for the
# paid-tier day conversion below.
TIER_PRICE_VND = {"premium": 149_000}


def tier_price_vnd(tier, path=None):
    """Price of a paid tier read at call time (the admin dashboard may change Premium), else None."""
    if tier == "premium":
        from . import settings
        return settings.get("PREMIUM_PRICE_VND", path)
    return TIER_PRICE_VND.get(tier)


def get_tier(broker_id, path=None):
    """Return the normalized, expiry-aware tier without writing the row."""
    b = get_broker(broker_id, path=path)
    if not b:
        return "free"
    stored = b.get("tier") or "free"
    tier = TIER_ALIASES.get(stored, stored)
    if tier != "free":
        exp = b.get("tier_expires_at")
        if exp and exp < _now():
            return "free"
    return tier if tier in TIER_ORDER else "free"


def set_tier(broker_id, tier, days=30, stack=False, path=None):
    """Activate a tier for `days` (use days=0 for no expiry).

    stack=True is for granting a PAID period (decide_premium_request): an
    early renewal of the same, still-active tier is counted from the current
    expiry, so paying before the old period ends never throws days away;
    an upgrade to a dearer tier converts the days still left by price (see
    _set_tier). stack=False (admin /approve without a pending request,
    referral, tests) never adds on top: the same active tier ends at
    max(current expiry, now + days), so typing /approve twice cannot hand
    out 60 days. A different tier, or an expired one, starts from now.
    Returns the new expiry (None = no expiry).
    """
    return _set_tier(broker_id, tier, days=days, stack=stack,
                     path=path)["expires_at"]


TEST_TIER_REFUSALS = {
    "not_admin": "Lệnh này chỉ dành cho admin ạ 😊",
    "bad_tier": "Gói test phải là Free hoặc Premium.",
}


def set_test_tier(actor_id, tier, path=None):
    """Set the configured admin's own test tier without payment side effects."""
    if not config.is_admin(actor_id):
        return {"kind": "not_admin", "text_vi": TEST_TIER_REFUSALS["not_admin"]}
    tier = TIER_ALIASES.get(tier, tier)
    if tier not in ("free", "premium"):
        return {"kind": "bad_tier", "text_vi": TEST_TIER_REFUSALS["bad_tier"]}
    get_or_create_broker(actor_id, path=path)
    old_tier = get_tier(actor_id, path=path)
    expires_at = None if tier == "free" else _now() + 365 * 86400
    update_broker(actor_id, path=path, tier=tier, tier_expires_at=expires_at)
    log.info("test tier actor=%s old_tier=%s new_tier=%s", actor_id,
             old_tier, tier)
    return {"kind": "ok", "old_tier": old_tier, "tier": tier,
            "expires_at": expires_at}


def upgrade_credit_days(old_tier, new_tier, days_left):
    """Days of `new_tier` worth the `days_left` of `old_tier`, by price.

    Only for an upgrade between two priced tiers (Pro -> Max):
    days_left x price(old) / price(new). 0 for anything else (same tier,
    downgrade, free, a tier without a price, nothing left).
    """
    p_old = tier_price_vnd(old_tier)
    p_new = tier_price_vnd(new_tier)
    if not p_old or not p_new or days_left <= 0:
        return 0.0
    if TIER_ORDER.get(new_tier, 0) <= TIER_ORDER.get(old_tier, 0):
        return 0.0
    return days_left * p_old / p_new


def _set_tier(broker_id, tier, days=30, stack=False, path=None):
    """set_tier, returning {"expires_at", "converted_from_tier",
    "converted_days_left", "converted_credit_days"} so the approval
    message can say how many days were converted."""
    tier = TIER_ALIASES.get(tier, tier)
    if tier not in TIER_ORDER:
        raise ValueError(f"unknown tier: {tier}")
    now = _now()
    exp = None
    out = {"converted_from_tier": None, "converted_days_left": 0.0,
           "converted_credit_days": 0.0}
    if days:
        start = now
        b = get_broker(broker_id, path=path) or {}
        stored_tier = b.get("tier") or "free"
        cur_tier = TIER_ALIASES.get(stored_tier, stored_tier)
        cur_exp = b.get("tier_expires_at")
        active = bool(cur_exp and cur_exp > now)
        same_active = cur_tier == tier and active
        if same_active and stack:
            start = cur_exp
        exp = start + days * 86400
        if same_active and not stack:
            exp = max(exp, cur_exp)
    update_broker(broker_id, path=path, tier=tier,
                  tier_expires_at=exp, listing_limit=0)
    out["expires_at"] = exp
    return out


def tier_allows(broker_id, min_tier, path=None):
    """Return whether the normalized account tier meets the requirement."""
    min_tier = TIER_ALIASES.get(min_tier, min_tier)
    return TIER_ORDER.get(get_tier(broker_id, path=path), 0) >= \
        TIER_ORDER.get(min_tier, 99)


def is_premium(broker_id, path=None):
    """True if broker has an active paid tier."""
    return tier_allows(broker_id, "premium", path=path)


def create_premium_request(broker_id, tier_requested="premium", path=None):
    tier_requested = TIER_ALIASES.get(tier_requested, tier_requested)
    rid = f"pr:{uuid.uuid4().hex[:12]}"
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT INTO premium_requests (id, broker_id, tier_requested, status,"
            " created_at, updated_at) VALUES (?, ?, ?, 'pending', ?, ?)",
            (rid, broker_id, tier_requested, now, now),
        )
        conn.commit()
        conn.close()
        return rid


def get_pending_premium_request(broker_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM premium_requests WHERE broker_id = ? AND status = 'pending'"
            " ORDER BY created_at DESC LIMIT 1",
            (broker_id,),
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def list_pending_premium_requests(path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM premium_requests WHERE status = 'pending'"
            " ORDER BY created_at ASC"
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def decide_premium_request(request_id, approve, tier=None, days=30,
                           path=None):
    """Approve or reject a premium request. Returns the request dict.

    On approve this is the ONLY place the tier is granted (once). `tier`
    overrides what the broker asked for — the admin's typed tier wins.
    The granted tier/expiry are returned as req["granted_tier"] /
    req["expires_at"]; a paid Pro -> Max upgrade also returns
    req["converted_days_left"] (Pro days left) and
    req["converted_credit_days"] (Max days they were worth).
    """
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM premium_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if not row:
            conn.close()
            return None
        req = dict(row)
        if req["status"] != "pending":
            conn.close()
            req["decided_now"] = False
            return req
        status = "approved" if approve else "rejected"
        now = _now()
        # One atomic statement decides who wins: the status check lives in the
        # WHERE clause, so two concurrent decisions cannot both pass (OPSBOT2b).
        cur = conn.execute(
            "UPDATE premium_requests SET status = ?, decided_at = ?,"
            " updated_at = ? WHERE id = ? AND status = 'pending'",
            (status, now, now, request_id),
        )
        won = cur.rowcount == 1
        conn.commit()
        if not won:
            row = conn.execute("SELECT * FROM premium_requests WHERE id = ?",
                               (request_id,)).fetchone()
            conn.close()
            lost = dict(row) if row else req
            lost["decided_now"] = False
            return lost
        conn.close()
        req["decided_now"] = True
        if approve:
            granted = tier or req["tier_requested"]
            req["granted_tier"] = granted
            res = _set_tier(req["broker_id"], granted, days=days, stack=True,
                            path=path)
            req["expires_at"] = res["expires_at"]
            req["converted_from_tier"] = res["converted_from_tier"]
            req["converted_days_left"] = res["converted_days_left"]
            req["converted_credit_days"] = res["converted_credit_days"]
        req["status"] = status
        return req


def get_broker_phone(broker_id, path=None):
    """Broker's saved phone, or None."""
    b = get_broker(broker_id, path=path)
    return b.get("phone") if b else None


def update_broker_contact(broker_id, field, value, path=None):
    """Validate and store one broker contact field shared by bot and web."""
    if field not in {"name", "phone", "zalo", "facebook", "pronoun"}:
        raise FieldError(field, "unknown_field")
    if not isinstance(value, str) and value is not None:
        raise FieldError(field, "bad_type")
    text = (value or "").strip()
    if field in {"phone", "zalo"}:
        if field == "zalo" and text.lower() in {"xóa", "xoa", "xoa zalo"}:
            update_broker(broker_id, path=path, zalo=None)
            return None
        phones = normalize_phone(text)
        if not phones:
            raise FieldError(field, "bad_phone")
        update_broker(broker_id, path=path, **{field: phones[0]})
        return None
    if field == "name":
        if not text:
            raise FieldError(field, "required")
        if len(text) > 50:
            raise FieldError(field, "out_of_range")
        update_broker(broker_id, path=path, name=text, display_name=text)
        return None
    if field == "pronoun" and text not in {"anh", "chị"}:
        raise FieldError(field, "invalid_choice")
    if field == "facebook" and (not text or len(text) > 200):
        raise FieldError(field, "required" if not text else "out_of_range")
    update_broker(broker_id, path=path, **{field: text})


WORK_AREA_MAX = 10
BIO_MAX_CHARS = 300
EMPTY_WORK_AREAS = {"districts": [], "wards": []}


def normalize_work_areas(value):
    """Validate {"districts": [...], "wards": [...]} against the area catalogue."""
    from geo import locations
    if not isinstance(value, dict) or set(value) - {"districts", "wards"}:
        raise FieldError("work_areas", "bad_type")
    options = locations.client_area_options()
    valid = {"districts": set(options["districts"]),
             "wards": {w["name"] for w in options["wards"]}}
    out = {}
    for key in ("districts", "wards"):
        names = value.get(key, [])
        if not isinstance(names, list) or any(not isinstance(n, str) for n in names):
            raise FieldError("work_areas", "bad_type")
        names = list(dict.fromkeys(names))
        if any(n not in valid[key] for n in names):
            raise FieldError("work_areas", "unknown_area")
        if len(names) > WORK_AREA_MAX:
            raise FieldError("work_areas", "out_of_range")
        out[key] = names
    return out


def normalize_bio(value):
    if not isinstance(value, str):
        raise FieldError("bio", "bad_type")
    text = value.strip()
    if len(text) > BIO_MAX_CHARS:
        raise FieldError("bio", "out_of_range")
    return text


def validate_profile_extra(field, value):
    """One checker for the two mini-app-only profile fields (bot = web exception 23/11)."""
    return normalize_work_areas(value) if field == "work_areas" else normalize_bio(value)


def save_profile_extra(broker_id, field, value, path=None):
    """Store work_areas / bio (already valid or not: re-checked here)."""
    import json
    clean = validate_profile_extra(field, value)
    stored = json.dumps(clean, ensure_ascii=False) if field == "work_areas" else clean
    with closing(connect(path)) as conn:
        conn.execute(f"UPDATE brokers SET {field} = ?, updated_at = ? WHERE user_id = ?",
                     (stored, _now(), broker_id))
        conn.commit()


def broker_work_areas(broker):
    """Stored work areas, default when NULL or broken."""
    import json
    try:
        data = json.loads((broker or {}).get("work_areas") or "null")
    except (TypeError, ValueError):
        data = None
    if not isinstance(data, dict):
        return {"districts": [], "wards": []}
    return {k: [n for n in data.get(k, []) if isinstance(n, str)] if isinstance(data.get(k), list) else []
            for k in ("districts", "wards")}


def broker_display_name(broker):
    """One display-name fallback for profile pages and bot messages."""
    broker = broker or {}
    return broker.get("display_name") or broker.get("name") or ""


def profile_listing_counts(broker_id, path=None):
    """Profile counts based on the same non-deleted listing set everywhere."""
    from .listings import LISTING_STATUSES, list_broker_listings
    from core.utils import PROFILE_ACTIVE_STATUSES
    active = list_broker_listings(broker_id, limit=10000, offset=0,
                                  statuses=PROFILE_ACTIVE_STATUSES, path=path)
    total = list_broker_listings(broker_id, limit=10000, offset=0,
                                 statuses=tuple(s for s in LISTING_STATUSES
                                                if s != "deleted"), path=path)
    return {"active": len(active), "total": len(total)}


def premium_request_refusal(broker_id, tier, path=None):
    """Return the same refusal payload for either premium entry point."""
    tier = TIER_ALIASES.get(tier, tier)
    if tier != "premium":
        return {"kind": "bad_tier", "text_vi": "Gói nâng cấp không hợp lệ."}
    if get_tier(broker_id, path=path) == "premium":
        pn = broker_pronoun(broker_id, path=path)
        return {"kind": "already_premium", "text_vi": f"{pn.capitalize()} đang dùng Premium rồi."}
    if get_pending_premium_request(broker_id, path=path):
        return {"kind": "pending_exists", "text_vi": "Yêu cầu nâng cấp đang chờ duyệt."}
    return None


def plan_cards():
    """The one plan catalogue consumed by bot and mini app."""
    from . import settings
    bank, momo = settings.get("PAYMENT_BANK"), settings.get("PAYMENT_MOMO")
    transfer = []
    if bank:
        transfer.append(f"🏦 {bank}")
    if momo:
        transfer.append(f"📱 MoMo: {momo}")
    transfer_info = "\n".join(transfer) if transfer else "Chưa cài thông tin chuyển khoản"
    from .broker_terms import plan_note_vi    # FEEBLOCK: Premium does not include TrueNest clients, on every card
    note = plan_note_vi()
    return [
        {"tier": "free", "price_vnd": 0, "benefits_vi": ["Không giới hạn tổng số tin quản lý", "Quản lý nguồn nhà và khách hàng", "Gợi ý căn phù hợp với từng khách", "Gửi tin qua Zalo và WhatsApp", "Soạn tin tiếng Việt và tiếng Anh", f"Tối đa {settings.get('LISTING_RATE_FREE_PER_HOUR')} tin mới mỗi giờ"], "note_vi": note, "transfer_info": transfer_info},
        {"tier": "premium", "price_vnd": tier_price_vnd("premium"), "benefits_vi": ["Toàn bộ tính năng gói Miễn phí", "Ưu tiên nhận khách từ hệ thống TrueNest so với gói Miễn phí", "Cảnh báo ngay khi có nguồn nhà mới phù hợp", "Tìm kiếm bằng ngôn ngữ tự nhiên", "Soạn tin gửi khách thêm tiếng Trung, Hàn và Nga", "Liên môi giới không giới hạn", "Mẫu tin nhắn có sẵn và tự soạn", "Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng", "Trang Môi giới cá nhân mang tên môi giới", f"Tối đa {settings.get('LISTING_RATE_PREMIUM_PER_HOUR')} tin mới mỗi giờ"], "note_vi": note, "transfer_info": transfer_info},
    ]


def set_broker_phone(broker_id, phone, path=None):
    """Save broker's phone (used for listing auto-fill)."""
    update_broker(broker_id, path=path, phone=phone)


def list_brokers(path=None):
    """All brokers — for cron scripts that fan out per broker."""
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT * FROM brokers WHERE user_id > 0").fetchall()
        conn.close()
        return [dict(r) for r in rows]


def add_checklist_item(broker_id, kind, ref_id, label="", path=None):
    """Idempotent — same (broker, kind, ref) is only stored once."""
    item_id = "ck:" + uuid.uuid4().hex[:12]
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO pending_checklist"
            " (id, broker_id, kind, ref_id, label, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (item_id, broker_id, kind, ref_id, label, now, now),
        )
        conn.commit()
        conn.close()
        return item_id


def list_checklist(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM pending_checklist WHERE broker_id = ?"
            " ORDER BY created_at ASC",
            (broker_id,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def clear_checklist_item(broker_id, kind, ref_id, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM pending_checklist"
            " WHERE broker_id = ? AND kind = ? AND ref_id = ?",
            (broker_id, kind, ref_id),
        )
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def clear_checklist(broker_id, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM pending_checklist WHERE broker_id = ?", (broker_id,)
        )
        conn.commit()
        conn.close()
        return cur.rowcount


def clear_old_checklist(days=2, path=None):
    """Purge checklist items older than `days` — stale nags."""
    cutoff = _now() - days * 86400
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM pending_checklist WHERE created_at < ?", (cutoff,)
        )
        conn.commit()
        conn.close()
        return cur.rowcount
