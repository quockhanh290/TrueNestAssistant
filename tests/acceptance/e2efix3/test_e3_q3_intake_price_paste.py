"""E2EFIX3 Q3 (owner decision 25/10: do it in this lane, measure first):
the price question of a NEW listing (bot intake) must not take the price of a
whole new post pasted while it waits.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Path read by the gate on main f030ddc: feat_intake._ask_missing (1533) sets
ctx.user_data["awaiting"] for price_vnd; bot.on_text step 1 (bot.py:701-705)
hands every text to feat_intake._handle_answer (2041) -> price branch
(2071-2079) -> db.money.parse_price_answer, whose free-text fallback
(db/money.py:58-62) finds "15tr" in the post. Same entry as SMALLFIX gate r1
(tests/acceptance/smallfix/test_sf_gate_r1.py:67-77).
Owner decisions 25/10 (Q1, Q1b): a text with at least 2 listing fields other
than the price is a new post: the question is released and the post goes on
to the new-listing intake.
"""
import asyncio

import pytest

import db
from intake import feat_intake
from e3_harness import (LONG_POST, OWNER, Harness, count_listings, paste_reached_new_listing_flow,
                        stored, to_user)



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _ask_price(h):
    """A draft without a price, and the bot's real intake question for it."""
    parsed = {k: v for k, v in __import__("e3_harness").FULL_PARSED.items() if k != "price_vnd"}
    lid = db.create_listing(OWNER, status="pending_info", parsed=parsed,
                            raw_text="Cho thuê căn hộ " + "x" * 60,
                            photo_file_ids=["p1", "p2", "p3"], missing_fields=["price_vnd"])
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    awaiting = ctx.user_data.get("awaiting") or {}
    assert awaiting.get("listing_id") == lid and awaiting.get("field") == "price_vnd", \
        ("setup: intake price question not open", awaiting)
    return lid


def test_pasted_post_is_not_the_price_of_the_draft(h):
    lid = _ask_price(h)
    out = to_user(h.text(OWNER, LONG_POST))
    p = stored(lid)
    assert p.get("price_vnd") is None, f"draft got its price from the pasted post: {p.get('price_vnd')}"
    assert p.get("area_m2") == 60.0 and p.get("bedrooms") == 2, f"draft mixed with the paste: {p}"
    assert out, "paste while the intake waits for a price: bot silent"


def test_pasted_post_releases_the_question_and_goes_to_intake(h):
    lid = _ask_price(h)
    before = count_listings()
    h.text(OWNER, LONG_POST)
    awaiting = h.ctx(OWNER).user_data.get("awaiting") or {}
    assert not (awaiting.get("listing_id") == lid and awaiting.get("field") == "price_vnd"), \
        "the intake price question must be released by a pasted post"
    assert paste_reached_new_listing_flow(OWNER, LONG_POST, before), \
        "the pasted post was dropped: it is neither in the intake buffer nor a new listing"
    assert count_listings() - before <= 1, "one paste made more than one listing"


# ----------------------------------------------------------------- controls
# Not xfail: green on main, must stay green after the lane.

@pytest.mark.parametrize("typed,expected", [
    ("13tr", 13_000_000),
    ("8tr thương lượng", 8_000_000),
    ("Giá mới 13tr nhé, chủ nhà vừa giảm cho khách thuê lâu", 13_000_000),
])
def test_control_intake_price_answer_is_still_taken(h, typed, expected):
    lid = _ask_price(h)
    h.text(OWNER, typed)
    assert stored(lid).get("price_vnd") == expected, (typed, stored(lid).get("price_vnd"))
