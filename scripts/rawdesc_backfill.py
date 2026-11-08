#!/usr/bin/env python3
"""RAWDESC one-time back-fill: write the Mô tả box of old listings from their original post.

Usage:  python scripts/rawdesc_backfill.py --db PATH [--dry-run]

Runs only when the DESC_AI switch is on (admin page).  A real run first copies the database next to itself
(<db>.bak-rawdesc-<time>), checks the copy, then fills listings whose description is empty and that the broker
never edited.  Run --dry-run first.  Prints counts and the total AI cost; never prints the API key or any post.
Exit codes: 0 done, 2 switch off, 3 backup check failed.
"""
import argparse
import datetime
import os
import sqlite3
import sys
import time
from contextlib import closing

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _count(path):
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0]


def _backup(path):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = f"{path}.bak-rawdesc-{stamp}"
    with closing(sqlite3.connect(path)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
    return target


def _cost_since(path, started):
    with closing(sqlite3.connect(path)) as conn:
        row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM desc_ai_calls WHERE called_at >= ?",
                           (started,)).fetchone()
    return float(row[0] or 0.0)


def main(argv=None):
    parser = argparse.ArgumentParser(description="RAWDESC back-fill")
    parser.add_argument("--db", default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    import config
    if args.db:
        config.DB_PATH = args.db
    path = config.DB_PATH
    from db import core, rawdesc, settings
    core.init_db(path)
    if not settings.get("DESC_AI", path):
        print("DESC_AI đang tắt: bật ở trang admin (sau khi cổng holdout đạt) rồi chạy lại. Chưa làm gì.")
        return 2
    if args.dry_run:
        result = rawdesc.backfill(path=path, dry_run=True)
        print(f"[dry-run] đủ điều kiện: {result['eligible']}. Không gọi AI, không ghi.")
        return 0
    backup = _backup(path)
    if _count(backup) != _count(path):
        print("Bản sao lưu lệch số dòng tg_listings, dừng.")
        return 3
    print(f"Đã sao lưu: {backup}")
    started = time.time()
    result = rawdesc.backfill(path=path)
    print(f"đủ điều kiện: {result['eligible']} | đã ghi: {result['written']} | "
          f"lỗi: {result['failed']} | bỏ qua: {result['skipped']} | chi phí AI: ${_cost_since(path, started):.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
