"""Score bot-saved listings against the independent RID50 key."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import unicodedata


FIELDS = ("price_vnd", "bedrooms", "property_type", "district", "ward", "street",
          "phone_present")


def _normalize_text(value) -> str | None:
    if value is None or value == "":
        return None
    text = str(value).replace("đ", "d").replace("Đ", "D")
    text = "".join(
        char for char in unicodedata.normalize("NFD", text)
        if unicodedata.category(char) != "Mn"
    )
    return " ".join(text.casefold().strip().split()) or None


def _normalize(field: str, value):
    if value is None or value == "":
        return None
    if field == "phone_present":
        return bool(value)
    if field in {"price_vnd", "bedrooms"}:
        try:
            number = float(value)
            return int(number) if number.is_integer() else number
        except (TypeError, ValueError):
            return value
    return _normalize_text(value)


def _without_district_prefix(value: str) -> str:
    return re.sub(r"^(?:quan\s+|q(?:\.\s*|\s+))", "", value, count=1)


def _without_street_prefix(value: str) -> str:
    return re.sub(r"^(?:duong|pho|kiet|hem|ngo)(?:\s+|[.:/-]\s*)", "", value,
                  count=1)


def _field_matches(field: str, expected, actual) -> bool:
    if field == "district":
        return _without_district_prefix(actual) == _without_district_prefix(expected)
    if field == "street":
        expected_street = _without_street_prefix(expected)
        actual_street = _without_street_prefix(actual)
        # A one-word fragment such as "an" is too weak to identify a street.
        if len(actual_street.split()) < 2:
            return False
        return re.search(rf"(?<!\w){re.escape(actual_street)}(?!\w)",
                         expected_street) is not None
    return actual == expected


def score_rows(key_rows: list[dict], saved_by_hash: dict[str, dict]) -> dict:
    stats = {field: {"correct": 0, "wrong": 0, "missing": 0, "wrong_cases": []}
             for field in FIELDS}
    overlap = 0
    street_free_text = 0
    phone_missing_samples = []
    for key in key_rows:
        saved = saved_by_hash.get(key["text_sha256"])
        if saved is not None:
            overlap += 1
        key_street = _normalize("street", key.get("street"))
        if key_street is not None and len(key_street.split()) > 6:
            street_free_text += 1
        for field in FIELDS:
            expected = _normalize(field, key.get(field))
            if expected is None:  # Null-key fields are deliberately not graded.
                continue
            actual = _normalize(field, None if saved is None else saved.get(field))
            if (field == "phone_present" and expected is True and actual is not True
                    and saved is not None and len(phone_missing_samples) < 5):
                phone_missing_samples.append({
                    "case_id": key["case_id"],
                    "raw_text": str(saved.get("_raw_text") or "")[:120],
                })
            if actual is None:
                stats[field]["missing"] += 1
                stats[field]["wrong_cases"].append(key["case_id"] + ":missing")
            elif _field_matches(field, expected, actual):
                stats[field]["correct"] += 1
            else:
                stats[field]["wrong"] += 1
                stats[field]["wrong_cases"].append(key["case_id"] + ":wrong")
    return {
        "overlap": overlap,
        "fields": stats,
        "street_free_text": street_free_text,
        "phone_missing_samples": phone_missing_samples,
    }


def _load_key(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _load_saved(path: Path) -> dict[str, dict]:
    saved = {}
    uri = path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        for raw_text, parsed_json in conn.execute(
                "SELECT raw_text, parsed FROM tg_listings ORDER BY created_at"):
            parsed = json.loads(parsed_json or "{}")
            parsed["phone_present"] = bool(parsed.get("primary_phone"))
            parsed["_raw_text"] = raw_text or ""
            digest = hashlib.sha256((raw_text or "").encode("utf-8")).hexdigest()
            saved[digest] = parsed
    return saved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args(argv)
    result = score_rows(_load_key(args.key), _load_saved(args.database))
    print(f"overlap: {result['overlap']}")
    print(f"street key is free text: {result['street_free_text']}")
    for field in FIELDS:
        row = result["fields"][field]
        print(f"{field}: correct={row['correct']} wrong={row['wrong']} "
              f"missing={row['missing']}")
        if row["wrong_cases"]:
            print("  cases: " + ", ".join(row["wrong_cases"]))
    for sample in result["phone_missing_samples"]:
        raw_preview = json.dumps(sample["raw_text"], ensure_ascii=False)
        print(f"phone missing: {sample['case_id']}: {raw_preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
