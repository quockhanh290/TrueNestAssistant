"""SEC3b: one photo counter per broker per Vietnam day, shared by the bot and the mini app.

Spec: tests/acceptance/sec3b/spec.md section 2.  ``take`` is one SQLite transaction.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import datetime as dt
import time

import config

_VN = dt.timezone(dt.timedelta(hours=7))


def _now():
    return time.time()


def _day():
    return dt.datetime.fromtimestamp(_now(), tz=_VN).date().isoformat()


def _db():
    from db.core import connect
    return connect()


def _migrate(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS photo_daily ("
                 "broker_id INTEGER NOT NULL, vn_day TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0, "
                 "notified INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (broker_id, vn_day))")


def cap():
    from db import settings
    return int(settings.get("PHOTO_DAILY_CAP"))


def exempt(broker_id):
    from db import gate
    admin = getattr(config, "ADMIN_TELEGRAM_ID", 0)
    return gate.is_unlimited(broker_id) or (bool(admin) and broker_id == admin)


def take(broker_id, source="bot"):
    """Count one photo. True = counted (or exempt); False = the day's cap is reached (nothing counted)."""
    if exempt(broker_id):
        return True
    limit = cap()
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        _migrate(conn)
        day = _day()
        row = conn.execute("SELECT used FROM photo_daily WHERE broker_id=? AND vn_day=?",
                           (broker_id, day)).fetchone()
        used = row["used"] if row else 0
        if used >= limit:
            conn.commit()
            return False
        if row:
            conn.execute("UPDATE photo_daily SET used=used+1 WHERE broker_id=? AND vn_day=?", (broker_id, day))
        else:
            conn.execute("INSERT INTO photo_daily (broker_id, vn_day, used) VALUES (?,?,1)", (broker_id, day))
        conn.commit()
        return True
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        conn.close()


def used_today(broker_id):
    conn = _db()
    try:
        _migrate(conn)
        row = conn.execute("SELECT used FROM photo_daily WHERE broker_id=? AND vn_day=?",
                           (broker_id, _day())).fetchone()
        return row["used"] if row else 0
    finally:
        conn.close()


def notice_due(broker_id):
    """True once per broker per Vietnam day (the 'limit reached' notice)."""
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        _migrate(conn)
        day = _day()
        conn.execute("INSERT OR IGNORE INTO photo_daily (broker_id, vn_day, used) VALUES (?,?,0)",
                     (broker_id, day))
        cur = conn.execute("UPDATE photo_daily SET notified=1 WHERE broker_id=? AND vn_day=? AND notified=0",
                           (broker_id, day))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


NOTICE = {
    "en": ("Today's photo limit ({cap} photos) is reached. Photos sent from now on are not saved; "
           "please send them again tomorrow."),
    "vi": "Hôm nay đã đủ {cap} ảnh, ảnh gửi thêm em chưa lưu được. Mai gửi lại giúp em nhé.",
    "ru": ("Дневной лимит фото ({cap} шт.) достигнут. Фото, отправленные сейчас, не сохраняются; "
           "пожалуйста, отправьте их снова завтра."),
    "zh": "今天的照片上限（{cap} 张）已满。之后发送的照片不会保存，请明天再发送。",
    "ko": "오늘의 사진 한도({cap}장)에 도달했어요. 이후에 보낸 사진은 저장되지 않으니 내일 다시 보내 주세요.",
}


def notice_text(lang):
    return (NOTICE.get(lang) or NOTICE["vi"]).format(cap=cap())
