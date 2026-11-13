#!/usr/bin/env python3
"""Backfill pHash for existing listing photos that only have dHash.

For each canonical photo entry with a web URL missing a pHash,
downloads the R2 URL to a temp file, computes pHash, and stores it via
db.add_photo_hash (preserving the existing dHash).

Usage:
    BOT_DB_PATH=broker_bot.db .venv/bin/python scripts/backfill_phash.py [--limit N] [--dry-run]

Notes:
- Downloads cost R2 egress bandwidth; run with --limit on big DBs.
- Idempotent: skips URLs that already have a pHash.
- Requires Pillow; skips gracefully when PIL is unavailable.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import os
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db  # noqa: E402
from listing_photos import list_entries  # noqa: E402
from photos import compute_phash  # noqa: E402


def _download(url, timeout=30):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TrueNest/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception as e:
        print(f"  download failed: {url[:60]}... ({e})")
        return None


def backfill(path=None, apply=False, limit=0):
    """Store missing pHashes for canonical web-photo entries.

    Hash columns deliberately retain their historic URL keys: other database
    readers use those keys for duplicate detection.  The entry ID identifies
    which canonical photo supplied each URL before it is hashed.
    """
    path = path or None
    with db.connect(path) as conn:
        rows = conn.execute(
            "SELECT id FROM tg_listings ORDER BY created_at DESC"
        ).fetchall()
    if limit:
        rows = rows[:limit]

    listings_done = photos_done = photos_failed = 0
    for row in rows:
        lid = row["id"]
        listing = db.get_listing(lid, path=path)
        if not listing:
            continue
        phashes = listing.get("photo_phashes") or {}
        missing = [(entry["id"], entry["web_url"])
                   for entry in list_entries(listing)
                   if entry.get("web_url") and entry["web_url"] not in phashes]
        if not missing:
            continue
        if not apply:
            print(f"{lid}: would backfill {len(missing)} photo(s)")
            listings_done += 1
            photos_done += len(missing)
            continue
        print(f"{lid}: backfilling {len(missing)} photo(s)...")
        for _entry_id, url in missing:
            data = _download(url)
            if not data:
                photos_failed += 1
                continue
            ext = os.path.splitext(url.split("?")[0])[1].lower() or ".jpg"
            fd, tmp = tempfile.mkstemp(suffix=ext)
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                ph = compute_phash(tmp)
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            if not ph:
                photos_failed += 1
                continue
            # URL remains the legacy-compatible hash key; the URL was selected
            # from this exact entry above, never from a parallel legacy array.
            if db.add_photo_hash(lid, url, None, ph, path=path):
                photos_done += 1
            else:
                photos_failed += 1
        listings_done += 1

    print(f"done: {listings_done} listing(s), {photos_done} phash(es) stored,"
          f" {photos_failed} failed")
    return listings_done, photos_done, photos_failed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0,
                    help="max listings to process (0 = all)")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would be done, change nothing")
    ap.add_argument("--apply", action="store_true",
                    help="store missing hashes (default is dry run)")
    ap.add_argument("--db", help="database path (default: config.DB_PATH)")
    args = ap.parse_args(argv)

    try:
        from photos import _pil_ok
        pil = _pil_ok()
    except Exception:
        pil = False
    if not pil:
        print("Pillow not available — nothing to do. Install Pillow first.")
        return 1

    backfill(args.db, apply=args.apply and not args.dry_run, limit=args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
