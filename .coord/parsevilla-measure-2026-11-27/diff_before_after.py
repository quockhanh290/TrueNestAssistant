"""PARSEVILLA 28/11: rule reader before (git ref PARSEVILLA_BEFORE_REF, default 84852388 = PARSESTREET) vs the
working tree on every RID post (read only). Counts changed fields; writes diff.json (diff_<i>.json with PARSEVILLA_SHARD=i/N). Run under pytest only:
    python -m pytest -q -s .coord/parsevilla-measure-2026-11-27/diff_before_after.py -p no:cacheprovider"""
import json
import os
import re
import sqlite3
import subprocess
import types
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = "file:D:/RentInDanang/rental-leads/rental.db?mode=ro"
PHONE = re.compile(r"\+?\d[\d \-.]{8,14}\d")
FIELDS = ("district", "ward", "street", "area_m2", "property_type", "bedrooms", "price_vnd",
          "area_landmark", "land_area_m2", "floor_area_m2")


def _parser_at(ref):
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:intake/parser.py"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("intake._parser_before")
    mod.__file__ = str(ROOT / "intake" / "parser.py")
    mod.__package__ = "intake"
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def test_diff():
    from intake import parser as after
    before = _parser_at(os.environ.get("PARSEVILLA_BEFORE_REF", "84852388"))
    rows = sqlite3.connect(DB, uri=True).execute(
        "select id, full_text, property_type from listings where full_text is not null order by id").fetchall()
    assert len(rows) > 5000
    shard, shards = (int(x) for x in os.environ.get("PARSEVILLA_SHARD", "0/1").split("/"))
    rows = rows[shard::shards]      # run shards in parallel processes; merge the diff_<i>.json files
    changed = Counter()
    kinds = Counter()
    samples = {}
    any_changed = 0
    by_type = Counter()
    for pid, text, rtype in rows:
        b = before.parse_listing(text)["fields"]
        a = after.parse_listing(text)["fields"]
        diff = [f for f in FIELDS if b.get(f) != a.get(f)]
        if diff:
            any_changed += 1
            by_type[rtype] += 1
        for f in diff:
            changed[f] += 1
            kind = "filled" if b.get(f) in (None, "") else ("cleared" if a.get(f) in (None, "") else "replaced")
            kinds[f + ":" + kind] += 1
            samples.setdefault(f + ":" + kind, []).append(
                [pid, b.get(f), a.get(f), PHONE.sub("<PHONE>", text[:300])])
    out = {"n": len(rows), "posts_changed": any_changed, "posts_changed_by_rid_type": dict(by_type),
           "fields_changed": dict(changed), "kinds": dict(kinds),
           "samples": {k: v[:30] for k, v in samples.items()}}
    print(json.dumps({k: out[k] for k in ("n", "posts_changed", "posts_changed_by_rid_type", "kinds")},
                     ensure_ascii=False), flush=True)
    Path(__file__).with_name(f"diff_{shard}.json" if shards > 1 else "diff.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
