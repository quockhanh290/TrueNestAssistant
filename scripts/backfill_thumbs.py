"""Create missing thumbnails for existing TrueNest listing photos.

The database is always opened read-only.  ``--apply`` writes local thumbnails
beside ``/media/`` originals and R2 thumbnails to the configured non-legacy
bucket; dry-run is the default.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import os
import sqlite3
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config
import photos
from listing_photos import list_entries


def _read_listing_photos(path):
    """Return missing thumbnail candidates from a strictly read-only DB."""
    db_path = Path(path or config.DB_PATH).resolve()
    uri = "file:" + db_path.as_posix() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        columns = {row[1] for row in conn.execute("PRAGMA table_info(tg_listings)")}
        fields = [field for field in ("id", "photos", "photo_file_ids", "photo_urls")
                  if field in columns]
        rows = conn.execute("SELECT " + ", ".join(fields) +
                            " FROM tg_listings ORDER BY id").fetchall()
    result = []
    for row in rows:
        listing = dict(row)
        for entry in list_entries(listing):
            url = entry.get("web_url")
            thumb = photos.thumb_url(url)
            if not thumb or url.endswith(".thumb.jpg"):
                continue
            if url.startswith("/media/"):
                name = url[len("/media/"):]
                if not photos.is_safe_local_photo_name(name):
                    continue
                source = os.path.join(photos.get_photo_dir(), name)
                destination = source + ".thumb.jpg"
                if os.path.isfile(source) and not os.path.exists(destination):
                    result.append(("local", listing["id"], entry["id"], source, destination))
            else:
                result.append(("r2", listing["id"], entry["id"], url, thumb))
    return result


def _download_source(url, destination):
    """Download one existing public R2 original to a temporary local file."""
    request = urllib.request.Request(url, headers={"User-Agent": "TrueNest-thumb-backfill"})
    with urllib.request.urlopen(request, timeout=30) as response, open(destination, "wb") as out:
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            out.write(chunk)


def _thumb_key(url):
    base = photos._r2_public_base() + "/"
    return url[len(base):] + ".thumb.jpg"


def backfill(path=None, apply=False):
    """Backfill thumbnails; return ``(candidate_photos, uploaded_thumbs)``."""
    if photos._r2_bucket() == photos._LEGACY_R2_BUCKET:
        raise RuntimeError("refusing legacy bucket rental-images")
    candidates = _read_listing_photos(path)
    if not apply:
        print(f"dry run: {len(candidates)} photos would get a thumb")
        return len(candidates), 0

    uploaded = 0
    for kind, _listing_id, _entry_id, source, destination in candidates:
        if kind == "local":
            try:
                photos.make_thumb(source, destination)
                if os.path.exists(destination):
                    uploaded += 1
            except Exception as exc:
                print(f"{source}: thumb failed ({type(exc).__name__})", file=sys.stderr)
            continue
        url = source
        key = _thumb_key(url)
        if photos._r2_exists(key):
            continue
        source_fd, source_path = tempfile.mkstemp(suffix=".source")
        thumb_fd, thumb_path = tempfile.mkstemp(suffix=".thumb.jpg")
        os.close(source_fd)
        os.close(thumb_fd)
        try:
            os.unlink(thumb_path)
            _download_source(url, source_path)
            photos.make_thumb(source_path, thumb_path)
            if os.path.exists(thumb_path) and photos._r2_put(key, thumb_path):
                uploaded += 1
        except Exception as exc:
            print(f"{url}: thumb failed ({type(exc).__name__})", file=sys.stderr)
        finally:
            for filename in (source_path, thumb_path):
                try:
                    os.unlink(filename)
                except OSError:
                    pass
    print(f"backfill: {uploaded}/{len(candidates)} thumbs uploaded")
    return len(candidates), uploaded


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="upload missing thumbnails")
    parser.add_argument("--db", help="database path (default: config.DB_PATH)")
    args = parser.parse_args(argv)
    try:
        backfill(args.db, apply=args.apply)
    except Exception as exc:
        print("thumbnail backfill failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
