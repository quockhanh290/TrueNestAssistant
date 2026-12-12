"""Kênh liên lạc công khai của môi giới (CONTACTSET, Khanh 29/11/2026).

Ba kênh: Telegram (@username), Zalo (số), WhatsApp (số). Mỗi kênh có giá trị + công tắc «Hiện trên trang chia sẻ».
Số điện thoại gọi (brokers.phone) không đi qua đây: luôn hiện như cũ.

Lưu: số Zalo ở cột sẵn có brokers.zalo (bot /zalo và màn Sửa hồ sơ vẫn ghi vào đó); Telegram, WhatsApp và ba công tắc
nằm trong cột JSON brokers.contact_channels. Cột này NULL = môi giới chưa bao giờ lưu màn Thông tin liên lạc:
khi đó trang /s/ chạy đúng luật cũ (chỉ hiện Zalo nếu đã có số), nên không kênh nào tự lộ ra khi chưa ai bấm Lưu.
Bấm Lưu một lần là cả ba công tắc được ghi rõ.
Ngoại lệ (30/11, chủ dự án): Telegram mặc định BẬT khi môi giới có username Telegram, kể cả khi chưa bấm Lưu; môi giới tắt trong màn.

Zalo nhận số điện thoại HOẶC link https://zalo.me/... (30/11). Số vẫn ở cột brokers.zalo; link nằm trong JSON (zalo.link).
Ảnh mã QR Zalo (png/jpg/webp, tối đa 2 MB) lưu bằng danh mục ảnh sẵn có (media.photos.store_photo_bytes), đường dẫn /media/<uuid>
nằm trong JSON (zalo.qr). Tải ảnh lên không tính là «đã lưu»: chỉ khi một kênh có công tắc «show» mới coi là đã bấm Lưu.

Luật nguồn khách (24/11; Khanh chốt lại 05/12, PHONEGATE): khách của chính MG (MG tự thêm, hoặc đến qua link/trang của MG)
thấy ngay tên, số và Zalo; khách đến qua TrueNest (bot khách, danh mục chung) chỉ thấy số và Zalo sau khi chốt giờ xem. Trang /s/
hỏi share_contact_visible(); bot khách và danh mục vẫn tự che số trong renter/ như cũ.
"""
import json
import re
import sqlite3
from contextlib import closing

from .core import connect, _now
from .validate import FieldError
from intake.normalize import normalize_phone

CHANNELS = ("telegram", "zalo", "whatsapp")
LABELS = {"telegram": "Telegram", "zalo": "Zalo", "whatsapp": "WhatsApp"}

_TG_USER = re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")
_ZALO_LINK = re.compile(r"^(?:https://)?zalo\.me/([A-Za-z0-9_][A-Za-z0-9_\-./?=&%]{0,119})$")
QR_MAX_BYTES = 2 * 1024 * 1024
QR_TYPES = ("image/png", "image/jpeg", "image/webp")

REFUSAL = {
    ("telegram", "bad_telegram"): "Nhập tên người dùng Telegram dạng @ten_nguoi_dung (5–32 ký tự chữ, số hoặc dấu gạch dưới) hoặc link t.me/ten.",
    ("zalo", "bad_phone"): "Nhập số điện thoại Zalo gồm 10 chữ số hoặc liên kết dạng zalo.me/...",
    ("whatsapp", "bad_whatsapp"): "Nhập số WhatsApp kèm mã quốc gia, ví dụ +84 905 123 456, hoặc số 0905 123 456.",
    ("telegram", "bad_type"): "Thông tin Telegram/Zalo/WhatsApp chưa hợp lệ.",
    ("zalo", "bad_type"): "Thông tin Telegram/Zalo/WhatsApp chưa hợp lệ.",
    ("whatsapp", "bad_type"): "Thông tin Telegram/Zalo/WhatsApp chưa hợp lệ.",
    ("zalo", "qr_type"): "Vui lòng chọn ảnh PNG, JPG hoặc WebP.",
    ("zalo", "qr_too_large"): "Ảnh vượt quá 2 MB. Vui lòng chọn ảnh nhỏ hơn.",
    ("zalo", "qr_invalid"): "Không đọc được ảnh mã QR. Vui lòng chọn ảnh khác.",
}


def refusal_text(field, reason):
    return REFUSAL.get((field, reason), "Thông tin liên lạc chưa hợp lệ. Vui lòng kiểm tra lại.")


def normalize_telegram(raw):
    """@Kevin_do, t.me/Kevin_do or a full t.me link gives Kevin_do; empty gives empty."""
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


def parse_zalo(raw):
    """('phone', '0905123456') | ('link', 'https://zalo.me/...') | ('', ''). Only https://zalo.me/... or zalo.me/... is a link."""
    if raw is None:
        return "", ""
    if not isinstance(raw, str):
        raise FieldError("zalo", "bad_type")
    text = raw.strip()
    if not text:
        return "", ""
    low = text.lower()
    if "zalo.me" in low or low.startswith(("http:", "https:", "www.")):
        m = _ZALO_LINK.match(text)
        if not m or ".." in m.group(1):
            raise FieldError("zalo", "bad_phone")
        return "link", "https://zalo.me/" + m.group(1)
    phones = normalize_phone(text)
    if not phones:
        raise FieldError("zalo", "bad_phone")
    return "phone", phones[0]


def normalize_zalo(raw):
    """Phone (same rule as the profile screen) or a zalo.me link; '' -> ''."""
    return parse_zalo(raw)[1]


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


def _flags_saved(stored):
    """True once the broker pressed Save: some channel carries a 'show' switch (a QR upload alone does not count)."""
    return isinstance(stored, dict) and any(isinstance(stored.get(c), dict) and "show" in stored[c] for c in CHANNELS)


def is_saved(broker):
    return _flags_saved(_stored(broker))


def _qr_ok(url):
    from media import photos
    if not isinstance(url, str):
        return False
    if url.startswith("/media/"):
        return photos.is_safe_local_photo_name(url[len("/media/"):])
    return url.startswith(photos.R2_PUBLIC_BASE.rstrip("/") + "/")


def zalo_qr(broker):
    """Image path/URL of the broker's Zalo QR, '' when none."""
    z = (_stored(broker) or {}).get("zalo")
    qr = str(z.get("qr") or "") if isinstance(z, dict) else ""
    return qr if _qr_ok(qr) else ""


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
            link = str(flag.get("link") or "")
            own = normalize_phone(broker.get("zalo") or "")
            own = link or (own[0] if own else (str(broker.get("zalo") or "").strip()))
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
        if ch == "zalo":
            out[ch]["kind"] = "link" if value.startswith("https://zalo.me/") else "phone" if value else ""
            out[ch]["qr"] = zalo_qr(broker)
    return {"saved": _flags_saved(stored), "channels": out}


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
    zalo_val = new["zalo"]["value"]
    zalo_link = zalo_val if zalo_val.startswith("https://zalo.me/") else ""
    zalo_col = (old.get("zalo") or None) if zalo_link else (zalo_val or None)    # a link never overwrites the phone column
    payload = {
        "telegram": {"value": new["telegram"]["value"], "show": new["telegram"]["show"]},
        "zalo": {"show": new["zalo"]["show"]},
        "whatsapp": {"value": new["whatsapp"]["value"], "show": new["whatsapp"]["show"]},
    }
    if zalo_link:
        payload["zalo"]["link"] = zalo_link
    qr = zalo_qr(old)
    if qr:
        payload["zalo"]["qr"] = qr
    with closing(connect(path)) as conn:
        conn.execute("UPDATE brokers SET zalo = ?, contact_channels = ?, updated_at = ? WHERE user_id = ?",
                     (zalo_col, json.dumps(payload, ensure_ascii=False), _now(), broker_id))
        conn.commit()
    return view(brokers.get_broker(broker_id, path=path))


CLICK_CHANNELS = ("phone", "zalo", "whatsapp", "telegram")


def _ensure_clicks(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS share_contact_clicks ("
                 " id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                 " client_id TEXT, channel TEXT NOT NULL, clicked_at REAL NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_share_contact_clicks_broker ON share_contact_clicks(broker_id, clicked_at)")
    # H7 07/12: the home the renter had open when he tapped (empty when unknown). Idempotent migration.
    cols = {row[1] for row in conn.execute("PRAGMA table_info(share_contact_clicks)").fetchall()}
    if "listing_id" not in cols:
        try:
            conn.execute("ALTER TABLE share_contact_clicks ADD COLUMN listing_id TEXT")
        except sqlite3.OperationalError as exc:      # another connection added it first
            if "duplicate column" not in str(exc).lower():
                raise
    if "src" not in cols:      # LISTINGREPORT L1 11/12: where the visitor came from (a label), NULL = not known
        try:
            conn.execute("ALTER TABLE share_contact_clicks ADD COLUMN src TEXT")
        except sqlite3.OperationalError as exc:
            if "duplicate column" not in str(exc).lower():
                raise
    conn.execute("CREATE INDEX IF NOT EXISTS idx_share_contact_clicks_listing ON share_contact_clicks(broker_id, listing_id, clicked_at)")   # LISTINGREPORT L3


def log_click(token, broker_id, channel, client_id=None, path=None, listing_id=None, src=None):
    """One row per tap on a contact button of /s/<token>. The link target is not logged (it is a public number or handle).
    listing_id (H7): the home open on the page, already checked against the link by the caller.
    src (LISTINGREPORT L1): a label of db.kho_metrics.VISIT_SOURCES, anything else is stored as NULL."""
    from . import kho_metrics
    src = src if src in kho_metrics.VISIT_SOURCES else None
    if channel not in CLICK_CHANNELS:
        raise FieldError("channel", "invalid_choice")
    with closing(connect(path)) as conn:
        _ensure_clicks(conn)
        conn.execute("INSERT INTO share_contact_clicks (token, broker_id, client_id, channel, clicked_at, listing_id, src)"
                     " VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (str(token)[:64], broker_id, None if client_id is None else str(client_id), channel, _now(),
                      None if listing_id is None else str(listing_id)[:80], src))
        conn.commit()


def click_counts(broker_id, since=0, path=None):
    """{'phone': n, 'zalo': n, ...} for the broker since a timestamp (read side of the contact log)."""
    with closing(connect(path)) as conn:
        _ensure_clicks(conn)
        rows = conn.execute("SELECT channel, COUNT(*) AS n FROM share_contact_clicks WHERE broker_id = ? AND clicked_at >= ?"
                            " GROUP BY channel", (broker_id, since)).fetchall()
    return {r["channel"]: r["n"] for r in rows}


def public_channels(broker):
    """Channels the share page draws as buttons: [{'channel','label','href'}] (+ 'qr' on Zalo when the broker uploaded one).
    Phone is not here (always the call button)."""
    broker = broker or {}
    out = []
    v = view(broker)["channels"]
    if not is_saved(broker):                 # never saved: Telegram when a username exists (default ON), Zalo when a number/link exists
        tg = str(broker.get("username") or "").lstrip("@")
        if tg and _TG_USER.match(tg):
            out.append({"channel": "telegram", "label": "Telegram", "href": "https://t.me/" + tg})
        z = v["zalo"]
        digits = re.sub(r"[^0-9]", "", str(broker.get("zalo") or ""))
        if z["kind"] == "link" or digits:
            item = {"channel": "zalo", "label": "Zalo", "href": z["value"] if z["kind"] == "link" else "https://zalo.me/" + digits}
            if z["qr"]:
                item["qr"] = z["qr"]
            out.append(item)
        return out
    for ch in CHANNELS:
        if not v[ch]["show"] or not v[ch]["value"]:
            continue
        val = v[ch]["value"]
        if ch == "telegram":
            href = "https://t.me/" + val
        elif ch == "zalo":
            href = val if v[ch]["kind"] == "link" else "https://zalo.me/" + re.sub(r"[^0-9]", "", val)
        else:
            href = "https://wa.me/" + re.sub(r"[^0-9]", "", val)
        item = {"channel": ch, "label": LABELS[ch], "href": href}
        if ch == "zalo" and v[ch]["qr"]:
            item["qr"] = v[ch]["qr"]
        out.append(item)
    return out


# PHONEGATE (Khanh 05/12/2026): sources of a client who came through TrueNest (renter bot, shared stock), not through the
# broker. renter/renter_schedule.py writes 'renter_bot' when it makes the broker's client at the fixed viewing hour.
TRUENEST_CLIENT_SOURCES = ("renter_bot",)


def share_contact_visible(broker_id, client_id, path=None):
    """Whether the /s/ page of this broker may show his phone, Zalo and other channels to the page's client.

    The broker's own client (added by hand, a /s/ booking, a bridge or group chat) and a page tied to no client (a link the
    broker spread himself: copy-link, inline, Guest) see them at once. A TrueNest client sees them only once a viewing
    hour is fixed: the renter-bot contact was released (renter_contact_intents.contact_released_at), or the broker has a
    scheduled or done viewing with this client. An unreadable state counts as not fixed (the number stays hidden)."""
    if not client_id:
        return True
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT source FROM clients WHERE id=? AND broker_id=?",
                               (client_id, broker_id)).fetchone()
        except sqlite3.OperationalError:     # no source column yet: no client can be marked TrueNest
            return True
        if not row or (row["source"] or "") not in TRUENEST_CLIENT_SOURCES:
            return True
        try:
            released = conn.execute(
                "SELECT 1 FROM renter_contact_intents WHERE broker_id=? AND client_id=?"
                " AND contact_released_at IS NOT NULL LIMIT 1", (broker_id, client_id)).fetchone()
            if released:
                return True
            fixed = conn.execute(
                "SELECT 1 FROM viewings WHERE broker_id=? AND client_id=? AND status IN ('scheduled','done') LIMIT 1",
                (broker_id, client_id)).fetchone()
            return bool(fixed)
        except sqlite3.OperationalError:
            return False


def _write_qr(broker_id, qr, path=None):
    from . import brokers
    old = brokers.get_broker(broker_id, path=path) or {}
    data = _stored(old) or {}
    z = data.get("zalo") if isinstance(data.get("zalo"), dict) else {}
    if qr:
        z["qr"] = qr
    else:
        z.pop("qr", None)
    data["zalo"] = z
    with closing(connect(path)) as conn:
        conn.execute("UPDATE brokers SET contact_channels = ?, updated_at = ? WHERE user_id = ?",
                     (json.dumps(data, ensure_ascii=False), _now(), broker_id))
        conn.commit()
    return view(brokers.get_broker(broker_id, path=path))


def check_qr_upload(content_type, length):
    """Reason string when the declared upload is not acceptable, else None. Declared size is checked before any read."""
    if content_type not in QR_TYPES:
        return "qr_type"
    if length > QR_MAX_BYTES:
        return "qr_too_large"
    return None


def set_zalo_qr(broker_id, data, content_type, path=None):
    """Store the QR through the photo store the listings use and remember its path. Raises FieldError."""
    reason = check_qr_upload(content_type, len(data))
    if reason:
        raise FieldError("zalo", reason)
    from media import photos
    stored = photos.store_photo_bytes(data, content_type)
    if not stored or not stored[0] or not _qr_ok(stored[0]):
        raise FieldError("zalo", "qr_invalid")
    return _write_qr(broker_id, stored[0], path=path)


def clear_zalo_qr(broker_id, path=None):
    return _write_qr(broker_id, "", path=path)
