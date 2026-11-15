#!/usr/bin/env python3
"""Dry-run (or carefully copied apply) migration for legacy listing codes.

The mapping intentionally delegates recognition to the same parser/code-table
helpers used by listing writes.  It never replaces a value already accepted as
a current code and leaves unmatched legacy text in place.
"""
from __future__ import annotations
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))

import argparse
import json
import shutil
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from listings.listing_codes import availability, codes, match_field, pet_policy  # noqa: E402
from intake.parser import parse_deposit_lease, parse_furnishing  # noqa: E402
from listings.feat_write import FURN_VI  # noqa: E402


CODED_FIELDS = ("amenities", "furnishing", "pet_policy", "lease_type",
                "deposit_months", "electricity_unit", "water_unit", "view",
                "availability")
MATCH_FIELDS = frozenset({"amenities", "furnishing", "pet_policy", "lease_type",
                          "deposit_months", "electricity_unit", "water_unit", "view"})
TEXT_READER_FIELD = {"deposit_months": "deposit"}


def _valid(field, value):
    if field == "furnishing":
        return value in {"full", "basic", "empty"}
    if field == "deposit_months":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if field == "availability":
        return availability({}, value).get("ok", False)
    return str(value).strip().lower() in codes(field)


def _matches(field, value):
    return list(dict.fromkeys(hit["code"] for hit in match_field(field, str(value))))


def _migrate_scalar(field, value):
    """Return (new value, mapped, unknown); no recognition rule lives here."""
    if value in (None, ""):
        return value, False, False
    if field == "view" and isinstance(value, (list, tuple)):
        if all(_valid(field, item) for item in value):
            return list(value), False, False
        found = []
        for item in value:
            if _valid(field, item):
                found.append(item)
            else:
                found.extend(_matches(field, item))
        return (list(dict.fromkeys(found)) if found else value), bool(found), not bool(found)
    if _valid(field, value):
        return value, False, False
    if field == "furnishing":
        code, _confidence = parse_furnishing(str(value))
        return (code if code else value), bool(code), not bool(code)
    if field == "deposit_months":
        parsed = parse_deposit_lease(str(value)).get("deposit_months")
        code = parsed[0] if parsed else None
        return (code if code is not None else value), code is not None, code is None
    hits = _matches(field, value)
    if not hits:
        return value, False, True
    # Single-value fields use the first deterministic hit.  A multi-view text
    # is represented as a list so no recognised view is lost.
    return (hits if field == "view" and len(hits) > 1 else hits[0]), True, False


def _text_hits(field, raw_text, description):
    """Code hits in priority order: original post first, description second."""
    found = []
    for source, text in (("raw_text", raw_text), ("description", description)):
        if not text:
            continue
        for hit in match_field(TEXT_READER_FIELD.get(field, field), str(text)):
            # Deposit's code only says which field it belongs to.  It is not a
            # month count.  Until the reader supplies an explicit months or
            # amount value, leaving the field empty is safer than inventing 1.
            code = hit.get("months", hit.get("amount")) if field == "deposit_months" else hit["code"]
            if code is None or isinstance(code, bool):
                continue
            if field == "deposit_months":
                try:
                    code = float(code)
                except (TypeError, ValueError):
                    continue
                if not 0 <= code <= 12:
                    continue
                code = int(code) if code.is_integer() else code
            snippet = str(text)[hit["span"][0]:hit["span"][1]]
            item = (code, snippet, source)
            if item not in found:
                found.append(item)
    return found


def _empty(value):
    return value is None or value == "" or value == []


def _show_code(value):
    """Render scalar and multi-value codes without assuming they are strings."""
    if isinstance(value, (list, tuple)):
        return ", ".join(_show_code(item) for item in value)
    return str(value)


def _code_items(value):
    """Flatten a code value for label lookup while preserving report display."""
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _code_items(item)
    else:
        yield value


def migrate_parsed(parsed, status=None, raw_text=""):
    """Build a migrated parsed object and per-field outcomes without mutation."""
    before = dict(parsed or {})
    after = dict(before)
    outcomes = []

    amenities = before.get("amenities")
    if isinstance(amenities, (list, tuple)):
        new_items, mapped_any, unknown = [], False, False
        for item in amenities:
            if _valid("amenities", item):
                new_items.append(item)
                continue
            hits = _matches("amenities", item)
            if hits:
                new_items.extend(hits)
                mapped_any = True
            else:
                # The write path's Khác bucket is the retained free-text item:
                # it stays in the amenities list rather than being discarded.
                new_items.append(item)
                unknown = True
        new_items = list(dict.fromkeys(new_items))
        after["amenities"] = new_items
        outcomes.append(("amenities", amenities, new_items, mapped_any, unknown))
    elif amenities not in (None, ""):
        value, mapped, unknown = _migrate_scalar("amenities", amenities)
        new_items = [value] if not isinstance(value, list) else value
        after["amenities"] = new_items
        outcomes.append(("amenities", amenities, new_items, mapped, unknown))

    # Legacy boolean policy remains intact; add its coded peer only when a
    # valid pet_policy is not already present.
    if "pet_policy" in before:
        value, mapped, unknown = _migrate_scalar("pet_policy", before["pet_policy"])
        after["pet_policy"] = value
        outcomes.append(("pet_policy", before["pet_policy"], value, mapped, unknown))
    elif "pet_friendly" in before:
        value = pet_policy(before["pet_friendly"])
        if value:
            after["pet_policy"] = value
        outcomes.append(("pet_policy", before["pet_friendly"], value or before["pet_friendly"],
                         bool(value), not bool(value)))

    for field in ("furnishing", "lease_type", "deposit_months",
                  "electricity_unit", "water_unit", "view"):
        if field not in before:
            continue
        value, mapped, unknown = _migrate_scalar(field, before[field])
        after[field] = value
        outcomes.append((field, before[field], value, mapped, unknown))

    text_fills = []
    for field in MATCH_FIELDS:
        # A structured value (including one normalised just above) always wins
        # over an inferred text value.  This is especially important for a
        # deposit: a raw-text amount or month count must never replace one.
        if not _empty(after.get(field)):
            continue
        hits = _text_hits(field, raw_text, before.get("description"))
        if not hits:
            continue
        if field == "amenities":
            value = list(dict.fromkeys(hit[0] for hit in hits))
        elif field == "view" and len(hits) > 1:
            value = list(dict.fromkeys(hit[0] for hit in hits))
        else:
            value = hits[0][0]
        after[field] = value
        outcomes.append((field, before.get(field), value, True, False))
        text_fills.extend({"field": field, "code": code, "snippet": snippet,
                           "source": source}
                          for code, snippet, source in hits)

    # Availability is read through its canonical helper and is intentionally
    # report-only: status and all other non-coded columns must never change.
    state = availability(before, status)
    outcomes.append(("availability", state["state"], state["state"], False,
                     state["state"] == "unknown"))
    return after, outcomes, text_fills


def inspect(path):
    uri = f"file:{Path(path).resolve().as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = conn.execute("SELECT id, status, raw_text, parsed FROM tg_listings ORDER BY id").fetchall()
    stats = {field: Counter() for field in CODED_FIELDS}
    examples = defaultdict(list)
    changes, unsafe = [], []
    plans = []
    review = []
    for listing_id, status, raw_text, raw in rows:
        try:
            parsed = json.loads(raw or "{}")
        except json.JSONDecodeError:
            parsed = {}
        after, outcomes, text_fills = migrate_parsed(parsed, status, raw_text)
        if after != parsed:
            changes.append(listing_id)
        plans.append((listing_id, raw, parsed, after, text_fills))
        for field in dict.fromkeys(fill["field"] for fill in text_fills):
            field_fills = [fill for fill in text_fills if fill["field"] == field]
            review.append({"listing_id": listing_id, "field": field,
                           "code": list(dict.fromkeys(fill["code"] for fill in field_fills)),
                           "snippet": "; ".join(dict.fromkeys(fill["snippet"] for fill in field_fills))})
        for field, old, new, mapped, unknown in outcomes:
            stats[field]["cannot_map" if unknown else "change" if old != new else "stay"] += 1
            shown_old = old
            if old in (None, ""):
                fill = next((item for item in text_fills if item["field"] == field), None)
                if fill:
                    shown_old = "van ban: " + fill["snippet"]
            if len(examples[field]) < 10 and shown_old not in (None, ""):
                examples[field].append((listing_id, shown_old, new))
        # Only parsed coded fields may differ; this catches accidental scope
        # expansion in a future edit of this migration.
        if any(k not in CODED_FIELDS and after.get(k) != parsed.get(k)
                                   for k in set(after) | set(parsed)):
            unsafe.append(listing_id)
    # A missing optional value is intentionally untouched too; include it in
    # the per-field "Giữ" total so every row is accounted for in every column.
    for field in CODED_FIELDS:
        stats[field]["stay"] += len(rows) - sum(stats[field].values())
    return plans, stats, examples, unsafe, review, len(rows), len(changes)


def render_report(source, total, changed, stats, examples, unsafe, applied_to=None):
    lines = ["# NORM2-A — migrate listing codes", "",
             f"Nguồn: `{source}`", f"Số listing: {total}",
             f"Listing sẽ đổi: {changed}",
             f"Áp dụng vào: `{applied_to}`" if applied_to else "Chế độ: dry run", "",
             "## Theo trường", "", "| Trường | Đổi | Giữ | Không ánh xạ |",
             "|---|---:|---:|---:|"]
    for field in CODED_FIELDS:
        s = stats[field]
        lines.append(f"| {field} | {s['change']} | {s['stay']} | {s['cannot_map']} |")
    lines += ["", "## Ví dụ (tối đa 10 mỗi trường)", ""]
    for field in CODED_FIELDS:
        lines += [f"### {field}", "", "| ID | Giá trị cũ | Mã/giá trị mới |",
                  "|---|---|---|"]
        for listing_id, old, new in examples[field]:
            lines.append(f"| {listing_id} | `{_show_code(old)}` | `{_show_code(new)}` |")
        if not examples[field]:
            lines.append("| — | — | — |")
        lines.append("")
    lines += ["## Kiểm tra phạm vi", "",
              f"- Listing có status hoặc trường không mã thay đổi: **{len(unsafe)}**."]
    if unsafe:
        lines.append("- ID: " + ", ".join(unsafe))
    else:
        lines.append("- Không có thay đổi ngoài các trường mã.")
    return "\n".join(lines) + "\n"


def render_review(source, review):
    lines = ["# Danh s\u00e1ch c\u1ea7n ch\u1ee7 duy\u1ec7t tr\u01b0\u1edbc khi \u0111i\u1ec1n t\u1eeb v\u0103n b\u1ea3n", "",
             f"Ngu\u1ed3n: `{source}`", "",
             "| M\u00e3 listing | Tr\u01b0\u1eddng | \u0110o\u1ea1n v\u0103n b\u1ea3n kh\u1edbp ch\u00ednh x\u00e1c | M\u00e3 | Nh\u00e3n ti\u1ebfng Vi\u1ec7t |",
             "|---|---|---|---|---|"]
    for item in review:
        code_values = list(_code_items(item["code"]))
        label = ", ".join(str(FURN_VI.get(code, __import__("listings.listing_codes", fromlist=["x"]).label(item["field"], code, "vi")))
                          if item["field"] == "furnishing"
                          else str(__import__("listings.listing_codes", fromlist=["x"]).label(item["field"], code, "vi"))
                          for code in code_values)
        snippet = item["snippet"].replace("|", "\\|")
        lines.append(f"| {item['listing_id']} | {item['field']} | `{snippet}` | {_show_code(item['code'])} | {label} |")
    if not review:
        lines.append("| — | — | Khong co truong trong nao duoc dien tu van ban | — | — |")
    return "\n".join(lines) + "\n"


def read_approved(path):
    approved = set()
    if not path:
        return approved
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"--approved dong {number} phai co: listing_id field")
        approved.add(tuple(parts))
    return approved


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sqlite_path")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--out", help="Bản sao đích bắt buộc khi --apply")
    ap.add_argument("--report", default=str(ROOT / "_norm" / "migrate_dry_run.md"))
    ap.add_argument("--review", default=str(ROOT / "_norm" / "migrate_review.md"))
    ap.add_argument("--approved", help="Tep da duyet: mot dong 'listing_id field'")
    args = ap.parse_args(argv)
    source = Path(args.sqlite_path)
    if source.name.lower() == "broker_bot.db":
        ap.error("từ chối broker_bot.db")
    if args.apply and not args.out:
        ap.error("--apply bắt buộc kèm --out (bản sao)")
    if args.out and Path(args.out).name.lower() == "broker_bot.db":
        ap.error("từ chối broker_bot.db")
    try:
        approved = read_approved(args.approved)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    plans, stats, examples, unsafe, review, total, changed = inspect(source)
    target = None
    if args.apply:
        target = Path(args.out)
        if target.resolve() == source.resolve():
            ap.error("--out phải là bản sao khác nguồn")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        with sqlite3.connect(target) as conn:
            for listing_id, raw, before, after, text_fills in plans:
                selected = dict(after)
                for field in {item["field"] for item in text_fills}:
                    if (listing_id, field) not in approved:
                        if field in before:
                            selected[field] = before[field]
                        else:
                            selected.pop(field, None)
                encoded = json.dumps(selected, ensure_ascii=False)
                if encoded != raw:
                    conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?", (encoded, listing_id))
            conn.commit()
    report = render_report(source, total, changed, stats, examples, unsafe, target)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    review_path = Path(args.review)
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(render_review(source, review), encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
