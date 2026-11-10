"""DESCFIX3 acceptance harness (09/11/2026). Owner popup 09/11 "Sửa 2 lỗi rồi bật": the holdout-6 grade of DESCFIX2
(main 158a9f6: 0 leaks, keeps 84-88%) found two errors to block before DESC_AI is switched on.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21). Strict xfail markers (reason
"DESCFIX3 chưa code") are removed by the gate once the code lands.

WHAT THE CODER MUST CHANGE: db.rawdesc.check_features (via _overclaim/_overclaim_ctx/_own_line or a new helper)
1. Evaluative adjectives need their word IN THE QUOTE: a "vi" saying yên tĩnh, rộng/rộng rãi, thoáng, sang trọng,
   hiện đại, mới, sạch sẽ, riêng/riêng tư, ấm cúng, đầy đủ, khô is dropped (reason starting "overclaim_") when the
   quote has no matching word (quiet/peaceful/calm..., spacious/large/big/wide/generous..., airy/breezy/bright/open...,
   luxury/premium/high-end/elegant..., modern/contemporary..., new/renovated..., clean..., private/own/separate/
   dedicated/personal/ensuite..., cozy/cosy/warm..., fully/full/equipped/complete..., dry...; or the same Vietnamese
   word). "an ninh" is already checked by the concept table (needs security/guard) and is not repeated here.
2. "Suitable for long-term living / long stay" is a lease length (own line): a vi with "lâu dài" / "dài hạn" /
   "ở lâu" whose quote says long-term / long term / long stay / lâu dài / dài hạn is dropped "own_line_lease".
The DESCFIX2 tests (../descfix2) must stay green: their KEEP lists use these adjectives with supporting quotes.

DATA: holdout6_items.jsonl = .coord/rawdesc/holdout-6/items.jsonl (SEEN since the 09/11 grade) with fake
phones/handles of the same shape (same method as ../descfix2/holdout5_items.jsonl; checked when made: has_source
True for all 60, 50 non-Vietnamese, same filtered_source length). Grade: .coord/rawdesc/holdout-6/grade/notes.md.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parents[2]), str(HERE.parent / "descfix2"), str(HERE.parent / "descfix")):
    if p not in sys.path:
        sys.path.insert(0, p)

from descfix2_harness import F, check, need  # noqa: E402,F401

TODO = "DESCFIX3 chưa code"


def load_holdout6():
    with open(HERE / "holdout6_items.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) == 60 and [r["n"] for r in rows] == list(range(1, 61))
    return {r["n"]: r for r in rows}


def kept_vi(features, raw):
    kept, drops = check(features, raw)
    return [f["vi"] for f in kept], drops
