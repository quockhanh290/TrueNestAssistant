"""Migrate legacy listing photo arrays into the canonical ``photos`` column.

Dry run is read-only.  Applying requires explicit owner approval and a
verified snapshot immediately before the one write transaction.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import contextlib
import json
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from listing_photos import legacy_columns, list_entries, normalize_entries
import photos
from scripts.backup_db import backup_database


def _ro_uri(path):
    return Path(path).resolve().as_uri() + "?mode=ro"


def _short(listing_id):
    return str(listing_id)[-8:]


def _json_array(raw):
    value = json.loads(raw or "[]")
    if not isinstance(value, list):
        raise ValueError("not an array")
    return value


def inspect(path):
    """Read only, returning migration work and accounting without writing."""
    rows, invalid, misaligned, legacy_telegram_keys = [], 0, 0, 0
    with contextlib.closing(sqlite3.connect(_ro_uri(path), uri=True)) as conn:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
        if not {"id", "photo_file_ids", "photo_urls"} <= columns:
            raise RuntimeError("tg_listings lacks legacy photo columns")
        select_photos = "photos" if "photos" in columns else "'[]' AS photos"
        for listing_id, raw_files, raw_urls, raw_photos in conn.execute(
                f"SELECT id, photo_file_ids, photo_urls, {select_photos} FROM tg_listings ORDER BY id"):
            try:
                files, urls = _json_array(raw_files), _json_array(raw_urls)
                legacy_telegram_keys += sum(
                    1 for url in urls
                    if isinstance(url, str) and url.strip().startswith(photos.TELEGRAM_KEY_PREFIX)
                )
                # Existing canonical data is not rewritten; only empty canonical
                # rows receive legacy-derived entries.
                canonical = normalize_entries(raw_photos)
                entries = canonical or list_entries({"photo_file_ids": files, "photo_urls": urls})
            except (TypeError, ValueError, json.JSONDecodeError):
                invalid += 1
                rows.append((listing_id, None, None, None, True))
                continue
            if len(files) != len(urls):
                misaligned += 1
            rows.append((listing_id, files, urls, entries, False))
    return rows, misaligned, invalid, legacy_telegram_keys


def report(rows, misaligned, invalid, legacy_telegram_keys=0):
    for listing_id, files, urls, entries, bad in rows:
        if bad:
            print(f"listing={_short(listing_id)} invalid_json=1")
            continue
        paired = sum(1 for entry in entries if entry.get("legacy_pairing"))
        print(f"listing={_short(listing_id)} files={len(files)} urls={len(urls)} "
              f"entries={len(entries)} one_sided={len(entries) - paired} legacy_pairing={paired}")
    print(f"summary listings={len(rows)} misaligned={misaligned} invalid={invalid} "
          f"legacy_telegram_keys={legacy_telegram_keys}")


def apply(path, rows):
    """Add the column when needed and fill rows in one checked transaction."""
    with contextlib.closing(sqlite3.connect(path)) as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            columns = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
            if "photos" not in columns:
                conn.execute("ALTER TABLE tg_listings ADD COLUMN photos TEXT NOT NULL DEFAULT '[]'")
            for listing_id, _files, _urls, entries, bad in rows:
                if bad:
                    raise RuntimeError("invalid legacy JSON; refusing partial migration")
                raw = json.dumps(entries, ensure_ascii=False, separators=(",", ":"))
                conn.execute("UPDATE tg_listings SET photos=? WHERE id=?", (raw, listing_id))
                stored = conn.execute("SELECT photos FROM tg_listings WHERE id=?", (listing_id,)).fetchone()[0]
                if normalize_entries(stored) != normalize_entries(entries):
                    raise RuntimeError("round-trip check failed for " + _short(listing_id))
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="SQLite database path")
    parser.add_argument("--apply", action="store_true", help="write canonical photos")
    parser.add_argument("--owner-approved", default="", metavar="TOKEN")
    args = parser.parse_args(argv)
    path = os.path.abspath(args.path)
    if not args.apply:
        try:
            rows, misaligned, invalid, legacy_telegram_keys = inspect(path)
            report(rows, misaligned, invalid, legacy_telegram_keys)
            return 0
        except (OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
            print("dry run failed: " + str(exc), file=sys.stderr)
            return 1
    if os.path.basename(path).lower() == "broker_bot.db" and args.owner_approved != "PHOTOSYNC-1":
        print("refusing --apply to broker_bot.db without --owner-approved PHOTOSYNC-1", file=sys.stderr)
        return 2
    if args.owner_approved != "PHOTOSYNC-1":
        print("--apply requires --owner-approved PHOTOSYNC-1", file=sys.stderr)
        return 2
    try:
        rows, misaligned, invalid, legacy_telegram_keys = inspect(path)
        report(rows, misaligned, invalid, legacy_telegram_keys)
        if invalid:
            raise RuntimeError("invalid legacy JSON; no rows were written")
        backup, *_ = backup_database(path)
        if not os.path.isfile(backup):
            raise RuntimeError("verified backup was not created")
        apply(path, rows)
        print("applied=1 backup=" + os.path.basename(backup))
        return 0
    except (OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
        print("apply failed: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
