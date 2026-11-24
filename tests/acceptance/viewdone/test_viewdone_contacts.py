"""VIEWDONE, the renter's "who holds your number" page (owner popup 07/11 after run10): the label of each broker row follows
the real state of the viewing: viewed / cancelled / request closed / still standing, plus "time has passed" for a viewing
behind us that the renter has not answered. Spec: .coord/viewdone/spec.md sections 2 and 4.

The tests read the state code and the held flag of the API, and compare the text on the page with the text served for
that state; they never compare whole sentences."""
import re

from viewdone_harness import *  # noqa: F401,F403
from viewdone_harness import (CONTACT_STATES, HOUR, L, NEW_KEYS, T, after, answer, app, booked, cancel_visit,  # noqa: F401
                              confirm, contact_row, contacts_ok, end_closed, end_expired, phone, prod, rw, texts)


def state_of(app, s):
    item = contact_row(app, s)
    assert item.get("state") in CONTACT_STATES, f"unknown state {item.get('state')!r}"
    return item


def held(item):
    """Spec 4: every row says whether that broker still holds the renter's number (the page no longer guesses it)."""
    assert isinstance(item.get("held"), bool), f"the row has no held flag: {sorted(item)}"
    return item["held"]


# ---- before and around the booked hour -------------------------------------------------------------------------------------

def test_before_the_hour_the_viewing_stands(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    item = state_of(app, s)
    assert item["state"] == "active", "guard: a coming viewing stands"
    assert held(item) is True


def test_inside_the_hour_of_the_viewing_it_still_stands(app, rw):
    s = booked(app, rw)
    after(s, HOUR - 60)                       # 09:59, the viewing may still be going on
    assert state_of(app, s)["state"] == "active", "guard: still inside the hour of the viewing"


# ---- after the hour ----------------------------------------------------------------------------------------------------------

def test_one_hour_after_with_no_answer_the_time_has_passed(app, rw):
    s = booked(app, rw)
    after(s, HOUR)                            # the same mark the S9 question uses
    item = state_of(app, s)
    assert item["state"] == "past", "no answer yet: not counted as seen"
    assert held(item) is True, "S5: a visit behind us keeps the contact while the request is open"


def test_answered_after_the_hour_is_viewed(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "disliked"])
    item = state_of(app, s)
    assert item["state"] == "viewed"
    assert held(item) is True


def test_one_home_answered_is_enough_to_be_viewed(app, rw):
    s = booked(app, rw)
    answer(app, s, ["may_close", None])
    assert state_of(app, s)["state"] == "viewed"


def test_one_home_not_viewed_and_one_liked_is_viewed(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "liked"])
    assert state_of(app, s)["state"] == "viewed"


def test_every_home_not_viewed_is_not_viewed(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "not_viewed"])
    item = state_of(app, s)
    assert item["state"] == "past", "'could not view' on every home is not a visit"
    assert held(item) is True


def test_changing_the_only_seen_answer_to_not_viewed_takes_viewed_away(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "not_viewed"])
    assert state_of(app, s)["state"] == "viewed", "control"
    answer(app, s, ["not_viewed", "not_viewed"])
    assert state_of(app, s)["state"] == "past", "computed from the answers as they are now"


def test_reading_the_page_does_not_rewrite_the_viewing(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    assert state_of(app, s)["state"] == "viewed"
    assert [v["status"] for v in rw.viewings(L)] == ["scheduled"], "spec 3: the state is worked out when read"


# ---- cancelled ---------------------------------------------------------------------------------------------------------------

def test_renter_cancel_before_the_hour_is_cancelled(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    item = state_of(app, s)
    assert item["state"] == "cancelled", "guard"
    assert held(item) is False


def test_broker_cancel_is_cancelled_and_stays_so_after_the_request_closes(app, rw):
    """UX-FIX 7.2(b).3, M1: môi giới đã tự huỷ vẫn giữ số khi khách đóng yêu cầu."""
    s = booked(app, rw)
    rw.at(0, 12)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
    assert state_of(app, s)["state"] == "cancelled"
    rw.at(0, 13)
    end_closed(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "cancelled", "the broker cancelled first: the row keeps saying so"
    assert held(item) is True


# ---- the request ends ----------------------------------------------------------------------------------------------------------

def test_request_closed_before_the_hour(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    end_closed(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "closed", "the renter closed her request; the visit did not happen because of that"
    assert held(item) is False


def test_request_closed_after_the_visit_was_answered(app, rw):
    """UX-FIX 7.2(b).3, M1: Ưng sau giờ xem rồi đóng nhu cầu vẫn giữ số."""
    s = booked(app, rw)
    answer(app, s, ["liked", None])
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    body = contacts_ok(app, s.rid)
    item = state_of(app, s)
    assert body["ended"] is True
    assert item["state"] == "viewed", "the visit took place; closing the request does not undo that"
    assert held(item) is True, "7.2(b).3: lịch đã qua giờ nên môi giới giữ số"


def test_request_closed_after_the_hour_with_no_answer(app, rw):
    """UX-FIX 7.2(b).3, M1: đóng sau giờ xem giữ số dù khách chưa trả lời."""
    s = booked(app, rw)
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "closed"
    assert held(item) is True


def test_request_expired_long_after_an_answered_visit(app, rw):
    s = booked(app, rw)
    answer(app, s, ["disliked", "disliked"])
    end_expired(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "viewed"
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    assert held(item) is True


def test_no_row_says_standing_once_the_request_has_ended(app, rw):
    """UX-FIX 7.2(b).6: trạng thái kết thúc không đổi, nhưng held phản ánh thẻ còn số thật."""
    s = booked(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    body = contacts_ok(app, s.rid)
    assert body["ended"] is True and body["items"]
    for item in body["items"]:
        assert item["state"] != "active", item
        assert held(item) is True, item


# ---- the words -------------------------------------------------------------------------------------------------------------------

def test_the_new_state_words_exist_in_five_languages(app, rw):
    for lang in ("vi", "en", "ru", "zh", "ko"):
        got = texts(app, lang)
        for key in NEW_KEYS:
            value = got.get(key)
            assert value and value.strip(), (lang, key)
            assert not re.findall(r"\{\w+\}", value), (lang, key, "no blank to fill")
        words = [got[k] for k in NEW_KEYS + ("contacts_active", "contacts_cancelled")]
        assert len(set(words)) == len(words), (lang, "each state reads differently", words)


def test_the_vietnamese_words_say_what_happened(app, rw):
    got = texts(app, "vi")
    assert "xem" in got["contacts_viewed"].lower()
    assert "qua" in got["contacts_past"].lower()
    assert "đóng" in got["contacts_closed"].lower()
    for key in NEW_KEYS:
        assert "hiệu lực" not in got[key].lower(), key


# ---- the page --------------------------------------------------------------------------------------------------------------------

def _row_on_page(phone, s):
    p = phone()
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    p.wait('[data-contacts-state="ready"]')
    return p.page.locator("[data-contact-row]").first


def test_page_shows_viewed_and_keeps_the_contact_while_open(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    want = texts(app, "vi")["contacts_viewed"]
    row = _row_on_page(phone, s)
    assert row.get_attribute("data-contact-state") == "viewed"
    assert row.get_attribute("data-contact-held") == "yes", "a visit behind us keeps the contact while the request is open"
    assert row.locator("[data-contact-removed]").count() == 0
    assert want in row.inner_text()


def test_page_after_close_shows_viewed_and_no_contact(app, rw, phone):
    """UX-FIX 7.2(b).3/.6, M1: trang sau khi đóng vẫn ghi môi giới giữ số đã mở."""
    s = booked(app, rw)
    answer(app, s, ["liked", None])
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    words = texts(app, "vi")
    row = _row_on_page(phone, s)
    shown = row.inner_text()
    assert row.get_attribute("data-contact-held") == "yes"
    assert row.locator("[data-contact-removed]").count() == 0
    assert words["contacts_viewed"] in shown
    assert words["contacts_active"] not in shown, "run10: 'Lịch còn hiệu lực' beside 'no longer has your number'"


def test_page_past_without_answer(app, rw, phone):
    s = booked(app, rw)
    after(s, HOUR + 60)
    words = texts(app, "vi")
    row = _row_on_page(phone, s)
    assert row.get_attribute("data-contact-state") == "past"
    assert row.get_attribute("data-contact-held") == "yes"
    assert words["contacts_past"] in row.inner_text()


# ---- G12 cross-check 07/11: expiry with no answer, crossings of the rules ------------------------------------------------

def test_request_expired_with_no_answer_is_closed(app, rw):
    s = booked(app, rw)
    end_expired(rw, s.rid)                    # day 9: long after the visit, nobody answered
    item = state_of(app, s)
    assert item["state"] == "closed"
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    assert held(item) is True


def test_renter_cancels_then_closes_is_closed(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    assert rw.intent(s.rid, L)["cancelled_by"] == "renter", "control: the renter's cancel is marked renter"
    rw.at(0, 13)
    end_closed(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "closed", "spec 2.4 rule 2: a renter cancel is folded into the close"
    assert held(item) is False


def test_broker_cancels_then_the_request_expires_is_cancelled(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
    assert rw.intent(s.rid, L)["cancelled_by"] == "broker", "control: close_viewing marks the broker (spec 0.3)"
    end_expired(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "cancelled"
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    assert held(item) is True, "the broker cancelled, the request then expired: the broker keeps the number"


def test_cancelled_wins_over_past(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    after(s, 3 * HOUR)                        # the cancelled hour is now behind us
    item = state_of(app, s)
    assert item["state"] == "cancelled", "a cancelled viewing never turns into 'time has passed'"
    assert held(item) is False


def test_viewed_wins_over_a_later_cancel(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
    assert rw.intent(s.rid, L)["status"] == "cancelled", "control: the intent is cancelled now"
    assert state_of(app, s)["state"] == "viewed", "spec 2.4 rule 1: the renter's answers say the visit took place"


def test_broker_marked_done_then_request_closed_is_viewed(app, rw):
    """UX-FIX 7.2(b).3/.6: lịch đã xem giữ số sau khi yêu cầu đóng."""
    s = booked(app, rw)
    after(s, 2 * HOUR)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "done")["ok"]
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    item = state_of(app, s)
    assert item["state"] == "viewed", "a viewing the broker marked done counts as viewed"
    assert held(item) is True


def test_page_closed_before_the_hour(app, rw, phone):
    s = booked(app, rw)
    rw.at(0, 12)
    end_closed(rw, s.rid)
    words = texts(app, "vi")
    row = _row_on_page(phone, s)
    assert row.get_attribute("data-contact-state") == "closed"
    assert row.get_attribute("data-contact-held") == "no"
    assert words["contacts_closed"] in row.inner_text()
    assert words["contacts_active"] not in row.inner_text()


def test_page_cancelled_by_the_broker(app, rw, phone):
    s = booked(app, rw)
    rw.at(0, 12)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
    words = texts(app, "vi")
    row = _row_on_page(phone, s)
    assert row.get_attribute("data-contact-state") == "cancelled", "guard"
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem (MG huỷ: còn số).
    assert row.get_attribute("data-contact-held") == "yes"
    assert words["contacts_cancelled"] in row.inner_text()
