"""RUIFIX8 item 1 - the deal_check bot message opens the /v2/deal screen, and that screen finds every home the
question can be about (a home on the renter's shortlist with a broker whose contact was released), not only homes of
a booked viewing whose slot has passed.  Meaning only (G10)."""
import rf8_harness  # noqa: F401
from deal30_harness import RENTER_TG, h, truenest_renter, at  # noqa: F401
from rf8_harness import need


def _content(rid, lid, lang="en"):
    import json
    from renter import feat_renter_outbox
    row = {"kind": "notice:deal_check", "payload": json.dumps({"listing_id": lid})}
    return feat_renter_outbox._content(row, {"id": rid, "language": lang, "renter_telegram_id": RENTER_TG})


def _key(rid, lid):
    from db import renter
    return renter.offer_code(rid, "home", lid)


def test_1a_deal_check_message_has_a_button_to_the_deal_screen_of_this_home(h):
    lid = h.listing(building_name="Toà Hỏi Mở")
    tn = truenest_renter(h, [lid])
    _body, markup = _content(tn["request_id"], lid)
    urls = [b.web_app.url for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]
    # 881ec715 (27/11, V3CUT): the bot deal button opens the v3 page (ui="v3"), not /v2
    want = "/v3/deal/" + tn["request_id"] + "/" + _key(tn["request_id"], lid)
    assert any(u.endswith(want) for u in urls), ("no button to the deal screen of this home", urls, want)
    answers = [b for row in markup.inline_keyboard for b in row if (b.callback_data or "").startswith("rb:dc:")]
    assert len(answers) == 3, "guard: the three one-tap answers stay in the message"


def test_1b_deal_screen_opens_for_a_home_whose_viewing_has_not_happened_yet(h):
    """The broker marks the home rented before the viewing: the renter is asked, the screen must open."""
    from renter import renter_deal_screen
    lid = h.listing(building_name="Toà Chưa Xem")
    tn = truenest_renter(h, [lid], viewing_at=at(18, 0, plus_days=2))
    rid = tn["request_id"]
    body, status = renter_deal_screen.page(RENTER_TG, rid, _key(rid, lid))
    assert status == 200, ("deal screen 404 for a home the renter is asked about", body)
    body, status = renter_deal_screen.answer(RENTER_TG, rid, _key(rid, lid), {"answer": "negotiating"})
    assert status == 200, body
    assert need("renter.renter_deal_check", "answers")(rid) == {lid: "negotiating"}


def test_1c_guard_viewed_home_opens(h):
    from renter import renter_deal_screen
    lid = h.listing(building_name="Toà Đã Xem")
    tn = truenest_renter(h, [lid])
    _body, status = renter_deal_screen.page(RENTER_TG, tn["request_id"], _key(tn["request_id"], lid))
    assert status == 200


def test_1d_guard_home_outside_the_shortlist_and_other_renter_get_404(h):
    from renter import renter_deal_screen
    lid, other = h.listing(building_name="Toà Của Khách"), h.listing(building_name="Toà Ngoài")
    tn = truenest_renter(h, [lid], viewing_at=at(18, 0, plus_days=2))
    rid = tn["request_id"]
    assert renter_deal_screen.page(RENTER_TG, rid, _key(rid, other))[1] == 404, "a home never shortlisted"
    assert renter_deal_screen.page(88009999, rid, _key(rid, lid))[1] == 404, "another Telegram user"


def test_1e_guard_no_released_contact_no_screen(h):
    import sqlite3
    from core import config
    from renter import renter_deal_screen
    lid = h.listing(building_name="Toà Chưa Mở Số")
    tn = truenest_renter(h, [lid], viewing_at=at(18, 0, plus_days=2))
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("UPDATE renter_contact_intents SET contact_released_at=NULL, status='pending' WHERE request_id=?",
                 (tn["request_id"],))
    conn.commit()
    conn.close()
    assert renter_deal_screen.page(RENTER_TG, tn["request_id"], _key(tn["request_id"], lid))[1] == 404
