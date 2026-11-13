"""Back up, then remove the listings a trial run created for one broker.

DRY RUN BY DEFAULT: nothing is written unless --apply is given.

  python cleanup_trial.py --since 2026-11-06T09:00 --broker 9119079238
  python cleanup_trial.py --since 1793930000 --broker 9119079238 --apply
  python cleanup_trial.py --since ... --broker ... --notify-match off [--apply]

What it finds (broker's rows created at/after --since, any status, drafts
included): tg_listings, paste_drafts, paste_photo_holds, every row in a table
having a listing_id column that points at those listings, the photo objects
in R2 (broker/<name> and its .thumb.jpg) and local /media files.
R2 objects still used by listings that stay are never deleted.

The product has no hard-delete or R2-delete function (the bot only sets
status='deleted'), so this script does the hard delete itself; the R2 DELETE
mirrors photos._r2_put (same endpoint, bucket, token).
"""
from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401

import argparse
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

PROD_DB = r"D:\TrueNest\TrueNestAssistant\broker_bot.db"
BACKUP_DIR = Path(r"D:\TrueNest\TrueNestAssistant\_db_backups")
R2_PREFIX = "broker/"


def parse_since(value: str) -> float:
    try:
        return float(value)
    except ValueError:
        return datetime.fromisoformat(value).timestamp()  # naive = local time


def db_path(arg: str | None) -> str:
    return arg or os.environ.get("BOT_DB_PATH") or PROD_DB


def _json_list(text):
    try:
        v = json.loads(text or "[]")
    except ValueError:
        return []
    return v if isinstance(v, list) else []


def _urls_of(row) -> set[str]:
    urls = set()
    for item in _json_list(row["photos"]):
        if isinstance(item, dict) and isinstance(item.get("web_url"), str):
            urls.add(item["web_url"])
    for item in _json_list(row["photo_urls"]):
        if isinstance(item, str):
            urls.add(item)
    return urls


def _r2_keys(urls, base: str) -> set[str]:
    keys = set()
    for u in urls:
        if base and u.startswith(base + "/"):
            key = u[len(base) + 1:]
        elif u.startswith(R2_PREFIX):
            key = u
        else:
            continue
        if key.startswith(R2_PREFIX) and ".." not in key:
            keys.add(key)
            keys.add(key + ".thumb.jpg")
    return keys


def _local_names(urls) -> set[str]:
    return {u[len("/media/"):] for u in urls
            if u.startswith("/media/") and re.fullmatch(r"[0-9a-f]{32}\.\w+", u[7:])}


def plan(conn, broker, since, public_base):
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, status, photos, photo_urls FROM tg_listings"
        " WHERE broker_id=? AND created_at>=? ORDER BY created_at", (broker, since)).fetchall()
    ids = [r["id"] for r in rows]
    urls = set()
    for r in rows:
        urls |= _urls_of(r)
    keep_urls = set()
    for r in conn.execute("SELECT photos, photo_urls FROM tg_listings"
                          " WHERE NOT (broker_id=? AND created_at>=?)", (broker, since)):
        keep_urls |= _urls_of(r)
    shared = urls & keep_urls
    urls -= shared
    children = {}
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    for t in tables:
        if t == "tg_listings":
            continue
        cols = [c[1] for c in conn.execute(f'PRAGMA table_info("{t}")')]
        if "listing_id" in cols and ids:
            q = ",".join("?" * len(ids))
            n = conn.execute(f'SELECT COUNT(*) FROM "{t}" WHERE listing_id IN ({q})', ids).fetchone()[0]
            if n:
                children[t] = n
    drafts = [r[0] for r in conn.execute(
        "SELECT id FROM paste_drafts WHERE broker_id=? AND created_at>=?", (broker, since))]
    holds = [r[0] for r in conn.execute(
        "SELECT id FROM paste_photo_holds WHERE broker_id=? AND created_at>=?", (broker, since))]
    # Duplicate questions held for the trial's drafts (6/11: 21 were left
    # open after cleanup because this table was not covered).
    dup_holds = ([r[0] for r in conn.execute(
        "SELECT token FROM listing_duplicate_holds WHERE broker_id=? AND created_at>=?",
        (broker, since))] if "listing_duplicate_holds" in tables else [])
    return {"dup_holds": dup_holds, "listings": [(r["id"], r["status"]) for r in rows], "ids": ids,
            "children": children, "drafts": drafts, "holds": holds,
            "photo_urls": sorted(urls), "r2_keys": sorted(_r2_keys(urls, public_base)),
            "local": sorted(_local_names(urls)), "shared_kept": len(shared)}


def r2_delete(key: str) -> bool:
    """Delete one R2 object (a missing object counts as done)."""
    import photos
    if not os.environ.get("R2_ACCOUNT_ID"):
        # photos.py here is TrueNestTGT's copy; r2_account.txt lives only in the
        # production repo (6/11: run 1 and run 2 lost every R2 delete to this).
        prod_file = Path(PROD_DB).with_name("r2_account.txt")
        if prod_file.exists():
            os.environ["R2_ACCOUNT_ID"] = prod_file.read_text(encoding="utf-8").strip()
    account, token = photos._r2_account_id(), photos._r2_token()
    if not account or not token:
        return False
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/accounts/" + account + "/r2/buckets/"
        + photos._r2_bucket() + "/objects/" + key,
        method="DELETE", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30):
            return True
    except urllib.error.HTTPError as exc:
        return exc.code == 404
    except Exception:
        return False


def backup(src: str, dest: Path, tables_counts: dict) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    s = sqlite3.connect(src)
    d = sqlite3.connect(str(dest))
    with d:
        s.backup(d)
    s.close()
    d.close()
    chk = sqlite3.connect(f"file:{Path(dest).as_posix()}?mode=ro", uri=True)
    try:
        if chk.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("backup integrity_check failed")
        for t, n in tables_counts.items():
            got = chk.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
            if got != n:
                raise RuntimeError(f"backup row count mismatch in {t}: {got} != {n}")
    finally:
        chk.close()


def main(argv=None, r2_delete_fn=None, now=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--broker", type=int, required=True)
    ap.add_argument("--db")
    ap.add_argument("--notify-match", choices=["on", "off"])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backup-dir", default=str(BACKUP_DIR))
    a = ap.parse_args(argv)
    r2_delete_fn = r2_delete_fn or r2_delete
    path = db_path(a.db)
    since = parse_since(a.since)
    import photos
    base = photos._r2_public_base()
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    dest = Path(a.backup_dir) / f"tgtrial-{stamp}.db"

    ro = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
    try:
        p = plan(ro, a.broker, since, base)
        cur_notify = ro.execute("SELECT notify_match FROM brokers WHERE user_id=?",
                                (a.broker,)).fetchone()
        counts = {t: ro.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                  for t in ["tg_listings", "paste_drafts", "paste_photo_holds", *p["children"],
                            *(["listing_duplicate_holds"] if p["dup_holds"] else [])]}
    finally:
        ro.close()

    print(f"DB: {path}")
    print(f"broker {a.broker}, since {datetime.fromtimestamp(since):%Y-%m-%d %H:%M:%S} ({since:.0f})")
    print(f"căn: {len(p['ids'])}  mã: {', '.join(f'{i}({s})' for i, s in p['listings']) or '-'}")
    print(f"nháp dán: {len(p['drafts'])}  giữ ảnh: {len(p['holds'])}"
          f"  giữ tin trùng: {len(p['dup_holds'])}")
    print(f"dòng bảng con: {p['children'] or '-'}")
    print(f"ảnh (url): {len(p['photo_urls'])}  khoá R2 (gồm thumb): {len(p['r2_keys'])}"
          f"  tệp local: {len(p['local'])}  ảnh dùng chung với căn giữ lại (bỏ qua): {p['shared_kept']}")
    print(f"notify_match hiện tại: {cur_notify[0] if cur_notify else 'KHÔNG CÓ BROKER'}"
          + (f" -> sẽ đặt {a.notify_match}" if a.notify_match else ""))
    print(f"tệp sao lưu sẽ tạo: {dest}")
    if not a.apply:
        print("CHẠY KHÔ: không đổi gì. Thêm --apply để ghi.")
        return 0

    if p["ids"] or p["drafts"] or p["holds"] or p["dup_holds"]:
        backup(path, dest, counts)
        print(f"đã sao lưu và kiểm: {dest}")
        conn = sqlite3.connect(path, timeout=30)
        try:
            with conn:
                q = ",".join("?" * len(p["ids"]))
                for t in p["children"]:
                    conn.execute(f'DELETE FROM "{t}" WHERE listing_id IN ({q})', p["ids"])
                if p["ids"]:
                    conn.execute(f"DELETE FROM tg_listings WHERE broker_id=? AND id IN ({q})",
                                 [a.broker, *p["ids"]])
                    conn.execute("UPDATE brokers SET listings_count=MAX(listings_count-?,0)"
                                 " WHERE user_id=?", (len(p["ids"]), a.broker))
                for t, key in (("paste_drafts", "drafts"), ("paste_photo_holds", "holds")):
                    for i in p[key]:
                        conn.execute(f"DELETE FROM {t} WHERE id=? AND broker_id=?", (i, a.broker))
                for tok in p["dup_holds"]:
                    conn.execute("DELETE FROM listing_duplicate_holds WHERE token=? AND broker_id=?",
                                 (tok, a.broker))
        finally:
            conn.close()
        print("đã xoá dòng DB")
    ok = bad = 0
    for k in p["r2_keys"]:
        if r2_delete_fn(k):
            ok += 1
        else:
            bad += 1
    if p["r2_keys"]:
        print(f"R2: xoá {ok}, lỗi {bad}")
    folder = Path(os.environ.get("PHOTO_DIR") or Path(path).parent / "photos")
    gone = 0
    for n in p["local"]:
        for f in (folder / n, folder / (n + ".thumb.jpg")):
            if f.is_file():
                f.unlink()
                gone += 1
    if p["local"]:
        print(f"tệp local đã xoá: {gone}")
    if a.notify_match:
        conn = sqlite3.connect(path, timeout=30)
        with conn:
            conn.execute("UPDATE brokers SET notify_match=? WHERE user_id=?",
                         (1 if a.notify_match == "on" else 0, a.broker))
        conn.close()
        print(f"notify_match = {a.notify_match}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
