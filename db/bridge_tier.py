"""Premium entitlement and one-time grace period for Zalo/WhatsApp bridges."""
from __future__ import annotations

import datetime as dt
from contextlib import closing
from zoneinfo import ZoneInfo

from .core import _now, connect


TEXTS_VI = {
    "C1": "Từ hôm nay, chuyển tin từ Zalo/WhatsApp về bot là quyền của gói Premium ({price}/tháng). {Pn} đang dùng cầu nên vẫn dùng miễn phí tới hết ngày {ngay}. Sau ngày đó, tin gửi qua Zalo/WhatsApp sẽ không vào danh mục nữa. Chuyển tiếp hoặc dán tin trên Telegram vẫn miễn phí như cũ.",
    "C2": "Còn 3 ngày (tới hết {ngay}) {pn} dùng cầu Zalo/WhatsApp miễn phí. Muốn tiếp tục chuyển tin từ Zalo/WhatsApp về bot, {pn} nâng Premium nhé. Chuyển tiếp trên Telegram vẫn miễn phí.",
    "C3": "Tin {pn} vừa gửi qua {kenh} chưa được đăng: cầu Zalo/WhatsApp là quyền của gói Premium. {Pn} dán hoặc chuyển tiếp tin đó vào bot trên Telegram (miễn phí), hoặc nâng Premium rồi gửi lại qua {kenh}.",
    "C3b": "Thêm một tin qua {kenh} chưa được đăng (cầu Zalo/WhatsApp cần gói Premium).",
    "C4a": "Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng). {Pn} có thể dùng thử Premium miễn phí 14 ngày.",
    "C4b": "Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng).",
    # Khanh 05/12: the Zalo/WhatsApp bridge is not listed as a Premium benefit any more; only early alerts stay.
    "C6": "Ưu tiên nhận khách từ hệ thống TrueNest so với gói Miễn phí",
    "grace": "Miễn phí tới hết {ngay}",
    "plans_button": "Xem gói Premium",
    "trial_button": "Dùng thử 14 ngày",
}

TEXTS_EN = {
    "C1": "From today, forwarding listings from Zalo/WhatsApp to the bot is a Premium feature ({price}/month). Since you already use it, it stays free for you until the end of {ngay}. After that, posts sent through Zalo/WhatsApp will no longer reach your listings. Forwarding or pasting posts on Telegram stays free.",
    "C2": "3 days left (until the end of {ngay}) of free Zalo/WhatsApp forwarding. To keep forwarding from Zalo/WhatsApp, please upgrade to Premium. Forwarding on Telegram stays free.",
    "C3": "The post you just sent via {kenh} was not published: the Zalo/WhatsApp bridge is a Premium feature. Paste or forward it to the bot on Telegram (free), or upgrade to Premium and send it again via {kenh}.",
    "C3b": "Another post via {kenh} was not published (the Zalo/WhatsApp bridge needs Premium).",
    "C4a": "Linking Zalo/WhatsApp is a Premium feature ({price}/month). You can try Premium free for 14 days.",
    "C4b": "Linking Zalo/WhatsApp is a Premium feature ({price}/month).",
    "C6": "Priority over Free for renters from TrueNest",
    "grace": "Free until the end of {ngay}",
    "plans_button": "See Premium plans",
    "trial_button": "Try free for 14 days",
}

DAY = 86400
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def migrate(path=None, now=None):
    """Create the tier tables and snapshot already-linked brokers exactly once."""
    now = _now() if now is None else float(now)
    try:
        with closing(connect(path)) as conn:
            activated = conn.execute(
                "SELECT value FROM bridge_tier_meta WHERE key='activated_at'"
            ).fetchone()
            columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(bridge_grace)").fetchall()
            }
        if activated is not None and "eligible" in columns:
            return
    except Exception:
        pass
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS bridge_tier_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS bridge_grace ("
            "broker_id INTEGER PRIMARY KEY, start_notice_at REAL, reminder_at REAL, "
            "last_block_notice_at REAL, eligible INTEGER NOT NULL DEFAULT 0)"
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(bridge_grace)").fetchall()}
        if "eligible" not in columns:
            conn.execute("ALTER TABLE bridge_grace ADD COLUMN eligible INTEGER NOT NULL DEFAULT 0")
        row = conn.execute("SELECT value FROM bridge_tier_meta WHERE key='activated_at'").fetchone()
        if row is None:
            conn.execute("INSERT INTO bridge_tier_meta (key, value) VALUES ('activated_at', ?)", (str(now),))
            linked = set()
            for table in ("zalo_links", "wa_links"):
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
                ).fetchone()
                if exists:
                    linked.update(int(r[0]) for r in conn.execute(
                        f"SELECT DISTINCT telegram_id FROM {table} WHERE telegram_id IS NOT NULL"
                    ).fetchall())
            conn.executemany(
                "INSERT OR IGNORE INTO bridge_grace (broker_id, eligible) VALUES (?, 1)",
                ((broker_id,) for broker_id in linked),
            )
        conn.commit()


def _activation(path=None):
    try:
        with closing(connect(path)) as conn:
            activated = conn.execute(
                "SELECT value FROM bridge_tier_meta WHERE key='activated_at'"
            ).fetchone()
    except Exception:
        return None
    return float(activated["value"]) if activated is not None else None


def _state(path=None):
    return _activation(path)


def _deadline(path=None):
    from . import settings
    return _state(path) + int(settings.get("BRIDGE_GRACE_DAYS", path)) * DAY


def _pronoun(broker_id, path=None):
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id, path=path)
    return pn, pn.capitalize()


def _price(path=None):
    from .brokers import tier_price_vnd
    return f"{int(tier_price_vnd('premium', path=path)):,}".replace(",", ".") + " ₫"


def _date(deadline):
    return dt.datetime.fromtimestamp(deadline - 1, VN_TZ).strftime("%d/%m")


def _eligible_grace(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT eligible FROM bridge_grace WHERE broker_id=?", (broker_id,)).fetchone()
    except Exception:
        return False
    return bool(row and row["eligible"] == 1)


def _has_bridge_link(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            for table in ("zalo_links", "wa_links"):
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
                ).fetchone()
                if exists and conn.execute(
                    f"SELECT 1 FROM {table} WHERE telegram_id=? LIMIT 1", (broker_id,)
                ).fetchone():
                    return True
    except Exception:
        return False
    return False


def _refusal_payload(broker_id, path=None):
    from . import gate
    trial = gate.personal_trial_available(broker_id, path=path)
    pn, Pn = _pronoun(broker_id, path)
    code = "C4a" if trial else "C4b"
    return {
        "kind": "tier_required",
        "feature": "bridge",
        "trial_available": trial,
        "text_vi": TEXTS_VI[code].format(pn=pn, Pn=Pn, price=_price(path)),
    }


def _rules_active(path=None):
    """BRIDGEFREE 05/12: luật Premium của cầu chỉ chạy khi admin bật TIER_PREMIUM_BRIDGE và PILOT_MODE tắt.
    Chưa chạy thì không migrate: 30 ngày chuyển tiếp và danh sách người đang nối chỉ tính từ lúc luật chạy."""
    from . import gate
    return gate.tier_needed("bridge", path) == "premium" and not gate.pilot_mode_status(path)["enabled"]


def bridge_refusal(broker_id, now=None, path=None):
    """Return the bridge-specific Premium refusal, or None while entitled/grandfathered."""
    if not _rules_active(path):
        return None
    now = _now() if now is None else float(now)
    migrate(path, now=now)
    from . import gate
    if gate.feature_refusal(broker_id, "bridge") is None:
        return None
    if _eligible_grace(broker_id, path) and now < _deadline(path):
        return None
    return _refusal_payload(broker_id, path)


def tier_status(broker_id, now=None, path=None):
    """Return the server-owned lock/grace copy used by the bridges settings page."""
    if not _rules_active(path):
        return {"locked": False, "grace_until": None, "text": None}
    now = _now() if now is None else float(now)
    from . import gate
    if gate.tier_allows(broker_id, "premium", path=path):
        return {"locked": False, "grace_until": None, "text": None}
    activated = _activation(path)
    if activated is None:
        if _has_bridge_link(broker_id, path):
            from . import settings
            deadline = now + int(settings.get("BRIDGE_GRACE_DAYS", path)) * DAY
            return {
                "locked": False,
                "grace_until": deadline,
                "text": TEXTS_VI["grace"].format(ngay=_date(deadline)),
            }
    elif _eligible_grace(broker_id, path):
        from . import settings
        deadline = activated + int(settings.get("BRIDGE_GRACE_DAYS", path)) * DAY
        if now < deadline:
            return {
                "locked": False,
                "grace_until": deadline,
                "text": TEXTS_VI["grace"].format(ngay=_date(deadline)),
            }
    refusal = _refusal_payload(broker_id, path)
    return {"locked": True, "grace_until": None, "text": refusal["text_vi"]}


def due_notices(now=None, path=None):
    """Return unmarked C1/C2 notices currently due for grace-eligible Free brokers."""
    if not _rules_active(path):
        return []
    now = _now() if now is None else float(now)
    migrate(path, now=now)
    deadline = _deadline(path)
    if now >= deadline:
        return []
    from . import gate
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT broker_id, start_notice_at, reminder_at FROM bridge_grace "
            "WHERE eligible=1 ORDER BY broker_id"
        ).fetchall()
    notices = []
    ngay = _date(deadline)
    for row in rows:
        broker_id = int(row["broker_id"])
        if gate.tier_allows(broker_id, "premium", path=path):
            continue
        pn, Pn = _pronoun(broker_id, path)
        values = {"pn": pn, "Pn": Pn, "price": _price(path), "ngay": ngay}
        if row["start_notice_at"] is None:
            notices.append({"broker_id": broker_id, "kind": "start", "text_vi": TEXTS_VI["C1"].format(**values)})
        if row["reminder_at"] is None and now >= deadline - 3 * DAY:
            notices.append({"broker_id": broker_id, "kind": "reminder", "text_vi": TEXTS_VI["C2"].format(**values)})
    return notices


def mark_notice(broker_id, kind, now=None, path=None):
    """Mark one successfully delivered tier notice once."""
    now = _now() if now is None else float(now)
    migrate(path, now=now)
    column = {"start": "start_notice_at", "reminder": "reminder_at"}.get(kind)
    if column is None:
        return False
    with closing(connect(path)) as conn:
        changed = conn.execute(
            f"UPDATE bridge_grace SET {column}=? WHERE broker_id=? AND eligible=1 AND {column} IS NULL",
            (now, broker_id),
        ).rowcount
        conn.commit()
    return bool(changed)


def block_notice(broker_id, channel, now=None, path=None):
    """Return a full or short notice for every dropped bridge post."""
    now = _now() if now is None else float(now)
    migrate(path, now=now)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT last_block_notice_at FROM bridge_grace WHERE broker_id=?", (broker_id,)
        ).fetchone()
        last = row["last_block_notice_at"] if row else None
        full = last is None or now - float(last) >= DAY
        if row is None:
            conn.execute(
                "INSERT INTO bridge_grace (broker_id, last_block_notice_at, eligible) VALUES (?, ?, 0)",
                (broker_id, now),
            )
        elif full:
            conn.execute("UPDATE bridge_grace SET last_block_notice_at=? WHERE broker_id=?", (now, broker_id))
        conn.commit()
    kenh = "WhatsApp" if str(channel).lower() == "whatsapp" else "Zalo"
    pn, Pn = _pronoun(broker_id, path)
    code = "C3" if full else "C3b"
    return {"text": TEXTS_VI[code].format(pn=pn, Pn=Pn, kenh=kenh), "full": full}
