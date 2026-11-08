"""Domain rules for the broker's daily reminder budget and item mentions."""
from contextlib import closing

from .core import connect
from . import vntime, settings

COUNTED_KINDS = ("morning_brief", "digest_midday", "digest_evening")
DAILY_CAP = 3


def _window(now):
    return now.astimezone(vntime.VN_TZ).date().isoformat()


def counted_today(broker_id, now, path=None):
    with closing(connect(path)) as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? "
            "AND status = 'sent' AND window_key = ? AND kind IN (?, ?, ?)",
            (broker_id, _window(now), *COUNTED_KINDS),
        ).fetchone()[0]


def may_send(broker_id, kind, now, path=None):
    return kind not in ("digest_midday", "digest_evening") or counted_today(
        broker_id, now, path) < settings.get("REMIND_DAILY_CAP", path)


def mention_count(broker_id, key, now=None, path=None):
    sql = ("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? "
           "AND kind = 'digest_item' AND ref_id = ? AND status IN ('sent', 'mentioned')")
    values = [broker_id, str(key)]
    if now is not None:
        sql += " AND window_key = ?"
        values.append(_window(now))
    with closing(connect(path)) as conn:
        return conn.execute(sql, values).fetchone()[0]


def record_mentions(broker_id, keys, now, path=None):
    window = _window(now)
    ts = vntime.to_ts(now)
    with closing(connect(path)) as conn:
        for key in dict.fromkeys(str(key) for key in keys if key is not None):
            conn.execute(
                "INSERT OR IGNORE INTO reminder_log "
                "(kind, ref_id, window_key, broker_id, status, attempts, created_at, sent_at) "
                "VALUES ('digest_item', ?, ?, ?, 'mentioned', 1, ?, ?)",
                (key, window, broker_id, ts, ts),
            )
        conn.commit()
