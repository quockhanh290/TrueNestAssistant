#!/usr/bin/env python3
"""Vô hiệu hoá hàng chờ cũ và sửa tham chiếu ảnh trên bản sao DB khi promote."""

import argparse
import json
import sqlite3
import time


DELETE_TABLES = ("bot_user_state", "rate_hits", "broker_bot_blocked")
HIDDEN_LISTING_STATUS = "expired"


def _tables(conn):
    return {row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}


def _columns(conn, table):
    return {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}


def _json_list(value):
    try:
        value = json.loads(value or "[]") if isinstance(value, str) else value
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _photo_rows(conn, tables):
    """Yield tables/rows which use the canonical or legacy listing-photo columns."""
    for table in sorted(tables):
        columns = _columns(conn, table)
        if not ({"photos", "photo_file_ids", "photo_urls"} & columns):
            continue
        selected = [name for name in ("photos", "photo_file_ids", "photo_urls") if name in columns]
        sql = ",".join(f'"{name}"' for name in selected)
        for row in conn.execute(f'SELECT rowid,{sql} FROM "{table}"').fetchall():
            yield table, columns, selected, row


def _fix_photos(conn, tables):
    cleared = 0
    only_file_id = 0
    only_listings = set()
    for table, columns, selected, row in _photo_rows(conn, tables):
        values = dict(zip(selected, row[1:]))
        entries = _json_list(values.get("photos"))
        file_ids = _json_list(values.get("photo_file_ids"))
        urls = _json_list(values.get("photo_urls"))
        changed_photos = False
        removed_ids = set()
        usable_entries = [entry for entry in entries if isinstance(entry, dict)]

        for entry in usable_entries:
            file_id = entry.get("telegram_file_id")
            if entry.get("web_url") and file_id:
                removed_ids.add(file_id)
                entry.pop("telegram_file_id", None)
                cleared += 1
                changed_photos = True
            elif file_id and not entry.get("web_url"):
                only_file_id += 1

        changed_file_ids = False
        if file_ids:
            if usable_entries:
                new_file_ids = [item for item in file_ids if item not in removed_ids]
            else:
                # Legacy arrays are paired by index, exactly as media.listing_photos reads them.
                new_file_ids = []
                for index, file_id in enumerate(file_ids):
                    if index < len(urls) and urls[index]:
                        cleared += 1
                    else:
                        new_file_ids.append(file_id)
                        if file_id:
                            only_file_id += 1
            changed_file_ids = new_file_ids != file_ids
            file_ids = new_file_ids

        if only_file_id:
            identity = None
            for name in ("id", "listing_id"):
                if name in columns:
                    identity = conn.execute(
                        f'SELECT "{name}" FROM "{table}" WHERE rowid=?', (row[0],)
                    ).fetchone()[0]
                    break
            # Only listing IDs are useful in the operator report.
            if identity is not None:
                row_has_only = any(
                    isinstance(entry, dict) and entry.get("telegram_file_id") and not entry.get("web_url")
                    for entry in usable_entries
                ) or (not usable_entries and any(file_ids))
                if row_has_only:
                    only_listings.add(str(identity))

        updates = []
        params = []
        if changed_photos:
            updates.append('"photos"=?')
            params.append(json.dumps(entries, ensure_ascii=False, separators=(",", ":")))
        if changed_file_ids and "photo_file_ids" in columns:
            updates.append('"photo_file_ids"=?')
            params.append(json.dumps(file_ids, ensure_ascii=False, separators=(",", ":")))
        if updates:
            params.append(row[0])
            conn.execute(f'UPDATE "{table}" SET {",".join(updates)} WHERE rowid=?', params)
    return cleared, only_file_id, sorted(only_listings)


def _update(conn, tables, table, sql, params=()):
    if table not in tables:
        return 0
    return conn.execute(sql, params).rowcount


def _unique_broker_ids(broker_ids):
    return list(dict.fromkeys(int(broker_id) for broker_id in (broker_ids or ())))


def _hide_broker_listings(conn, tables, broker_ids, copied_at):
    hidden = {broker_id: 0 for broker_id in _unique_broker_ids(broker_ids)}
    if "tg_listings" not in tables:
        return hidden
    columns = _columns(conn, "tg_listings")
    timestamp = ",updated_at=?" if "updated_at" in columns else ""
    # The listing_changes_upd trigger logs every status change; this is a bulk edit of a COPY, so the rows it adds
    # are removed again (promote_staging_db.sh requires every table to keep its row count).
    history = "listing_changes" in tables
    history_top = (conn.execute("SELECT COALESCE(MAX(id), 0) FROM listing_changes").fetchone()[0]
                   if history else 0)
    for broker_id in hidden:
        params = ([HIDDEN_LISTING_STATUS, copied_at, broker_id]
                  if timestamp else [HIDDEN_LISTING_STATUS, broker_id])
        hidden[broker_id] = conn.execute(
            f"UPDATE tg_listings SET status=?{timestamp}"
            " WHERE broker_id=? AND status='submitted'",
            params,
        ).rowcount
    if history:
        conn.execute("DELETE FROM listing_changes WHERE id>?", (history_top,))
    return hidden


def fixup(db_path, now=None, hide_brokers=()):
    """Sửa tại chỗ duy nhất DB ``db_path`` và trả báo cáo; ``now`` là epoch giây."""
    copied_at = float(time.time() if now is None else now)
    report = {
        "photo_file_id_cleared": 0,
        "photo_only_file_id": 0,
        "photo_only_file_id_listings": [],
        "outbox_marked_sent": 0,
        "renter_message_queue_marked_sent": 0,
        "send_queue_failed": 0,
        "pending_asks_closed": 0,
        "bridge_relay_out_closed": 0,
        "hidden_broker_listings": {},
        "deleted": {name: 0 for name in (*DELETE_TABLES, "photo_upload_retries")},
    }
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("BEGIN IMMEDIATE")
        tables = _tables(conn)
        report["hidden_broker_listings"] = _hide_broker_listings(
            conn, tables, hide_brokers, copied_at)
        (report["photo_file_id_cleared"], report["photo_only_file_id"],
         report["photo_only_file_id_listings"]) = _fix_photos(conn, tables)

        report["outbox_marked_sent"] = _update(
            conn, tables, "outbox_notifications",
            "UPDATE outbox_notifications SET sent_at=? WHERE sent_at IS NULL", (copied_at,))
        # Bot khách polls this table on startup. Keep renter_notice_log as its dedupe ledger.
        report["renter_message_queue_marked_sent"] = _update(
            conn, tables, "renter_message_queue",
            "UPDATE renter_message_queue SET sent_at=? WHERE sent_at IS NULL", (copied_at,))
        report["send_queue_failed"] = _update(
            conn, tables, "send_queue",
            "UPDATE send_queue SET status='failed' WHERE status='queued'")

        if "pending_asks" in tables:
            columns = _columns(conn, "pending_asks")
            if "closed_at" in columns:
                assignment = "closed_at=?"
                params = [copied_at]
                if "skip_how" in columns:
                    assignment += ",skip_how='auto_timeout'"
                report["pending_asks_closed"] = conn.execute(
                    f"UPDATE pending_asks SET {assignment} WHERE closed_at IS NULL", params
                ).rowcount
            elif "status" in columns:
                report["pending_asks_closed"] = conn.execute(
                    "UPDATE pending_asks SET status='closed' WHERE status='open'"
                ).rowcount

        if "bridge_relay_out" in tables:
            columns = _columns(conn, "bridge_relay_out")
            sent_open = "sent_at IS NULL" + (" AND failed_at IS NULL" if "failed_at" in columns else "")
            question_open = ("answered_at IS NULL AND COALESCE(options_json,'') NOT IN ('','[]')"
                             if {"answered_at", "options_json"} <= columns else "0")
            set_parts = [f"sent_at=CASE WHEN {sent_open} THEN ? ELSE sent_at END"]
            params = [copied_at]
            if "answered_at" in columns:
                set_parts.append(f"answered_at=CASE WHEN {question_open} THEN ? ELSE answered_at END")
                params.append(copied_at)
            report["bridge_relay_out_closed"] = conn.execute(
                f"UPDATE bridge_relay_out SET {','.join(set_parts)} WHERE ({sent_open}) OR ({question_open})",
                params,
            ).rowcount

        for table in DELETE_TABLES:
            report["deleted"][table] = _update(conn, tables, table, f'DELETE FROM "{table}"')
        report["deleted"]["photo_upload_retries"] = _update(
            conn, tables, "photo_upload_retries",
            "DELETE FROM photo_upload_retries WHERE reason='fetch'")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return report


def _positive_broker_id(value):
    try:
        broker_id = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("BROKER_ID phải là số nguyên dương") from exc
    if broker_id <= 0:
        raise argparse.ArgumentTypeError("BROKER_ID phải là số nguyên dương")
    return broker_id


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="đường dẫn bản sao broker_bot.db")
    parser.add_argument("--hide-broker", action="append", default=[], type=_positive_broker_id,
                        metavar="BROKER_ID", help="ẩn các căn đang đăng của môi giới này (có thể lặp lại)")
    args = parser.parse_args(argv)
    report = fixup(args.db, hide_brokers=args.hide_broker)
    print("Đã sửa bản sao DB.")
    print(f"Ảnh đã bỏ file_id cũ: {report['photo_file_id_cleared']}")
    print(f"Ảnh chỉ có file_id (giữ nguyên): {report['photo_only_file_id']}")
    if report["photo_only_file_id_listings"]:
        print("Căn có ảnh chỉ file_id: " + ", ".join(report["photo_only_file_id_listings"]))
    print(f"Outbox môi giới đã chặn: {report['outbox_marked_sent']}")
    print(f"Outbox khách đã chặn: {report['renter_message_queue_marked_sent']}")
    print(f"Send queue chuyển failed (promoted): {report['send_queue_failed']}")
    for broker_id, count in report["hidden_broker_listings"].items():
        print(f"Môi giới {broker_id}: đã ẩn {count} căn đang đăng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
