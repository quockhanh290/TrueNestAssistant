"""Admin-only provenance for merged kho cards (spec 2.G / 4.3)."""
import hashlib
import json
import time
from contextlib import closing

from core import config
from .core import connect


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_source_snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT, entry_id TEXT NOT NULL,
        fingerprint TEXT NOT NULL, payload TEXT NOT NULL, recorded_at REAL NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_source_snapshot_ids (
        snapshot_id INTEGER NOT NULL, listing_id TEXT NOT NULL,
        PRIMARY KEY(snapshot_id, listing_id))""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_kho_source_ids_listing ON kho_source_snapshot_ids(listing_id)")


def _admin(admin_id):
    if not config.is_admin(admin_id):
        from .kho_review import KhoReviewError
        raise KhoReviewError("not_admin", "Trang này chỉ dành cho quản trị.", 403)


def _units(path):
    from . import kho_review, public_stock, unit_pick
    with closing(connect(path)) as conn:
        candidates = public_stock.kho_copies(conn, path)
        bridges = public_stock._grouping_copies(conn, public_stock.kho_copies(conn, path, include_hidden=True))
        brokers = public_stock._broker_rows(conn, candidates)
        merges = kho_review.current_merges(None, conn)
    from geo import market
    out = []
    with market.cells_scope():      # OFFERSPEED: one read of the market for every home
        units = unit_pick.lowest_price_units(bridges, path=path, human_labels=True,
                                             keep_ids={item["id"] for _, item in candidates})
        for unit in units:
            ids = {item["id"] for _, item in unit["copies"]}
            own = [merge for merge in merges if merge["a_id"] in ids and merge["b_id"] in ids]
            info = {}
            entry = kho_review.build_entry(unit, brokers, "vi", own, path, info)
            if public_stock.card_eligible(entry):
                out.append((entry, info["sources"], ids))
    return out


def _current_for(listing_id, path):
    from . import public_stock
    entries, index = public_stock.stock_index(path, "vi")
    entry, _ = public_stock.resolve_entry(entries, index, listing_id, path)
    if entry is None:
        from .kho_review import KhoReviewError
        raise KhoReviewError("not_found", "Không tìm thấy căn danh mục này.", 404)
    for built, sources, ids in _units(path):
        if built["id"] == entry["id"]:
            return {"entry_id": built["id"], **sources}, ids
    from .kho_review import KhoReviewError
    raise KhoReviewError("not_found", "Không tìm thấy căn danh mục này.", 404)


def current(admin_id, listing_id, path=None, now=None):
    _admin(admin_id)
    return _current_for(str(listing_id), path)[0]


def record(path=None, now=None):
    now = time.time() if now is None else now
    written = 0
    with closing(connect(path)) as conn:
        migrate(conn)
        for entry, sources, ids in _units(path):
            stable = {"entry_id": entry["id"], **sources}
            fingerprint = hashlib.sha1(json.dumps(stable, ensure_ascii=False, sort_keys=True,
                                                  default=str).encode("utf-8")).hexdigest()
            payload = {**stable, "recorded_at": now}
            raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
            previous = conn.execute("SELECT fingerprint FROM kho_source_snapshots WHERE entry_id=?"
                                    " ORDER BY id DESC LIMIT 1", (entry["id"],)).fetchone()
            if previous and previous["fingerprint"] == fingerprint:
                continue
            cur = conn.execute("INSERT INTO kho_source_snapshots(entry_id,fingerprint,payload,recorded_at)"
                               " VALUES (?,?,?,?)", (entry["id"], fingerprint, raw, now))
            for listing_id in ids:
                conn.execute("INSERT OR IGNORE INTO kho_source_snapshot_ids(snapshot_id,listing_id) VALUES (?,?)",
                             (cur.lastrowid, listing_id))
                conn.execute("INSERT OR REPLACE INTO kho_entry_aliases(old_id,new_id,created_at) VALUES (?,?,?)",
                             (listing_id, entry["id"], now))
            written += 1
        conn.commit()
    return written


def history(admin_id, listing_id, path=None):
    _admin(admin_id)
    with closing(connect(path)) as conn:
        migrate(conn)
        rows = conn.execute("SELECT s.payload FROM kho_source_snapshots s"
                            " JOIN kho_source_snapshot_ids i ON i.snapshot_id=s.id"
                            " WHERE i.listing_id=? ORDER BY s.recorded_at, s.id", (str(listing_id),)).fetchall()
    return [json.loads(row["payload"]) for row in rows]
