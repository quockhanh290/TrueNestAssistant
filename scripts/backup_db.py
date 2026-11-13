"""Create a verified daily SQLite backup for the broker bot database."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import contextlib
import glob
import os
from pathlib import Path
import sqlite3
import sys

# Running ``python scripts/backup_db.py`` puts scripts/, rather than the
# repository root, on sys.path.  Imports from the bot already have the root
# available and must not modify sys.path.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if __name__ == "__main__" and ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config
from db import vntime
import photos


DEFAULT_KEEP = 14


class VerificationError(RuntimeError):
    """Raised when a completed backup does not match its source snapshot."""


def backup_folder(path):
    """Return the backup directory used by ``db.migrate`` for *path*."""
    return os.path.join(os.path.dirname(os.path.abspath(path)), "backups")


def read_only_uri(path):
    """Return a SQLite URI which prevents writes to the source database."""
    return Path(path).resolve().as_uri() + "?mode=ro"


def table_row_counts(conn):
    """Return row counts for every table in a connection."""
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    return {
        name: conn.execute(
            'SELECT COUNT(*) FROM "' + name.replace('"', '""') + '"'
        ).fetchone()[0]
        for (name,) in tables
    }


def verify_backup(path, expected_counts):
    """Check integrity and table row counts of *path* against a snapshot."""
    with contextlib.closing(sqlite3.connect(path)) as conn:
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise VerificationError("PRAGMA integrity_check returned: " + str(result))
        actual_counts = table_row_counts(conn)
    if actual_counts != expected_counts:
        raise VerificationError(
            "table row counts differ: expected %r, got %r"
            % (expected_counts, actual_counts)
        )
    return actual_counts


def daily_files(folder):
    """Return daily backup files in oldest-to-newest filename order."""
    return sorted(glob.glob(os.path.join(folder, "broker_bot.daily-*.db")))


def remove_old_daily_backups(folder, keep, dry_run=False):
    """Remove all but the newest *keep* daily backups; return removal count."""
    old_files = daily_files(folder)[:-keep] if keep else daily_files(folder)
    if not dry_run:
        for old_file in old_files:
            os.remove(old_file)
    return len(old_files)


def mirror_photo_folder(source_folder, destination_folder, dry_run=False):
    """Copy new or changed local photos into the backup folder.

    Returns ``(copied, total)``.  It never removes source files or prunes old
    backup photos, which keeps a backup usable when a listing is later edited.
    """
    source = Path(source_folder)
    if not source.is_dir():
        return 0, 0
    copied = total = 0
    for item in source.iterdir():
        if not item.is_file() or not photos.is_safe_local_photo_name(item.name):
            continue
        total += 1
        target = Path(destination_folder) / item.name
        changed = (not target.is_file() or
                   target.stat().st_size != item.stat().st_size or
                   target.stat().st_mtime_ns != item.stat().st_mtime_ns)
        if changed:
            copied += 1
            if not dry_run:
                target.parent.mkdir(parents=True, exist_ok=True)
                # copy2 preserves timestamps, making the next run a no-op.
                import shutil
                shutil.copy2(item, target)
    return copied, total


def backup_database(path=None, keep=DEFAULT_KEEP, dry_run=False):
    """Create, verify, and retain a daily backup.  Return a summary tuple."""
    path = path or config.DB_PATH
    if keep < 0:
        raise ValueError("--keep must be zero or greater")
    if not os.path.exists(path):
        raise FileNotFoundError("source database does not exist: " + path)

    folder = backup_folder(path)
    stamp = vntime.now().strftime("%Y%m%d-%H%M%S")
    destination = os.path.join(folder, "broker_bot.daily-" + stamp + ".db")

    # An explicit read transaction fixes both the row-count comparison and the
    # backup API to the same committed snapshot while writers remain free to run.
    source = sqlite3.connect(read_only_uri(path), uri=True)
    try:
        source.execute("BEGIN")
        counts = table_row_counts(source)
        total_rows = sum(counts.values())
        if dry_run:
            existing = daily_files(folder) if os.path.isdir(folder) else []
            removed = max(0, len(existing) + 1 - keep)
            photo_copied, photo_total = mirror_photo_folder(
                photos.get_photo_dir(path), os.path.join(folder, "photos"),
                dry_run=True)
            return destination, counts, total_rows, removed, photo_copied, photo_total

        os.makedirs(folder, exist_ok=True)
        destination_conn = sqlite3.connect(destination)
        try:
            source.backup(destination_conn)
        finally:
            destination_conn.close()
    finally:
        source.close()

    try:
        verify_backup(destination, counts)
    except Exception as exc:
        try:
            os.remove(destination)
        except OSError as remove_exc:
            print(
                "warning: could not delete unverified backup " + destination
                + ": " + str(remove_exc),
                file=sys.stderr,
            )
        raise VerificationError("backup verification failed: " + str(exc)) from exc

    photo_copied, photo_total = mirror_photo_folder(
        photos.get_photo_dir(path), os.path.join(folder, "photos"))
    removed = remove_old_daily_backups(folder, keep)
    return destination, counts, total_rows, removed, photo_copied, photo_total


def main(argv=None):
    """Run the command-line daily backup program and return its exit status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=int, default=DEFAULT_KEEP,
                        help="number of daily backups to retain (default: 14)")
    parser.add_argument("--dry-run", action="store_true",
                        help="show the planned backup without writing files")
    args = parser.parse_args(argv)
    try:
        destination, counts, total_rows, removed, photo_copied, photo_total = backup_database(
            keep=args.keep, dry_run=args.dry_run
        )
    except (OSError, sqlite3.Error, ValueError, VerificationError) as exc:
        print("backup failed: " + str(exc), file=sys.stderr)
        return 1

    prefix = "dry run: would create " if args.dry_run else "backup: "
    size_kb = 0 if args.dry_run else os.path.getsize(destination) // 1024
    print(
        f"{prefix}{destination} | {size_kb} KB | {len(counts)} tables | "
        f"{total_rows} rows | {removed} old daily files removed | "
        f"{photo_copied} photo files copied | {photo_total} photo files total"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
