"""Shared entitlement and ownership gates for bot and web writers."""
from __future__ import annotations

from contextlib import closing
import json

from core import config
from .core import connect, _now
from .brokers import TIER_ALIASES, TIER_ORDER, broker_pronoun, get_broker
from .clients import get_client
from .listings import get_listing
from .ownership import owner_of
from . import vntime
from . import settings
from . import paysafe_text


PERSONAL_TRIAL_DAYS = 14


def payment_safe_mode(path=None) -> bool:
    """PAYSAFE (04/12): the one place that reads the switch. On = Telegram surfaces (bot, mini app) hide the
    Premium price and every way to pay; the public web page /premium is not affected."""
    return bool(settings.get("PAYMENT_SAFE_MODE", path))


def sponsor_enabled(path=None) -> bool:
    """The single reader for the sponsored-listing feature switch."""
    return bool(settings.get("SPONSOR_ENABLED", path))


def sponsor_price_vnd(path=None) -> int:
    return int(settings.get("SPONSOR_PRICE_VND", path))


def sponsor_min_topup_vnd(path=None) -> int:
    return int(settings.get("SPONSOR_MIN_TOPUP_VND", path))


def sponsor_topup_open(path=None) -> bool:
    return sponsor_enabled(path) and not payment_safe_mode(path)


def sponsor_topup_options(path=None):
    price = sponsor_price_vnd(path)
    minimum = sponsor_min_topup_vnd(path)
    return [{"amount_vnd": amount, "credits": amount // price}
            for amount in (minimum, minimum * 2, minimum * 4)]


def is_unlimited(telegram_id):
    """Read the live configured owner-account set on every call."""
    if not isinstance(telegram_id, int) or isinstance(telegram_id, bool) or telegram_id <= 0:
        return False
    return telegram_id in config.UNLIMITED_TELEGRAM_IDS


def _ensure_pilot_read_schema(conn):
    """Create pilot tables only on an explicit write/migration path."""
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_mode (id INTEGER PRIMARY KEY CHECK (id = 1), enabled INTEGER NOT NULL DEFAULT 0, changed_by INTEGER, changed_at REAL, round_no INTEGER NOT NULL DEFAULT 0)")
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(pilot_mode)").fetchall()}
    if "round_no" not in cols:
        conn.execute("ALTER TABLE pilot_mode ADD COLUMN round_no INTEGER NOT NULL DEFAULT 0")
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_mode_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, changed_by INTEGER NOT NULL, changed_at REAL NOT NULL, enabled INTEGER NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_round_usage (round_no INTEGER NOT NULL, broker_id INTEGER NOT NULL, used_at REAL NOT NULL, ended_at REAL, PRIMARY KEY (round_no, broker_id))")
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_fee_waivers (deal_id TEXT PRIMARY KEY, round_no INTEGER NOT NULL, waived_at REAL NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS pilot_off_confirmations (broker_id INTEGER PRIMARY KEY, expires_at REAL NOT NULL)")


# Feature -> minimum tier required.
FEATURE_TIER = {
    "natural_query": "premium",
    "auto_match": "free",
    "match_notice": "free",  # MATCHFREE: Khanh 12/12/2026 mo cho Mien phi
    "fb_multilang": "premium",
    "viewings": "free",
    "templates": "premium",
    "commission": "free",
    "refresh": "free",
    "send2client": "free",
    "followup": "free",
    "broadcast": "premium",
    "s_stock": "premium",
    "bridge": "free",   # BRIDGEFREE: Khanh chốt 05/12/2026 cầu thuộc gói Miễn phí; admin bật TIER_PREMIUM_BRIDGE để chỉ Premium
    # TIERSPLIT (Khanh 06/12/2026): Dashboard statistics (trend tiles, charts, totals) are Premium; the deal log and
    # commission ("commission") stay Free because they are how deals (and the referral fee) are found.
    # Admin turns TIER_PREMIUM_DASHBOARD off to open it to Free again.
    "dashboard": "premium",
    "market": "premium",
    "namebar_nobrand": "premium",
    "secretary": "premium",        # SECEMBER 14/12 (Khanh): "Gói miễn phí ko có thư ký" -- cards, taps, auto-ask
    "listing_report": "premium",   # LISTINGREPORT L3 (Khanh 11/12): one key for the per-home report and the personal-page report
}

FEATURE_NAME_VI = {
    "natural_query": "Tìm kiếm bằng ngôn ngữ tự nhiên",
    "auto_match": "Tự động gợi ý tin cho khách",
    "match_notice": "Thông báo căn mới khớp khách",
    "fb_multilang": "Soạn tin tiếng Trung, Hàn, Nga",
    "viewings": "Lịch xem nhà",
    "templates": "Mẫu tin nhắn",
    "commission": "Theo dõi hoa hồng",
    "refresh": "Gợi ý cập nhật tin cũ",
    "send2client": "Gửi tin cho khách",
    "broadcast": "Liên môi giới",
    "s_stock": "Trang Môi giới cá nhân",   # BROKER-KHO; draft text, single table in webapp/broker_page_copy.py (PKG)
    "bridge": "Cầu Zalo/WhatsApp",
    "dashboard": "Thống kê Dashboard",
    "market": "Bản tin thị trường",
    "namebar_nobrand": "Tắt logo TrueNest trên ảnh",
    "secretary": "Chế độ thư ký",   # CHO KHANH DUYET 14/12 (tên trong câu Premium có sẵn)
    "listing_report": "Báo cáo hiệu quả căn và trang",   # name awaits approval (spec 5, 8.3)
}


# ADMINSETTINGS (Khanh 04/12): every feature of FEATURE_TIER gets a bool setting TIER_PREMIUM_<FEATURE> (on = Premium
# only). Adding a feature is one more line in the tables above; nothing else changes. The table stays the default.
settings.register_feature_tiers(FEATURE_TIER, FEATURE_NAME_VI)


def tier_needed(feature, path=None):
    """The tier a feature needs: the admin's row when one is saved, else FEATURE_TIER, else premium."""
    default = FEATURE_TIER.get(feature, "premium")
    if default not in ("free", "premium"):
        return default
    key = settings.tier_key(feature)
    try:
        if key in settings.REGISTRY and settings.source_of(key, path=path) == "db":
            return "premium" if settings.get(key, path=path) else "free"
    except settings.SettingError:
        pass
    return default


def pilot_mode_status(path=None):
    """Read the durable global trial switch; never cache it in process memory."""
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT enabled, changed_by, changed_at, round_no FROM pilot_mode WHERE id = 1").fetchone()
    except Exception:
        return {"enabled": False, "changed_by": None, "changed_at": None, "round_no": 0}
    return {"enabled": bool(row["enabled"]) if row else False,
            "changed_by": row["changed_by"] if row else None,
            "changed_at": row["changed_at"] if row else None,
            "round_no": int(row["round_no"] or 0) if row else 0}


def _current_round(path=None, conn=None):
    if conn is not None:
        row = conn.execute(
            "SELECT round_no AS n FROM pilot_round_usage ORDER BY round_no DESC LIMIT 1"
        ).fetchone()
        return int(row["n"] or 0) if row else 0
    with closing(connect(path)) as own_conn:
        _ensure_pilot_read_schema(own_conn)
        return _current_round(path=path, conn=own_conn)


def real_tier(broker_id, path=None):
    """Return the stored, expiry-aware tier without mutating the database."""
    broker = get_broker(broker_id, path=path) or {}
    real = broker.get("tier") or "free"
    expires = broker.get("tier_expires_at")
    if expires and expires < _now():
        real = "free"
    real = TIER_ALIASES.get(real, real)
    if real not in TIER_ORDER:
        real = "free"
    return real


def effective_tier(broker_id, path=None):
    """Return the stored tier plus the global pilot entitlement."""
    if is_unlimited(broker_id):
        return "premium"
    try:
        with closing(connect(path)) as conn:
            broker = conn.execute("SELECT tier, tier_expires_at, trial_ends_at FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
            try:
                pilot = conn.execute("SELECT enabled FROM pilot_mode WHERE id = 1").fetchone()
            except Exception:
                pilot = None
    except Exception:
        broker = None
        pilot = None
    stored = broker["tier"] if broker else "free"
    real = TIER_ALIASES.get(stored, stored)
    if real not in TIER_ORDER:
        real = "free"
    if broker and broker["tier_expires_at"] and broker["tier_expires_at"] < _now():
        real = "free"
    if pilot and pilot["enabled"] and TIER_ORDER.get(real, 0) < TIER_ORDER["premium"]:
        return "premium"
    if real == "free" and broker and broker["trial_ends_at"] and broker["trial_ends_at"] > _now():
        return "premium"
    return real


def personal_trial_refusal(broker_id, path=None):
    """Return the stable refusal for the one-time personal trial, if any."""
    if is_unlimited(broker_id):
        pn = broker_pronoun(broker_id, path=path)
        return {"kind": "already_premium", "text_vi": f"{pn.capitalize()} đang dùng Premium rồi."}
    pn = broker_pronoun(broker_id, path=path)
    if real_tier(broker_id, path=path) != "free":
        return {"kind": "already_premium", "text_vi": f"{pn.capitalize()} đang dùng Premium rồi."}
    if pilot_mode_status(path).get("enabled"):
        return {"kind": "pilot_active", "text_vi": "Chế độ dùng thử chung đang mở."}
    broker = get_broker(broker_id, path=path) or {}
    if broker.get("trial_ends_at") is not None:
        return {"kind": "trial_used", "text_vi": f"{pn.capitalize()} đã dùng lượt thử cá nhân rồi."}
    return None


def personal_trial_available(broker_id, path=None):
    """Return whether pressing the trial button would start a new trial."""
    return personal_trial_refusal(broker_id, path=path) is None


def start_personal_trial(broker_id, path=None):
    """Start the broker's only personal trial and return its end timestamp."""
    refusal = personal_trial_refusal(broker_id, path=path)
    if refusal:
        return refusal
    end = _now() + settings.get("PERSONAL_TRIAL_DAYS", path) * 86400
    with closing(connect(path)) as conn:
        changed = conn.execute(
            "UPDATE brokers SET trial_ends_at = ?, updated_at = ? "
            "WHERE user_id = ? AND trial_ends_at IS NULL",
            (end, _now(), broker_id),
        ).rowcount
        conn.commit()
    if not changed:
        pn = broker_pronoun(broker_id, path=path)
        return {"kind": "trial_used", "text_vi": f"{pn.capitalize()} đã dùng lượt thử cá nhân rồi."}
    return {"kind": "started", "trial_ends_at": end}


def tier_allows(broker_id, min_tier, path=None):
    return TIER_ORDER.get(effective_tier(broker_id, path=path), 0) >= TIER_ORDER.get(min_tier, 99)


def pilot_unlimited_trial(broker_id, feature, path=None):
    """Pilot-only exception: Free gets unlimited cross-broker leads."""
    return (feature == "xbroker_match" and pilot_mode_status(path)["enabled"]
            and TIER_ORDER.get(real_tier(broker_id, path=path), 0) < TIER_ORDER["premium"])


def note_bot_use(broker_id, path=None):
    """Record one broker's bot use during the current pilot, idempotently."""
    status = pilot_mode_status(path)
    if not status["enabled"]:
        return False
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR IGNORE INTO pilot_round_usage (round_no, broker_id, used_at) VALUES (?, ?, ?)",
                     (max(1, status["round_no"]), broker_id, _now()))
        conn.commit()
    return True


def pilot_was_used(broker_id, path=None):
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT 1 FROM pilot_round_usage WHERE broker_id = ? AND ended_at IS NOT NULL",
                               (broker_id,)).fetchone()
        except Exception:
            row = None
    return bool(row)


def mark_deal_fee_waived(deal_id, path=None):
    """Persist the pilot fee decision on the deal itself."""
    with closing(connect(path)) as conn:
        _ensure_pilot_read_schema(conn)
        row = conn.execute("SELECT round_no, enabled FROM pilot_mode WHERE id = 1").fetchone()
        if row and row["enabled"]:
            conn.execute("INSERT OR IGNORE INTO pilot_fee_waivers (deal_id, round_no, waived_at) VALUES (?, ?, ?)",
                         (deal_id, max(1, int(row["round_no"] or 1)), _now()))
        conn.commit()


def deal_fee_waived(deal, path=None):
    """Read the durable fee waiver; never infer it from current pilot state."""
    if not deal:
        return False
    if deal.get("pilot_fee_waived"):
        return True
    try:
        with closing(connect(path)) as conn:
            return bool(conn.execute("SELECT 1 FROM pilot_fee_waivers WHERE deal_id = ?", (deal.get("id"),)).fetchone())
    except Exception:
        return False


def fee_owed_for_deal(deal, path=None):
    """Shared fee/debt predicate used by bot and web callers."""
    from .deal_source import deal_fee_vnd
    return bool(deal and (deal.get("commission_vnd") or 0) > 0 and deal_fee_vnd(deal) > 0
                and not deal_fee_waived(deal, path=path) and not deal.get("paid"))


def deal_counts_as_settled(deal, path=None):
    """Return whether a deal belongs in the settled/closed presentation.

    COMMREC 29/11: a deal that owes no fee (own client, or the TrueNest fee switch was off when it was made: fee
    frozen at 0, DEAL30 D2) is settled too; before, it sat with the debts (bot 🔴, mini app "Chờ phí") although
    the broker owes nothing on it. A deal whose bill waits for review still owes its fee and is not settled."""
    if not deal:
        return False
    if deal.get("paid") or deal_fee_waived(deal, path=path):
        return True
    from .deal_source import deal_fee_vnd
    # A commission-0 row (only reachable by editing the DB; commission must be > 0) keeps the red dot as pinned
    # 23/10 in tests/test_pilot_bot_handlers.py: it is a broken row to look at, not a settled deal.
    return ((deal.get("commission_vnd") or 0) > 0 and deal_fee_vnd(deal) <= 0
            and deal.get("bill_sent_at") is None)


def fee_is_shown(broker_id, path=None):
    """Whether platform-fee fields are visible for a broker."""
    return not pilot_mode_status(path).get("enabled", False)


def fee_is_shown_for_deal(deal, path=None):
    """Whether a deal's fee is visible, including permanent pilot waivers."""
    return not deal_fee_waived(deal, path=path) and fee_is_shown(
        (deal or {}).get("broker_id"), path=path)


def set_pilot_mode(actor_id, enabled, path=None, source="bot"):
    """The single admin-controlled switch used by bot and web."""
    if not config.is_admin(actor_id):
        return {"kind": "not_admin", "text_vi": "Lệnh này chỉ dành cho admin ạ 😊"}
    enabled = bool(enabled)
    now = _now()
    with closing(connect(path)) as conn:
        _ensure_pilot_read_schema(conn)
        old = conn.execute(
            "SELECT enabled, round_no FROM pilot_mode WHERE id = 1"
        ).fetchone()
        old_enabled = bool(old["enabled"]) if old else False
        current = _current_round(path, conn=conn)
        old_round = int(old["round_no"] or 0) if old and "round_no" in old.keys() else current
        round_no = (old_round + 1 if enabled and not old_enabled
                    else max(1, old_round))
        conn.execute("INSERT INTO pilot_mode (id, enabled, changed_by, changed_at, round_no) VALUES (1, ?, ?, ?, ?) "
                     "ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled, changed_by=excluded.changed_by, changed_at=excluded.changed_at, round_no=excluded.round_no",
                     (1 if enabled else 0, actor_id, now, round_no))
        conn.execute("INSERT INTO pilot_mode_audit (changed_by, changed_at, enabled) VALUES (?, ?, ?)",
                     (actor_id, now, 1 if enabled else 0))
        if old_enabled != enabled:      # ADMINCFG: one dashboard log row per real change, from any entry point
            settings.log_change(conn, "PILOT_MODE", old_enabled, enabled, "db", actor_id, source, now)
        if old_enabled and not enabled:
            rows = conn.execute("SELECT broker_id FROM pilot_round_usage WHERE round_no = ? AND ended_at IS NULL", (old_round,)).fetchall()
            for row in rows:
                broker_id = row["broker_id"]
                nid = f"pilot-ended:{old_round}:{broker_id}"
                conn.execute("INSERT OR IGNORE INTO outbox_notifications "
                             "(id, ntype, request_id, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                             (nid, "pilot_ended", str(broker_id),
                              json.dumps({"broker_id": broker_id}), now))
                conn.execute("UPDATE pilot_round_usage SET ended_at = ? WHERE round_no = ? AND broker_id = ?",
                             (now, old_round, broker_id))
        conn.commit()
    return {"kind": "ok", "enabled": enabled, "changed": old_enabled != enabled,
            "changed_at": now}


def is_admin(actor_id):
    """Return whether an actor may use admin-only controls."""
    return config.is_admin(actor_id)


def begin_pilot_off_confirmation(actor_id, path=None, ttl=300):
    """Record one admin's expiring off confirmation without changing pilot mode."""
    if not is_admin(actor_id):
        return False
    with closing(connect(path)) as conn:
        _ensure_pilot_read_schema(conn)
        status = conn.execute("SELECT enabled FROM pilot_mode WHERE id = 1").fetchone()
        if not status or not status["enabled"]:
            return False
        conn.execute("INSERT INTO pilot_off_confirmations (broker_id, expires_at) VALUES (?, ?) "
                     "ON CONFLICT(broker_id) DO UPDATE SET expires_at=excluded.expires_at",
                     (actor_id, _now() + ttl))
        conn.commit()
    return True


def consume_pilot_off_confirmation(actor_id, path=None):
    """Consume an unexpired confirmation owned by this admin."""
    if not is_admin(actor_id):
        return False
    with closing(connect(path)) as conn:
        _ensure_pilot_read_schema(conn)
        row = conn.execute("SELECT expires_at FROM pilot_off_confirmations WHERE broker_id = ?",
                           (actor_id,)).fetchone()
        conn.execute("DELETE FROM pilot_off_confirmations WHERE broker_id = ?", (actor_id,))
        conn.commit()
    return bool(row and row["expires_at"] >= _now())


def cancel_pilot_off_confirmation(actor_id, path=None):
    """Clear this admin's pending off confirmation."""
    with closing(connect(path)) as conn:
        _ensure_pilot_read_schema(conn)
        conn.execute("DELETE FROM pilot_off_confirmations WHERE broker_id = ?", (actor_id,))
        conn.commit()


def feature_refusal(broker_id, feature, *, source=None, readonly=False):
    """Return the stable refusal payload, or ``None`` when feature is usable."""
    required_tier = tier_needed(feature)
    if tier_allows(broker_id, required_tier):
        return None
    return {
        "kind": "tier_required",
        "feature": feature,
        "required_tier": required_tier,
        "text_vi": f"{FEATURE_NAME_VI.get(feature, 'Tính năng này')} cần gói {required_tier.title()}.",
    }


def requires_tier(broker_id, feature, *, source=None, readonly=False):
    """Compatibility boolean used by existing bot handlers."""
    return feature_refusal(broker_id, feature, source=source, readonly=readonly) is None


def requires_tier_readonly(broker_id, feature, *, source=None):
    """Compatibility helper for locked handlers that keep the old signature."""
    return requires_tier(broker_id, feature, source=source, readonly=True)


def premium_gate_text(feature, pn, tier_labels, tier_prices):
    """Build the Vietnamese upgrade prompt from the shared feature catalogue."""
    from .brokers import plan_cards

    required_tier = tier_needed(feature)
    name = FEATURE_NAME_VI.get(feature, "Tính năng này")
    if payment_safe_mode():         # PAYSAFE (P5): name the feature only, no price, no "nâng cấp"
        return paysafe_text.R2_VI.format(name=name)
    label = tier_labels.get(required_tier, "Premium 💎")
    # Unknown legacy feature tiers fall back to the displayed paid card.
    display_tier = required_tier if required_tier in tier_prices else "premium"
    card = next((c for c in plan_cards() if c["tier"] == display_tier), None)
    price = (f"{card['price_vnd']:,}".replace(",", ".") + " ₫/tháng" if card and card["price_vnd"]
             else tier_prices.get(display_tier, ""))
    return (
        f"🔒 <b>{name}</b> là tính năng {label} ({price}).\n\n"
        f"{pn.capitalize()} nâng cấp để dùng nhé — chỉ vài phút thôi ạ 😊"
    )


async def send_gate(update_or_q, feature, uid, *, text, reply_markup, edit=False):
    """Deliver a gate prompt while preserving the bot's Update/callback behaviour."""
    if (not edit and getattr(update_or_q, "message", None) is None
            and getattr(update_or_q, "callback_query", None) is not None):
        update_or_q, edit = update_or_q.callback_query, True
    if edit:
        await update_or_q.edit_message_text(text, parse_mode="HTML",
                                            reply_markup=reply_markup)
    else:
        await update_or_q.message.reply_text(text, parse_mode="HTML",
                                             reply_markup=reply_markup)


def usable_listing(broker_id, listing_id, path=None):
    """Return a live listing owned by broker, otherwise ``None``."""
    if owner_of("listing", listing_id, path=path) != broker_id:
        return None
    listing = get_listing(listing_id, path=path)
    if not listing or listing.get("status") == "deleted":
        return None
    return listing


def split_usable_listings(broker_id, ids):
    """Partition listing IDs in input order into usable and rejected IDs."""
    ok_ids, bad_ids = [], []
    for listing_id in ids:
        (ok_ids if usable_listing(broker_id, listing_id) else bad_ids).append(listing_id)
    return ok_ids, bad_ids


def owned_client(broker_id, client_id):
    """Return a client only when it belongs to broker."""
    return get_client(client_id, broker_id=broker_id)
