"""Seed an isolated TrueNest database from real RentInDanang posts.

Dry-run by default.  Pass ``--yes`` to make the AI calls and write the DB.
The source database is always opened read-only.
"""

from __future__ import annotations
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import logging
import os
from pathlib import Path
import random
import re
import sqlite3
import sys
import threading


SOURCE_DB = Path("D:/RentInDanang/rental-leads/rental.db")
BROKER_ID = 900000001
BROKER_NAME = "Môi giới thử RID"
ESTIMATED_COST_PER_POST = 0.008
MAX_POSTS = 300
_COST_RE = re.compile(r"\bcost_usd=([0-9]+(?:\.[0-9]+)?)")
REPO_ROOT = Path(__file__).resolve().parents[2]


class _CallTotals(logging.Handler):
    """Collect the cost figures emitted by listing_ai without printing logs."""

    def __init__(self) -> None:
        super().__init__()
        self.cost_usd = 0.0
        self._lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        match = _COST_RE.search(record.getMessage())
        if match:
            with self._lock:
                self.cost_usd += float(match.group(1))


def _args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--limit", required=True, type=int)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--yes", action="store_true",
                        help="perform AI calls and create the database")
    parser.add_argument("--force", action="store_true",
                        help="replace an existing output database")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= MAX_POSTS:
        parser.error(f"--limit must be between 1 and {MAX_POSTS}")
    if args.out.name.casefold() == "broker_bot.db":
        parser.error("refusing to use broker_bot.db as --out")
    if args.out.exists() and not args.force:
        parser.error("--out already exists; pass --force to replace it")
    return args


def _read_sample(limit: int, seed: int) -> list[tuple[int, str]]:
    uri = SOURCE_DB.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = [(row[0], row[1] or "") for row in conn.execute(
            "SELECT id, full_text FROM listings ORDER BY id")]
    if limit > len(rows):
        raise RuntimeError(f"source has only {len(rows)} posts")
    return random.Random(seed).sample(rows, limit)


def _partition_posts(rows, listing_parser):
    accepted = []
    refused = Counter()
    for rid, text in rows:
        kind, reason = listing_parser.intake_verdict(text)
        if kind == "listing":
            accepted.append((rid, text))
        else:
            refused[reason] += 1
    return accepted, refused


def _print_refusals(refused: Counter) -> None:
    total = sum(refused.values())
    print(f"posts refused: {total}")
    for reason, count in sorted(refused.items(), key=lambda item: (-item[1], item[0])):
        print(f"  {reason}: {count}")


def _read_with_totals(rows, listing_ai, photo_count=None):
    calls = 0
    failures = 0
    lock = threading.Lock()
    original_call = listing_ai._call_model

    def counted_call(text, **kwargs):
        nonlocal calls, failures
        result = original_call(text, **kwargs)
        with lock:
            calls += 1
            if result is None:
                failures += 1
        return result

    listing_ai._call_model = counted_call
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(
                lambda row: (row, listing_ai.read_listing(
                    row[1], photo_count=photo_count(row) if photo_count else 0)),
                rows,
            ))
    finally:
        listing_ai._call_model = original_call
    return results, calls, failures


def _create_listing(text, result, listing_rules, write_core, content_hash_for_listing,
                    broker_id=BROKER_ID, changed_by=None):
    fields = dict(result["fields"])
    fields, _area_notice = listing_rules.listing_area_notice(fields, broker_id)
    guessed = [
        field for field in listing_rules.guessed_area_fields(result.get("confidence"))
        if fields.get(field)
    ]
    if guessed:
        fields["guessed_fields"] = guessed
    else:
        fields.pop("guessed_fields", None)
    return write_core.submit_listing(
        broker_id,
        raw_text=text,
        photos=[],
        parsed=fields,
        missing_fields=result["missing"],
        content_hash=content_hash_for_listing([text], []),
        source="bot",
        changed_by=changed_by,
        duplicate_action="new",
        lenient=True,
        check_missing=True,
    )


def main(argv: list[str] | None = None) -> int:
    args = _args(argv)
    out = args.out.resolve()
    os.environ["BOT_DB_PATH"] = str(out)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    import db
    from db import listing_rules
    from db import migrate
    from ai import listing_ai
    from intake import parser as listing_parser
    from listings import write_core
    from core.utils import content_hash_for_listing

    rows = _read_sample(args.limit, args.seed)
    accepted, refused = _partition_posts(rows, listing_parser)
    print(f"posts drawn: {len(rows)}")
    print(f"posts to read: {len(accepted)}")
    _print_refusals(refused)
    print(f"estimated AI cost: ${len(accepted) * ESTIMATED_COST_PER_POST:.3f}")
    if not args.yes:
        print("dry run: add --yes to create the database")
        return 0

    if out.exists():
        out.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)
    migrate.main(str(out))
    db.get_or_create_broker(BROKER_ID, display_name=BROKER_NAME, path=str(out))
    db.set_tier(BROKER_ID, "premium", days=0, path=str(out))

    cost_totals = _CallTotals()
    old_log_level = listing_ai.log.level
    listing_ai.log.setLevel(logging.INFO)
    listing_ai.log.addHandler(cost_totals)
    try:
        read_results, ai_calls, ai_failures = _read_with_totals(accepted, listing_ai)
    finally:
        listing_ai.log.removeHandler(cost_totals)
        listing_ai.log.setLevel(old_log_level)

    created = 0
    runtime_refused = Counter(refused)
    for _row, ((rid, text), result) in enumerate(read_results, 1):
        cap = listing_rules.listing_cap_refusal(BROKER_ID, path=str(out))
        if cap:
            runtime_refused[cap["kind"]] += 1
            continue
        try:
            saved = _create_listing(
                text, result, listing_rules, write_core, content_hash_for_listing)
        except Exception as exc:
            runtime_refused[f"write failure: {type(exc).__name__}"] += 1
            continue
        if saved.get("ok"):
            created += 1
        else:
            runtime_refused[saved.get("kind", "unknown write refusal")] += 1
        if _row % 50 == 0:
            print(f"processed {_row}/{len(read_results)}; listings created: {created}")

    print(f"listings created: {created}")
    _print_refusals(runtime_refused)
    print(f"AI calls: {ai_calls}")
    print(f"AI failures (parser fallback): {ai_failures}")
    print(f"total AI cost: ${cost_totals.cost_usd:.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
