"""DESCFIX2 §3-§4.

§3 unchanged safety: the filtered source of the 60 holdout-5 posts (fake numbers, same shape) carries no contact
(holdout-4 is covered by ../descfix/test_descfix_d1_filter.py). Green now, must stay green.
§4 the prompt (data/desc_ai_prompt.txt): no deterministic gate on the AI; only a static contract — any language in,
Vietnamese out, the owner's idea list named, and the feature count it asks for equals the check's input cap."""
import pathlib
import re

import pytest

from descfix2_harness import TODO, leaks, load_holdout5, need

ROOT = pathlib.Path(__file__).resolve().parents[3]
ITEMS = load_holdout5()


@pytest.mark.parametrize("n", sorted(ITEMS))
def test_holdout5_filtered_source_has_no_contact(n):
    raw = ITEMS[n]["raw_text"]
    text = need("db.rawdesc", "filtered_source")(raw)
    assert not leaks(text, raw), (n, leaks(text, raw))


def _prompt():
    return (ROOT / "data" / "desc_ai_prompt.txt").read_text(encoding="utf-8")


@pytest.mark.xfail(strict=True, reason=TODO)
def test_prompt_takes_any_language_and_answers_in_vietnamese():
    text = _prompt().lower()
    assert re.search(r"any language|whatever language|english|ngôn ngữ nào", text), "prompt must say the post may be in any language"
    assert "vietnamese" in text


@pytest.mark.xfail(strict=True, reason=TODO)
def test_prompt_names_the_owner_idea_list():
    """Owner 09/11: view, near/far (with the distance or minutes), new condition, house rules, furniture, building
    amenities. Lease terms were in the first list; the second popup (09/11) moved them to "never list"."""
    text = _prompt().lower()
    missing = [name for name, rx in [
        ("view", r"\bview"),
        ("near/far + distance", r"distance|minutes?|\bkm\b"),
        ("new condition", r"brand[- ]new|renovat|newly"),
        ("house rules", r"rules?"),
        ("furniture", r"furnish|furniture"),
        ("building amenities", r"building amenities|amenities of the building|building amenit"),
    ] if not re.search(rx, text)]
    assert missing == [], missing


@pytest.mark.xfail(strict=True, reason=TODO)
def test_prompt_feature_count_matches_the_check_cap():
    rawdesc = need("db.rawdesc")
    counts = [int(m) for m in re.findall(r"at most (\d+) features", _prompt(), re.I)]
    assert counts and all(c == rawdesc.MAX_FEATURES_IN for c in counts), (counts, rawdesc.MAX_FEATURES_IN)
    assert rawdesc.MAX_FEATURES_IN >= 22, rawdesc.MAX_FEATURES_IN


@pytest.mark.xfail(strict=True, reason=TODO)
def test_prompt_never_list_names_the_own_line_fields():
    """Owner 09/11: deposit, lease length / minimum stay and pets have their own lines; the "Never list" rule of the
    prompt names them explicitly (today they are only implied through "known")."""
    text = _prompt().lower()
    start = text.find("never list")
    assert start >= 0, "prompt lost its 'Never list' rule"
    end = text.find("never invent", start)
    rule = text[start:end if end > start else start + 800]
    missing = [name for name, rx in [("price", r"price"), ("deposit", r"deposit"),
                                     ("lease length / minimum stay", r"lease|minimum stay"), ("pets", r"pets?")]
               if not re.search(rx, rule)]
    assert missing == [], (missing, rule)
