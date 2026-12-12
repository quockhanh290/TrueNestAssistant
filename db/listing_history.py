"""LISTINGHIST (Khanh 06/12/2026): price history and change log of every listing (tg_listings).

Storage
- listing_changes: one row per changed field: old -> new value, when, source, who, and for a change
  that came from another post (dedup_merge) the source post and its broker.
- Written by two SQLite triggers on tg_listings, so no write path can skip them, including scripts
  that open the file with sqlite3 directly:
    listing_changes_ins  AFTER INSERT: one 'created' row {price_vnd, status, broker_id}, the first
                         point of the price history;
    listing_changes_upd  AFTER UPDATE: one row per tracked column whose value changed; the parsed JSON
                         is split per top-level key (field 'parsed.<key>'). A parsed value that is not a
                         JSON object is logged whole as field 'parsed' and never blocks the write.
  Values are stored as JSON text (json_quote / json) and decoded by the readers.
- Columns in SKIPPED_COLUMNS are technical (timestamps, counters, hashes, derived copies) and are not
  logged. A column added to tg_listings later is tracked after the next init_db (the trigger text is
  regenerated from the live schema and replaced when it differs).

Source (who/what changed it)
- A trigger cannot see the caller. The writer puts one row in listing_change_ctx inside the SAME
  transaction as its UPDATE (stamp) and deletes it before commit (clear). Writes serialize in SQLite,
  so no other connection ever sees that row; a rollback removes it too. A write without a stamp is
  recorded as source='unknown' (never guessed).
- The caller's intent travels in a contextvar: `with change_source("dedup_merge", src_listing_id=...,
  src_broker_id=...)`. The innermost block wins; src_* and actor_id are inherited from the outer block
  when not given. Without a block, the db write function uses its own default (set_listing_status /
  update_listing_field map their changed_by label via source_for).
"""
import contextlib
import contextvars
import json
import sqlite3
from contextlib import closing

from .core import connect

SOURCES = ("broker_edit", "dedup_merge", "ai_reparse", "admin", "system", "unknown")

# tg_events.changed_by label -> history source. Every broker-facing path label is the broker's own edit.
_CHANGED_BY = {
    "broker": "broker_edit", "bot": "broker_edit", "web": "broker_edit", "webapp": "broker_edit",
    "text": "broker_edit", "photo": "broker_edit", "forward": "broker_edit", "deal": "broker_edit",
    "duplicate_hold": "dedup_merge", "system": "system", "admin": "admin", "e2e": "system",
}

# Not logged: timestamps and counters that move on every read/share, hashes, derived copies of a
# logged column (photo_file_ids/photo_urls follow photos), generated post text, bookkeeping.
SKIPPED_COLUMNS = frozenset({
    "id", "updated_at", "created_at", "confirmed_at", "last_shared_at", "soft_signal_at", "public_updated_at",
    "last_followup_at", "missing_fields", "view_count", "inquiry_count", "content_hash",
    "photo_file_ids", "photo_urls", "photo_hashes", "photo_phashes", "saved_post", "saved_post_meta",
    "city_source",
})
# Columns that hold JSON text: stored as JSON (not as an escaped string) when valid.
_JSON_COLUMNS = frozenset({"photos"})

_CTX = contextvars.ContextVar("listing_change_ctx", default=None)


def source_for(changed_by):
    return _CHANGED_BY.get(changed_by, "unknown")


@contextlib.contextmanager
def change_source(source, *, actor_id=None, src_listing_id=None, src_broker_id=None):
    if source not in SOURCES:
        raise ValueError("listing change source %r is not in listing_history.SOURCES" % (source,))
    outer = _CTX.get() or {}
    ctx = {"source": source,
           "actor_id": actor_id if actor_id is not None else outer.get("actor_id"),
           "src_listing_id": src_listing_id if src_listing_id is not None else outer.get("src_listing_id"),
           "src_broker_id": src_broker_id if src_broker_id is not None else outer.get("src_broker_id")}
    token = _CTX.set(ctx)
    try:
        yield ctx
    finally:
        _CTX.reset(token)


def current():
    return _CTX.get()


def stamp(conn, default_source=None, *, actor_id=None, at=None):
    """Put the caller's source in listing_change_ctx for the open transaction. The contextvar wins over
    default_source; with neither, any leftover row is removed so the trigger records 'unknown'."""
    ctx = _CTX.get()
    if ctx is None and default_source:
        ctx = {"source": default_source, "actor_id": actor_id}
    try:
        if ctx is None:
            conn.execute("DELETE FROM listing_change_ctx")
            return
        conn.execute(
            "INSERT OR REPLACE INTO listing_change_ctx(id, source, actor_id, src_listing_id, src_broker_id, at)"
            " VALUES (1, ?, ?, ?, ?, ?)",
            (ctx["source"], ctx.get("actor_id") if ctx.get("actor_id") is not None else actor_id,
             ctx.get("src_listing_id"), ctx.get("src_broker_id"), at))
    except sqlite3.OperationalError as exc:      # DB not migrated yet: history is never a reason to fail a write
        if "no such table" not in str(exc):
            raise


def clear(conn):
    try:
        conn.execute("DELETE FROM listing_change_ctx")
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            raise


def update_as_broker(listing_id, **fields):
    """db.update_listing for a write the broker made (bot: photos, text, answers): source 'broker_edit' with the
    listing owner as actor. A source already declared by the caller (dedup_merge, ai_reparse...) is kept."""
    import db
    if _CTX.get() is not None:
        return db.update_listing(listing_id, **fields)
    row = db.get_listing(listing_id, path=fields.get("path"))
    owner = row.get("broker_id") if isinstance(row, dict) else None
    with change_source("broker_edit", actor_id=owner if isinstance(owner, int) else None):
        return db.update_listing(listing_id, **fields)


# ---------------------------------------------------------------- schema

_DDL = """
CREATE TABLE IF NOT EXISTS listing_changes (
    -- plain rowid, not AUTOINCREMENT: an UPDATE of tg_listings (even of 0 rows) would otherwise write
    -- sqlite_sequence through the trigger, and init_db must leave row counts unchanged.
    id             INTEGER PRIMARY KEY,
    listing_id     TEXT    NOT NULL,
    field          TEXT    NOT NULL,
    old_value      TEXT,
    new_value      TEXT,
    changed_at     REAL    NOT NULL,
    source         TEXT    NOT NULL DEFAULT 'unknown',
    actor_id       INTEGER,
    src_listing_id TEXT,
    src_broker_id  INTEGER
);
CREATE INDEX IF NOT EXISTS idx_listing_changes_listing ON listing_changes(listing_id, changed_at);
CREATE INDEX IF NOT EXISTS idx_listing_changes_field ON listing_changes(listing_id, field, changed_at);
CREATE TABLE IF NOT EXISTS listing_change_ctx (
    id             INTEGER PRIMARY KEY CHECK (id = 1),
    source         TEXT    NOT NULL,
    actor_id       INTEGER,
    src_listing_id TEXT,
    src_broker_id  INTEGER,
    at             REAL
);
"""

_CTX_COLS = ("COALESCE((SELECT at FROM listing_change_ctx WHERE id = 1),"
             " (julianday('now') - 2440587.5) * 86400.0),"
             " COALESCE((SELECT source FROM listing_change_ctx WHERE id = 1), 'unknown'),"
             " (SELECT actor_id FROM listing_change_ctx WHERE id = 1),"
             " (SELECT src_listing_id FROM listing_change_ctx WHERE id = 1),"
             " (SELECT src_broker_id FROM listing_change_ctx WHERE id = 1)")
_INS_COLS = ("INSERT INTO listing_changes(listing_id, field, old_value, new_value, changed_at, source,"
             " actor_id, src_listing_id, src_broker_id)")


def _enc(expr, is_json):
    if is_json:
        return f"CASE WHEN {expr} IS NULL THEN NULL WHEN json_valid({expr}) THEN json({expr}) ELSE json_quote({expr}) END"
    return f"json_quote({expr})"


def _obj(expr):
    """The parsed text when it is a JSON object, else '{}' (json_each must never see bad JSON)."""
    return f"(CASE WHEN json_valid({expr}) AND substr(ltrim({expr}), 1, 1) = '{{' THEN {expr} ELSE '{{}}' END)"


def _is_obj(expr):
    return f"(json_valid({expr}) AND substr(ltrim({expr}), 1, 1) = '{{')"


def _each_enc(alias):
    return (f"CASE WHEN {alias}.type IS NULL THEN NULL"
            f" WHEN {alias}.type IN ('object', 'array') THEN {alias}.value"
            f" WHEN {alias}.type = 'true' THEN 'true' WHEN {alias}.type = 'false' THEN 'false'"
            f" WHEN {alias}.type = 'null' THEN 'null' ELSE json_quote({alias}.value) END")


def _photo_ids(expr):
    """The photo entry ids in order ('a,b,c'); the whole text when it is not a JSON array."""
    return (f"(CASE WHEN json_valid({expr}) AND substr(ltrim({expr}), 1, 1) = '[' THEN"
            f" (SELECT group_concat(COALESCE(json_extract(value, '$.id'), value), ',') FROM json_each({expr}))"
            f" ELSE {expr} END)")


def tracked_columns(conn):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")]
    return [c for c in cols if c not in SKIPPED_COLUMNS and c != "parsed"]


def _trigger_sql(conn):
    stmts = []
    for col in tracked_columns(conn):
        j = col in _JSON_COLUMNS
        old_c, new_c = 'OLD."%s"' % col, 'NEW."%s"' % col
        changed = f"{old_c} IS NOT {new_c}"
        if col == "photos":     # only when a photo is added/removed/reordered, not when a URL is filled in
            changed += f" AND {_photo_ids(old_c)} IS NOT {_photo_ids(new_c)}"
        stmts.append(
            f"{_INS_COLS} SELECT NEW.id, '{col}', {_enc(old_c, j)}, {_enc(new_c, j)},"
            f" {_CTX_COLS} WHERE {changed};")
    o, n = "OLD.parsed", "NEW.parsed"
    stmts.append(
        f"{_INS_COLS} SELECT NEW.id, 'parsed.' || k.key, {_each_enc('o')}, {_each_enc('n')}, {_CTX_COLS}"
        f" FROM (SELECT key FROM json_each({_obj(o)}) UNION SELECT key FROM json_each({_obj(n)})) AS k"
        f" LEFT JOIN json_each({_obj(o)}) AS o ON o.key = k.key"
        f" LEFT JOIN json_each({_obj(n)}) AS n ON n.key = k.key"
        f" WHERE {o} IS NOT {n} AND {_is_obj(o)} AND {_is_obj(n)}"
        f" AND (o.type IS NOT n.type OR o.value IS NOT n.value);")
    stmts.append(
        f"{_INS_COLS} SELECT NEW.id, 'parsed', json_quote({o}), json_quote({n}), {_CTX_COLS}"
        f" WHERE {o} IS NOT {n} AND NOT ({_is_obj(o)} AND {_is_obj(n)});")
    upd = ("CREATE TRIGGER listing_changes_upd AFTER UPDATE ON tg_listings FOR EACH ROW BEGIN\n  "
           + "\n  ".join(stmts) + "\nEND")
    price = f"CASE WHEN {_is_obj('NEW.parsed')} THEN json_extract(NEW.parsed, '$.price_vnd') END"
    ins = ("CREATE TRIGGER listing_changes_ins AFTER INSERT ON tg_listings FOR EACH ROW BEGIN\n  "
           f"{_INS_COLS} SELECT NEW.id, 'created', NULL,"
           f" json_object('price_vnd', {price}, 'status', NEW.status, 'broker_id', NEW.broker_id), {_CTX_COLS};"
           "\nEND")
    return {"listing_changes_upd": upd, "listing_changes_ins": ins}


def migrate(conn):
    """Idempotent. Replaces a trigger only when its text differs (new column, changed rule)."""
    conn.executescript(_DDL)
    have = {r[0]: r[1] for r in conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'listing_changes_%'")}
    for name, sql in _trigger_sql(conn).items():
        if have.get(name) != sql:
            conn.execute(f'DROP TRIGGER IF EXISTS "{name}"')
            conn.execute(sql)


# ---------------------------------------------------------------- readers

def _dec(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


def _kho_merges(conn, listing_id):
    """Kho cards merged by the admin («Cùng căn»): stored in kho_review_merges, not in tg_listings, so the
    trigger never sees them; shown here as dedup_merge rows of both listings."""
    try:
        rows = conn.execute(
            "SELECT m.*, la.broker_id AS a_broker, lb.broker_id AS b_broker FROM kho_review_merges m"
            " LEFT JOIN tg_listings la ON la.id = m.a_id LEFT JOIN tg_listings lb ON lb.id = m.b_id"
            " WHERE m.a_id = ? OR m.b_id = ?", (listing_id, listing_id)).fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for m in rows:
        other_is_b = m["a_id"] == listing_id
        out.append({
            "id": None, "listing_id": listing_id, "field": "kho_merge", "old_value": None,
            "new_value": {"a_id": m["a_id"], "b_id": m["b_id"], "shown_id": m["shown_id"],
                          "choices": _dec(m["choices"]) or {}, "ended_at": m["ended_at"],
                          "ended_reason": m["ended_reason"]},
            "changed_at": m["published_at"], "source": "dedup_merge", "actor_id": m["published_by"],
            "src_listing_id": m["b_id"] if other_is_b else m["a_id"],
            "src_broker_id": m["b_broker"] if other_is_b else m["a_broker"]})
    return out


def listing_history(listing_id, path=None, limit=None):
    """Every change of one listing, oldest first: {id, listing_id, field, old_value, new_value, changed_at,
    source, actor_id, src_listing_id, src_broker_id}. Values are decoded from JSON."""
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute("SELECT * FROM listing_changes WHERE listing_id = ? ORDER BY changed_at, id",
                                (listing_id,)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        out = [{**dict(r), "old_value": _dec(r["old_value"]), "new_value": _dec(r["new_value"])} for r in rows]
        out += _kho_merges(conn, listing_id)
    out.sort(key=lambda r: (r["changed_at"] or 0, r["id"] or 0))
    if limit:
        out = out[-int(limit):]
    return out


def price_history(listing_id, path=None):
    """[{at, price_vnd, source}] oldest first: the price at creation, then every price change.
    A removed price (None) is not a point; two equal prices in a row are one point."""
    points = []
    rows = listing_history(listing_id, path=path)
    if not any(r["field"] == "created" for r in rows):
        # listing made before LISTINGHIST: the first logged change knows the price it replaced (time unknown)
        first = next((r for r in rows if r["field"] == "parsed.price_vnd"), None)
        if first and first["old_value"] is not None:
            points.append({"at": None, "price_vnd": first["old_value"], "source": "unknown"})
    for r in rows:
        if r["field"] == "created":
            price = (r["new_value"] or {}).get("price_vnd") if isinstance(r["new_value"], dict) else None
        elif r["field"] == "parsed.price_vnd":
            price = r["new_value"]
        else:
            continue
        if price is None or (points and points[-1]["price_vnd"] == price):
            continue
        points.append({"at": r["changed_at"], "price_vnd": price, "source": r["source"]})
    return points
