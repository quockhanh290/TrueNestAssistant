"""Backfill locally served photo URLs for listings that only have Telegram IDs.

Runs in dry-run mode unless ``--apply`` is explicitly supplied.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config
import db
import photos


def listings_needing_backfill(path=None):
    """Return listings with Telegram photos but no public photo URLs."""
    with db.connect(path) as conn:
        rows = conn.execute(
            "SELECT id, photo_file_ids FROM tg_listings "
            "WHERE photo_file_ids IS NOT NULL "
            "AND photo_file_ids != '[]' "
            "AND (photo_urls IS NULL OR photo_urls = '[]') "
            "ORDER BY id"
        ).fetchall()
    return [(row["id"], json.loads(row["photo_file_ids"] or "[]"))
            for row in rows]


def backfill(path=None, apply=False, bot_token=None):
    """Backfill eligible listings and return ``(listing_count, url_count)``.

    A dry run intentionally does not download or write photos; it reports the
    exact work that ``--apply`` would perform.
    """
    path = path or config.DB_PATH
    token = config.BOT_TOKEN if bot_token is None else bot_token
    listing_count = url_count = 0
    for listing_id, file_ids in listings_needing_backfill(path):
        listing_count += 1
        if not apply:
            print(f"{listing_id}: would backfill {len(file_ids)} photos")
            continue
        saved = 0
        for file_id in file_ids:
            url, dhash, phash = photos.upload_photo_sync(file_id, token)
            storage_key = url or photos.TELEGRAM_KEY_PREFIX + file_id
            # Hashes are recorded under the local URL when saved, otherwise
            # under the stable Telegram key, matching normal listing intake.
            db.add_photo_hash(listing_id, storage_key, dhash, phash, path=path)
            if url:
                if db.add_photo_url(listing_id, url, path=path):
                    saved += 1
                    url_count += 1
        print(f"{listing_id}: backfilled {saved}/{len(file_ids)} photos")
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
