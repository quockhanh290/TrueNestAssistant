"""DUPFIX acceptance: number gates on real data (Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec.md section 4. Fixture fixture_rid302.json = the 302 listings of the test account on 11/11,
anonymised (no text, phone or URL; ids L001.. in creation order; photo codes + price/PN/district/street/building/area),
and 77 hand-labelled pairs (the 76 open duplicate questions + 1 answered Yên Bái pair; .coord/dupaudit/).
The test rebuilds a temporary database in creation order and asks the rule right after each new listing is saved, so
the old homes are only the listings that existed then. It never opens broker_bot.db.
G2 and G3 are controls (green on main 597c8a8): the fix must not lose real duplicates.
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import db  # noqa: E402
from dupfix_common import BROKER, fresh_db, named  # noqa: E402

FIX = json.loads((HERE / "fixture_rid302.json").read_text(encoding="utf-8"))
LISTINGS = FIX["listings"]
PAIRS = FIX["pairs"]


def _near(a, b):
    return bool(a and b and bin(int(a, 16) ^ int(b, 16)).count("1") <= 5)


def _shared(new, old):
    """Photos of ``new`` with a near photo on ``old`` (dHash or pHash)."""
    return sum(1 for p in new["photos"]
               if any(_near(x, y) for x in p for q in old["photos"] for y in q))


BY = {item["id"]: item for item in LISTINGS}
ORDER = {item["id"]: i for i, item in enumerate(LISTINGS)}
TWO_PHOTO_PAIRS = [(LISTINGS[i]["id"], LISTINGS[j]["id"])
                   for i in range(len(LISTINGS)) for j in range(i)
                   if _shared(LISTINGS[i], LISTINGS[j]) >= 2]


@pytest.fixture(scope="module")
def answers(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    try:
        fresh_db(mp, tmp_path_factory.mktemp("dupfix_gate"))
        wanted = {p["new"] for p in PAIRS} | {new for new, _ in TWO_PHOTO_PAIRS}
        ids, out = {}, {}
        for item in LISTINGS:
            lid = db.create_listing(BROKER, status="submitted", parsed=dict(item["fields"]),
                                    raw_text=f"DUPFIX fixture {item['id']} " + "x" * 40,
                                    photo_file_ids=[f"{item['id']}_{i}" for i in range(max(1, len(item["photos"])))])
            ids[item["id"]] = lid
            for i, (dh, ph) in enumerate(item["photos"]):
                db.add_photo_hash(lid, f"https://example.com/fx/{item['id']}/{i}.jpg", dh, ph)
            if item["id"] in wanted:
                groups = [tuple(h for h in p if h) for p in item["photos"]]
                result = db.find_duplicate_listing(BROKER, parsed=dict(item["fields"]),
                                                   raw_text=f"DUPFIX fixture {item['id']} " + "x" * 40,
                                                   photo_hashes=[g for g in groups if g], exclude_id=lid)
                back = {v: k for k, v in ids.items()}
                out[item["id"]] = (None if not result else
                                   {"match_by": result.get("match_by"),
                                    "id": back.get(result["id"]),
                                    "named": {back.get(x) for x in named(result)}})
        yield out
    finally:
        mp.undo()


def test_fixture_is_what_the_audit_measured():
    assert len(LISTINGS) == 302
    labels = {}
    for p in PAIRS:
        labels[(p["asked_by"], p["label"])] = labels.get((p["asked_by"], p["label"]), 0) + 1
    assert labels == {("fields", "different"): 47, ("fields", "unclear"): 8, ("photo", "same"): 13,
                      ("photo", "unclear"): 6, ("photo", "building"): 3}, labels
    assert len(TWO_PHOTO_PAIRS) == 26
    assert all(ORDER[p["old"]] < ORDER[p["new"]] for p in PAIRS)


def test_g1_wrong_questions_at_most_five(answers):
    wrong = [p for p in PAIRS if p["label"] in ("different", "building")
             and answers[p["new"]] and p["old"] in answers[p["new"]]["named"]]
    assert len(wrong) <= 5, (f"spec G1: {len(wrong)} of 50 pairs labelled 'other home' are still asked (gate <= 5)",
                             [(p["new"], p["old"], p["label"]) for p in wrong][:12])


def test_g1b_no_fields_question_when_both_have_photos_and_none_is_near(answers):
    fields_pairs = [p for p in PAIRS if p["asked_by"] == "fields"]
    assert len(fields_pairs) == 55
    assert all(BY[p["new"]]["photos"] and BY[p["old"]]["photos"] and _shared(BY[p["new"]], BY[p["old"]]) == 0
               for p in fields_pairs), "fixture: every fields-only pair has photo codes on both sides, none near"
    asked = [p for p in fields_pairs if answers[p["new"]] and answers[p["new"]]["match_by"] == "fields"
             and p["old"] in answers[p["new"]]["named"]]
    assert not asked, (f"spec L1/G1b: {len(asked)} of 55 pairs asked by the fields rule although both sides have "
                       "photos and none is near", [(p["new"], p["old"]) for p in asked][:12])


def test_g2_control_every_same_home_by_photo_is_still_asked(answers):
    same = [p for p in PAIRS if p["label"] == "same"]
    assert len(same) == 13
    kept = [p for p in same if answers[p["new"]] and answers[p["new"]]["match_by"] == "photo"
            and _shared(BY[p["new"]], BY[answers[p["new"]]["id"]]) >= 1]
    lost = [(p["new"], p["old"], answers[p["new"]]) for p in same if p not in kept]
    assert len(kept) == 13, (f"spec G2: {len(kept)}/13 same-home pairs still asked by photo", lost)


def _bedrooms_differ(new, old):
    a, b = BY[new]["fields"].get("bedrooms"), BY[old]["fields"].get("bedrooms")
    return a is not None and b is not None and float(a) != float(b)


def test_g3_control_every_pair_with_two_shared_photos_is_still_asked(answers):
    # DUPFIX2 L5 (owner 12/11, spec2.md section 4): the 4 pairs whose bedroom counts are both known and differ are
    # the same building, not the same home; they are gated by test_dupfix2_rule.py::test_g3b (must NOT be asked).
    same_home = [(new, old) for new, old in TWO_PHOTO_PAIRS if not _bedrooms_differ(new, old)]
    assert len(same_home) == 22, len(same_home)
    lost = [(new, old, answers[new]) for new, old in same_home
            if not (answers[new] and answers[new]["match_by"] == "photo")]
    assert not lost, (f"spec G3: {22 - len(lost)}/22 pairs with >= 2 shared photos still asked by photo", lost)
