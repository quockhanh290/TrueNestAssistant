"""Score aggregate AI-reader runs without printing individual rows."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys


FIELDS = ("property_type", "bedrooms", "price_vnd", "street", "available_from")
LABEL_KEYS = {"available_from": "avail_md"}
SOURCES = (
    ("parser", "parser_run1.jsonl"),
    ("product run 1", "product_run1.jsonl"),
    ("product run 2", "product_run2.jsonl"),
    ("product run 3", "product_run3.jsonl"),
    ("extended run 1", "extended_run1.jsonl"),
    ("extended run 2", "extended_run2.jsonl"),
    ("extended run 3", "extended_run3.jsonl"),
)


def _load_helpers(labels_path):
    here = Path(__file__).resolve().parent
    helper_path = here.parent / "parsefix" / "score_holdout.py"
    old_holdout = os.environ.get("HOLDOUT_DIR")
    os.environ["HOLDOUT_DIR"] = str(Path(labels_path).resolve().parent)
    try:
        spec = importlib.util.spec_from_file_location("aimeasure_score_helpers", helper_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.right, module.want_date
    finally:
        if old_holdout is None:
            os.environ.pop("HOLDOUT_DIR", None)
        else:
            os.environ["HOLDOUT_DIR"] = old_holdout


def _load_jsonl(path):
    rows = {}
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            n = row["n"]
            if n in rows:
                raise ValueError(f"duplicate n in {Path(path).name}")
            rows[n] = row
    return rows


def score(set_dir, runs_dir, labels_path):
    right, want_date = _load_helpers(labels_path)
    set_rows = _load_jsonl(Path(set_dir) / "to_label.jsonl")
    labels = _load_jsonl(labels_path)
    # 2/11 coordinator: score whatever run files exist (a gate may run product mode only).
    sources = {name: _load_jsonl(Path(runs_dir) / filename)
               for name, filename in SOURCES if (Path(runs_dir) / filename).exists()}
    expected = set(set_rows)
    if set(labels) != expected:
        raise ValueError("set and labels n values do not match")
    for name, rows in sources.items():
        if set(rows) != expected:
            raise ValueError(f"{name} row count or n values do not match labels")

    for field in FIELDS:
        parts = []
        label_key = LABEL_KEYS.get(field, field)
        for name, rows in sources.items():
            if field == "available_from":
                count = sum(rows[n].get(field) == want_date(labels[n].get(label_key))
                            for n in labels)
            else:
                count = sum(right(field, rows[n].get(field), labels[n].get(label_key))
                            for n in labels)
            parts.append(f"{name} {count}/{len(labels)}")
        agreements = []
        for family in ("product", "extended"):
            if f"{family} run 1" not in sources:
                continue
            run_rows = [sources[f"{family} run {number}"] for number in (1, 2, 3)]
            count = sum(len({json.dumps(run[n].get(field), sort_keys=True)
                             for run in run_rows}) == 1 for n in labels)
            agreements.append(f"{family} agreement {count}/{len(labels)}")
        print(f"{field}: " + "; ".join(parts + agreements))


def _parse_args(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", dest="set_dir", required=True)
    parser.add_argument("--runs-dir", required=True)
    parser.add_argument("--labels", required=True)
    return parser.parse_args(argv)


def main(argv=None):
    args = _parse_args(argv)
    score(args.set_dir, args.runs_dir, args.labels)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
