"""S5 (owner decisions 04/11): when the renter cancels a confirmed viewing the broker of that viewing loses her number at
once, unless another confirmed viewing with the same broker still stands; a viewing that took place keeps the contact until
the request closes or expires, then every broker loses it and only the log stays. Spec: .coord/clientbot/s5-s12-spec.md."""
import json
import re

from s5s12_harness import *  # noqa: F401,F403
from s5s12_harness import (CONTACT, L, NAMES, OTHER_TG, T, app, booked_at, broker_key, cancel_visit, client_row,  # noqa: F401
                           confirm, contacts_ok, end_closed, end_expired, holds_number, page_of, phone, pick_homes,
                           post_times, prod, rebook, row_of, rw, sent_texts, stage)


def test_cancel_takes_the_number_off_that_brokers_card(app, rw):
    s = booked_at(app, rw)
    assert holds_number(client_row(rw, s.rid, L)), "control: the confirm gave Linh the number"
    rw.at(0, 12)
    cancel_visit(app, s)
    card = client_row(rw, s.rid, L)
    assert not card["phone"], card["phone"]
    assert not holds_number(card), "the number is nowhere on the card (notes included)"


def test_cancel_hides_the_telegram_handle_too(app, rw):
    s = stage(app, rw, channel="telegram", contact="@hoa_thue")
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    assert holds_number(client_row(rw, s.rid, L), "@hoa_thue"), "control: the handle is on the card"
    rw.at(0, 12)
    cancel_visit(app, s)
    assert not holds_number(client_row(rw, s.rid, L), "@hoa_thue")


def test_the_trace_of_the_cancelled_visit_stays(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    assert [v["status"] for v in rw.viewings(L)] == ["cancelled"], "the viewing row is kept, marked cancelled"
    row = rw.intent(s.rid, L)
    assert row["status"] == "cancelled" and row["contact_released_at"] is not None
    bot = rw.deliver()
    assert any("hủy" in t or "hủy" in t for t in sent_texts(bot, L)), "Linh is still told the renter cancelled"


def test_the_other_broker_keeps_the_number(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.at(0, 12)
    cancel_visit(app, s, uid=L)
    assert not holds_number(client_row(rw, s.rid, L))
    assert holds_number(client_row(rw, s.rid, T)), "Tuan's visit is untouched"


def test_booking_again_after_a_cancel_gives_the_number_back(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    assert not holds_number(client_row(rw, s.rid, L))
    rw.at(0, 13)
    rebook(app, s)
    assert not holds_number(client_row(rw, s.rid, L)), "waiting for a new hour: still no number"
    rw.at(0, 15)
    assert confirm(app, s.rid, L, s.slots[1])[0] == 200
    assert holds_number(client_row(rw, s.rid, L)), "a new confirm releases it again"


def test_a_second_confirmed_visit_with_the_same_broker_keeps_the_number(app, rw):
    """The card is found by phone, so two requests with the same number share one card at one broker."""
    first = booked_at(app, rw)
    second_rid, _, _ = rw.scene(tg=OTHER_TG)
    keys = page_of(app, second_rid, uid=OTHER_TG)["brokers"]
    keys = [b["home_keys"] for b in keys if b["name"] == NAMES[L]][0]
    assert app.call("POST", "/api/renter/offers/" + second_rid + "/shortlist", uid=OTHER_TG, body={"keys": keys})[0] == 200
    status, _ = post_times(app, second_rid, first.slots, "phone", CONTACT, uid=OTHER_TG)
    assert status == 200
    assert confirm(app, second_rid, L, first.slots[1])[0] == 200
    cid = rw.intent(first.rid, L)["client_id"]
    assert rw.intent(second_rid, L)["client_id"] == cid, "control: one shared card"
    rw.at(0, 12)
    cancel_visit(app, first)
    assert holds_number(client_row(rw, first.rid, L)), "the other request still has a confirmed visit with Linh"
    key = broker_key(page_of(app, second_rid, uid=OTHER_TG), NAMES[L])
    status, body = app.call("POST", "/api/renter/schedule/" + second_rid + "/cancel", uid=OTHER_TG, body={"key": key})
    assert status == 200, (status, body)
    assert not holds_number(client_row(rw, first.rid, L)), "the last confirmed visit is gone: number off"


# ---- a visit that took place, then the request ends ------------------------------------------------------------------

def test_a_visit_that_took_place_keeps_the_contact_until_the_request_ends(app, rw):
    s = booked_at(app, rw)
    rw.at(1, 12)                                              # the 09:00 viewing of day 1 is behind us
    rw.tick()
    rw.deliver()
    assert holds_number(client_row(rw, s.rid, L)), "visited, request still open: Linh keeps the contact"


def test_close_after_the_visit_takes_the_number_from_every_broker(app, rw):
    """UX-FIX 7.2(b), M1: đóng yêu cầu sau giờ xem giữ số cho từng môi giới đã xác nhận."""
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    rw.at(1, 16)
    end_closed(rw, s.rid)
    for uid in (L, T):
        assert holds_number(client_row(rw, s.rid, uid)), uid


def test_the_log_stays_when_the_number_goes(app, rw):
    s = booked_at(app, rw)
    rw.at(1, 16)
    end_closed(rw, s.rid)
    assert len(rw.viewings(L)) == 1 and rw.viewings(L)[0]["status"] != "cancelled", "the viewing record is kept"
    assert rw.intent(s.rid, L)["contact_released_at"] is not None
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    assert item["slot_at"] == s.slot and item["homes"], "the renter's log still names the visit and the homes"


def test_expiry_keeps_the_number_for_every_broker(app, rw):
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    end_expired(rw, s.rid)
    for uid in (L, T):
        assert holds_number(client_row(rw, s.rid, uid)), uid


def test_the_owner_sync_job_also_keeps_the_number(app, rw):
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    s = booked_at(app, rw)
    rw.at(9, 12)
    prod("db.renter_owner").sync_closed(now=rw.clock.t)
    assert rw.rr(s.rid)["status"] == "expired"
    assert holds_number(client_row(rw, s.rid, L))


def test_close_with_a_visit_still_ahead_cancels_it_and_takes_the_number(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 12)                                              # the visit is tomorrow 09:00
    end_closed(rw, s.rid)
    assert rw.viewings(L)[0]["status"] == "cancelled"
    assert not holds_number(client_row(rw, s.rid, L))


def test_a_broker_who_never_confirmed_gets_no_card(app, rw):
    s = booked_at(app, rw, uids=(L, T))                       # Tuan was asked, never confirmed
    end_closed(rw, s.rid)
    assert rw.clients(T) == []


# ---- the renter's own screen ---------------------------------------------------------------------------------------------

def test_the_contacts_answer_says_when_the_request_has_ended(app, rw):
    s = booked_at(app, rw)
    assert contacts_ok(app, s.rid).get("ended") is False, "the answer says whether the request has ended"
    rw.at(1, 16)
    end_closed(rw, s.rid)
    body = contacts_ok(app, s.rid)
    assert body.get("ended") is True and body["count"] == 1, "the list is kept as a log"


def test_the_old_promise_that_cancelling_does_not_revoke_is_gone_from_the_words(app, rw):
    for lang, stale in (("vi", ("không thu hồi", "vẫn giữ liên hệ")), ("en", ("does not revoke", "contact kept")),
                        ("ru", ("не отзывает", "контакт сохранён")), ("zh", ("不会收回", "仍保留联系方式")),
                        ("ko", ("회수하지 않", "연락처 유지"))):
        status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
        assert status == 200
        every = json.dumps(body["texts"], ensure_ascii=False)
        for phrase in stale:
            assert phrase not in every, (lang, phrase)


def test_new_contact_words_exist_in_five_languages_with_the_same_blanks(app, rw):
    seen = {}
    for lang in ("vi", "en", "ru", "zh", "ko"):
        status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
        assert status == 200
        for key in ("contacts_removed", "contacts_ended"):
            value = body["texts"].get(key)
            assert value and value.strip(), (lang, key)
            seen.setdefault(key, set()).add(tuple(sorted(re.findall(r"\{\w+\}", value))))
    assert all(len(v) == 1 for v in seen.values()), seen


def test_the_page_marks_a_removed_contact_on_the_row(app, rw, phone):
    s = booked_at(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    p = phone()
    p.go("/v2/contacts/" + s.rid, "[data-contacts-page]")
    p.wait('[data-contacts-state="ready"]')
    row = p.page.locator("[data-contact-row]").first
    assert row.get_attribute("data-contact-held") == "no"
    assert row.locator("[data-contact-removed]").count() == 1


# ---- owner answer 05/11: the broker cancelling takes the number too -----------------------------------------------------

def _broker_cancel(rw, uid, vid):
    assert prod("listings.write_core").close_viewing(uid, vid, "cancelled")["ok"]


def test_the_broker_cancelling_a_confirmed_visit_keeps_the_number(app, rw):
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    s = booked_at(app, rw)
    assert holds_number(client_row(rw, s.rid, L)), "control"
    rw.at(0, 12)
    _broker_cancel(rw, L, s.viewing_id)
    assert holds_number(client_row(rw, s.rid, L))


def test_the_broker_cancelling_keeps_the_number_while_another_visit_stands(app, rw):
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem.
    first = booked_at(app, rw)
    second_rid, _, _ = rw.scene(tg=OTHER_TG)
    keys = [b["home_keys"] for b in page_of(app, second_rid, uid=OTHER_TG)["brokers"] if b["name"] == NAMES[L]][0]
    assert app.call("POST", "/api/renter/offers/" + second_rid + "/shortlist", uid=OTHER_TG, body={"keys": keys})[0] == 200
    assert post_times(app, second_rid, first.slots, "phone", CONTACT, uid=OTHER_TG)[0] == 200
    assert confirm(app, second_rid, L, first.slots[1])[0] == 200
    rw.at(0, 12)
    _broker_cancel(rw, L, first.viewing_id)
    assert holds_number(client_row(rw, first.rid, L)), "the other confirmed visit still stands"
    _broker_cancel(rw, L, rw.intent(second_rid, L)["viewing_id"])
    assert holds_number(client_row(rw, first.rid, L)), "broker cancelled both visits and still keeps the number"
