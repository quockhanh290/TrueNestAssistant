"""DESCFIX2 length (owner 09/11, second popup): the description may be up to 700 characters, no 3-sentence limit.

The grader counts features in the FINAL text. Measured on main 9988efe with the KEEP lists and no feature cap: the
full text is 509 characters for #52 and ~620 for #55, so the old 400-character cut (RAWDESC3 §3) lost features.
../rawdesc3/test_rawdesc3_compose.py moves to 700 with this lane."""
import pytest

from descfix2_harness import KEEP, KNOWN, TODO, check, load_holdout5, need

ITEMS = load_holdout5()


def _lower_first(vi):
    return vi[0].lower() + vi[1:] if len(vi) > 1 and vi[0].isupper() and vi[1].islower() else vi


@pytest.mark.xfail(strict=True, reason=TODO)
def test_max_chars_is_700():
    assert need("db.rawdesc", "MAX_CHARS") == 700


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("n", [52, 55])
def test_long_posts_keep_90_percent_in_the_final_text(n):
    rawdesc = need("db.rawdesc")
    kept, _drops = check(KEEP[n], ITEMS[n]["raw_text"], KNOWN[n])
    text = rawdesc.compose_description(kept)
    assert len(text) <= 700, len(text)
    shown = [f["vi"] for f in KEEP[n] if _lower_first(f["vi"]) in text]
    assert len(shown) >= 0.9 * len(KEEP[n]), (n, f"{len(shown)}/{len(KEEP[n])}", len(text), text)
