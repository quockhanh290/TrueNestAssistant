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
from urllib.parse import quote

from . import whatsapp as wam
from . import zalo as zdb
from .core import connect

CHANNELS = ("zalo", "whatsapp")


def wa_enabled() -> bool:
    """True when this bot shares its DB with a WhatsApp bridge: the bridge's
    non-secret WA_PHONE_NUMBER_ID is in the bot's environment (WATEST 27/11).
    Without it a code could never be redeemed, so none is handed out."""
    return bool(os.environ.get("WA_PHONE_NUMBER_ID", "").strip())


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


def channel_enabled(channel: str) -> bool:
    return channel == "zalo" or (channel == "whatsapp" and wa_enabled())


def issue_code(telegram_id: int, channel: str) -> dict:
    """{"ok": True, "code", "ttl_min"} or {"ok": False, "error": "bad_channel"|"not_enabled"}."""
    if channel not in CHANNELS:
        return {"ok": False, "error": "bad_channel"}
    if not channel_enabled(channel):
        return {"ok": False, "error": "not_enabled"}
    if channel == "zalo":
        return {"ok": True, "code": zdb.create_pairing_code(telegram_id),
                "ttl_min": zdb.PAIRING_TTL_SEC // 60}
    return {"ok": True, "code": wam.create_wa_pairing_code(telegram_id),
            "ttl_min": wam.WA_PAIRING_TTL_SEC // 60}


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
