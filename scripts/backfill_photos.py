"""Backfill locally served photo URLs for listings that only have Telegram IDs.

Runs in dry-run mode unless ``--apply`` is explicitly supplied.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config
import db
import photos
from listing_photos import list_entries, set_web_url


def listings_needing_backfill(path=None):
    """Return canonical entries that still need their Telegram photo uploaded."""
    with db.connect(path) as conn:
        rows = conn.execute(
            "SELECT id FROM tg_listings ORDER BY id"
        ).fetchall()
    result = []
    for row in rows:
        listing = db.get_listing(row["id"], path=path)
        entries = list_entries(listing or {})
        pending = [entry for entry in entries
                   if entry.get("telegram_file_id") and not entry.get("web_url")]
        if pending:
            result.append((row["id"], pending))
    return result


def backfill(path=None, apply=False, bot_token=None):
    """Backfill eligible listings and return ``(listing_count, url_count)``.

    A dry run intentionally does not download or write photos; it reports the
    exact work that ``--apply`` would perform.
    """
    path = path or config.DB_PATH
    token = config.BOT_TOKEN if bot_token is None else bot_token
    listing_count = url_count = 0
    for listing_id, entries in listings_needing_backfill(path):
        listing_count += 1
        if not apply:
            print(f"{listing_id}: would backfill {len(entries)} photos")
            continue
        saved = 0
        for entry in entries:
            file_id = entry["telegram_file_id"]
            url, dhash, phash = photos.upload_photo_sync(file_id, token)
            storage_key = url or photos.TELEGRAM_KEY_PREFIX + file_id
            # Hashes are recorded under the local URL when saved, otherwise
            # under the stable Telegram key, matching normal listing intake.
            db.add_photo_hash(listing_id, storage_key, dhash, phash, path=path)
            if url:
                # Bind the uploaded URL to the exact canonical entry, rather
                # than whichever Telegram entry happens to be first.
                current = db.get_listing(listing_id, path=path)
                current_entries = list_entries(current or {})
                try:
                    updated = set_web_url(current_entries, entry["id"], url)
                except KeyError:
                    continue
                if updated != current_entries:
                    db.update_listing(listing_id, path=path, photos=updated)
                    saved += 1
                    url_count += 1
        print(f"{listing_id}: backfilled {saved}/{len(entries)} photos")
    return listing_count, url_count


def main(argv=None):
    """Run the local-photo backfill command."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="download and save photos (default is dry run)")
    parser.add_argument("--db", help="database path (default: config.DB_PATH)")
    args = parser.parse_args(argv)
    try:
        listing_count, url_count = backfill(args.db, apply=args.apply)
    except Exception as exc:
        print("backfill failed: " + str(exc), file=sys.stderr)
        return 1
    if args.apply:
        print(f"backfill complete: {listing_count} listings | {url_count} photo URLs added")
    else:
        print(f"dry run: {listing_count} listings would be backfilled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
