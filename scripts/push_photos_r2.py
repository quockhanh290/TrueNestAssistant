"""Push existing local listing photos to R2 (dry-run unless --apply)."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
import time
from contextlib import closing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import config
import db
from media import listing_photos
from media import photo_store
from media import photos


def _candidates(path):
    with closing(db.connect(path)) as conn:
        ids = [row["id"] for row in conn.execute(
            "SELECT id FROM tg_listings ORDER BY id").fetchall()]
    result = []
    folder = photos.get_photo_dir(path)
    for listing_id in ids:
        listing = db.get_listing(listing_id, path=path)
        for entry in listing_photos.list_entries(listing or {}):
            old_url = entry.get("web_url")
            if not old_url or not old_url.startswith("/media/"):
                continue
            name = old_url[len("/media/"):]
            if photos.is_safe_local_photo_name(name):
                result.append({"listing_id": listing_id, "entry_id": entry["id"],
                               "old_url": old_url, "name": name,
                               "path": os.path.join(folder, name)})
    return result


def _backup(path):
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = path + ".bak-" + stamp
    suffix = 1
    while os.path.exists(target):
        target = path + f".bak-{stamp}-{suffix}"
        suffix += 1
    with closing(sqlite3.connect(path)) as source:
        with closing(sqlite3.connect(target)) as dest:
            source.backup(dest)
    return target


def _write_updates(path, pushed):
    by_listing = {}
    for item in pushed:
        by_listing.setdefault(item["listing_id"], []).append(item)
    with closing(db.connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        for listing_id, changes in by_listing.items():
            row = conn.execute(
                "SELECT photos,photo_file_ids,photo_urls,photo_hashes,photo_phashes"
                " FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
            if not row:
                raise RuntimeError("listing disappeared: " + listing_id)
            entries = listing_photos.list_entries(dict(row))
            dhashes = json.loads(row["photo_hashes"] or "{}")
            phashes = json.loads(row["photo_phashes"] or "{}")
            for change in changes:
                current = next((entry for entry in entries
                                if entry["id"] == change["entry_id"]), None)
                if not current or current.get("web_url") != change["old_url"]:
                    raise RuntimeError("photo changed during push: " + listing_id)
                # PHOTOFIX2 (R15): the same re-keying rule as the retry job.
                entries, dhashes, phashes = photo_store.move_entry_url(
                    {**dict(row), "photos": entries, "photo_hashes": dhashes, "photo_phashes": phashes},
                    change["entry_id"], change["old_url"], change["new_url"])
            file_ids, urls = listing_photos.legacy_columns(entries)
            conn.execute(
                "UPDATE tg_listings SET photos=?,photo_file_ids=?,photo_urls=?,"
                "photo_hashes=?,photo_phashes=?,updated_at=? WHERE id=?",
                (json.dumps(entries, ensure_ascii=False), json.dumps(file_ids),
                 json.dumps(urls), json.dumps(dhashes), json.dumps(phashes),
                 time.time(), listing_id))
        conn.commit()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=config.DB_PATH, help="SQLite database path")
    parser.add_argument("--apply", action="store_true", help="upload and update the database")
    args = parser.parse_args(argv)
    path = os.path.abspath(args.db)
    candidates = _candidates(path)
    print(f"{len(candidates)} local photos to push to R2")
    if not args.apply:
        return 0
    backup = _backup(path)
    print("database backup: " + backup)
    pushed = []
    for item in candidates:
        if not os.path.isfile(item["path"]):
            print("missing local photo: " + item["old_url"])
            return 1
        key = photos.R2_PREFIX + item["name"]
        if not photos._r2_put_with_thumb(key, item["path"]):
            print("R2 upload failed: " + item["old_url"])
            return 1
        pushed.append({**item, "new_url": photos._r2_public_url(key)})
    try:
        _write_updates(path, pushed)
    except Exception as exc:
        print("database update failed: " + type(exc).__name__)
        return 1
    print(f"pushed {len(pushed)} photos; local files kept")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
