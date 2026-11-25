"""R1 (Khanh 24/11): a CANCELLED viewing has no Call button - API show_call=false and no [data-bk-call] on the card."""
import json

from cal_harness import BROKER, booked, card, h, open_with_code, site, state_of, status_of  # noqa: F401
from ux_harness import Web


def _cancel_by_broker(h, b):
    from listings import write_core
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")


def test_api_cancelled_by_broker_has_no_call(h):
    """RED: db/share.py:701 still lists 'cancelled' in the show_call states -> True."""
    b = booked(h)
    _cancel_by_broker(h, b)
    out = state_of(b)
    assert out.get("state") == "cancelled", out
    assert out.get("show_call") is False, out


def test_api_cancelled_by_renter_has_no_call(h):
    """RED: same line; the renter cancels a pending viewing."""
    b = booked(h)
    with Web() as w:
        st, body = w.call("POST", f"/s/{b['token']}/booking-cancel", {"code": b["code"], "lang": "vi"})
    assert st == 200 and body.get("state") == "cancelled", (st, body)
    assert state_of(b).get("show_call") is False


def test_guard_declined_and_expired_still_show_call(h):
    """GUARD: only 'cancelled' loses the button; declined keeps it (UX-FIX2 1.3)."""
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    out = state_of(b)
    assert out.get("state") == "declined" and out.get("show_call") is True, out


def test_card_cancelled_by_broker_has_no_call_button(h, site):
    """RED: the real server says show_call=true for cancelled, so the card draws [data-bk-call]."""
    from cal_harness import open_with_code
    b = booked(h)
    _cancel_by_broker(h, b)
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "cancelled"
    assert c.locator("[data-bk-call]").count() == 0, "cancelled card still has the Call button"


def test_card_never_draws_call_for_cancelled_even_if_server_says_show_call(h, site):
    """RED: the card itself must not trust show_call for state=cancelled (stale server / old cache)."""
    b = booked(h)
    body = {"state": "cancelled", "text": "Lịch xem đã bị hủy.", "call_hint": "Gọi môi giới",
            "show_call": True, "can_cancel": False, "scheduled_at": None}
    site.page.route("**/booking-status", lambda r: r.fulfill(status=200, content_type="application/json",
                                                            body=json.dumps(body)))
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "cancelled"
    assert c.locator("[data-bk-call]").count() == 0
