"""REQSPECS-CLEAN acceptance: owner answers 23/10 on English animal words (Q1) and
bare pet words (Q6).

Written by the gate (round 0). Codex must not edit this file (R21).
Synthetic phrases only. Pairs are (must_read, expected, must_not_read, expected_for_it):
the first assert is red on 4c61fa0, the second guards against an over-broad fix (R17).
"""
import pytest

from intake import parser

# Q1 (owner 23/10): "cats ok", "dogs allowed" read allowed; "small dog ok" reads
# small_only. On 4c61fa0 all read empty: plural or unqualified English animal
# words have no policy branch (parser.py:307-315).
Q1_PAIRS = [
    ("cats ok", "allowed", "catwalk ok", None),
    ("dogs allowed", "allowed", "bikes allowed", None),
    ("cats allowed", "allowed", "kids allowed", None),
    ("dog ok", "allowed", "hotdog ok", None),
    ("small dog ok", "small_only", "small room ok", None),
    ("small cats ok", "small_only", "small kitchen ok", None),
]

# Q6 (owner 23/10): a bare pet word with no policy word reads EMPTY, never a
# guess. On 4c61fa0 the fallback at parser.py:316-319 reads it as allowed.
Q6_PAIRS = [
    ("thú cưng", None, "thú cưng ok", "allowed"),
    ("pets", None, "pets welcome", "allowed"),
    ("pet", None, "pet friendly", "allowed"),
    ("vật nuôi", None, "nhận vật nuôi", "allowed"),
    ("pets, gym, pool", None, "pets ok, gym, pool", "allowed"),
    ("tiện ích: hồ bơi, gym, thú cưng", None, "tiện ích: hồ bơi, gym, cho nuôi thú cưng", "allowed"),
    ("Thú cưng.", None, "Thú cưng được phép.", "allowed"),
]


@pytest.mark.parametrize("read, expected, guard, guard_expected", Q1_PAIRS, ids=[p[0] for p in Q1_PAIRS])
def test_rc_english_animal_with_policy_word_reads_policy(read, expected, guard, guard_expected):
    assert parser.parse_pet(read)[0] == expected  # PINNED: red on 4c61fa0
    assert parser.parse_pet(guard)[0] == guard_expected
    # parser.py:593-597 copies the value into fields.pet_policy.
    assert parser.parse_listing(read)["fields"].get("pet_policy") == expected


@pytest.mark.parametrize("read, expected, guard, guard_expected", Q6_PAIRS, ids=[p[0] for p in Q6_PAIRS])
def test_rc_bare_pet_word_reads_empty(read, expected, guard, guard_expected):
    assert parser.parse_pet(read) == (None, None)  # PINNED: red on 4c61fa0
    assert "pet_policy" not in parser.parse_listing(read)["fields"]
    assert parser.parse_pet(guard)[0] == guard_expected


# Q6 guard, from the gate's G4 corpus measure 23/10 (synthetic forms of shapes seen
# in posts): a fix that only accepts a policy word AFTER the pet word turns real
# "allowed" posts empty. On 4c61fa0 these read allowed through the bare-word
# fallback; they must still read allowed after Q6.
POLICY_WORD_FIRST = ["ok pets", "oke pets", "okay pets", "OK PET", "accept pets",
                     "receive pets", "welcome pets", "pets allow", "allowed pet",
                     "pets accepted", "thân thiện thú cưng", "nhận khách nuôi pet",
                     "cho phép chó & mèo"]
# Negations with a verb, same corpus measure: on 4c61fa0 they read allowed.
NEGATED_VERB = ["do not accept pets", "don't accept pets", "pets are not accepted",
                "k nuôi pet", "không nhận khách nuôi thú cưng", "không nhận khách có thú cưng"]


@pytest.mark.parametrize("text", POLICY_WORD_FIRST)
def test_rc_policy_word_before_pet_word_stays_allowed(text):
    assert parser.parse_pet("pets") == (None, None)  # PINNED: red on 4c61fa0 (Q6)
    assert parser.parse_pet(text)[0] == "allowed", text


@pytest.mark.parametrize("text", NEGATED_VERB)
def test_rc_negated_pet_verb_reads_not_allowed(text):
    assert parser.parse_pet(text)[0] == "not_allowed"  # PINNED: red on 4c61fa0
