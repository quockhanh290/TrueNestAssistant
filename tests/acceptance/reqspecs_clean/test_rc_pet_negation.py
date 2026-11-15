"""REQSPECS-CLEAN acceptance: negated pet phrases must never read as allowed.

Written by the gate (round 0, G1/G9). Codex must not edit this file (R21).
All phrases are synthetic; no post or lead text is copied here.

Owner decision 19/10 (memory project-norm-decisions-19-10): pet_policy has
exactly four values: allowed, not_allowed, small_only, ask.
Rule R17: every new must-read phrase is paired with a must-not-read phrase.
Each pair is (must_read, expected, must_not_read, expected_for_it). The first
assert is the one that is red on 4c61fa0; the second guards against an
over-broad fix (for example: any "no"/"không" in the text means not_allowed).
"""
import pytest

from intake import parser

REASON = "REQSPECS-CLEAN: negated pet phrases read as allowed (parse_pet)"

# English negations. On 4c61fa0 the left phrase reads allowed (or empty for
# dogs/cats) because parser.py:302-319 has no English negation and the
# fallback at parser.py:316-319 turns any pet word into allowed.
EN_PAIRS = [
    ("no pets", "not_allowed", "no smoking, pets allowed", "allowed"),
    ("no pet", "not_allowed", "no deposit, pet friendly", "allowed"),
    ("NO PETS", "not_allowed", "NO SMOKING. PETS WELCOME", "allowed"),
    ("No Pets Allowed", "not_allowed", "No agent fee, pets allowed", "allowed"),
    ("pets not allowed", "not_allowed", "pets allowed, not far from the beach", "allowed"),
    ("pet not allowed", "not_allowed", "pet allowed, not furnished", "allowed"),
    ("pets are not allowed", "not_allowed", "pets are allowed", "allowed"),
    ("not pet friendly", "not_allowed", "pet friendly, not noisy", "allowed"),
    ("sorry, no pets", "not_allowed", "sorry, no parking", None),
    ("strictly no pets", "not_allowed", "strictly no smoking, pets ok", "allowed"),
    ("no-pets", "not_allowed", "no-smoking, pet-friendly", "allowed"),
    ("pets: no", "not_allowed", "pets: yes", "allowed"),
    ("pet: no", "not_allowed", "pets no problem", "allowed"),
    ("pet: not allowed", "not_allowed", "pet: allowed", "allowed"),
    ("no pets please", "not_allowed", "no noise please, pets welcome", "allowed"),
    ("no dogs", "not_allowed", "no smoking", None),
    ("no cats", "not_allowed", "no catering", None),
    ("no dogs or cats", "not_allowed", "no dogecoin payments", None),
    ("dogs not allowed", "not_allowed", "bikes not allowed", None),
]

# Vietnamese negations that 4c61fa0 misses. Left phrase reads allowed or
# empty on 4c61fa0 (measured 23/10 with scratchpad rc0/petprobe.py).
VI_PAIRS = [
    ("cấm nuôi thú cưng", "not_allowed", "cấm hút thuốc, cho nuôi thú cưng", "allowed"),
    ("cấm nuôi chó mèo", "not_allowed", "cấm nuôi gà", None),
    ("không được nuôi thú cưng", "not_allowed", "được nuôi thú cưng, không hút thuốc", "allowed"),
    ("không được nuôi chó", "not_allowed", "không được hút thuốc, cho nuôi chó", "allowed"),
    ("ko nuôi thú cưng", "not_allowed", "ko hút thuốc, nhận thú cưng", "allowed"),
    ("không cho phép nuôi thú cưng", "not_allowed", "cho phép nuôi thú cưng", "allowed"),
    ("không cho phép thú cưng", "not_allowed", "không cho phép hút thuốc, thú cưng ok", "allowed"),
    ("không nhận nuôi thú cưng", "not_allowed", "nhận nuôi thú cưng", "allowed"),
    ("không cho thú cưng", "not_allowed", "không cho hút thuốc, cho nuôi thú cưng", "allowed"),
    ("cấm nuôi pet", "not_allowed", "cấm ồn ào, pet ok", "allowed"),
    ("thú cưng không được phép", "not_allowed", "thú cưng được phép", "allowed"),
    ("thú cưng: không", "not_allowed", "thú cưng: có", "allowed"),
]


def _ids(pairs):
    return [p[0] for p in pairs]


@pytest.mark.parametrize("read, expected, guard, guard_expected", EN_PAIRS, ids=_ids(EN_PAIRS))
def test_rc_english_negation_reads_not_allowed(read, expected, guard, guard_expected):
    # parser.py:295 parse_pet returns (value, confidence); value is one of the
    # four owner codes (listing_codes pet_policy) or None.
    assert parser.parse_pet(read)[0] == expected  # PINNED: red on 4c61fa0
    assert parser.parse_pet(guard)[0] == guard_expected


@pytest.mark.parametrize("read, expected, guard, guard_expected", VI_PAIRS, ids=_ids(VI_PAIRS))
def test_rc_vietnamese_negation_reads_not_allowed(read, expected, guard, guard_expected):
    # parser.py:310 is the not_allowed branch; it needs these verb forms too.
    assert parser.parse_pet(read)[0] == expected  # PINNED: red on 4c61fa0
    assert parser.parse_pet(guard)[0] == guard_expected


@pytest.mark.parametrize("read, expected, guard, guard_expected",
                         EN_PAIRS[:4] + VI_PAIRS[:3], ids=_ids(EN_PAIRS[:4] + VI_PAIRS[:3]))
def test_rc_negation_reaches_the_listing_field(read, expected, guard, guard_expected):
    # parser.py:593-597 copies parse_pet into fields.pet_policy; every bot and
    # web caller reads parse_listing, so the field must carry the same value.
    fields = parser.parse_listing(read)["fields"]
    assert fields.get("pet_policy") == expected  # PINNED: red on 4c61fa0
    assert parser.parse_listing(guard)["fields"].get("pet_policy") == guard_expected


def test_rc_cam_cat_reads_not_allowed_and_sand_stays_empty():
    # Carried gap: English cat after Vietnamese cấm is an animal; Vietnamese
    # cát (sand) is not. parser.py:297-301 protects whole English dog/cat.
    assert parser.parse_pet("cấm cat")[0] == "not_allowed"
    assert parser.parse_pet("CẤM CAT")[0] == "not_allowed"
    assert parser.parse_pet("cấm dog")[0] == "not_allowed"
    assert parser.parse_pet("cấm cát")[0] is None
    assert parser.parse_pet("không nhận cát")[0] is None
    # Same sentence with nuôi between cấm and the animal: empty on 4c61fa0.
    assert parser.parse_pet("cấm nuôi cat")[0] == "not_allowed"  # PINNED: red on 4c61fa0
    assert parser.parse_pet("cấm nuôi cát")[0] is None


def test_rc_no_negated_phrase_reads_allowed():
    # Must not happen: a phrase that negates pets is stored as allowed.
    # R17: an empty field beats a false value, so None is tolerated here,
    # allowed never is. Includes the ambiguous phrase from owner question Q3.
    negated = [p[0] for p in EN_PAIRS + VI_PAIRS] + ["không có thú cưng"]
    allowed = [text for text in negated if parser.parse_pet(text)[0] == "allowed"]
    assert allowed == []  # PINNED: red on 4c61fa0
