"""BOOKALL 08/12: per-home state inside one viewing (viewing_listings) and the broker-side lateness clock.

One viewing (buổi xem) may hold up to VIEWING_MAX_LISTINGS homes.  Each home has its own answer:
pending (the broker has not asked the owner yet), ok (owner agrees, home is part of the visit) or no.
viewings.listing_ids stays the ordered list of homes still in the visit (pending + ok); homes the broker
turned down keep their row here (state no) but leave nothing else behind.

Lateness (Khanh 08/12): a broker is "late" on a viewing when he confirmed it more than 2 AWAKE hours after
the guest booked; hours inside the broker night window (settings BROKER_QUIET_START..END, 23:00-06:00) do not
count.  viewings.confirmed_at holds the first confirmation."""
import datetime as _dt
import json
from contextlib import closing

from .core import _now, connect
from . import vntime

LATE_AFTER_SECONDS = 2 * 3600
LATE_RED_RATE = 0.30
STATES = ("pending", "ok", "no")


# ------------------------------------------------------------------ schema

def migrate(conn):
    """viewing_listings table, viewings.confirmed_at, and the one-time fill for old rows (idempotent)."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS viewing_listings ("
        " viewing_id TEXT NOT NULL,"
        " listing_id TEXT NOT NULL,"
        " state TEXT NOT NULL DEFAULT 'pending',"
        " state_at DOUBLE,"
        " source_booking_id TEXT,"
        " PRIMARY KEY (viewing_id, listing_id))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_viewing_listings_listing ON viewing_listings(listing_id)")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(viewings)")}
    if "confirmed_at" not in cols:
        conn.execute("ALTER TABLE viewings ADD COLUMN confirmed_at DOUBLE")
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    # old viewings: one row per home, state follows the visit (pending -> pending, open/finished -> ok, else no)
    todo = conn.execute(
        "SELECT id, status, listing_ids, listing_id, created_at, updated_at FROM viewings v"
        " WHERE NOT EXISTS (SELECT 1 FROM viewing_listings x WHERE x.viewing_id = v.id)").fetchall()
    for row in todo:
        try:
            ids = json.loads(row["listing_ids"] or "[]")
        except (TypeError, ValueError):
            ids = []
        if not ids and row["listing_id"]:
            ids = [row["listing_id"]]
        state = state_for_status(row["status"])
        for lid in dict.fromkeys(str(x) for x in ids if x):
            conn.execute(
                "INSERT OR IGNORE INTO viewing_listings (viewing_id, listing_id, state, state_at)"
                " VALUES (?,?,?,?)", (row["id"], lid, state, row["updated_at"] or row["created_at"]))
    if "share_bookings" in tables:
        bcols = {r[1] for r in conn.execute("PRAGMA table_info(share_bookings)")}
        if "confirmed_at" in bcols and "viewing_id" in bcols:
            conn.execute(
                "UPDATE viewings SET confirmed_at = (SELECT MIN(b.confirmed_at) FROM share_bookings b"
                " WHERE b.viewing_id = viewings.id AND b.confirmed_at IS NOT NULL)"
                " WHERE confirmed_at IS NULL AND status IN ('scheduled','done')"
                " AND EXISTS (SELECT 1 FROM share_bookings b WHERE b.viewing_id = viewings.id"
                " AND b.confirmed_at IS NOT NULL)")
            conn.execute(
                "UPDATE viewing_listings SET source_booking_id = (SELECT b.id FROM share_bookings b"
                " WHERE b.viewing_id = viewing_listings.viewing_id AND b.listing_id = viewing_listings.listing_id"
                " ORDER BY b.created_at LIMIT 1) WHERE source_booking_id IS NULL")


def state_for_status(status):
    if status == "pending":
        return "pending"
    if status in ("scheduled", "done"):
        return "ok"
    return "no"


# ------------------------------------------------------------------ reads

def rows(viewing_id, path=None):
    """Homes of one viewing in the order they were added: [{listing_id, state, state_at, source_booking_id}]."""
    if not viewing_id:
        return []
    with closing(connect(path)) as conn:
        try:
            got = conn.execute(
                "SELECT listing_id, state, state_at, source_booking_id FROM viewing_listings"
                " WHERE viewing_id=? ORDER BY rowid", (viewing_id,)).fetchall()
        except Exception:
            return []
    return [dict(r) for r in got]


def states_map(viewing_id, path=None):
    return {r["listing_id"]: r["state"] for r in rows(viewing_id, path=path)}


def live_count(viewing_id, path=None):
    """Homes still in the visit (pending or ok)."""
    return sum(1 for r in rows(viewing_id, path=path) if r["state"] != "no")


# ------------------------------------------------------------------ writes

def insert_rows(conn, viewing_id, listing_ids, state, now=None, source_booking_id=None):
    now = _now() if now is None else now
    for lid in dict.fromkeys(str(x) for x in (listing_ids or []) if x):
        conn.execute(
            "INSERT OR IGNORE INTO viewing_listings (viewing_id, listing_id, state, state_at, source_booking_id)"
            " VALUES (?,?,?,?,?)", (viewing_id, lid, state, now, source_booking_id))


def _json_ids(conn, viewing_id):
    row = conn.execute("SELECT listing_ids, listing_id FROM viewings WHERE id=?", (viewing_id,)).fetchone()
    if not row:
        return None
    try:
        ids = json.loads(row["listing_ids"] or "[]")
    except (TypeError, ValueError):
        ids = []
    if not ids and row["listing_id"]:
        ids = [row["listing_id"]]
    return ids


def sync_listing_ids(viewing_id, listing_ids, status, path=None):
    """update_viewing(listing_ids=...) keeps this table in step: new homes join with the visit's own state,
    homes that left the list lose their row."""
    want = list(dict.fromkeys(str(x) for x in (listing_ids or []) if x))
    with closing(connect(path)) as conn:
        try:
            have = {r["listing_id"] for r in conn.execute(
                "SELECT listing_id FROM viewing_listings WHERE viewing_id=?", (viewing_id,))}
        except Exception:
            return
        add = [x for x in want if x not in have]
        drop = [x for x in have if x not in want]
        insert_rows(conn, viewing_id, add, state_for_status(status))
        for lid in drop:
            conn.execute("DELETE FROM viewing_listings WHERE viewing_id=? AND listing_id=?", (viewing_id, lid))
        conn.commit()


def add_listings(conn, viewing_id, listing_ids, booking_ids=None, max_listings=None, now=None):
    """Join homes to an open viewing (state pending) inside the caller's transaction.  Returns the list of
    homes really added; None when the visit would pass max_listings."""
    from listings import write_core
    cap = write_core.VIEWING_MAX_LISTINGS if max_listings is None else max_listings
    now = _now() if now is None else now
    current = _json_ids(conn, viewing_id)
    if current is None:
        return None
    new = [x for x in dict.fromkeys(listing_ids) if x not in current]
    if len(current) + len(new) > cap:
        return None
    for lid in new:
        bid = (booking_ids or {}).get(lid)
        conn.execute(       # a home the broker once turned down comes back as a fresh question
            "INSERT INTO viewing_listings (viewing_id, listing_id, state, state_at, source_booking_id)"
            " VALUES (?,?, 'pending', ?, ?)"
            " ON CONFLICT(viewing_id, listing_id) DO UPDATE SET state='pending', state_at=excluded.state_at,"
            " source_booking_id=excluded.source_booking_id", (viewing_id, lid, now, bid))
    if new:
        conn.execute("UPDATE viewings SET listing_ids=?, updated_at=? WHERE id=?",
                     (json.dumps(current + new, ensure_ascii=False), now, viewing_id))
    return new


def set_state(viewing_id, listing_id, state, now=None, path=None):
    if state not in STATES:
        raise ValueError("bad state")
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE viewing_listings SET state=?, state_at=? WHERE viewing_id=? AND listing_id=?",
            (state, now, viewing_id, listing_id))
        conn.commit()
        return cur.rowcount > 0


def apply_choice(viewing_id, ok_ids, now=None, path=None):
    """Confirm sheet: homes in ok_ids become ok, every other live home becomes no (and leaves listing_ids).
    ok_ids None -> every live home is ok.  Returns the ok ids in order."""
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = _json_ids(conn, viewing_id) or []
        keep = [x for x in current if ok_ids is None or x in set(ok_ids)]
        for lid in current:
            conn.execute(
                "UPDATE viewing_listings SET state=?, state_at=? WHERE viewing_id=? AND listing_id=?",
                ("ok" if lid in keep else "no", now, viewing_id, lid))
        conn.execute("UPDATE viewings SET listing_ids=?, updated_at=? WHERE id=?",
                     (json.dumps(keep, ensure_ascii=False), now, viewing_id))
        conn.commit()
    return keep


def drop_listing(viewing_id, listing_id, state="no", now=None, path=None):
    """One home leaves the visit (guest dropped it, or the broker said it cannot be seen): state is kept for
    the record and listing_ids loses it.  state "gone" deletes the row.  Returns how many live homes remain."""
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = _json_ids(conn, viewing_id) or []
        left = [x for x in current if x != listing_id]
        if state == "gone":
            conn.execute("DELETE FROM viewing_listings WHERE viewing_id=? AND listing_id=?",
                         (viewing_id, listing_id))
        else:
            conn.execute("UPDATE viewing_listings SET state=?, state_at=? WHERE viewing_id=? AND listing_id=?",
                         (state, now, viewing_id, listing_id))
        conn.execute("UPDATE viewings SET listing_ids=?, updated_at=? WHERE id=?",
                     (json.dumps(left, ensure_ascii=False), now, viewing_id))
        conn.commit()
    return len(left)


def close_pending(viewing_id, now=None, path=None):
    """The whole visit is cancelled: homes still waiting for an answer become no."""
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        try:
            conn.execute("UPDATE viewing_listings SET state='no', state_at=? WHERE viewing_id=? AND state='pending'",
                         (now, viewing_id))
            conn.commit()
        except Exception:
            pass


def mark_confirmed(viewing_id, now=None, path=None):
    """First broker confirmation of this visit; later ones keep the first time."""
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute("UPDATE viewings SET confirmed_at=? WHERE id=? AND confirmed_at IS NULL",
                           (now, viewing_id))
        conn.commit()
        return cur.rowcount > 0


# ------------------------------------------------------------------ awake clock

def _quiet_minutes():
    from . import settings
    def mins(text):
        h, m = str(text).split(":")
        return int(h) * 60 + int(m)
    try:
        return mins(settings.get("BROKER_QUIET_START")), mins(settings.get("BROKER_QUIET_END"))
    except Exception:
        return 22 * 60, 7 * 60


def _quiet_bounds(day, start, end):
    base = _dt.datetime.combine(day, _dt.time(0), tzinfo=vntime.VN_TZ)
    s = base + _dt.timedelta(minutes=start)
    e = base + _dt.timedelta(minutes=end) + (_dt.timedelta(days=1) if end <= start else _dt.timedelta())
    return s, e


def awake_deadline(t0, seconds=LATE_AFTER_SECONDS):
    """Epoch when `seconds` of broker AWAKE time have passed since t0 (night window skipped)."""
    start, end = _quiet_minutes()
    if start == end:
        return float(t0) + seconds
    cur = _dt.datetime.fromtimestamp(float(t0), vntime.VN_TZ)
    remaining = float(seconds)
    for _ in range(400):
        spans = [_quiet_bounds(cur.date() + _dt.timedelta(days=d), start, end) for d in (-1, 0, 1)]
        inside = [q for q in spans if q[0] <= cur < q[1]]
        if inside:
            cur = inside[0][1]
            continue
        nxt = min(q[0] for q in spans if q[0] > cur)
        avail = (nxt - cur).total_seconds()
        if remaining <= avail:
            return (cur + _dt.timedelta(seconds=remaining)).timestamp()
        remaining -= avail
        cur = nxt
    return float(t0) + seconds


def awake_seconds(t0, t1):
    """Broker awake seconds between t0 and t1."""
    t0, t1 = float(t0), float(t1)
    if t1 <= t0:
        return 0.0
    start, end = _quiet_minutes()
    if start == end:
        return t1 - t0
    quiet = 0.0
    first = _dt.datetime.fromtimestamp(t0, vntime.VN_TZ).date() - _dt.timedelta(days=1)
    last = _dt.datetime.fromtimestamp(t1, vntime.VN_TZ).date()
    day = first
    while day <= last:
        s, e = _quiet_bounds(day, start, end)
        lo, hi = max(t0, s.timestamp()), min(t1, e.timestamp())
        if hi > lo:
            quiet += hi - lo
        day += _dt.timedelta(days=1)
    return (t1 - t0) - quiet


def is_late(booked_at, answered_at=None):
    """True when more than 2 awake hours passed between booking and answer (answered_at None = still waiting)."""
    answered_at = _now() if answered_at is None else answered_at
    return awake_seconds(booked_at, answered_at) > LATE_AFTER_SECONDS


# ------------------------------------------------------------------ late rate (admin)

def _source_of(conn, viewing_id):
    if conn.execute("SELECT 1 FROM share_bookings WHERE viewing_id=? LIMIT 1", (viewing_id,)).fetchone():
        return "share"
    try:
        if conn.execute("SELECT 1 FROM renter_contact_intents WHERE viewing_id=? LIMIT 1",
                        (viewing_id,)).fetchone():
            return "renter"
    except Exception:
        pass
    return None


def late_counts(broker_ids=None, now=None, days=30, path=None):
    """{broker_id: {"share": [late, total], "renter": [late, total]}} over viewings first confirmed in the last
    `days` days.  total = confirmed visits, late = those confirmed > 2 awake hours after the guest booked."""
    now = _now() if now is None else now
    out = {}
    with closing(connect(path)) as conn:
        want = "" if not broker_ids else " AND broker_id IN (%s)" % ",".join("?" for _ in broker_ids)
        args = [now - days * 86400] + list(broker_ids or [])
        got = conn.execute(
            "SELECT id, broker_id, created_at, confirmed_at FROM viewings"
            " WHERE confirmed_at IS NOT NULL AND confirmed_at >= ?" + want, args).fetchall()
        for v in got:
            source = _source_of(conn, v["id"])
            if not source:
                continue
            entry = out.setdefault(v["broker_id"], {"share": [0, 0], "renter": [0, 0]})
            entry[source][1] += 1
            if is_late(v["created_at"], v["confirmed_at"]):
                entry[source][0] += 1
    return out


def late_summary(counts):
    """One broker's entry -> {share_late, share_total, renter_late, renter_total, share_hot, renter_hot}."""
    counts = counts or {"share": [0, 0], "renter": [0, 0]}
    out = {}
    for key in ("share", "renter"):
        late, total = counts[key]
        out[key + "_late"], out[key + "_total"] = late, total
        out[key + "_hot"] = bool(total) and late / total >= LATE_RED_RATE
    return out
