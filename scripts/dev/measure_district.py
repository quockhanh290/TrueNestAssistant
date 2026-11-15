"""Measure district extraction against an independent source-of-truth database.

The source database is opened read-only.  Its structured district field is the
answer; only its free-text description is passed to ``parser.parse_listing``.
This script deliberately does not import ``locations``.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = Path(
    r"D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db"
)
TABLE = "normalized_observations"
SOURCE = "nhatot"
TEXT_COLUMN = "normalized_json:description"
DISTRICT_COLUMN = "district_norm"
SEED = 7
SAMPLE_SIZE = 600
GOLD_SIZE = 100

# The source uses current Vietnamese labels.  Scores are reported using the
# former district boundaries, so renamed wards/districts compare to one key.
DISTRICT_TO_OLD = {
    "quan hai chau": "Hải Châu",
    "quan son tra": "Sơn Trà",
    "quan ngu hanh son": "Ngũ Hành Sơn",
    "quan cam le": "Cẩm Lệ",
    "quan lien chieu": "Liên Chiểu",
    "quan thanh khe": "Thanh Khê",
    "huyen hoa vang": "Hòa Vang",
}
LABEL_ALIASES = {
    "hải châu": "Hải Châu",
    "sơn trà": "Sơn Trà",
    "ngũ hành sơn": "Ngũ Hành Sơn",
    "cẩm lệ": "Cẩm Lệ",
    "liên chiểu": "Liên Chiểu",
    "thanh khê": "Thanh Khê",
    "hòa vang": "Hòa Vang",
}


def _connect_read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect("file:" + path.as_posix() + "?mode=ro", uri=True)


def _read_posts(db_path: Path) -> list[dict[str, str]]:
    with _connect_read_only(db_path) as con:
        columns = {row[1] for row in con.execute(f'pragma table_info("{TABLE}")')}
        required = {"external_id", "source", "normalized_json", DISTRICT_COLUMN}
        missing = required - columns
        if missing:
            raise RuntimeError(f"{TABLE} thiếu cột: {', '.join(sorted(missing))}")
        rows = con.execute(
            f'''select external_id, json_extract(normalized_json, '$.description'), {DISTRICT_COLUMN}
                from "{TABLE}"
                where source=? and length(coalesce(json_extract(normalized_json, '$.description'), ''))>=80
                order by external_id''',
            (SOURCE,),
        ).fetchall()
    if len(rows) < SAMPLE_SIZE:
        raise RuntimeError(f"nguồn chỉ có {len(rows)} dòng đủ dài; cần {SAMPLE_SIZE}")
    sample = random.Random(SEED).sample(rows, SAMPLE_SIZE)
    return [
        {
            "post_id": str(row[0]),
            "text": row[1] or "",
            "district": DISTRICT_TO_OLD.get(str(row[2]).strip().lower()),
            "source_district": str(row[2]),
        }
        for row in sample
    ]


def _parse_batch(cwd: Path, texts: list[str]) -> list[dict]:
    code = (
        "import json,sys; from intake import parser; "
        "items=json.load(sys.stdin); "
        "print(json.dumps([parser.parse_listing(x).get('fields', {}) for x in items], "
        "ensure_ascii=False))"
    )
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONHASHSEED"] = "0"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=cwd,
        input=json.dumps(texts, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=True,
        env=env,
    )
    return json.loads(result.stdout)


def _reference_checkout(ref: str, parent: Path) -> Path:
    checkout = parent / "reference"
    archive = subprocess.run(
        ["git", "archive", ref], cwd=ROOT, capture_output=True, check=True
    ).stdout
    import io
    import tarfile

    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        tar.extractall(checkout)
    return checkout


def _canonical(label: object) -> str | None:
    if not label:
        return None
    value = str(label).strip().lower()
    return LABEL_ALIASES.get(value, str(label).strip())


def _write_gold(path: Path, posts: list[dict[str, str]]) -> None:
    entries = [
        {
            "post_id": post["post_id"],
            "district": post["district"],
            "source_district": post["source_district"],
            "source": SOURCE,
            "text_column": TEXT_COLUMN,
        }
        for post in posts
        if post["district"]
    ][:GOLD_SIZE]
    if len(entries) != GOLD_SIZE or len({entry["post_id"] for entry in entries}) != GOLD_SIZE:
        raise RuntimeError("không tạo được 100 nhãn gold duy nhất")
    path.write_text(
        json.dumps(
            {
                "seed": SEED,
                "sample_size": SAMPLE_SIZE,
                "source_db": str(DEFAULT_DB),
                "source_table": TABLE,
                "district_column": DISTRICT_COLUMN,
                "description_column": TEXT_COLUMN,
                "labels": entries,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _load_gold(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(row["post_id"]): row["district"] for row in data["labels"]}


def _metrics(posts: list[dict[str, str]], parsed: list[dict], gold: dict[str, str]) -> dict:
    missing = sum(not _canonical(fields.get("district")) for fields in parsed)
    wrong = sum(
        post["post_id"] in gold
        and _canonical(fields.get("district")) is not None
        and _canonical(fields.get("district")) != gold[post["post_id"]]
        for post, fields in zip(posts, parsed)
    )
    return {
        "missing": missing,
        "missing_pct": missing / len(posts) * 100,
        "wrong_gold": wrong,
        "gold_size": len(gold),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--gold", type=Path, default=ROOT / "_w3_gold.json")
    ap.add_argument("--write-gold", action="store_true")
    args = ap.parse_args()

    posts = _read_posts(args.db)
    texts = [post["text"] for post in posts]
    after = _parse_batch(ROOT, texts)
    with tempfile.TemporaryDirectory(prefix="w3_district_") as tmp:
        ref_root = _reference_checkout(args.ref, Path(tmp))
        before = _parse_batch(ref_root, texts)
    if args.write_gold or not args.gold.exists():
        _write_gold(args.gold, posts)
    gold = _load_gold(args.gold)
    before_m = _metrics(posts, before, gold)
    after_m = _metrics(posts, after, gold)
    print(f"db={args.db} mode=ro")
    print(f"source={SOURCE} table={TABLE} description={TEXT_COLUMN} district={DISTRICT_COLUMN}")
    print(f"rows_eligible={len(posts)} intent=rent seed={SEED}")
    print(f"before_missing={before_m['missing']}/{len(posts)} ({before_m['missing_pct']:.2f}%)")
    print(f"after_missing={after_m['missing']}/{len(posts)} ({after_m['missing_pct']:.2f}%)")
    print(f"before_wrong_gold={before_m['wrong_gold']}/{before_m['gold_size']}")
    print(f"after_wrong_gold={after_m['wrong_gold']}/{after_m['gold_size']}")
    if after_m["wrong_gold"] > before_m["wrong_gold"]:
        raise SystemExit("FAIL: sai sau tăng")
    if after_m["missing"] >= before_m["missing"]:
        raise SystemExit("FAIL: thiếu sau không giảm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
