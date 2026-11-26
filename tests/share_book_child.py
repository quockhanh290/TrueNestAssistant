"""Child process for tests/test_share_book_multiproc.py (not collected by pytest: no test_ prefix).

Started only by that test with a temporary SQLite file. Refuses to run on any other database.
Argv: db_path token listing_id preferred_date clock_offset marker_dir index
Prints one JSON line: the result of create_share_booking_with_pending.

Forced interleave: right after open_booking_for has looked, this process drops 'checked_<index>' in
marker_dir and waits up to WAIT seconds for the other process's marker. Two processes that can both
pass the check meet here and both create a booking; under a lock shared by the processes the second
one cannot reach the check while the first holds the lock, so the first waits out WAIT alone.
"""
import json
import os
import sys
import time

WAIT = 3.0


def main():
    db_path, token, lid, day, offset, marker_dir, index = sys.argv[1:8]
    real = os.path.realpath(db_path)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    inside_repo = os.path.normcase(real).startswith(os.path.normcase(os.path.realpath(root)) + os.sep)
    if os.path.basename(real).lower() == "broker_bot.db" or inside_repo or not os.path.exists(real):
        raise SystemExit(f"unsafe database path for the child: {real}")
    os.environ["BOT_DB_PATH"] = real
    sys.path.insert(0, root)
    real_time = time.time
    off = float(offset)
    time.time = lambda: real_time() + off

    import datetime as _dt
    from core import config
    config.DB_PATH = real
    import db
    from db import share as share_db, vntime
    vntime.now = lambda: _dt.datetime.fromtimestamp(time.time(), vntime.VN_TZ)

    look = share_db.open_booking_for

    def open_booking_for(*a, **kw):
        found = look(*a, **kw)
        open(os.path.join(marker_dir, f"checked_{index}"), "w").close()
        other = os.path.join(marker_dir, f"checked_{1 - int(index)}")
        end = real_time() + WAIT
        while real_time() < end and not os.path.exists(other):
            time.sleep(0.02)
        return found
    share_db.open_booking_for = open_booking_for

    go = os.path.join(marker_dir, "go")
    end = real_time() + 30
    while not os.path.exists(go) and real_time() < end:
        time.sleep(0.01)
    page = db.get_share_page(token, bump_view=False)
    out = share_db.create_share_booking_with_pending(
        page, token, "Khach Thu", "0938471256", listing_id=lid, preferred_date=day,
        preferred_band="morning", contact_channel="zalo")
    print(json.dumps({"ok": bool(out.get("ok")), "duplicate": bool(out.get("duplicate")),
                      "kind": (out.get("pending") or {}).get("kind")}))


if __name__ == "__main__":
    main()
