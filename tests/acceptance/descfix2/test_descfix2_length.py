"""DESCFIX2 — BLOCKED ON AN OWNER DECISION (not for the coder until the coordinator says so).

The grader counts features in the FINAL text. compose_description cuts at MAX_CHARS = 400 and 3 sentences
(RAWDESC3 spec §3, tested by ../rawdesc3/test_rawdesc3_compose.py). Measured on main 9988efe with the KEEP lists and
no feature cap: the full text is 153-273 characters for #1/#6/#13/#43 but 509 for #52 (17 features) and ~620 for
#55 (22 features), so a 400-character text cannot hold 90% of those posts. Either the owner raises the limit
(then this test turns green and the two 400-character tests in rawdesc3 change with it) or keeps 400 and accepts
that long posts lose features (then this file is retired with that reason)."""
import pytest

from descfix2_harness import KEEP, KNOWN, check, load_holdout5, need

ITEMS = load_holdout5()
WAIT = "DESCFIX2 chờ chủ dự án quyết độ dài mô tả (400 ký tự / 3 câu)"


def _lower_first(vi):
    return vi[0].lower() + vi[1:] if len(vi) > 1 and vi[0].isupper() and vi[1].islower() else vi


@pytest.mark.xfail(strict=True, reason=WAIT)
@pytest.mark.parametrize("n", [52, 55])
def test_long_posts_keep_90_percent_in_the_final_text(n):
    rawdesc = need("db.rawdesc")
    kept, _drops = check(KEEP[n], ITEMS[n]["raw_text"], KNOWN[n])
    text = rawdesc.compose_description(kept)
    shown = [f["vi"] for f in KEEP[n] if _lower_first(f["vi"]) in text]
    assert len(shown) >= 0.9 * len(KEEP[n]), (n, f"{len(shown)}/{len(KEEP[n])}", len(text), text)
