"""DUPFIX2 acceptance: shared photos but a different number of bedrooms = same building, not the same home
(Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec2.md section 1 (L5). Owner decision 12/11: two listings that share photos but whose bedroom
counts are both known and differ are two homes in one building; the rule must not call it a duplicate.
Behaviour only (G10): which old listing the rule names. test_control_* must stay green.
ACCEPTANCE FILE (R21): do not edit, skip or xfail; make it pass in product code.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupfix -q -p no:cacheprovider
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dupfix_common import H, add, ask, fresh_db, named  # noqa: E402
# The number gate reuses the round-0 rebuild of the 302 real listings (same module fixture, same data).
from test_dupfix_gate import BY, PAIRS, TWO_PHOTO_PAIRS, _shared, answers  # noqa: E402,F401


@pytest.fixture
def _db(monkeypatch, tmp_path):
    fresh_db(monkeypatch, tmp_path)


# ------------------------------------------------------------------ L5 case by case
@pytest.mark.parametrize("shared", [1, 3])
def test_l5_shared_photos_other_bedrooms_is_not_a_duplicate(_db, shared):
    codes = [H["a"], H["b"], H["c"]][:shared]
    old = add(codes + [H["k"]], bedrooms=1)
    new = add(codes + [H["m"]], bedrooms=3)          # same building photos, other flat
    result = ask(new)
    assert old not in named(result), ("spec2 L5: shared photos with 1 vs 3 bedrooms is the same building, "
                                      "not the same home", shared, result)


def test_control_shared_photos_same_bedrooms_still_a_duplicate(_db):
    old = add([H["a"], H["b"], H["k"]], bedrooms=2)
    new = add([H["a"], H["b"], H["m"]], bedrooms=2, price_vnd=14_000_000)
    assert old in named(ask(new))


@pytest.mark.parametrize("side", ["old", "new"])
def test_control_shared_photos_bedrooms_unknown_on_one_side_still_a_duplicate(_db, side):
    old = add([H["a"], H["b"], H["k"]], **({"bedrooms": None} if side == "old" else {}))
    new = add([H["a"], H["b"], H["m"]], **({"bedrooms": None} if side == "new" else {}))
    assert old in named(ask(new)), "spec2 L5 only applies when BOTH bedroom counts are known"


def test_l5_picks_the_same_flat_among_building_listings(_db):
    one = add([H["a"], H["b"], H["k"]], bedrooms=1)
    two = add([H["a"], H["b"], H["m"]], bedrooms=2)
    new = add([H["a"], H["b"], H["n"]], bedrooms=2)
    names = named(ask(new))
    assert two in names and one not in names, ("spec2 L5: the 1-bedroom listing of the building is not this home",
                                               {"one": one, "two": two, "named": names})


# ------------------------------------------------------------------ number gate on the 302 real listings
DIFF_BR = [(n, o) for n, o in TWO_PHOTO_PAIRS
           if BY[n]["fields"].get("bedrooms") is not None and BY[o]["fields"].get("bedrooms") is not None
           and float(BY[n]["fields"]["bedrooms"]) != float(BY[o]["fields"]["bedrooms"])]
SAME_BR = [pair for pair in TWO_PHOTO_PAIRS if pair not in DIFF_BR]


def test_fixture_two_photo_pairs_split_by_bedrooms():
    # Measured 12/11 (spec2 section 3): 4 of the 26 pairs with >= 2 shared photos have other bedroom counts;
    # 3 of them are the audit's "same building, other flat" pairs.
    assert len(DIFF_BR) == 4 and len(SAME_BR) == 22, DIFF_BR
    building = {(p["new"], p["old"]) for p in PAIRS if p["label"] == "building"}
    assert building <= set(DIFF_BR), building


def test_g1_wrong_questions_at_most_one(answers):
    wrong = [p for p in PAIRS if p["label"] in ("different", "building")
             and answers[p["new"]] and p["old"] in answers[p["new"]]["named"]]
    assert len(wrong) <= 1, (f"spec2 G1: {len(wrong)} of 50 pairs labelled 'other home' are still asked (gate <= 1)",
                             [(p["new"], p["old"], p["label"]) for p in wrong])


def test_g2_same_homes_still_asked_13_of_13(answers):
    same = [p for p in PAIRS if p["label"] == "same"]
    kept = [p for p in same if answers[p["new"]] and answers[p["new"]]["match_by"] == "photo"
            and _shared(BY[p["new"]], BY[answers[p["new"]]["id"]]) >= 1]
    assert len(kept) == 13, (f"spec2 G2: {len(kept)}/13", [(p["new"], p["old"], answers[p["new"]])
                                                          for p in same if p not in kept])


def test_g3_pairs_with_two_shared_photos_and_same_bedrooms_still_asked_22_of_22(answers):
    lost = [(n, o, answers[n]) for n, o in SAME_BR if not (answers[n] and answers[n]["match_by"] == "photo")]
    assert not lost, (f"spec2 G3: {22 - len(lost)}/22 still asked by photo", lost)


def test_g3b_pairs_with_other_bedrooms_are_not_asked(answers):
    asked = [(n, o) for n, o in DIFF_BR if answers[n] and o in answers[n]["named"]]
    assert not asked, ("spec2 L5: shared photos with other bedroom counts must not name that old listing", asked)
