"""READER-EN2 acceptance, part E: a lead that says the beach is only optional
stores no area; only a beach the renter requires stores Sơn Trà + Ngũ Hành
Sơn (owner answer Q10, popup 23/10/2026; gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Owner Q10 (23/10): "not a priority", "beach would be nice", "biển thì tốt"
and the like do NOT store an area; the beach districts are a filter only when
the beach is a requirement. Rule (spec 3.1, beach point): the beach word is
optional when its own clause (split at . , ; ! ? ( ) and line breaks) says
"not (a) (top) priority / requirement / must / necessary / essential /
required / mandatory", "would be nice / great / good / a plus / a bonus",
"nice to have", "a plus", "a bonus" or "optional". Preference words
("preferably", "ideally", "if possible", "preferred") are NOT optional
markers in this lane (spec Q11, open for the owner; "beachfront if possible"
keeps both districts in test_en2_two_areas.py).

Measured 23/10 on the reference rebased onto main b4c2be1, 979 kept RID
leads: 82 areas come from the beach rule alone; the beach clause of 6 of them
carries one of the optional markers (4 read by hand as optional: "not a
priority", "good but not priority" twice, "would be good"), 24 carry only a
preference word, 52 neither. All texts below are written for these tests (no
lead text is copied).

On b4c2be1 no beach text stores an area (the beach rule does not exist yet),
so every test here is red at its must-read line (the required beach), and the
optional half pins the Q10 rule once the beach rule lands.

Rule R17: each optional text is paired with the same lead where the beach is
required.
"""
import pytest

from en2_harness import OWNER, Harness, row_areas


ST, NHS = "Sơn Trà", "Ngũ Hành Sơn"
NOTHING = (None, None, frozenset())
BEACH = (None, None, frozenset({ST, NHS}))
BASE = "Khách {name} {phone}: looking for a 1PN apartment under 12tr. {tail}"

# (id, optional tail, the same lead with the beach required)
PAIRS = [
    ("not_a_priority", "Near the beach is nice but not a priority.",
     "Near the beach is a must."),
    ("not_a_requirement", "Being close to the beach is not a requirement",
     "Being close to the beach is required"),
    ("would_be_nice", "Walking distance to the beach would be nice",
     "Walking distance to the beach please"),
    ("optional", "The beach is optional for us, good wifi matters more",
     "We need to be near the beach, good wifi matters too"),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _phone(n):
    return f"0905333{n:03d}"


@pytest.mark.parametrize("pair", PAIRS, ids=[p[0] for p in PAIRS])
def test_optional_beach_stores_no_area_and_a_required_beach_stores_both_bot_equals_web(h, pair):
    _id, optional, required = pair
    text = BASE.format(name="Ivy", phone=_phone(501), tail=optional)
    saved = h.paste_client(text)
    assert saved is not None, "paste flow saved nothing"
    assert row_areas(saved) == NOTHING, (optional, row_areas(saved))
    assert row_areas(h.web_requirements(text)) == NOTHING, optional
    text = BASE.format(name="Jon", phone=_phone(502), tail=required)
    saved = h.paste_client(text)
    assert saved is not None, "paste flow saved nothing"
    # b4c2be1: no beach rule, both sides read no area
    assert row_areas(saved) == BEACH, (required, row_areas(saved))
    assert row_areas(h.web_requirements(text)) == BEACH, required


def test_a_bonus_about_something_else_and_vietnamese_bien_thi_tot(h):
    """The optional marker must be about the beach: "a pool would be a bonus"
    in its own clause leaves a required beach a filter. Vietnamese "gần biển
    thì tốt" stores nothing: the beach rule is English only in this lane
    (spec Q9 second half, default kept), and Q10 says an optional beach is
    no filter anyway."""
    text = BASE.format(name="Kai", phone=_phone(511), tail="Gần biển thì tốt, không bắt buộc.")
    saved = h.paste_client(text)
    assert saved is not None and row_areas(saved) == NOTHING, row_areas(saved)
    assert row_areas(h.web_requirements(text)) == NOTHING
    text = BASE.format(name="Lea", phone=_phone(512),
                       tail="Must be near the beach, a pool would be a bonus")
    saved = h.paste_client(text)
    assert saved is not None
    # b4c2be1: no beach rule
    assert row_areas(saved) == BEACH, row_areas(saved)
    assert row_areas(h.web_requirements(text)) == BEACH


def test_bot_requirement_edit_with_an_optional_beach_keeps_the_stored_area(h):
    """merge_requirements reads the edit with the same reader: an optional
    beach names no area, so the stored district stays (spec 3.1 editing); a
    required beach replaces it with the two districts."""
    import db
    cid = db.create_client(OWNER, name="Mia", phone=_phone(521),
                           requirements={"bedrooms": 1.0, "district": "Hải Châu",
                                         "max_price": 12_000_000.0})
    assert row_areas(db.get_client(cid))[0] == "Hải Châu"                      # guard
    after = h.edit_requirements(cid, "near the beach would be nice")
    assert row_areas(after)[0] == "Hải Châu", row_areas(after)
    assert row_areas(after)[2] != frozenset({ST, NHS}), row_areas(after)
    after = h.edit_requirements(cid, "near the beach is a must")
    # b4c2be1: merge_requirements reads no area from the beach
    assert row_areas(after) == BEACH, row_areas(after)
