"""Create the independent RID50 answer key from RID structured columns."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sqlite3


SOURCE_DB = Path("D:/RentInDanang/rental-leads/rental.db")
SOURCE_CASES = Path("D:/TrueNest/TrueNestAssistant/.coord/tgtrial/rid50/cases.jsonl")
OUT_DIR = Path("C:/tmp/rid_testdb")
OUT_CASES = OUT_DIR / "cases.jsonl"
OUT_KEY = OUT_DIR / "rid50_key.jsonl"


def _readonly_uri(path: Path) -> str:
    return path.resolve().as_uri() + "?mode=ro"


def _value(row: sqlite3.Row, *columns: str):
    for column in columns:
        value = row[column]
        if value is not None and (not isinstance(value, str) or value.strip()):
            if isinstance(value, float) and value.is_integer():
                value = int(value)
            return value, f"listings.{column}"
    return None, "none"


def build_key() -> list[dict]:
    cases = [json.loads(line) for line in SOURCE_CASES.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    result = []
    with sqlite3.connect(_readonly_uri(SOURCE_DB), uri=True) as conn:
        conn.row_factory = sqlite3.Row
        for case in cases:
            text_matches = conn.execute(
                "SELECT id, post_url, price_vnd, bedrooms, property_type, district_std, "
                "district, street_norm, street_raw, has_phone FROM listings "
                "WHERE full_text = ?", (case["text"],)).fetchall()
            matches = [row for row in text_matches if
                       "RID-" + hashlib.sha256(row["post_url"].encode("utf-8")).hexdigest()[:10]
                       == case["id"]]
            if len(matches) != 1:
                raise RuntimeError(
                    f"case {case['id']} matched {len(matches)} RID URLs; expected 1")
            row = matches[0]
            values = {
                "price_vnd": _value(row, "price_vnd"),
                "bedrooms": _value(row, "bedrooms"),
                "property_type": _value(row, "property_type"),
                "district": _value(row, "district_std", "district"),
                "ward": (None, "none"),
                "street": _value(row, "street_norm", "street_raw"),
                "phone_present": _value(row, "has_phone"),
            }
            item = {
                "case_id": case["id"],
                "rid_listing_id": row["id"],
                "text_sha256": hashlib.sha256(case["text"].encode("utf-8")).hexdigest(),
            }
            for field, (value, source) in values.items():
                if field == "phone_present" and value is not None:
                    value = bool(value)
                item[field] = value
                item[f"{field}_source"] = source
            result.append(item)
    return result


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE_CASES, OUT_CASES)
    rows = build_key()
    OUT_KEY.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    print(f"wrote {len(rows)} cases to {OUT_KEY}")
    for field in ("price_vnd", "bedrooms", "property_type", "district", "ward",
                  "street", "phone_present"):
        print(f"{field}: {sum(row[field] is not None for row in rows)}/{len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
