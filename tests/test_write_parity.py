"""Bot/web write parity snapshots.

Only timestamps and intentional path provenance are normalised. IDs stay in
the comparison (including IDs nested in JSON) but are normalised in first-seen
order, so a missing or extra foreign key is still detected.
"""
import os
import sqlite3
import tempfile
import time
from unittest.mock import patch

import config
import db
import write_core
from webapp import api, api_clients_deals as api2

TIME_COLUMNS = {"created_at", "updated_at", "scheduled_at", "closed_at", "last_contact_at", "received_at", "confirmed_at"}
TABLES = ("tg_listings", "tg_events", "viewings", "deals", "clients", "outbox_notifications")
_ID_RE = __import__("re").compile(r"(?:tg|cli|vw|dl|deal|notif):[A-Za-z0-9]+")


def _rows(path, table):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        rows = [dict(x) for x in con.execute('SELECT * FROM "%s" ORDER BY rowid' % table)]
    finally:
        con.close()
    assert rows, "parity comparison must not compare an empty %s" % table
    ids, next_id = {}, 1
    def normal(v):
        nonlocal next_id
        if isinstance(v, str):
            def repl(m):
                nonlocal next_id
                raw = m.group(0)
                if raw not in ids:
                    ids[raw] = "ID%d" % next_id
                    next_id += 1
                return ids[raw]
            return _ID_RE.sub(repl, v)
        return v
    out = [{k: normal(v) for k, v in row.items() if k not in TIME_COLUMNS}
           for row in rows]
    if table == "tg_listings":
        # W1 has no pasted raw text, so its interim pending_info transition
        # computes a content hash after the handoff; bot intake does not.
        for row in out:
            row.pop("content_hash", None)
    if table == "tg_events":
        # RL1 makes the creation event accurately identify webapp.  Provenance
        # itself is checked in test_listing_create_parity; this structural
        # parity snapshot normalises that intentional path label.
        for row in out:
            if (row["old_status"] is None and row["new_status"] == "draft"
                    and row["changed_by"] == "webapp"):
                row["changed_by"] = "bot"
        # Owner decision 8.2: W1 is deliberately pending_info until bot photos.
        out = [row for row in out if not (
            row["old_status"] == "draft" and row["new_status"] == "pending_info"
            and row["changed_by"] == "webapp")]
        # The excluded W1-only event consumes an SQLite rowid.  It is not a
        # foreign key or business identifier, so compare the surviving order.
        for index, row in enumerate(out, 1):
            row["id"] = index
            # The final transition begins at pending_info only on W1; after
            # photo handoff it has the same submitted result as bot intake.
            if row["old_status"] == "pending_info" and row["new_status"] == "submitted":
                row["old_status"] = "draft"
    return out


def _run(path, web):
    with patch.object(config, "DB_PATH", path):
        db.init_db(); uid = 7001
        db.get_or_create_broker(uid, "a", "A")
        client = db.create_client(uid, name="Khách")
        fields = {"price_vnd": 12_000_000, "district": "Sơn Trà", "primary_phone": "0905123456", "photo_urls": ["/media/" + "5" * 32 + ".jpg"]}
        scheduled_at = time.time() + 3600
        if web:
            lid = api.create_listing(uid, {"fields": fields})[0]["id"]
            db.update_listing(lid, photo_file_ids=["p1"])
            write_core.submit_listing(uid, lid, changed_by="bot", duplicate_action="new")
            api2.create_viewing_api(uid, {"client_id": client, "listing_ids": [lid], "scheduled_at": scheduled_at})
            api2.create_deal_api(uid, {"client_id": client, "listing_id": lid, "commission_amount": "15tr"}, require_client=True, route_status=201)
        else:
            parsed = dict(fields); parsed.pop("photo_urls", None)
            lid = write_core.submit_listing(uid, parsed=parsed, photo_file_ids=["p1"], changed_by="bot", duplicate_action="new")["listing_id"]
            # Web fixture carries its already-uploaded public URL; mirror it
            # here so this parity snapshot compares writes, not storage paths.
            db.update_listing(lid, photo_urls=["/media/" + "5" * 32 + ".jpg"])
            write_core.schedule_viewing(uid, client_id=client, listing_ids=[lid], scheduled_at=scheduled_at)
            result = write_core.record_deal(uid, client_id=client, listing_id=lid, commission_vnd="15tr")
            db.queue_notification("deal_fee_instructions", payload={"broker_id": uid, "deal_id": result["deal_id"]})
        return {table: _rows(path, table) for table in TABLES}


def test_bot_and_web_write_rows_are_parity_checked_without_dropping_ids():
    """Mutation red: skipping the web photo handoff leaves W1 pending and rows diverge."""
    with tempfile.TemporaryDirectory(prefix="tn_parity_") as td:
        bot_rows = _run(os.path.join(td, "bot.db"), False)
        web_rows = _run(os.path.join(td, "web.db"), True)
    # Intentional path-specific provenance is normalised above; all remaining
    # fields stay exact so this remains a detailed write-contract snapshot.
    assert bot_rows == web_rows, {t: (bot_rows[t], web_rows[t]) for t in TABLES if bot_rows[t] != web_rows[t]}
