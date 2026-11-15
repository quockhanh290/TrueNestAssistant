"""Import real RentInDanang posts (with photos) into one existing broker's stock.

Reuses seed_test_db.py (sampling filter, AI reader with cost totals, field
massage) and the shared intake path ``write_core.submit_listing``.

Dry run unless ``--yes``.  A database file named broker_bot.db needs ``--yes``
and is backed up (sqlite3 backup API) before any write.  The broker must
already exist.  ``--delete-manifest`` soft-deletes exactly the listings a
previous run wrote to its manifest, through the same status function the bot's
"delete" button uses.
"""

from __future__ import annotations
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import logging
import os
from pathlib import Path
import random
import sqlite3
import sys
import unicodedata
import urllib.request

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import seed_test_db  # noqa: E402  (no app module is imported at module level)

CHANGED_BY = "admin"          # a label already in db.listings.CHANGE_SOURCES
MAX_PHOTOS = 6
FETCH_TIMEOUT = 20
FETCH_UA = "Mozilla/5.0 (TrueNest rid_import_broker)"   # R2 answers 403 to urllib's default
KEY_DIRS = (REPO_ROOT, Path("D:/TrueNest/TrueNestAssistant"))
REAL_DB_NAME = "broker_bot.db"
SOURCE_DB = seed_test_db.SOURCE_DB


# ----------------------------------------------------------------- selection
def _image_urls(raw):
    try:
        urls = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [u for u in urls if isinstance(u, str) and "r2.dev" in u]


def _district_key(value):
    """'Hải Châu' and 'Hai Chau' are one district in RID's district_std."""
    text = unicodedata.normalize("NFD", (value or "").strip())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").casefold() or "(none)"


def read_candidates(source_db=None):
    source_db = Path(source_db or SOURCE_DB)
    uri = source_db.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = conn.execute(
            "SELECT id, full_text, excerpt, district_std, image_urls FROM listings "
            "WHERE image_urls LIKE '%r2.dev%' AND dup_of IS NULL "
            "AND price_vnd IS NOT NULL ORDER BY id").fetchall()
    out = []
    for rid, full_text, excerpt, district, images in rows:
        text = (full_text or "").strip() or (excerpt or "").strip()
        urls = _image_urls(images)
        if text and urls:
            out.append({"rid": rid, "text": text, "district": _district_key(district),
                        "image_urls": urls})
    return out


def _quotas(sizes, limit):
    """Proportional quota per group, each group >= 1 (largest remainder)."""
    total = sum(sizes.values())
    quota = {k: 1 for k in sizes}
    spare = limit - len(sizes)
    if spare <= 0:
        return quota
    exact = {k: spare * v / total for k, v in sizes.items()}
    for k in sizes:
        quota[k] += int(exact[k])
    left = limit - sum(quota.values())
    for k in sorted(sizes, key=lambda k: (-(exact[k] - int(exact[k])), k))[:left]:
        quota[k] += 1
    return {k: min(v, sizes[k]) for k, v in quota.items()}


def select_posts(candidates, limit, seed):
    """Seeded random sample spread over districts in proportion to their size."""
    rng = random.Random(seed)
    groups = defaultdict(list)
    for item in candidates:
        groups[item["district"]].append(item)
    limit = min(limit, len(candidates))
    names = sorted(groups)
    if limit < len(names):                      # fewer slots than districts
        names = sorted(rng.sample(names, limit))
    quota = _quotas({k: len(groups[k]) for k in names}, limit)
    picked = []
    for name in names:
        picked.extend(rng.sample(groups[name], quota[name]))
    return picked


# ------------------------------------------------------------------ database
def is_real_db(path):
    return Path(path).name.casefold() == REAL_DB_NAME


def _count_listings(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        return conn.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0]
    finally:
        conn.close()


def count_live(db_path, broker_id):
    conn = sqlite3.connect(str(db_path))
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM tg_listings WHERE broker_id=? AND status!='deleted'",
            (broker_id,)).fetchone()[0]
    finally:
        conn.close()


def backup_db(db_path):
    """Copy the database with the sqlite3 backup API and verify the row count."""
    db_path = Path(db_path)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = db_path.with_name(f"{db_path.name}.bak-rid-{stamp}")
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(target))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    before, after = _count_listings(db_path), _count_listings(target)
    if before != after:
        raise RuntimeError(f"backup mismatch: tg_listings {before} vs {after}")
    print(f"backup: {target} (tg_listings {after} = {before})")
    return target


# -------------------------------------------------------------------- photos
def _sniff_type(data, declared):
    """R2 serves these files as application/octet-stream; go by the magic bytes."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"\x89PNG":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return declared or "image/jpeg"


def _fetch_image(url):
    """Download one public R2 image; one retry.  Returns (bytes, content_type) or None."""
    for _attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": FETCH_UA})
            with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
                data = resp.read()
                return data, _sniff_type(data, resp.headers.get_content_type())
        except Exception:
            continue
    return None


def _fetch_and_store(url):
    from media import photos
    got = _fetch_image(url)
    if not got:
        return None
    stored = photos.store_photo_bytes(got[0], got[1])
    if not stored or not stored[0]:
        return None
    return stored            # (url, dhash, phash)


def fetch_and_store_all(urls):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(_fetch_and_store, urls[:MAX_PHOTOS]))


def attach_and_submit(listing_id, broker_id, urls, db, listing_photos, write_core):
    """Store photos the way the web upload does, then re-run the shared submit."""
    results = fetch_and_store_all(urls)
    ok = [r for r in results if r]
    entries = []
    for url, _dh, _ph in ok:
        entries = listing_photos.add_entry(entries, web_url=url)
    if entries:
        db.update_listing(listing_id, photos=entries)
        for url, dhash, phash in ok:
            db.add_photo_hash(listing_id, url, dhash, phash)
    submitted = write_core.submit_listing(
        broker_id, listing_id, source="bot", changed_by=CHANGED_BY,
        duplicate_action="ask", check_missing=True)
    return len(ok), len(results) - len(ok), submitted


def _random_value(field, rng, listing, broker_phone):
    """A value inside the field's valid domain; None when no honest value exists."""
    import datetime
    from listings import listing_codes
    from geo import locations
    parsed = listing.get("parsed") or {}
    if field == "pet_policy":
        return rng.choice(listing_codes.codes("pet_policy"))
    if field == "furnishing":
        return rng.choice(listing_codes.codes("furnishing"))
    if field == "property_type":
        return rng.choice(listing_codes.codes("property_type"))
    if field == "deposit_months":
        return rng.choice([1, 2])
    if field == "min_lease_months":
        return rng.choice([1, 3, 6, 12])
    if field == "bedrooms":
        return rng.randint(1, 3)
    if field == "bathrooms":
        return rng.randint(1, max(1, int(parsed.get("bedrooms") or 1)))
    if field == "available_from":
        return (datetime.date.today() + datetime.timedelta(days=rng.randint(0, 30))).isoformat()
    if field == "primary_phone":
        return broker_phone or None            # never invent a phone number
    if field == "district":
        try:
            found = locations.client_street_district(listing.get("raw_text") or "")
        except Exception:
            found = None
        return found if found in locations.OLD_DISTRICTS else rng.choice(locations.OLD_DISTRICTS)
    if field == "price_vnd":
        return rng.randrange(5_000_000, 20_000_001, 500_000)
    return None                                # photos: cannot be made up


def fill_random(listing_id, broker_id, rng, db, listing_rules, write_core):
    """Fill every missing required field through the shared edit path.

    Returns (filled {field: value}, stuck [field]).  The last field filled makes
    ``edit_listing_field`` re-run the normal submit, so the status is the real one.
    """
    broker_phone = (db.get_broker(broker_id) or {}).get("phone")
    filled, stuck = {}, []
    for _round in range(len(listing_rules.REQUIRED_LISTING_FIELDS)):
        listing = db.get_listing(listing_id)
        todo = [m["field"] for m in listing_rules.missing_required_fields(listing)
                if m["field"] not in stuck]
        if not todo:
            break
        field = todo[0]
        value = _random_value(field, rng, listing, broker_phone)
        res = (listing_rules.edit_listing_field(broker_id, listing_id, field, value,
                                                source=CHANGED_BY)
               if value is not None else {"ok": False})
        if res.get("ok"):
            filled[field] = value
        else:
            stuck.append(field)
    listing = db.get_listing(listing_id)
    if (listing and listing.get("status") == "pending_info" and not stuck
            and not listing_rules.missing_required_fields(listing)):
        write_core.submit_listing(broker_id, listing_id, source="bot", changed_by=CHANGED_BY,
                                  duplicate_action="ask", check_missing=True)
    return filled, stuck


def load_ai_env():
    """Same files start-all.ps1 reads; never printed.  True when a key is present."""
    for var, name in (("ANTHROPIC_API_KEY", "anthropic_key.txt"),
                      ("ANTHROPIC_WORKSPACE_ID", "anthropic_workspace.txt")):
        if os.environ.get(var, "").strip():
            continue
        for folder in KEY_DIRS:
            f = folder / name
            if f.is_file() and f.read_text(encoding="utf-8").strip():
                os.environ[var] = f.read_text(encoding="utf-8").strip()
                break
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


# ------------------------------------------------------------------ commands
def _args(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", required=True, type=Path)
    p.add_argument("--broker", required=True, type=int, help="Telegram id of an existing broker")
    p.add_argument("--limit", type=int)
    p.add_argument("--seed", type=int)
    p.add_argument("--yes", action="store_true")
    p.add_argument("--fill-random", action="store_true",
                   help="fill missing required fields with seeded random valid values")
    p.add_argument("--manifest", type=Path)
    p.add_argument("--delete-manifest", type=Path)
    a = p.parse_args(argv)
    if a.delete_manifest is None:
        if a.limit is None or a.seed is None or a.manifest is None:
            p.error("--limit, --seed and --manifest are required for an import")
        if not 1 <= a.limit <= seed_test_db.MAX_POSTS:
            p.error(f"--limit must be between 1 and {seed_test_db.MAX_POSTS}")
    if not a.db.exists():
        p.error(f"--db {a.db} does not exist")
    return a


def _bootstrap(db_path):
    os.environ["BOT_DB_PATH"] = str(db_path)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from core import config
    config.DB_PATH = str(db_path)          # config reads the env once at import


def _require_broker(broker_id, db):
    if not db.get_broker(broker_id):
        print(f"ERROR: broker {broker_id} is not in the brokers table of this DB; "
              "nothing was written (this tool never creates brokers).")
        return False
    return True


def delete_manifest(args):
    db_path = args.db.resolve()
    _bootstrap(db_path)
    import db
    from db import listing_rules
    if not _require_broker(args.broker, db):
        return 2
    manifest = json.loads(Path(args.delete_manifest).read_text(encoding="utf-8"))
    if manifest.get("broker") != args.broker:
        print(f"ERROR: manifest broker {manifest.get('broker')} != --broker {args.broker}")
        return 2
    ids = list(manifest.get("listing_ids") or [])
    print(f"live listings of broker {args.broker}: {count_live(db_path, args.broker)}")
    print(f"manifest lists {len(ids)} listings to delete")
    if not args.yes:
        if is_real_db(db_path):
            print("dry run: broker_bot.db needs --yes")
        else:
            print("dry run: add --yes to delete")
        return 0
    if is_real_db(db_path):
        backup_db(db_path)
    result = Counter()
    for lid in ids:
        res = listing_rules.change_listing_status(
            args.broker, lid, "deleted", source=CHANGED_BY)
        result[res.get("kind") if res.get("ok") else "failed:" + str(res.get("kind"))] += 1
    print("delete results:", dict(result))
    print(f"live listings of broker {args.broker}: {count_live(db_path, args.broker)}")
    return 0


def run_import(args):
    db_path = args.db.resolve()
    real = is_real_db(db_path)
    _bootstrap(db_path)
    import db
    from db import listing_rules
    from ai import listing_ai
    from media import listing_photos
    from intake import parser as listing_parser
    from listings import write_core
    from core.utils import content_hash_for_listing

    if not _require_broker(args.broker, db):
        return 2
    picked = select_posts(read_candidates(), args.limit, args.seed)
    rows = [(p["rid"], p["text"]) for p in picked]
    meta = {p["rid"]: p for p in picked}
    accepted, refused = seed_test_db._partition_posts(rows, listing_parser)
    print(f"posts drawn: {len(rows)}; to read with AI: {len(accepted)}")
    print("districts drawn:", dict(sorted(Counter(p["district"] for p in picked).items())))
    seed_test_db._print_refusals(refused)
    print(f"estimated AI cost: ${len(accepted) * seed_test_db.ESTIMATED_COST_PER_POST:.3f}")
    print(f"broker live listings now: {count_live(db_path, args.broker)}")
    if not args.yes:
        print("dry run: add --yes to import" +
              (" (required for broker_bot.db)" if real else ""))
        return 0
    if not load_ai_env():
        print("ERROR: no ANTHROPIC_API_KEY (env or anthropic_key.txt); refusing to "
              "import with parser fallback only.")
        return 2
    if real:
        backup_db(db_path)

    totals = seed_test_db._CallTotals()
    old_level = listing_ai.log.level
    listing_ai.log.setLevel(logging.INFO)
    listing_ai.log.addHandler(totals)
    try:
        read_results, ai_calls, ai_failures = seed_test_db._read_with_totals(
            accepted, listing_ai,
            photo_count=lambda row: min(MAX_PHOTOS, len(meta[row[0]]["image_urls"])))
    finally:
        listing_ai.log.removeHandler(totals)
        listing_ai.log.setLevel(old_level)

    created, by_status, filled_names, stuck_all = [], Counter(), Counter(), Counter()
    skipped = Counter(refused)
    photos_ok = photos_bad = 0
    try:
        for n, ((rid, text), result) in enumerate(read_results, 1):
            cap = listing_rules.listing_cap_refusal(args.broker)
            if cap:
                skipped[cap["kind"]] += 1
                continue
            try:
                saved = seed_test_db._create_listing(
                    text, result, listing_rules, write_core, content_hash_for_listing,
                    broker_id=args.broker, changed_by=CHANGED_BY)
                if not saved.get("ok"):
                    skipped[saved.get("kind", "unknown write refusal")] += 1
                    continue
                lid = saved["listing_id"]
                good, bad, final = attach_and_submit(
                    lid, args.broker, meta[rid]["image_urls"], db, listing_photos, write_core)
                photos_ok += good
                photos_bad += bad
            except Exception as exc:
                skipped[f"write failure: {type(exc).__name__}"] += 1
                continue
            filled, stuck = {}, []
            if args.fill_random:
                filled, stuck = fill_random(
                    lid, args.broker, random.Random(args.seed + len(created)),
                    db, listing_rules, write_core)
                filled_names.update(filled.keys())
                stuck_all.update(stuck)
            status = (db.get_listing(lid) or {}).get("status", "?")
            by_status[status] += 1
            created.append({"listing_id": lid, "rid": rid, "status": status,
                            "submit_kind": final.get("kind"), "photos": good,
                            "filled_random": filled, "stuck_fields": stuck})
            if n % 50 == 0:
                print(f"processed {n}/{len(read_results)}; created {len(created)}")
    finally:
        manifest = {
            "broker": args.broker, "seed": args.seed, "limit": args.limit,
            "db": str(db_path),
            "created_at": dt.datetime.now().isoformat(timespec="seconds"),
            "listing_ids": [c["listing_id"] for c in created],
            "rid_ids": [c["rid"] for c in created],
            "items": created,
        }
        Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
        Path(args.manifest).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"listings created: {len(created)}; by status (after fill): {dict(by_status)}")
    if args.fill_random:
        print(f"random fields filled by name: {dict(filled_names)}")
        print(f"fields that could not be filled: {dict(stuck_all)}")
    print("not created:")
    seed_test_db._print_refusals(skipped)
    print(f"photos stored: {photos_ok}; photo failures: {photos_bad}")
    print(f"AI calls: {ai_calls}; AI failures (parser fallback): {ai_failures}")
    print(f"total AI cost: ${totals.cost_usd:.6f}")
    print(f"manifest: {args.manifest}")
    print(f"broker live listings now: {count_live(db_path, args.broker)}")
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = _args(argv)
    return delete_manifest(args) if args.delete_manifest else run_import(args)


if __name__ == "__main__":
    sys.exit(main())
