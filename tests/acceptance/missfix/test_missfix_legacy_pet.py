"""MISSFIX gap (commit 91ef1b2): the list card must treat an old row that stores only the boolean
pet_friendly answer exactly like the detail does (detail passes allow_legacy_pet_friendly=True,
and the list API must too), otherwise the card says "Thiếu: Chính sách thú cưng" while the
detail says nothing.  Fresh temporary SQLite per test; never broker_bot.db.
"""
import pytest

from test_missfix import (COMPLETE, THREE, REQUIRED, detail, fields_of, h,  # noqa: F401
                          list_item, make_listing)


@pytest.mark.parametrize("answer", [True, False])
def test_legacy_pet_friendly_row_list_equals_detail(h, answer):
    me = h.broker(9811)
    lid = make_listing(me, "LEGPET", drop=("pet_policy",), photos=THREE,
                       extra={"pet_friendly": answer})
    card, det = list_item(me, lid), detail(me, lid)
    assert "pet_policy" not in fields_of(det["missing_required"]), det["missing_required"]
    assert "pet_policy" not in fields_of(card["missing_required"]), card["missing_required"]
    assert card["missing_required"] == det["missing_required"] == []


def test_row_with_neither_pet_answer_is_still_missing_on_both(h):
    me = h.broker(9812)
    lid = make_listing(me, "NOPET", drop=("pet_policy",), photos=THREE)
    card, det = list_item(me, lid), detail(me, lid)
    assert fields_of(card["missing_required"]) == fields_of(det["missing_required"]) == ["pet_policy"]
