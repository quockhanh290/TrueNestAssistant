"""Build the isolated RID load/device-trial database."""

from __future__ import annotations
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))

import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sys


REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Reuse the existing, reviewed RID source/sample and bot-write workflows.
from scripts.dev import seed_test_db as seed_db


SAFE_ROOT = Path("C:/tmp/rid_testdb")
SOURCE_CASES = Path("D:/TrueNest/TrueNestAssistant/.coord/tgtrial/rid50/cases.jsonl")
DEFAULT_OUT = SAFE_ROOT / "rid_test.db"
DEFAULT_LIMIT = 300
MAX_POSTS = 400
DEFAULT_SEED = 50
MAX_COST_USD = 5.0
MAX_AI_ERROR_RATE = 0.10
ESTIMATED_COST_PER_POST = seed_db.ESTIMATED_COST_PER_POST
_USAGE_RE = re.compile(
    r"input_tokens=(\d+) output_tokens=(\d+) cost_usd=([0-9.]+)"
)


def validate_output_path(value: str | Path) -> Path:
    """Return a resolved output path, rejecting every path outside scratch."""
    root = SAFE_ROOT.resolve()
    out = Path(value).resolve()
    try:
        out.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"output must be under {root}") from exc
    if out == root or out.suffix.casefold() != ".db":
        raise ValueError("output must be a .db file under the scratch directory")
    return out


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--dry-run", action="store_true",
                        help="build with the deterministic parser and no AI calls")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= MAX_POSTS:
        parser.error(f"--limit must be between 1 and {MAX_POSTS}")
    try:
        args.out = validate_output_path(args.out)
    except ValueError as exc:
        parser.error(str(exc))
    return args


class UsageCapture(logging.Handler):
    """Capture the token/cost line emitted by one listing_ai call."""

    def __init__(self) -> None:
        super().__init__()
        self.input_tokens = 0
        self.output_tokens = 0
        self.cost_usd = 0.0

    def emit(self, record: logging.LogRecord) -> None:
        match = _USAGE_RE.search(record.getMessage())
        if match:
            self.input_tokens += int(match.group(1))
            self.output_tokens += int(match.group(2))
            self.cost_usd += float(match.group(3))


def _read_one(text: str, listing_ai) -> tuple[dict, bool, UsageCapture]:
    usage = UsageCapture()
    original_call = listing_ai._call_model
    called = False
    ai_used = False

    def tracked_call(value, **kwargs):
        nonlocal called, ai_used
        called = True
        result = original_call(value, **kwargs)
        ai_used = isinstance(result, dict)
        return result

    listing_ai._CACHE.clear()
    listing_ai._call_model = tracked_call
    old_level = listing_ai.log.level
    listing_ai.log.setLevel(logging.INFO)
    listing_ai.log.addHandler(usage)
    try:
        result = listing_ai.read_listing(text, photo_count=0)
    finally:
        listing_ai.log.removeHandler(usage)
        listing_ai.log.setLevel(old_level)
        listing_ai._call_model = original_call
    return result, bool(called and ai_used), usage


def _case_rows(path: Path) -> list[tuple[str, str]]:
    """Load the mandatory RID cases without changing their decoded text."""
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    rows = [(case["id"], case["text"]) for case in cases]
    hashes = [hashlib.sha256(text.encode("utf-8")).digest() for _case_id, text in rows]
    if len(set(hashes)) != len(hashes):
        raise RuntimeError("answer-key cases contain duplicate raw text")
    return rows


def _rows_for_build(limit: int, seed: int, cases_path: Path) -> tuple[
        list[tuple[object, str]], set[object]]:
    """Put every key case first, then fill to limit with unique random posts."""
    mandatory = _case_rows(cases_path)
    if len(mandatory) > limit:
        raise RuntimeError(
            f"--limit {limit} is smaller than {len(mandatory)} mandatory cases")
    seen = {hashlib.sha256(text.encode("utf-8")).digest()
            for _case_id, text in mandatory}
    rows: list[tuple[object, str]] = list(mandatory)
    candidates = seed_db._read_sample(limit, seed)
    for rid, text in candidates:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        if digest in seen:
            continue
        seen.add(digest)
        rows.append((rid, text))
        if len(rows) == limit:
            break
    if len(rows) != limit:
        raise RuntimeError(f"could select only {len(rows)} unique posts for --limit {limit}")
    return rows, {case_id for case_id, _text in mandatory}


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out = validate_output_path(args.out)  # Safety gate before any app import.
    os.environ["BOT_DB_PATH"] = str(out)
    os.environ["LISTING_AI"] = "0" if args.dry_run else "1"

    import db
    from db import listing_rules, migrate
    from ai import listing_ai
    from intake import parser as listing_parser
    from listings import write_core
    from core.utils import content_hash_for_listing

    estimated = args.limit * ESTIMATED_COST_PER_POST
    if estimated > MAX_COST_USD:
        print(f"STOP estimated cost ${estimated:.3f} exceeds ${MAX_COST_USD:.2f}")
        return 2

    try:
        rows, mandatory_ids = _rows_for_build(
            args.limit, args.seed, SOURCE_CASES)
    except RuntimeError as exc:
        print(f"STOP {exc}")
        return 2
    random_rows = [row for row in rows if row[0] not in mandatory_ids]
    accepted_random, refused = seed_db._partition_posts(random_rows, listing_parser)
    accepted_ids = mandatory_ids | {rid for rid, _text in accepted_random}
    accepted_count = len(mandatory_ids) + len(accepted_random)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    migrate.main(str(out))
    db.get_or_create_broker(seed_db.BROKER_ID, display_name=seed_db.BROKER_NAME,
                            path=str(out))
    db.set_tier(seed_db.BROKER_ID, "premium", days=0, path=str(out))

    ok = fail = ai_used_count = ai_errors = ai_calls = 0
    input_tokens = output_tokens = 0
    cost_usd = 0.0
    for rid, text in rows:
        if rid not in accepted_ids:
            fail += 1
            print(f"post={rid} ok=no ai_used=no input_tokens=0 output_tokens=0")
            continue
        call_counted = False
        try:
            result, ai_used, usage = _read_one(text, listing_ai)
            if not args.dry_run:
                ai_calls += 1
                call_counted = True
                if not ai_used:
                    ai_errors += 1
            ai_used_count += int(ai_used)
            input_tokens += usage.input_tokens
            output_tokens += usage.output_tokens
            cost_usd += usage.cost_usd
            saved = seed_db._create_listing(
                text, result, listing_rules, write_core, content_hash_for_listing)
            saved_ok = bool(saved.get("ok"))
            ok += int(saved_ok)
            fail += int(not saved_ok)
            print(
                f"post={rid} ok={'yes' if saved_ok else 'no'} "
                f"ai_used={'yes' if ai_used else 'no'} "
                f"input_tokens={usage.input_tokens} "
                f"output_tokens={usage.output_tokens}"
            )
        except Exception as exc:
            fail += 1
            if not args.dry_run and not call_counted:
                ai_calls += 1
                ai_errors += 1
            print(
                f"post={rid} ok=no ai_used=no input_tokens=0 output_tokens=0 "
                f"error={type(exc).__name__}"
            )
        if (not args.dry_run and ai_calls
                and ai_errors / ai_calls > MAX_AI_ERROR_RATE):
            print(
                f"STOP AI errors {ai_errors}/{ai_calls} "
                f"({ai_errors / ai_calls:.1%}) exceed {MAX_AI_ERROR_RATE:.0%}"
            )
            break

    print(
        f"TOTAL drawn={len(rows)} accepted={accepted_count} ok={ok} fail={fail} "
        f"ai_used={ai_used_count} ai_errors={ai_errors}/{ai_calls} "
        f"input_tokens={input_tokens} output_tokens={output_tokens} "
        f"cost_usd={cost_usd:.6f} estimated_cost_usd={estimated:.3f}"
    )
    if refused:
        seed_db._print_refusals(refused)
    return 2 if (not args.dry_run and ai_calls
                 and ai_errors / ai_calls > MAX_AI_ERROR_RATE) else 0


if __name__ == "__main__":
    raise SystemExit(main())
