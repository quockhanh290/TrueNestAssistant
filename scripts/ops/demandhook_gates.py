"""DEMANDHOOK A-5: trial gates A1-A7 per broker, read-only.

Usage: python scripts/ops/demandhook_gates.py --db <path to the staging database>
Opens the database with ``mode=ro`` only.  Prints internal broker ids and numbers, never names or phones.

Gate meaning (docs/research/broker-onboarding-2026-11-29.md, 4A):
  A1  broker row exists (the broker pressed Start); also prints the saved area code
  A2  hours from the broker's created_at to its 5th listing in stock (not draft, not deleted)
  A3  share of saved listings (cfm:save / stray:yes, one per listing; a batch once) whose posting event
      carries a group message id (core.group_intake.is_group_mid)
  A4  share of saved listings with at most 1 question of the bot (cfm:area* taps + typed answers to a bot
      question) since the broker's previous save; edit / add_hl / hl_done do not count
  A5  calendar days (Vietnam time) of the 7 days before ``now`` with at least one new listing (not draft)
  A6  None: asked in words, not in the database
  A7  True when the broker turned the morning digest off (brokers.notify_digest = 0)
"""
import argparse
import datetime as dt
import sqlite3
import sys
from contextlib import closing
from urllib.parse import quote

VN = dt.timezone(dt.timedelta(hours=7))
GROUP_MID_BASE = 2 ** 52          # core.group_intake.GROUP_MID_BASE (real Telegram ids are < 2**31)
QUESTION_PREFIXES = ("cfm:area",)   # only what the bot asks; cfm:edit / add_hl / hl_done are the broker's own choice
SAVE_PREFIX = "cfm:save:"
STRAY_YES_PREFIX = "stray:yes:"
ANSWER_DOORS = ("awaiting", "guided")   # typed text that answers a question of the bot (price, phone...)


def _open_ro(db_path):
    uri = "file:" + quote(str(db_path).replace("\\", "/"), safe="/:") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _epoch(now):
    if now is None:
        return dt.datetime.now(VN).timestamp()
    if now.tzinfo is None:
        now = now.replace(tzinfo=VN)
    return now.timestamp()


def _has(conn, table, column=None):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)]
    return bool(cols) if column is None else column in cols


def _stock_times(conn, uid):
    return [r[0] for r in conn.execute(
        "SELECT created_at FROM tg_listings WHERE broker_id = ? AND status NOT IN ('draft', 'deleted')"
        " ORDER BY created_at", (uid,))]


def _is_group_mid(mid):
    try:
        return int(mid) >= GROUP_MID_BASE
    except (TypeError, ValueError):
        return False


def _saved_listing_id(data):
    """Listing id of a save callback (cfm:save:<id> or stray:yes:<id>), else None."""
    for prefix in (SAVE_PREFIX, STRAY_YES_PREFIX):
        if data.startswith(prefix):
            return data[len(prefix):] or None
    return None


def _callback_listing_id(data):
    """Listing id (last part) of any cfm:<action>:<id> callback, else None."""
    if not data.startswith("cfm:"):
        return None
    parts = data.split(":", 2)
    return parts[2] or None if len(parts) == 3 else None


def _is_bot_question_answer(kind, door, reply_to_is_bot):
    return kind == "text" and (door in ANSWER_DOORS or bool(reply_to_is_bot))


def _saves(rows):
    """[(listing_id, first save time)] in save order; a second tap on the same listing is ignored."""
    seen, out = set(), []
    for row in rows:
        if row["kind"] != "callback":
            continue
        listing_id = _saved_listing_id(row["callback_data"] or "")
        if listing_id and listing_id not in seen:
            seen.add(listing_id)
            out.append((listing_id, row["received_at"], row["id"]))
    return out


def _events(conn, uid):
    cols = ("id", "kind", "received_at", "message_id", "callback_data", "batch_id", "door", "reply_to_is_bot")
    return [dict(zip(cols, r)) for r in conn.execute(
        "SELECT %s FROM intake_events WHERE broker_id = ? ORDER BY received_at, id" % ", ".join(cols), (uid,))]


def _per_listing_windows(rows):
    """[(listing_id, events between the broker's previous save and this save)] per saved listing."""
    saves = _saves(rows)
    out, start = [], -1
    for listing_id, _at, event_id in saves:
        position = next(i for i, row in enumerate(rows) if row["id"] == event_id)
        out.append((listing_id, [row for row in rows[start + 1:position + 1]]))
        start = position
    return out


def _group_share(conn, uid):
    """A3: share of saved listings whose posting came through a group (one count per listing, a batch once)."""
    if not _has(conn, "intake_events"):
        return None
    rows = _events(conn, uid)
    windows = _per_listing_windows(rows)
    if not windows:
        return None
    group_batches = {r["batch_id"] for r in rows
                     if r["batch_id"] and r["kind"] in ("text", "photo") and _is_group_mid(r["message_id"])}
    group = 0
    for _listing_id, events in windows:
        posts = [r for r in events if r["kind"] in ("text", "photo")]
        group += int(any(_is_group_mid(r["message_id"]) or (r["batch_id"] and r["batch_id"] in group_batches)
                         for r in posts))
    return group / len(windows)


def _quiet_save_share(conn, uid):
    """A4: share of saved listings that needed at most 1 question of the bot, counted from the card to the save.

    Questions: cfm:area* taps and typed answers to a bot question (not cfm:edit, add_hl, hl_done).
    """
    if not _has(conn, "intake_events"):
        return None
    rows = _events(conn, uid)
    windows = _per_listing_windows(rows)
    if not windows:
        return None
    quiet = 0
    for listing_id, events in windows:
        asked = 0
        for row in events:
            data = row["callback_data"] or ""
            if row["kind"] == "callback":
                asked += int(data.startswith(QUESTION_PREFIXES) and _callback_listing_id(data) == listing_id)
            elif _is_bot_question_answer(row["kind"], row["door"], row["reply_to_is_bot"]):
                asked += 1
        quiet += int(asked <= 1)
    return quiet / len(windows)


def compute_gates(db_path, now=None):
    """{broker_id: {"A1": ..., ..., "A7": ...}} for every broker row."""
    now_ts = _epoch(now)
    window_start = now_ts - 7 * 86400
    out = {}
    with closing(_open_ro(db_path)) as conn:
        digest_col = _has(conn, "brokers", "notify_digest")
        area_col = _has(conn, "brokers", "area_code")
        rows = conn.execute(
            "SELECT user_id, created_at, %s, %s FROM brokers ORDER BY user_id"
            % ("notify_digest" if digest_col else "1", "area_code" if area_col else "NULL")).fetchall()
        for uid, created_at, digest, area in rows:
            times = _stock_times(conn, uid)
            fifth = (times[4] - created_at) / 3600.0 if len(times) >= 5 and created_at is not None else None
            days = {dt.datetime.fromtimestamp(t, VN).date() for t in times if window_start <= t < now_ts}
            out[uid] = {"A1": True, "A1_area": area or None, "A2": fifth,
                        "A3": _group_share(conn, uid), "A4": _quiet_save_share(conn, uid),
                        "A5": len(days), "A6": None, "A7": digest == 0}
    return out


def _fmt(value):
    if isinstance(value, float):
        return "%.2f" % value
    return "-" if value is None else str(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--db", required=True, help="path to the trial database (opened read-only)")
    args = parser.parse_args(argv)
    gates = compute_gates(args.db)
    print("broker_id  " + "  ".join("A%d" % i for i in range(1, 8)))
    for uid, g in gates.items():
        print("%s  " % uid + "  ".join("A%d=%s" % (i, _fmt(g["A%d" % i])) for i in range(1, 8))
              + ("  area=%s" % g["A1_area"] if g["A1_area"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
