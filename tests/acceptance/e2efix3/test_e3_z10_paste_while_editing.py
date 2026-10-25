"""E2EFIX3 part Z10: a whole new post pasted while the bot waits for a price
must not become the price of the listing being edited.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8), E2E run C:\\tmp\\e2e_run\\latest-report.json, check Z10
(D:\\TrueNest\\TrueNestE2E\\scripts\\e2e\\scenarios\\z.py:483-509): the old
listing's 12tr became 15tr ("Em cập nhật giá thành 15tr/tháng rồi nhé ✓").
Path read by the gate on main f030ddc: bot.on_text step 1b (bot.py:707-711)
hands any text to feat_listings._handle_edit_answer (1248) ->
_validate_edit (1042-1052) -> db.money.parse_price_answer (db/money.py:35)
-> its last fallback parser.parse_price (db/money.py:58-62), which finds
"15tr" inside the post. The fallback itself must stay: SMALLFIX gate r1
(tests/acceptance/smallfix/test_sf_gate_r1.py:80-88) pins "giá 8tr",
"tầm 8tr", "8tr thương lượng" as 8tr.
Default chosen for owner question Q1 of the spec: a post is released from
the edit step (like the commission step, feat_deals.py:522-528) and goes on
to the new-listing intake.
"""
import pytest

from e3_harness import (LONG_POST, OWNER, Harness, count_listings, paste_reached_new_listing_flow,
                        stored, to_user)


SHORT_MULTILINE_POST = "Cho thuê 15tr\n2PN Hải Châu 60m2\nLH 0907654321"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.parametrize("post", [LONG_POST, SHORT_MULTILINE_POST], ids=["long_one_line", "short_multiline"])
def test_pasted_post_does_not_overwrite_the_price(h, post):
    lid = h.listing()
    h.open_price_edit(lid)
    out = to_user(h.text(OWNER, post))
    p = stored(lid)
    assert p["price_vnd"] == 12_000_000, f"price of the edited listing taken from the paste: {p['price_vnd']}"
    assert p.get("area_m2") == 60.0 and p.get("bedrooms") == 2, f"edited listing mixed with the paste: {p}"
    assert out, "paste while waiting for a price: bot silent"


def test_pasted_post_releases_the_edit_step_and_goes_to_intake(h):
    lid = h.listing()
    before = count_listings()
    h.open_price_edit(lid)
    h.text(OWNER, LONG_POST)
    assert "editing" not in h.ctx(OWNER).user_data, "the price step must be released by a pasted post"
    assert paste_reached_new_listing_flow(OWNER, LONG_POST, before), \
        "the pasted post was dropped: it is neither in the intake buffer nor a new listing"
    assert count_listings() - before <= 1, "one paste made more than one listing"
    # after the release a short price no longer edits the old listing
    h.text(OWNER, "13tr")
    assert stored(lid)["price_vnd"] == 12_000_000


# ----------------------------------------------------------------- controls
# Not xfail: green on main, must stay green after the lane.

@pytest.mark.parametrize("typed,expected", [
    ("13tr", 13_000_000),
    ("8tr thương lượng", 8_000_000),
    # a sentence about the price, not a post: no second listing field
    ("Giá mới 13tr nhé, chủ nhà vừa giảm cho khách thuê lâu", 13_000_000),
])
def test_control_price_answer_is_still_taken(h, typed, expected):
    lid = h.listing()
    h.open_price_edit(lid)
    h.text(OWNER, typed)
    assert stored(lid)["price_vnd"] == expected, (typed, stored(lid)["price_vnd"])
    assert "editing" not in h.ctx(OWNER).user_data


def test_control_long_text_in_the_description_step_is_the_description(h):
    # The guard is for the price step only: a description is long by nature.
    lid = h.listing()
    h.open_field_edit(lid, "description")
    h.text(OWNER, LONG_POST)
    p = stored(lid)
    assert p["price_vnd"] == 12_000_000
    assert "cầu Rồng" in (p.get("description") or ""), f"description step lost the text: {p.get('description')!r}"
