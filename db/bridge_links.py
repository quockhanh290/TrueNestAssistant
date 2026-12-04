"""One place for "nối Zalo / WhatsApp" seen from Telegram: the bot commands
(/linkzalo, /linkwhatsapp, /unlinkzalo, /unlinkwhatsapp) and the mini app
screen /settings/bridges call these same functions (bot = web, Khanh 27/11).

No new code rules: the code itself still comes from db.zalo.create_pairing_code
and db.whatsapp.create_wa_pairing_code (a new code marks the previous unused one
used, whichever surface issued it), and unlinking still goes through
db.zalo.unlink_zalo / db.whatsapp.unlink_whatsapp, the functions the bridges
call on "HUY LINK". This module only adds "which links belong to this Telegram
user", so a broker can only ever see and remove their own links.
"""
from __future__ import annotations

import os
import re
import time
from urllib.parse import quote

from . import whatsapp as wam
from . import zalo as zdb
from .core import connect

CHANNELS = ("zalo", "whatsapp")


def wa_enabled() -> bool:
    """True when this bot shares its DB with a WhatsApp bridge: the bridge's
    non-secret WA_PHONE_NUMBER_ID is in the bot's environment (WATEST 27/11).
    Without it a code could never be redeemed, so none is handed out."""
    return bool(os.environ.get("WA_PHONE_NUMBER_ID", "").strip()) and relay_enabled("whatsapp")


def relay_enabled(channel) -> bool:
    """ADMINSETTINGS switches BRIDGE_ZALO_ENABLED / BRIDGE_WA_ENABLED (default on). Off = what comes through that
    bridge is not processed. Unknown channels stay on."""
    from . import settings
    key = {"zalo": "BRIDGE_ZALO_ENABLED", "whatsapp": "BRIDGE_WA_ENABLED"}.get(channel)
    return True if key is None else bool(settings.get(key))


def off_notice(lang="vi") -> str:
    """The sentence for a broker whose bridge is off. Written by the owner in settings; empty = say nothing."""
    from . import settings
    return str(settings.get("BRIDGE_OFF_NOTICE_EN" if lang == "en" else "BRIDGE_OFF_NOTICE_VI") or "").strip()


# BWFIX C (28/11): môi giới thật không biết gửi mã tới đâu. Số/tài khoản nhận tin của cầu nằm trong
# cấu hình (không viết cứng): BRIDGE_ZALO_CONTACT (vd "0905 xxx xxx (Zalo TrueNest)"),
# BRIDGE_WA_CONTACT (số WhatsApp hiển thị, vd "+84 905 xxx xxx"). Chưa đặt thì câu cũ.
CONTACT_ENV = {"zalo": "BRIDGE_ZALO_CONTACT", "whatsapp": "BRIDGE_WA_CONTACT"}


def receiver_contact(channel: str) -> str:
    """Số/tài khoản nhận tin của cầu channel, hoặc "" khi chưa cấu hình."""
    name = CONTACT_ENV.get(channel)
    return os.environ.get(name, "").strip() if name else ""


def wa_me_link(code: str) -> str:
    """Link wa.me mở sẵn khung chat với số nhận tin và điền sẵn mã, hoặc "" khi chưa có số."""
    digits = re.sub(r"\D", "", receiver_contact("whatsapp"))
    if len(digits) < 8:
        return ""
    return f"https://wa.me/{digits}?text={quote(code)}"


def zalo_me_link() -> str:
    """LINKQR (Khanh 28/11): https://zalo.me/0xxxxxxxxx mở trang hồ sơ có nút Nhắn tin (đã thử dạng 0…;
    số 84… đổi về 0…). Số < 8 chữ số hoặc chưa cấu hình thì ""."""
    digits = _zalo_digits()
    return f"https://zalo.me/{digits}" if len(digits) >= 8 else ""


def _zalo_digits() -> str:
    digits = re.sub(r"\D", "", receiver_contact("zalo"))
    if digits.startswith("84") and len(digits) in (11, 12):
        digits = "0" + digits[2:]
    return digits


def contact_copy(channel: str) -> str:
    """Số TrueNest để môi giới sao chép (dự phòng khi nút không mở được), "" khi chưa có số hợp lệ."""
    if channel == "zalo":
        d = _zalo_digits()
        return d if len(d) >= 8 else ""
    digits = re.sub(r"\D", "", receiver_contact(channel))
    return "+" + digits if len(digits) >= 8 else ""


def open_url(channel: str, code: str = "") -> str:
    """Link mở thẳng app: WhatsApp = wa.me/<số>?text=<mã> (1 chạm), Zalo = zalo.me/<số> (dán mã)."""
    if channel == "whatsapp":
        if code:
            return wa_me_link(code)
        digits = re.sub(r"\D", "", receiver_contact("whatsapp"))
        return f"https://wa.me/{digits}" if len(digits) >= 8 else ""
    if channel == "zalo":
        return zalo_me_link()
    return ""


# LINKQR: câu chữ chung cho bot và mini app (bot = web): nút + 3 bước + nhãn số dự phòng.
_NAME = {"zalo": "Zalo", "whatsapp": "WhatsApp"}
_DONE = "Nhận tin «Đã liên kết» là xong: tin {pn} chuyển tiếp trên {app} sẽ tự về bot Telegram này."
ZALO_TOAST = "Đã chép mã, dán vào Zalo rồi gửi"


def link_texts(channel: str, has_url: bool, pn: str = "") -> dict:
    """{"button", "steps"[3], "contact_label"}: cùng câu ở /linkzalo, /linkwhatsapp và màn web."""
    app = _NAME.get(channel, channel)
    if not pn:
        from db.brokers import broker_pronoun
        pn = broker_pronoun()
    if channel == "whatsapp" and has_url:
        return {"button": "Mở WhatsApp gửi mã",
                "steps": ["Bấm «Mở WhatsApp gửi mã»: WhatsApp mở khung chat với số TrueNest, mã đã điền sẵn.",
                          "Bấm Gửi trong WhatsApp.", _DONE.format(app=app, pn=pn)],
                "contact_label": "Số WhatsApp TrueNest"}
    if channel == "zalo" and has_url:
        return {"button": "Mở Zalo",
                "steps": ["Chép mã rồi bấm «Mở Zalo»: Zalo mở trang của TrueNest.",
                          "Trong Zalo bấm Nhắn tin, dán mã rồi gửi.", _DONE.format(app=app, pn=pn)],
                "contact_label": "Số Zalo TrueNest"}
    to = "tài khoản Zalo nhận tin của TrueNest" if channel == "zalo" else "số WhatsApp nhận tin của TrueNest"
    return {"button": "", "steps": ["Sao chép mã ở trên.", f"Mở {app}, gửi mã cho {to}.", _DONE.format(app=app, pn=pn)],
            "contact_label": ""}


def link_payload(channel: str, code: str = "", with_qr: bool = True, pn: str = "") -> dict:
    """Phần thêm vào /api/bridges và /api/bridges/code: contact, contact_copy, open_url, qr (data URL), texts.
    Số < 8 chữ số thì open_url = qr = contact_copy = "" (giữ câu cũ)."""
    url = open_url(channel, code)
    qr = ""
    if url and with_qr:
        from core.link_qr import qr_data_url
        qr = qr_data_url(url)
    return {"contact": receiver_contact(channel), "contact_copy": contact_copy(channel) if url else "",
            "open_url": url, "qr": qr, "texts": link_texts(channel, bool(url), pn)}


def channel_enabled(channel: str) -> bool:
    return (channel == "zalo" and relay_enabled("zalo")) or (channel == "whatsapp" and wa_enabled())


def issue_code(telegram_id: int, channel: str, remind: bool = True) -> dict:
    """{"ok": True, "code", "ttl_min"} or {"ok": False, "error": "bad_channel"|"not_enabled"}.

    LINKQR: remind=True hẹn nhắc một lần sau REMIND_AFTER_SEC nếu mã này chưa dùng (chưa liên kết và chưa
    có mã mới hơn). Mã do chính lời nhắc cấp lại thì remind=False, nên không nhắc tiếp."""
    if channel not in CHANNELS:
        return {"ok": False, "error": "bad_channel"}
    if not channel_enabled(channel):
        return {"ok": False, "error": "not_enabled"}
    if channel == "zalo":
        r = {"ok": True, "code": zdb.create_pairing_code(telegram_id),
             "ttl_min": zdb.PAIRING_TTL_SEC // 60}
    else:
        r = {"ok": True, "code": wam.create_wa_pairing_code(telegram_id),
             "ttl_min": wam.WA_PAIRING_TTL_SEC // 60}
    if remind:
        _schedule_reminder(telegram_id, channel, r["code"])
    return r


# ---------------------------------------------------------------- LINKQR nhắc 15 phút
REMIND_AFTER_SEC = 15 * 60
_CODE_TABLE = {"zalo": "zalo_pairing_codes", "whatsapp": "wa_pairing_codes"}


def _ensure_reminders(conn) -> None:
    conn.execute(
        """CREATE TABLE IF NOT EXISTS bridge_link_reminders (
            telegram_id INTEGER NOT NULL,
            channel TEXT NOT NULL,
            code TEXT NOT NULL,
            due_at INTEGER NOT NULL,
            sent_at INTEGER,
            PRIMARY KEY (telegram_id, channel)
        )""")


def _schedule_reminder(telegram_id: int, channel: str, code: str, now: int | None = None) -> None:
    """Một dòng mỗi (môi giới, kênh): mã mới thay hẹn cũ, nên chỉ mã mới nhất được nhắc."""
    now = int(time.time()) if now is None else int(now)
    conn = connect()
    try:
        _ensure_reminders(conn)
        conn.execute("INSERT OR REPLACE INTO bridge_link_reminders (telegram_id, channel, code, due_at, sent_at)"
                     " VALUES (?, ?, ?, ?, NULL)", (int(telegram_id), channel, code, now + REMIND_AFTER_SEC))
        conn.commit()
    finally:
        conn.close()


def _has_table(conn, name: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone())


def due_reminders(now: int | None = None) -> list:
    """Hẹn đã tới giờ, chưa gửi, mà mã vẫn chưa dùng (used = 0: chưa liên kết, chưa bị mã mới thay).
    Hẹn không còn cần nhắc thì đóng luôn (sent_at âm = bỏ, không gửi) để không đọc lại."""
    now = int(time.time()) if now is None else int(now)
    conn = connect()
    try:
        if not _has_table(conn, "bridge_link_reminders"):
            return []
        rows = [dict(r) for r in conn.execute(
            "SELECT telegram_id, channel, code FROM bridge_link_reminders WHERE sent_at IS NULL AND due_at <= ?",
            (now,)).fetchall()]
        out = []
        for r in rows:
            table = _CODE_TABLE.get(r["channel"])
            row = (conn.execute(f"SELECT used FROM {table} WHERE code = ?", (r["code"],)).fetchone()
                   if table and _has_table(conn, table) else None)
            if row is not None and not row["used"] and channel_enabled(r["channel"]):
                out.append(r)
            else:
                conn.execute("UPDATE bridge_link_reminders SET sent_at = ? WHERE telegram_id = ? AND channel = ?"
                             " AND code = ? AND sent_at IS NULL", (-now, r["telegram_id"], r["channel"], r["code"]))
        conn.commit()
        return out
    finally:
        conn.close()


def claim_reminder(telegram_id: int, channel: str, code: str, now: int | None = None) -> bool:
    """Đánh dấu đã nhắc; True chỉ cho lần gọi đầu (hai vòng chạy chồng không nhắc hai lần)."""
    now = int(time.time()) if now is None else int(now)
    conn = connect()
    try:
        _ensure_reminders(conn)
        cur = conn.execute("UPDATE bridge_link_reminders SET sent_at = ? WHERE telegram_id = ? AND channel = ?"
                           " AND code = ? AND sent_at IS NULL", (now, int(telegram_id), channel, code))
        conn.commit()
        return cur.rowcount == 1
    finally:
        conn.close()


def current_code(telegram_id: int, channel: str, now: int | None = None):
    """Mã còn dùng được mới nhất của môi giới cho kênh: {"code", "ttl_min"} hoặc None. Chỉ đọc."""
    now = int(time.time()) if now is None else int(now)
    table = _CODE_TABLE.get(channel)
    if not table:
        return None
    conn = connect()
    try:
        if not _has_table(conn, table):
            return None
        row = conn.execute(f"SELECT code, expires_at FROM {table} WHERE telegram_id = ? AND used = 0"
                           " AND expires_at >= ? ORDER BY created_at DESC LIMIT 1", (int(telegram_id), now)).fetchone()
        return {"code": row["code"], "ttl_min": max(1, (int(row["expires_at"]) - now + 59) // 60)} if row else None
    finally:
        conn.close()


def _rows(channel: str, telegram_id: int):
    """Read-only: never creates the link tables (GET /api/profile and GET /api/bridges must not
    write the DB). The bridges create them on start; until then there is simply no link."""
    if channel == "zalo":
        table, sql = "zalo_links", ("SELECT zalo_id AS ext, zalo_name AS name, linked_at FROM zalo_links"
                                    " WHERE telegram_id = ? ORDER BY linked_at DESC")
    else:
        table, sql = "wa_links", ("SELECT phone AS ext, wa_name AS name, linked_at FROM wa_links"
                                  " WHERE telegram_id = ? ORDER BY linked_at DESC")
    conn = connect()
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                            (table,)).fetchone():
            return []
        return [dict(r) for r in conn.execute(sql, (int(telegram_id),)).fetchall()]
    finally:
        conn.close()


def mask(channel: str, ext: str) -> str:
    """Hide the middle of a phone / Zalo id: '84905222555' -> '+84 90•••555'."""
    s = str(ext or "")
    if channel == "whatsapp":
        if len(s) <= 6:
            return "+" + s[:1] + "•••" if s else ""
        return "+" + s[:2] + " " + s[2:4] + "•••" + s[-3:]
    if len(s) <= 4:
        return "•••" + s[-2:] if s else ""
    return "•••" + s[-4:]


def link_status(telegram_id: int) -> dict:
    """Per channel: enabled + the caller's own links (masked id, name, linked_at)."""
    out = {}
    for ch in CHANNELS:
        links = [{"handle": mask(ch, r["ext"]), "name": r["name"] or "",
                  "linked_at": int(r["linked_at"] or 0)} for r in _rows(ch, telegram_id)]
        out[ch] = {"enabled": channel_enabled(ch), "linked": bool(links), "links": links}
    return out


def unlink(telegram_id: int, channel: str) -> int:
    """Remove every link of `channel` that belongs to telegram_id. Returns how many."""
    if channel not in CHANNELS:
        return 0
    fn = zdb.unlink_zalo if channel == "zalo" else wam.unlink_whatsapp
    return sum(1 for r in _rows(channel, telegram_id) if fn(r["ext"]))
