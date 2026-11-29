"""Kênh liên lạc công khai của môi giới (CONTACTSET, Khanh 29/11/2026).

Ba kênh: Telegram (@username), Zalo (số), WhatsApp (số). Mỗi kênh có giá trị + công tắc «Hiện trên trang chia sẻ».
Số điện thoại gọi (brokers.phone) không đi qua đây: luôn hiện như cũ.

Lưu: số Zalo ở cột sẵn có brokers.zalo (bot /zalo và màn Sửa hồ sơ vẫn ghi vào đó); Telegram, WhatsApp và ba công tắc
nằm trong cột JSON brokers.contact_channels. Cột này NULL = môi giới chưa bao giờ lưu màn Thông tin liên lạc:
khi đó trang /s/ chạy đúng luật cũ (chỉ hiện Zalo nếu đã có số), nên không kênh nào tự lộ ra khi chưa ai bấm Lưu.
Bấm Lưu một lần là cả ba công tắc được ghi rõ.

Luật nguồn khách (24/11, không đổi): /s/ là link MG tự gửi nên hiện đủ kênh MG bật; khách TrueNest ẩn danh (bot khách, kho)
vẫn che số tới khi MG chốt lịch, do renter/ và kho quyết, không qua hàm này.
"""
import json
import re
from contextlib import closing

from .core import connect, _now
from .validate import FieldError
from intake.normalize import normalize_phone

CHANNELS = ("telegram", "zalo", "whatsapp")
LABELS = {"telegram": "Telegram", "zalo": "Zalo", "whatsapp": "WhatsApp"}

_TG_USER = re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")

REFUSAL = {
    ("telegram", "bad_telegram"): "Telegram chưa đúng: gõ @tên_người_dùng (5–32 ký tự chữ, số hoặc gạch dưới) hoặc dán link t.me/tên.",
    ("zalo", "bad_phone"): "Số Zalo chưa đúng, nhập số điện thoại 10 số như 0905 123 456.",
    ("whatsapp", "bad_whatsapp"): "Số WhatsApp chưa đúng, nhập số có mã nước như +84 905 123 456 hoặc số 0905 123 456.",
    ("telegram", "bad_type"): "Thông tin Telegram chưa hợp lệ.",
    ("zalo", "bad_type"): "Thông tin Zalo chưa hợp lệ.",
    ("whatsapp", "bad_type"): "Thông tin WhatsApp chưa hợp lệ.",
}


def refusal_text(field, reason):
    return REFUSAL.get((field, reason), "Thông tin liên lạc chưa hợp lệ, kiểm tra lại nhé.")


def normalize_telegram(raw):
    """'@Kevin_do', 't.me/Kevin_do', 'https://t.me/Kevin_do?x' -> 'Kevin_do'; '' -> ''."""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise FieldError("telegram", "bad_type")
    text = raw.strip()
    if not text:
        return ""
    text = re.sub(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/", "", text, flags=re.I)
    text = text.split("?", 1)[0].split("/", 1)[0].lstrip("@").strip()
    if not _TG_USER.match(text):
        raise FieldError("telegram", "bad_telegram")
    return text


def normalize_zalo(raw):
    """Same rule as the profile screen (one VN mobile/landline); '' -> ''."""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise FieldError("zalo", "bad_type")
    if not raw.strip():
        return ""
    phones = normalize_phone(raw.strip())
    if not phones:
        raise FieldError("zalo", "bad_phone")
    return phones[0]


def normalize_whatsapp(raw):
    """Digits with country code: '0905 123 456' -> '84905123456', '+1 403 555 0100' -> '14035550100'; '' -> ''."""
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise FieldError("whatsapp", "bad_type")
    text = raw.strip()
    if not text:
        return ""
    if re.search(r"[A-Za-z]", text):
        raise FieldError("whatsapp", "bad_whatsapp")
    digits = re.sub(r"\D", "", text)
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0") and not text.lstrip().startswith("+"):
        digits = "84" + digits[1:]
    if not 9 <= len(digits) <= 15 or digits.startswith("0"):
        raise FieldError("whatsapp", "bad_whatsapp")
    return digits


def _stored(broker):
    try:
        data = json.loads((broker or {}).get("contact_channels") or "null")
    except (TypeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_saved(broker):
    return _stored(broker) is not None


def _bridge_whatsapp(broker_id):
    """Raw number of the broker's own linked WhatsApp (read only), '' when none."""
    try:
        from db import bridge_links as bl
        rows = bl._rows("whatsapp", broker_id)
    except Exception:
        return ""
    return re.sub(r"\D", "", str(rows[0]["ext"])) if rows else ""


def _display(channel, value):
    if channel == "telegram":
        return "@" + value if value else ""
    return value or ""


def view(broker):
    """What the Thông tin liên lạc screen shows: value + switch per channel, filled from data the broker already has.

    source: where the value came from ('saved' = broker typed it, others = suggestion the broker has not confirmed yet).
    Unsaved: every channel that has a value starts ON, but /s/ keeps the old rule until the broker saves.
    """
    broker = broker or {}
    stored = _stored(broker)
    store = stored or {}
    out = {}
    for ch in CHANNELS:
        flag = store.get(ch) if isinstance(store.get(ch), dict) else {}
        if ch == "zalo":
            own = normalize_phone(broker.get("zalo") or "")
            own = own[0] if own else (str(broker.get("zalo") or "").strip())
            sug = (normalize_phone(broker.get("phone") or "") or [""])[0]
            value, source = (own, "saved") if own else (sug, "phone" if sug else "")
        elif ch == "telegram":
            own = str(flag.get("value") or "")
            sug = str(broker.get("username") or "").lstrip("@")
            value, source = (own, "saved") if own else (sug, "telegram" if sug else "")
        else:
            own = str(flag.get("value") or "")
            sug = _bridge_whatsapp(broker.get("user_id")) if broker.get("user_id") else ""
            value, source = (own, "saved") if own else (sug, "bridge" if sug else "")
        if stored is not None and "show" in flag:
            show = bool(flag["show"]) and bool(value)
        else:
            show = bool(value)
        out[ch] = {"value": value, "display": _display(ch, value), "show": show, "source": source}
    return {"saved": stored is not None, "channels": out}


def save(broker_id, channels, path=None):
    """channels: {"telegram": {"value", "show"}, "zalo": {...}, "whatsapp": {...}}. All three are checked before any write.

    Returns the new view. Raises FieldError (first bad channel) without writing anything.
    """
    from . import brokers
    if not isinstance(channels, dict) or set(channels) - set(CHANNELS):
        raise FieldError("channels", "bad_type")
    old = brokers.get_broker(broker_id, path=path) or {}
    cur = view(old)["channels"]
    norm = {"telegram": normalize_telegram, "zalo": normalize_zalo, "whatsapp": normalize_whatsapp}
    new = {}
    for ch in CHANNELS:
        item = channels.get(ch)
        if item is None:
            item = {"value": cur[ch]["value"], "show": cur[ch]["show"]}
        if not isinstance(item, dict):
            raise FieldError(ch, "bad_type")
        value = norm[ch](item.get("value", cur[ch]["value"]))
        show = item.get("show", cur[ch]["show"])
        if not isinstance(show, bool):
            raise FieldError(ch, "bad_type")
        new[ch] = {"value": value, "show": bool(show and value)}
    payload = {
        "telegram": {"value": new["telegram"]["value"], "show": new["telegram"]["show"]},
        "zalo": {"show": new["zalo"]["show"]},
        "whatsapp": {"value": new["whatsapp"]["value"], "show": new["whatsapp"]["show"]},
    }
    with closing(connect(path)) as conn:
        conn.execute("UPDATE brokers SET zalo = ?, contact_channels = ?, updated_at = ? WHERE user_id = ?",
                     (new["zalo"]["value"] or None, json.dumps(payload, ensure_ascii=False), _now(), broker_id))
        conn.commit()
    return view(brokers.get_broker(broker_id, path=path))


CLICK_CHANNELS = ("phone", "zalo", "whatsapp", "telegram")


def _ensure_clicks(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS share_contact_clicks ("
                 " id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                 " client_id TEXT, channel TEXT NOT NULL, clicked_at REAL NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_share_contact_clicks_broker ON share_contact_clicks(broker_id, clicked_at)")


def log_click(token, broker_id, channel, client_id=None, path=None):
    """One row per tap on a contact button of /s/<token>. The link target is not logged (it is a public number or handle)."""
    if channel not in CLICK_CHANNELS:
        raise FieldError("channel", "invalid_choice")
    with closing(connect(path)) as conn:
        _ensure_clicks(conn)
        conn.execute("INSERT INTO share_contact_clicks (token, broker_id, client_id, channel, clicked_at) VALUES (?, ?, ?, ?, ?)",
                     (str(token)[:64], broker_id, None if client_id is None else str(client_id), channel, _now()))
        conn.commit()


def click_counts(broker_id, since=0, path=None):
    """{'phone': n, 'zalo': n, ...} for the broker since a timestamp (read side of the contact log)."""
    with closing(connect(path)) as conn:
        _ensure_clicks(conn)
        rows = conn.execute("SELECT channel, COUNT(*) AS n FROM share_contact_clicks WHERE broker_id = ? AND clicked_at >= ?"
                            " GROUP BY channel", (broker_id, since)).fetchall()
    return {r["channel"]: r["n"] for r in rows}


def public_channels(broker):
    """Channels the share page draws as buttons: [{'channel','label','href'}]. Phone is not here (always the call button)."""
    broker = broker or {}
    stored = _stored(broker)
    out = []
    if stored is None:                                   # never saved: the old rule, Zalo only when a number exists
        zalo = re.sub(r"[^0-9]", "", str(broker.get("zalo") or ""))
        if zalo:
            out.append({"channel": "zalo", "label": "Zalo", "href": "https://zalo.me/" + zalo})
        return out
    v = view(broker)["channels"]
    for ch in CHANNELS:
        if not v[ch]["show"] or not v[ch]["value"]:
            continue
        val = v[ch]["value"]
        if ch == "telegram":
            href = "https://t.me/" + val
        elif ch == "zalo":
            href = "https://zalo.me/" + re.sub(r"[^0-9]", "", val)
        else:
            href = "https://wa.me/" + re.sub(r"[^0-9]", "", val)
        out.append({"channel": ch, "label": LABELS[ch], "href": href})
    return out
