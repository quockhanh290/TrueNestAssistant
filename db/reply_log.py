"""Privacy-safe audit log for broker replies to open summary cards."""

from contextlib import closing
import json
import re
import time

from .core import connect


_PHONE = re.compile(r"(?<!\d)\+?\d(?:[ .-]?\d){8,}(?!\d)")


def mask_phones(text):
    """Mask phone-shaped runs of at least nine digits, preserving other numbers."""
    value = str(text or "")

    def replace(match):
        digits = re.sub(r"\D", "", match.group(0))
        return "[đã ẩn SĐT]" if len(digits) >= 9 else match.group(0)

    return _PHONE.sub(replace, value)


def _migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS card_reply_log ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL, "
        "listing_id TEXT NOT NULL, awaiting_field TEXT, text_masked TEXT NOT NULL, "
        "intent TEXT, fields TEXT NOT NULL DEFAULT '{}', button TEXT, "
        "created_at REAL NOT NULL)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_card_reply_log_broker_created "
        "ON card_reply_log(broker_id, created_at)"
    )


def record_reply(broker_id, listing_id, text, *, awaiting_field=None,
                 intent=None, fields=None, now=None):
    """Record one masked card reply and return its row id."""
    stamp = time.time() if now is None else now
    safe_text = mask_phones(text)
    def safe_value(value):
        if isinstance(value, dict):
            return {key: ("[đã ẩn SĐT]" if key == "primary_phone"
                          else safe_value(item))
                    for key, item in value.items()}
        if isinstance(value, list):
            return [safe_value(item) for item in value]
        return mask_phones(value) if isinstance(value, str) else value

    safe_fields = json.dumps(safe_value(fields or {}),
                             ensure_ascii=False, sort_keys=True)
    with closing(connect()) as conn:
        _migrate(conn)
        cur = conn.execute(
            "INSERT INTO card_reply_log "
            "(broker_id, listing_id, awaiting_field, text_masked, intent, fields, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (broker_id, listing_id, awaiting_field, safe_text, intent,
             safe_fields, stamp))
        conn.commit()
        return cur.lastrowid


def attach_button(broker_id, listing_id, button, now=None):
    """Attach a button to the newest matching reply that has none."""
    with closing(connect()) as conn:
        _migrate(conn)
        row = conn.execute(
            "SELECT id FROM card_reply_log WHERE broker_id=? AND listing_id=? "
            "AND button IS NULL ORDER BY created_at DESC, id DESC LIMIT 1",
            (broker_id, listing_id)).fetchone()
        if not row:
            return False
        conn.execute("UPDATE card_reply_log SET button=? WHERE id=?",
                     (str(button), row["id"]))
        conn.commit()
        return True


def list_replies(broker_id):
    """Return decoded reply rows oldest first for one broker."""
    with closing(connect()) as conn:
        _migrate(conn)
        rows = conn.execute(
            "SELECT broker_id, listing_id, awaiting_field, text_masked, intent, "
            "fields, button, created_at FROM card_reply_log WHERE broker_id=? "
            "ORDER BY created_at, id", (broker_id,)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["fields"] = json.loads(item.get("fields") or "{}")
        except (TypeError, ValueError):
            item["fields"] = {}
        result.append(item)
    return result


def purge_old(days=180, now=None):
    """Delete replies older than the retention window."""
    stamp = time.time() if now is None else now
    with closing(connect()) as conn:
        _migrate(conn)
        cur = conn.execute("DELETE FROM card_reply_log WHERE created_at < ?",
                           (stamp - float(days) * 86400,))
        conn.commit()
        return cur.rowcount
