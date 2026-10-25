"""READER-EN2 gate round 2: deciding tests (rules G1 NEW, R21).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests; make them pass in product code only.

Every XF test reproduces a product bug of the round 2 lane code on the real path
(bot paste, fix step and requirement edit through bot.on_callback / bot.on_text,
the web parse POST /api/clients/parse). On the lane code each XF test is red by
AssertionError (strict xfail); after the fix the gate removes the marks. The
GUARD tests run without a mark and are green on the lane: they pin owner Q13
(24/10), which had no test, and kill gate mutations that survived.

Texts are written for these tests; phones are made-up 0905 222 9xx numbers.
"""
import datetime as dt

import pytest

from en2_harness import Harness, row_areas

ST, NHS, HC = "Sơn Trà", "Ngũ Hành Sơn", "Hải Châu"
BEACH = frozenset({ST, NHS})
BASE = "Khách {name} {phone}: looking for a 2PN apartment {tail}"



@pytest.fixture
def h(monkeypatch, tmp_path):
    hh = Harness(monkeypatch, tmp_path)
    hh.freeze_today(dt.date(2026, 10, 23))
    return hh


def _both(h, text):
    """(web parse areas, bot paste row areas) for one text."""
    return row_areas(h.web_requirements(text)), row_areas(h.paste_client(text))


# Item 2 (NEW). Spec 3.1: '"not far / not too far from the beach" is a wish and fires';
# gate round 1 item 4 repeated it ("not far / not too far from the beach vẫn là mong muốn
# và vẫn bật"). Lane: client_request._beach_requested removes only "not too far" before
# its far-from test, so "not far from the beach" stores no area.
@pytest.mark.parametrize("tail", ["not far from the beach", "somewhere not far from the beach, quiet"])
def test_gate_not_far_from_the_beach_is_a_wish(h, tail):
    for n, (t, expect) in enumerate(((tail, BEACH), ("far from the beach", frozenset()))):
        web, bot = _both(h, BASE.format(name="Nam", phone=f"090522294{n}", tail=t))
        assert web == (None, None, expect), (t, web)
        assert bot == (None, None, expect), (t, bot)


# Item 3 (NEW). Owner Q12 (24/10): a client who writes that the beach "does not matter,
# doesn't matter, no matter, not important" gets no area filter, as Q10 (marker inside the
# beach clause). Lane: the optional markers of _beach_requested have "does not matter /
# doesn't matter" only, so "not important" stores Sơn Trà + Ngũ Hành Sơn. R17: the wish half of each
# pair still stores both districts.
Q12 = [
    ("not_important", "the beach is not important to us", "the beach is important to us"),
    ("near_not_important", "near the beach is not important", "near the beach is important"),
    ("not_so_important", "being close to the beach is not so important",
     "being close to the beach is important"),
]


@pytest.mark.parametrize("case", Q12, ids=[c[0] for c in Q12])
def test_gate_q12_beach_not_important_stores_no_area(h, case):
    _id, optional, wanted = case
    for n, (t, expect) in enumerate(((wanted, BEACH), (optional, frozenset()))):
        web, bot = _both(h, BASE.format(name="Khoa", phone=f"090522295{n}", tail=t))
        assert web == (None, None, expect), (t, web)
        assert bot == (None, None, expect), (t, bot)


# Item 1 (NEW). Spec 3.1 "Bot paste fix 📍 Khu vực: the typed text is read by the same
# reader"; R24. Lane: feat_clients._handle_add_client decides whether the typed district
# also stores the ward of the same name from the words "ở / khu vực / tại" in the ORIGINAL
# paste (read_shared_ward regex in the handler). The same typed answer then stores
# ("Hải Châu", "Hải Châu") or ("Hải Châu", None) depending on how the first paste was worded.
# This test does not choose between the two results (that is the CHANGED CRITERIA question
# of the fix list); it only asks that the typed answer alone decides.
PAIRS = [
    ("o_vs_bare", "Khách Hà 0905222961: cần căn 2PN ở Thanh Khê dưới 10tr",
     "Khách Hà 0905222962: cần căn 2PN Thanh Khê dưới 10tr"),
    ("hoi_an_vi_vs_en", "Khách Hà 0905222963: cần căn 2PN ở Hội An dưới 10tr",
     "Khách Hà 0905222964: need a 2PN in Hoi An under 10tr"),
]


@pytest.mark.parametrize("case", PAIRS, ids=[c[0] for c in PAIRS])
def test_gate_fix_area_result_depends_only_on_the_typed_text(h, case):
    _id, first, second = case
    rows = []
    for text in (first, second):
        _picker, replies, row = h.paste_fix_text(text, "district", "Hải Châu")
        assert row is not None, replies
        rows.append(row_areas(row))
    assert rows[0][0] == rows[1][0] == HC, rows
    assert rows[0] == rows[1], rows


# GUARD, owner Q13 (24/10): a bot requirement edit reads the move-in date with the paste
# reader; a new date replaces the old one, an edit without a date keeps it.
# (db/client_rules.merge_requirements -> read_client_requirements -> client_request.read_move_in)
def test_guard_q13_requirement_edit_replaces_and_keeps_the_move_in_date(h):
    saved = h.paste_client(BASE.format(name="Mai", phone="0905222970",
                                       tail="in Son Tra, move in on 15 November"))
    assert saved["move_in_date"] == "2026-11-15", saved
    edited = h.edit_requirements(saved["id"], "2PN Sơn Trà dưới 15tr, move in from 1 December")
    assert edited["move_in_date"] == "2026-12-01", edited.get("move_in_date")
    kept = h.edit_requirements(saved["id"], "2PN Sơn Trà dưới 14tr")
    assert kept["move_in_date"] == "2026-12-01", kept.get("move_in_date")
    vi = h.edit_requirements(saved["id"], "2PN Sơn Trà dưới 14tr, dọn vào 5/1")
    assert vi["move_in_date"] == "2027-01-05", vi.get("move_in_date")
