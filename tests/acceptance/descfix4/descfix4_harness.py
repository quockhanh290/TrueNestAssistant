"""DESCFIX4 acceptance harness (09/11/2026). Owner popup 09/11 "Sửa thêm rồi chấm lại": the blind grade of holdout-7
(main 7328549, DESCFIX3) kept card+description 86.6 / 90.5 / 89.7 % (gate >= 90 % every run). Root cause measured on
holdout-7 (.coord/descfix4/spec.md): a large share of what was lost was returned by the model and then dropped by
check_features by mistake (a cross-language word the adjective/concept tables miss, a one-word amenity quote, a
spaced-dash list, a room count inside a good feature, "nhận khách" read as lease, "17m" read as 17 million, a price
range read as two units); the rest the model did not return (prompt).

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code / data/desc_ai_prompt.txt only (codex_rules R21). Strict xfail
markers (reason "DESCFIX4 pre-code") are removed by the gate once the code lands.

Decisions that still hold (must stay green): no invented adjective (DESCFIX3: the adjective's own word must be in the
quote, any language), never repeat deposit / lease length / pets / utilities (DESCFIX2), <= 700 characters, 0 phone.

DATA: holdout7_items.jsonl = .coord/rawdesc/holdout-7/items.jsonl in blind order n = 1..60 (n = the grader's item
number) with fake phones/handles of the same shape (first 3 digits kept, rest random; @handle letters replaced).
Checked when made: has_source and filtered_source length identical for all 60. SEEN set (graded 09/11, used to
write these tests) -> a development check, never the blind gate (that is holdout-8, spec.md section 5).
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parents[2]), str(HERE.parent / "descfix2"), str(HERE.parent / "descfix")):
    if p not in sys.path:
        sys.path.insert(0, p)

from descfix2_harness import F, check, need  # noqa: E402,F401

TODO = "DESCFIX4 pre-code"


def load_holdout7():
    with open(HERE / "holdout7_items.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) == 60 and [r["n"] for r in rows] == list(range(1, 61))
    return {r["n"]: r for r in rows}


def quote_present(quote, raw):
    """The quote is really in the text the AI receives (case/space/punctuation ignored) - so a drop is never
    'quote_not_found'. Deliberately NOT quote_in_source: some cases are about the too-short rule itself."""
    rawdesc = need("db.rawdesc")
    q, s = rawdesc._norm(quote), rawdesc._norm(rawdesc.filtered_source(raw))
    return bool(q) and (" " + q + " ") in (" " + s + " ")


def kept_vi(features, raw, known=None):
    kept, drops = check(features, raw, known)
    return [f["vi"] for f in kept], drops
