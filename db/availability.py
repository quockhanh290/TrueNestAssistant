"""AVAIL L1 (Khanh 10/12/2026): «căn còn trống». Spec docs/design/availability-spec-2026-12-10.md (sections 1-3, 5, 8, 11).

Two layers, kept apart:
- a broker's own listing (tg_listings.status, confirmed_at) is changed ONLY by that broker, never from here;
- the TrueNest catalogue card (kho: /kho, renter bot, renter_stock) reads kho_age.excluded_ids, which reads the
  "group freshness" this module writes (table kho_group_fresh).

When listing L is confirmed (new post E1, repost E2, "Còn trống" E3), every listing that passes the gate of spec 1.2
with L (two different brokers, rule F sure, >= AVAIL_MIN_SHARED_PHOTOS shared photos, price gap <= AVAIL_MAX_PRICE_GAP_PCT,
no admin "different" label; direct edges only, never transitive) gets kho_group_fresh = max(old, fresh_ts(L)).

Invariant (spec 3, test 1): this module never writes tg_listings, listing_refresh_log or any log of another broker.
Domain layer: no Telegram, no webapp import. Every hook is wrapped by the caller; a failure here never blocks the
broker's own action.
"""
import json
import hashlib
import logging
import re
import sqlite3
import time
from contextlib import closing

from db.core import connect, reuse_connections
from db.listings import RefreshBatch

log = logging.getLogger(__name__)

DAY = 86400.0
_EPS = 1.0
NEW_POST_KINDS = ("new_post", "repost")       # spec 2.1 applies to these (E1, E2)
SIGNAL_KINDS = ("viewing_ok", "xrent_kept", "price_drop", "viewing_moved", "debrief")   # L4: not new posts (2.1)
KINDS = NEW_POST_KINDS + ("confirm",) + SIGNAL_KINDS   # E3 (and later E7/E8 of L3) = "confirm"
BAD_NEWS_KINDS = ("rented", "deal", "deposited", "deposit_said")
COPY_JACCARD = 0.9                            # spec 2.1: a verbatim copy of a peer's post does not refresh that peer
LIVE = "submitted"
PAIR_REVIEW_SOURCE = "avail"                  # kho-review queue label, never a listing changed_by/source


# ---- settings -----------------------------------------------------------------------------------------------------

def _get(key, path=None):
    from . import settings
    return settings.get(key, path)


def enabled(path=None):
    """AVAIL_ENABLED. Spec 8: on on staging, off on prod until the gate. An explicit value (Quản trị or env) wins;
    left at its default it follows TRUENEST_ENV (staging = on). Unreadable -> off (nothing changes)."""
    import os
    try:
        from . import settings
        if settings.source_of("AVAIL_ENABLED", path) == "code":
            return os.environ.get("TRUENEST_ENV", "").strip().lower() == "staging"
        return bool(settings.get("AVAIL_ENABLED", path))
    except Exception:
        return False


def _int(key, path=None):
    return int(_get(key, path))


# ---- schema -------------------------------------------------------------------------------------------------------

_TABLES = ("kho_group_fresh", "availability_events", "kho_marks", "availability_asks")
_INDEXES = ("idx_availability_events_at", "idx_kho_marks_open_trigger_kind")


def migrate(conn):
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE name IN (%s)"
                                       % ",".join("?" * (len(_TABLES) + len(_INDEXES))), _TABLES + _INDEXES)}
    if len(have) == len(_TABLES) + len(_INDEXES) and conn.execute(
            "SELECT 1 FROM pragma_table_info('brokers') WHERE name='share_avail_mode'").fetchone():
        return          # already migrated: one read instead of 8 DDL statements per call
    broker_cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if broker_cols and "share_avail_mode" not in broker_cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN share_avail_mode TEXT NOT NULL DEFAULT 'ask'")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_group_fresh (
        listing_id TEXT PRIMARY KEY, fresh_at REAL NOT NULL, source_listing_id TEXT, kind TEXT, at REAL NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS availability_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id TEXT NOT NULL, source_listing_id TEXT,
        source_broker_id INTEGER, kind TEXT NOT NULL, impact TEXT NOT NULL, old_value REAL, new_value REAL,
        at REAL NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_availability_events_at ON availability_events(at)")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, trigger_listing_id TEXT NOT NULL,
        trigger_broker_id INTEGER NOT NULL, kind TEXT NOT NULL, listing_ids TEXT NOT NULL,
        created_at REAL NOT NULL, lifted_at REAL, lifted_reason TEXT, lifted_by INTEGER)""")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_kho_marks_open_trigger_kind"
                 " ON kho_marks(trigger_listing_id, kind) WHERE lifted_at IS NULL")
    conn.execute("""CREATE TABLE IF NOT EXISTS availability_asks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id TEXT NOT NULL, broker_id INTEGER NOT NULL,
        reason TEXT NOT NULL, source TEXT NOT NULL, created_at REAL NOT NULL,
        answered_at REAL, answer TEXT)""")


# ---- L3 share confirmation ----------------------------------------------------------------------------------------

def _words_for(code, lang="vi", **values):
    from .availability_text import text
    out = text(code, lang)
    for key, value in values.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def _owned_listing(conn, broker_id, listing_id):
    row = conn.execute("SELECT * FROM tg_listings WHERE id=? AND broker_id=?",
                       (str(listing_id), int(broker_id))).fetchone()
    if row is None:
        return None
    from . import listings
    return listings._listing_dict(row)


def _public_name(listing):
    from .xbroker_confirm import public_title
    return public_title(listing)


def share_mode(broker_id, path=None):
    """Server-owned L3 setting. AVAIL off preserves the pre-L3 share flow."""
    if not enabled(path):
        return "off"
    sql = "SELECT share_avail_mode FROM brokers WHERE user_id=?"
    with closing(connect(path)) as conn:
        try:
            row = conn.execute(sql, (int(broker_id),)).fetchone()
        except sqlite3.OperationalError:            # column not there yet: migrate once, then read
            migrate(conn)
            conn.commit()
            row = conn.execute(sql, (int(broker_id),)).fetchone()
    return row[0] if row and row[0] in ("ask", "auto") else "ask"


def set_share_mode(broker_id, mode, path=None):
    if mode not in ("ask", "auto"):
        raise ValueError("share mode must be ask or auto")
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute("UPDATE brokers SET share_avail_mode=? WHERE user_id=?", (mode, int(broker_id)))
        conn.commit()
    return mode


def share_question(broker_id, listing_ids, lang="vi", path=None):
    ids = list(dict.fromkeys(str(item) for item in (listing_ids or ())))
    with closing(connect(path)) as conn:
        listings = [_owned_listing(conn, broker_id, item) for item in ids]
    listings = [item for item in listings if item is not None]
    n = len(listings)
    return {"text": _words_for("A7", lang, n=n), "all_button": _words_for("A8", lang, n=n),
            "rented_buttons": [{"listing_id": item["id"],
                                "text": _words_for("A9", lang, can=_public_name(item))}
                               for item in listings],
            "never_button": _words_for("S4", lang), "busy_text": _words_for("A12", lang)}


def confirm_before_share(broker_id, listing_ids, rented_ids=(), *, source="bot", lang="vi", path=None):
    with reuse_connections():     # one thread, one batch of listings: reuse its SQLite connections (schema read once)
        return _confirm_before_share(broker_id, listing_ids, rented_ids, source=source, lang=lang, path=path)


def _flush(batch, in_batch, accepted):
    """Commit the batch. If the commit fails nothing in it was written: those ids leave the accepted list."""
    try:
        batch.flush()
    except Exception:
        log.exception("availability: batch commit failed for %s", in_batch)
        for item in in_batch:
            if item in accepted:
                accepted.remove(item)
    del in_batch[:]


def _confirm_before_share(broker_id, listing_ids, rented_ids=(), *, source="bot", lang="vi", path=None):
    """E7/E9. Listing order is stable and every state write goes through listing_rules."""
    from .listing_rules import refresh_listing as apply_claim
    ids = list(dict.fromkeys(str(item) for item in (listing_ids or ())))
    rented_set = {str(item) for item in (rented_ids or ())}
    sendable, rented = [], []
    batch, in_batch = RefreshBatch(path), []
    with closing(connect(path)) as conn:
        live = {item for item in ids if (_owned_listing(conn, broker_id, item) or {}).get("status") == LIVE}
    for listing_id in ids:
        claimed = "rented" if listing_id in rented_set else "available"
        # a plain «still available» on a live listing joins one transaction; anything else writes on its own
        # connection, so the batch is committed first
        extra = {"batch": batch} if claimed == "available" and listing_id in live else {}
        if not extra:
            _flush(batch, in_batch, sendable)
        try:
            result = apply_claim(int(broker_id), listing_id, claimed, source=source, check_velocity=False, **extra)
        except Exception:
            # A failure in the middle never lets a listing through: it is neither sendable nor reported rented.
            log.exception("availability: confirming %s before a share failed", listing_id)
            continue
        if not result.get("ok"):
            continue
        if claimed == "rented":
            rented.append(listing_id)
        else:
            sendable.append(listing_id)
            if extra:
                in_batch.append(listing_id)
    _flush(batch, in_batch, sendable)
    if rented and sendable:
        message = _words_for("A10", lang, k=len(rented), m=len(sendable))
    elif rented and not sendable:
        message = _words_for("A11", lang, n=len(rented))
    else:
        message = ""
    return {"ok": True, "sendable": sendable, "rented": rented, "text": message}


def share_auto(broker_id, listing_ids, path=None):
    with reuse_connections():
        return _share_auto(broker_id, listing_ids, path)


def _share_auto(broker_id, listing_ids, path=None):
    """E8: an automatic share is the broker's own full availability claim. Only a listing that is live
    (status submitted) is refreshed, through listing_rules; a deleted / rented / draft / expired listing is untouched."""
    from .listing_rules import refresh_listing as apply_claim
    ids = list(dict.fromkeys(str(item) for item in (listing_ids or ())))
    done = []
    with closing(connect(path)) as conn:
        live = {item for item in ids
                if (_owned_listing(conn, broker_id, item) or {}).get("status") == LIVE}
    batch, in_batch = RefreshBatch(path), []
    for listing_id in ids:
        if listing_id not in live:
            continue
        try:
            result = apply_claim(int(broker_id), listing_id, "available", source="send_auto",
                                 check_velocity=False, log_source="send_auto", batch=batch)
        except Exception:
            log.exception("availability: auto confirm of %s failed", listing_id)
            continue
        if result.get("ok"):
            done.append(listing_id)
            in_batch.append(listing_id)
    _flush(batch, in_batch, done)
    return done


def stop_asking(broker_id, lang="vi", path=None):
    from .brokers import broker_pronoun
    set_share_mode(broker_id, "auto", path)
    pronoun = broker_pronoun(broker_id, path=path)
    return _words_for("S5", lang, ban=pronoun.capitalize())


def _open_ask(conn, broker_id, listing_id):
    row = conn.execute("SELECT id FROM availability_asks WHERE broker_id=? AND listing_id=? AND answered_at IS NULL"
                       " ORDER BY id LIMIT 1", (int(broker_id), str(listing_id))).fetchone()
    return row[0] if row else None


def _create_ask(conn, listing, reason, source, now=None):
    """One open question per (broker, listing). -> (ask_id, created)."""
    existing = _open_ask(conn, listing["broker_id"], listing["id"])
    if existing is not None:
        return existing, False
    now = time.time() if now is None else float(now)
    cur = conn.execute("INSERT INTO availability_asks(listing_id, broker_id, reason, source, created_at)"
                       " VALUES (?,?,?,?,?)", (listing["id"], listing["broker_id"], reason, source, now))
    return cur.lastrowid, True


def _queue_ask(ask_id, broker_id, path=None):
    """The broker gets the question (A13 / A1c) through send_queue; a failure here never blocks the caller."""
    try:
        from . import send_queue
        send_queue.enqueue("avail_ask", str(ask_id), int(broker_id), {"ask_id": int(ask_id)}, path=path)
    except Exception:
        log.exception("availability: queueing ask %s failed", ask_id)


def inline_followup(broker_id, listing_id, lang="vi", path=None):
    if not enabled(path):
        return None
    if share_mode(broker_id, path) == "auto":
        share_auto(broker_id, [listing_id], path)
        return None
    with closing(connect(path)) as conn:
        migrate(conn)
        listing = _owned_listing(conn, broker_id, listing_id)
        if listing is None:
            return None
        ask_id, created = _create_ask(conn, listing, "inline", "inline")
        conn.commit()
    if created:                       # a second send of the same home reuses the open question, queues nothing new
        _queue_ask(ask_id, broker_id, path)
    from .brokers import broker_pronoun
    return {"ask_id": ask_id,
            "text": _words_for("A13", lang, ban=broker_pronoun(broker_id, path=path).capitalize(),
                               can=_public_name(listing)),
            "buttons": [{"text": _words_for("A3", lang), "answer": "available"},
                        {"text": _words_for("A2", lang), "answer": "rented"}]}


def client_said_rented(listing_id, source, path=None):
    """A1c: a client's report creates only a question; it changes and hides nothing."""
    if source not in ("debrief", "report") or not enabled(path):
        return None
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        if row is None:
            return None
        from . import listings
        listing = listings._listing_dict(row)
        ask_id, created = _create_ask(conn, listing, "client_rented", source)
        conn.commit()
    if created:
        _queue_ask(ask_id, listing["broker_id"], path)
    return ask_id


def ask_message(ask_id, lang="vi", path=None):
    with closing(connect(path)) as conn:
        migrate(conn)
        ask = conn.execute("SELECT * FROM availability_asks WHERE id=?", (int(ask_id),)).fetchone()
        listing = conn.execute("SELECT * FROM tg_listings WHERE id=?", (ask["listing_id"],)).fetchone() if ask else None
    if ask is None or listing is None or ask["answered_at"] is not None:
        return None
    from . import listings
    listing = listings._listing_dict(listing)
    code = "A1c" if ask["reason"] == "client_rented" else "A13"
    from .brokers import broker_pronoun
    values = {"can": _public_name(listing), "ban": broker_pronoun(ask["broker_id"], path=path).capitalize()}
    return {"text": _words_for(code, lang, **values),
            "buttons": [{"text": _words_for("A3", lang), "answer": "available"},
                        {"text": _words_for("A2", lang), "answer": "rented"}]}


def answer_ask(broker_id, ask_id, answer, lang="vi", path=None):
    if answer not in ("available", "rented"):
        raise ValueError("answer must be available or rented")
    with closing(connect(path)) as conn:
        migrate(conn)
        ask = conn.execute("SELECT * FROM availability_asks WHERE id=? AND broker_id=?",
                           (int(ask_id), int(broker_id))).fetchone()
        if ask is None:
            return {"ok": False, "text": _words_for("A16", lang)}
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (ask["listing_id"],)).fetchone()
        if ask["answered_at"] is not None:
            return {"ok": False, "text": _words_for("A16", lang)}
    if row is None:
        return {"ok": False, "text": _words_for("A16", lang)}
    from .listing_rules import refresh_listing as apply_claim
    from . import listings
    # Apply the claim first: a refusal (e.g. the overdue-fee gate) leaves the question open and says nothing new.
    result = apply_claim(int(broker_id), ask["listing_id"], answer,
                         source="bot", check_velocity=(answer == "available"))
    if not result.get("ok"):
        return {"ok": False, "text": "", "kind": result.get("kind")}
    with closing(connect(path)) as conn:
        changed = conn.execute("UPDATE availability_asks SET answered_at=?, answer=?"
                               " WHERE id=? AND answered_at IS NULL", (time.time(), answer, int(ask_id))).rowcount
        conn.commit()
    if not changed:
        return {"ok": False, "text": _words_for("A16", lang)}
    listing = listings._listing_dict(row)
    code = "A4" if answer == "available" else "A5"
    return {"ok": bool(result.get("ok")), "text": _words_for(code, lang, can=_public_name(listing))}


# ---- the gate of spec 1.2 -----------------------------------------------------------------------------------------

def _price(item_parsed):
    try:
        value = float((item_parsed or {}).get("price_vnd") or 0)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def price_gap_pct(a, b):
    """Gap in % of the lower price; None when one side has no price (spec 1.2.4: a missing price passes)."""
    if a is None or b is None:
        return None
    return abs(a - b) * 100.0 / min(a, b)


def _words(text):
    return set(re.findall(r"\w+", str(text or "").lower()))


def jaccard(a, b):
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def _parsed(row):
    try:
        out = json.loads(row["parsed"] or "{}")
    except (TypeError, ValueError):
        return {}
    return out if isinstance(out, dict) else {}


def peers(conn, listing_id, path=None, snap=None):
    """[(peer_id, shared_photos, price_gap_pct_or_None)]: the live listings of OTHER brokers that pass the gate of
    spec 1.2 with ``listing_id``. Direct edges only (spec 1.3). Banned brokers neither send nor receive (spec 7)."""
    from . import kho_review, same_home, same_unit, unit_pick
    labeled = _labeled_same_peers(conn, listing_id, path)
    snap = snap or same_unit.Snapshot(conn)
    me = snap.listing(conn, listing_id)
    if me is None or not me.hashes:
        return sorted(labeled)
    min_photos = _int("AVAIL_MIN_SHARED_PHOTOS", path)
    max_gap = float(_get("AVAIL_MAX_PRICE_GAP_PCT", path))
    brokers = set()
    for value in me.hashes:
        brokers.update(tag for _, tag in snap.index.near(value))
    brokers.discard(me.broker)
    if not brokers:
        return sorted(labeled)
    banned = unit_pick.banned_brokers(list(brokers | {me.broker}), path)
    if me.broker in banned:
        return []
    cands = [item for item in snap.listings.values()
             if item.broker in brokers and item.broker not in banned and item.id != me.id]
    if not cands:
        return sorted(labeled)
    ids = [me.id] + [item.id for item in cands]
    marks = ",".join("?" * len(ids))
    rows = {r["id"]: r for r in conn.execute(
        "SELECT id, status, parsed FROM tg_listings WHERE id IN (%s)" % marks, ids).fetchall()}
    my_price = _price(_parsed(rows[me.id])) if me.id in rows else None
    different = {frozenset((a, b)) for a, b, label in kho_review.current_label_rows(ids, conn) if label == "different"}
    out = []
    blocked = []
    for item in cands:
        if item.id in labeled:
            continue
        row = rows.get(item.id)
        if row is None or row["status"] != LIVE:
            continue
        if same_unit.same_broker(me, item):
            continue
        if frozenset((me.id, item.id)) in different:
            continue
        verdict = same_home.judge_same_home(me, item, ctx=snap)
        if verdict.label != same_home.SURE or not verdict.reasons:
            continue
        if not str(verdict.reasons[0]).startswith(("photo:", "photo-set:")) or verdict.score < min_photos:
            continue
        gap = price_gap_pct(my_price, _price(_parsed(row)))
        if gap is not None and gap > max_gap + 1e-9:
            blocked.append((me.id, item.id, int(verdict.score), ["gap:%d" % int(round(gap))]))
            continue
        out.append((item.id, int(verdict.score), gap))
    if blocked and enabled(path):
        try:
            kho_review.offer_pairs(blocked, source=PAIR_REVIEW_SOURCE, path=path)
        except Exception:
            log.exception("availability: queueing price-blocked pairs failed for %s", listing_id)
    out.extend(p for p in labeled.values() if p[0] not in {o[0] for o in out})
    return sorted(out)


def _labeled_same_peers(conn, listing_id, path=None):
    """{peer_id: (peer_id, shared, gap)}: live listings of other, unbanned brokers that Khanh labelled «same» directly
    with ``listing_id`` (Khanh 10/12): no price or photo gate, no bridging."""
    from . import kho_review, unit_pick
    try:
        mine = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        others = [b if a == listing_id else a for a, b, label in kho_review.current_label_rows(None, conn)
                  if label == "same" and listing_id in (a, b)]
        if mine is None or not others:
            return {}
        marks = ",".join("?" * len(others))
        rows = conn.execute("SELECT id, broker_id, status FROM tg_listings WHERE id IN (%s)" % marks, others).fetchall()
        rows = [r for r in rows if r["status"] == LIVE and r["broker_id"] != mine["broker_id"]]
        banned = unit_pick.banned_brokers([mine["broker_id"]] + [r["broker_id"] for r in rows], path)
        if mine["broker_id"] in banned:
            return {}
        return {r["id"]: (r["id"], 0, None) for r in rows if r["broker_id"] not in banned}
    except Exception:
        log.exception("availability: labelled-same lookup failed for %s", listing_id)
        return {}


# ---- write side ---------------------------------------------------------------------------------------------------

def on_confirmed(listing_id, kind="confirm", at=None, origin_ts=None, path=None, snap_cache=None):
    """E1 (new_post), E2 (repost), E3 (confirm): refresh the catalogue card of every peer (spec 2, 3).
    Writes only kho_group_fresh + availability_events. Returns the number of peers refreshed (0 when off)."""
    if kind not in KINDS or not enabled(path):
        return 0
    at = time.time() if at is None else float(at)
    if kind in NEW_POST_KINDS:
        origin = at if origin_ts is None else float(origin_ts)
        if at - origin > _int("AVAIL_NEW_POST_DAYS", path) * DAY + _EPS:      # spec 2.1: an old post refreshes nobody
            return 0
    from . import listings
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        if row is None or row["status"] != LIVE:
            return 0
        me = listings._listing_dict(row)
        fresh = listings.fresh_ts(dict(me, confirmed_at=me.get("confirmed_at") or me.get("created_at")), path=path)
        snap = None
        if snap_cache is not None:      # a batch (RefreshBatch.flush): the photo-hash snapshot is read once, not per listing
            if "snap" not in snap_cache:
                from . import same_unit
                snap_cache["snap"] = same_unit.Snapshot(conn)
            snap = snap_cache["snap"]
        found = peers(conn, me["id"], path=path, snap=snap)
        if kind in NEW_POST_KINDS and found:
            texts = {r["id"]: r["raw_text"] for r in conn.execute(
                "SELECT id, raw_text FROM tg_listings WHERE id IN (%s)" % ",".join("?" * len(found)),
                [p for p, _, _ in found]).fetchall()}
            found = [p for p in found if jaccard(me.get("raw_text"), texts.get(p[0])) < COPY_JACCARD]
        migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        done = 0
        for peer_id, _, _ in found:
            old = conn.execute("SELECT fresh_at FROM kho_group_fresh WHERE listing_id=?", (peer_id,)).fetchone()
            old_value = old["fresh_at"] if old else None
            if old_value is not None and old_value >= fresh:
                continue
            conn.execute("INSERT INTO kho_group_fresh(listing_id, fresh_at, source_listing_id, kind, at)"
                         " VALUES (?,?,?,?,?) ON CONFLICT(listing_id) DO UPDATE SET fresh_at=excluded.fresh_at,"
                         " source_listing_id=excluded.source_listing_id, kind=excluded.kind, at=excluded.at",
                         (peer_id, fresh, me["id"], kind, at))
            conn.execute("INSERT INTO availability_events(listing_id, source_listing_id, source_broker_id, kind, impact,"
                         " old_value, new_value, at) VALUES (?,?,?,?,?,?,?,?)",
                         (peer_id, me["id"], me.get("broker_id"), kind, "kho_fresh", old_value, fresh, at))
            done += 1
        _react_to_confirmation(conn, me, found, kind, at, path)
        conn.commit()
    return done


def _mark_ids(raw):
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return []
    return [str(item) for item in value] if isinstance(value, list) else []


def _lift_row(conn, mark, reason, at, by=None):
    """Lift one still-open mark and write exactly one audit event for that lift."""
    changed = conn.execute(
        "UPDATE kho_marks SET lifted_at=?, lifted_reason=?, lifted_by=? WHERE id=? AND lifted_at IS NULL",
        (at, reason, by, mark["id"])).rowcount
    if changed:
        conn.execute("INSERT INTO availability_events(listing_id, source_listing_id, source_broker_id, kind, impact,"
                     " old_value, new_value, at) VALUES (?,?,?,?,?,?,?,?)",
                     (mark["trigger_listing_id"], mark["trigger_listing_id"], mark["trigger_broker_id"],
                      mark["kind"], "kho_mark_lift", mark["created_at"], at, at))
    return changed


def _hold_id(conn, mark):
    row = conn.execute("SELECT updated_at FROM tg_listings WHERE id=?", (mark["trigger_listing_id"],)).fetchone()
    reported_at = row["updated_at"] if row is not None else mark["created_at"]
    report = "%s@%s" % (mark["trigger_listing_id"], reported_at or 0)
    return "h_" + hashlib.sha1(report.encode()).hexdigest()[:12]


def _make_mark_hold(conn, mark, confirmed_id, at):
    """Create the 21/11 hold immediately; its id matches kho_age._detect_holds for the same rented report."""
    from . import kho_age
    kho_age.migrate(conn)
    ids = sorted(set(_mark_ids(mark["listing_ids"])) | {str(confirmed_id)})
    return conn.execute(
        "INSERT OR IGNORE INTO kho_age_holds(id, listing_ids, rented_ids, available_ids, created_at)"
        " VALUES (?,?,?,?,?)",
        (_hold_id(conn, mark), json.dumps(ids), json.dumps([mark["trigger_listing_id"]]),
         json.dumps([str(confirmed_id)]), at)).rowcount


def _react_to_confirmation(conn, listing, found, kind, at, path):
    """Spec 2.3: the setter retracts their mark; contradictory fresh news creates a hold or releases an old mark."""
    try:
        marks = conn.execute("SELECT * FROM kho_marks WHERE lifted_at IS NULL ORDER BY id").fetchall()
    except sqlite3.OperationalError:
        return 0
    if not marks:
        return 0
    source_id = str(listing["id"])
    affected = {source_id} | {str(peer_id) for peer_id, _, _ in found}
    release_after = _int("AVAIL_KHO_MARK_RELEASE_DAYS", path) * DAY
    changed = 0
    for mark in marks:
        if mark["trigger_listing_id"] == source_id:
            changed += _lift_row(conn, mark, "confirmed", at)
            continue
        if not affected.intersection(_mark_ids(mark["listing_ids"])):
            continue
        if at - mark["created_at"] >= release_after - _EPS:
            changed += _lift_row(conn, mark, "relisted", at)
        else:
            changed += _make_mark_hold(conn, mark, source_id, at)
    return changed


def on_bad_news(listing_id, kind, path=None, at=None):
    """E4/E4b/E5: hide only the TrueNest catalogue card; never modify a broker listing."""
    if not enabled(path):
        return 0
    at = time.time() if at is None else float(at)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.commit()
        if kind not in BAD_NEWS_KINDS:
            return 0
        row = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        if row is None:
            return 0
        found = peers(conn, str(listing_id), path=path)
        ids = sorted({str(listing_id)} | {str(peer_id) for peer_id, _, _ in found})
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "INSERT OR IGNORE INTO kho_marks(trigger_listing_id, trigger_broker_id, kind, listing_ids, created_at)"
            " VALUES (?,?,?,?,?)", (str(listing_id), row["broker_id"], kind, json.dumps(ids), at))
        if not cur.rowcount:
            conn.commit()
            return 0
        for hidden_id in ids:
            conn.execute("INSERT INTO availability_events(listing_id, source_listing_id, source_broker_id, kind,"
                         " impact, old_value, new_value, at) VALUES (?,?,?,?,?,?,?,?)",
                         (hidden_id, str(listing_id), row["broker_id"], kind, "kho_mark", None, at, at))
        conn.commit()
    return 1


def hook_bad_news(listing_id, kind, path=None, at=None):
    """Failure-isolated wrapper used by broker and renter workflows."""
    try:
        return on_bad_news(listing_id, kind, path=path, at=at)
    except Exception:
        log.exception("availability bad-news hook failed for %s (%s)", listing_id, kind)
        return 0


def lift_marks_for(listing_id, reason, by=None, path=None, now=None):
    """Lift open marks placed by this listing. Used when its owner retracts the report."""
    if not enabled(path):
        return 0
    now = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute("SELECT * FROM kho_marks WHERE trigger_listing_id=? AND lifted_at IS NULL",
                            (str(listing_id),)).fetchall()
        changed = sum(_lift_row(conn, row, reason, now, by) for row in rows)
        conn.commit()
    return changed


def lift_marks_in_ids(ids, reason, by=None, path=None, now=None):
    """Admin resolution: lift every open mark whose hidden group overlaps the resolved hold."""
    if not enabled(path):
        return 0
    wanted = {str(item) for item in ids}
    now = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute("SELECT * FROM kho_marks WHERE lifted_at IS NULL").fetchall()
        changed = sum(_lift_row(conn, row, reason, now, by) for row in rows
                      if wanted.intersection(_mark_ids(row["listing_ids"])))
        conn.commit()
    return changed


def tick(path=None, now=None):
    """L2 maintenance entry point. Releases require fresh news; elapsed time alone never lifts a mark."""
    if not enabled(path):
        return {"lifted": 0}
    now = time.time() if now is None else float(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        conn.commit()
    return {"lifted": 0, "at": now}


def open_mark_ids(conn):
    """All listing ids hidden by an open mark; a pre-L2 database safely returns none."""
    try:
        rows = conn.execute("SELECT listing_ids FROM kho_marks WHERE lifted_at IS NULL").fetchall()
    except sqlite3.OperationalError:
        return set()
    return {item for row in rows for item in _mark_ids(row[0])}


def mark_metrics(conn, now=None):
    """Counts shown beside approved A29/A30 text on the kho-age dashboard."""
    now = time.time() if now is None else float(now)
    try:
        hidden = conn.execute("SELECT COUNT(*) FROM kho_marks WHERE lifted_at IS NULL").fetchone()[0]
        shown_7d = conn.execute("SELECT COUNT(*) FROM kho_marks WHERE lifted_at IS NOT NULL"
                                " AND lifted_at-created_at<=?", (7 * DAY + _EPS,)).fetchone()[0]
    except sqlite3.OperationalError:
        hidden = shown_7d = 0
    return {"hidden": hidden, "shown_7d": shown_7d}


def hook_confirmed(listing_id, kind, at=None, origin_ts=None, path=None, snap_cache=None):
    """The call sites' wrapper: a failure is logged and never reaches the broker's flow (spec 2)."""
    try:
        return on_confirmed(listing_id, kind, at=at, origin_ts=origin_ts, path=path, snap_cache=snap_cache)
    except Exception:
        log.exception("availability hook failed for %s (%s)", listing_id, kind)
        return 0


# ---- read side ----------------------------------------------------------------------------------------------------

def group_fresh_map(conn, ids=None):
    """{listing_id: fresh_at} from kho_group_fresh. A missing table (old database) gives {} (R14)."""
    try:
        if ids is None:
            rows = conn.execute("SELECT listing_id, fresh_at FROM kho_group_fresh").fetchall()
        else:
            ids = [str(i) for i in ids]
            if not ids:
                return {}
            rows = []
            for start in range(0, len(ids), 500):
                part = ids[start:start + 500]
                rows += conn.execute("SELECT listing_id, fresh_at FROM kho_group_fresh WHERE listing_id IN (%s)"
                                     % ",".join("?" * len(part)), part).fetchall()
    except sqlite3.OperationalError:
        return {}
    return {r[0]: r[1] for r in rows}


def kho_fresh_ts(conn, listing, own=None, group=None, path=None):
    """Catalogue freshness of one copy: max(own freshness, group freshness) (spec 1.4.3). Off -> own freshness."""
    from . import kho_age
    own = kho_age._freshness(listing) if own is None else own
    if not enabled(path):
        return own
    if group is None:
        group = group_fresh_map(conn, [listing["id"]]).get(listing["id"])
    return max(own, group or 0)


def _own_age_days(row, now):
    from . import listings
    base = listings.confirmed_ts(row) or row.get("created_at") or now
    return (now - listings.fresh_ts(dict(row, confirmed_at=base))) / DAY


def own_state(row, now=None, path=None):
    """'ok' | 'uncertain' | 'hidden' for /s/ by the listing's OWN age (spec 5). Off, or not a live status -> 'ok'."""
    if not row or row.get("status") not in (LIVE, "uncertain") or not enabled(path):
        return "ok"
    now = time.time() if now is None else now
    days = _own_age_days(row, now)
    if days > _int("AVAIL_HIDE_DAYS", path):
        return "hidden"
    if days > _int("AVAIL_UNCERTAIN_DAYS", path):
        return "uncertain"
    return "ok"


def own_hidden_ids(conn, ids, now=None, path=None):
    """Ids whose own age is past AVAIL_HIDE_DAYS (spec 3). For /s/, never for the kho."""
    from . import listings
    ids = [str(i) for i in ids or ()]
    if not ids or not enabled(path):
        return set()
    out = set()
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        for row in conn.execute("SELECT * FROM tg_listings WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            if own_state(listings._listing_dict(row), now, path) == "hidden":
                out.add(row["id"])
    return out


def admin_check(key, value, path=None):
    """Quản trị refuses a bad order of the freshness marks: W (warn) < P (priority) <= Y (uncertain) < Z (hide)
    (spec 8; UI độ tươi 11/12). Returns True when the set is valid."""
    marks = ("AVAIL_WARN_DAYS", "AVAIL_PRIORITY_DAYS", "AVAIL_UNCERTAIN_DAYS", "AVAIL_HIDE_DAYS")
    if key not in marks:
        return True
    w, p, y, z = (int(value) if k == key else _int(k, path) for k in marks)
    return w < p <= y < z


__all__ = ["enabled", "migrate", "share_mode", "set_share_mode", "share_question", "confirm_before_share",
           "share_auto", "stop_asking", "inline_followup", "client_said_rented", "ask_message", "answer_ask",
           "peers", "on_confirmed", "hook_confirmed", "on_bad_news", "hook_bad_news",
           "lift_marks_for", "lift_marks_in_ids", "tick", "open_mark_ids", "mark_metrics", "group_fresh_map",
           "kho_fresh_ts", "own_state", "own_hidden_ids", "admin_check", "price_gap_pct", "jaccard"]
