"""VIEWDONE, the broker's client card (owner popup 07/11 after run10): a viewing behind us that the renter answered in S9
(any home with a verdict other than "could not view") counts as seen; the card counts those homes under "Căn đã xem" and
no longer says "Đã hẹn" for a viewing that is over. Bot card and mini app card show the same thing (one shared rule).
Spec: .coord/viewdone/spec.md sections 2, 3 and 4."""
from viewdone_harness import *  # noqa: F401,F403
from viewdone_harness import SLOTS  # noqa: F401
from viewdone_harness import (BROKER_TOKEN, HOUR, L, VIEWING_STATES, after, answer, app, booked, bot_card,  # noqa: F401
                              bot_seen_numbers, broker_viewing, card_id, other_listing, viewing_of, client_row, end_closed, phone, prod, rw, seen_ids, web_card,
                              web_viewing)

BOOKED = "Đã hẹn"
DONE = "Đã xem"


def answered_homes(rw, s, seen_only=True):
    got = rw.q("SELECT listing_id, verdict FROM renter_debrief WHERE viewing_id=? ORDER BY listing_id", s.viewing_id)
    return sorted(str(r["listing_id"]) for r in got if not seen_only or r["verdict"] != "not_viewed")


def card_state(app, rw, s):
    card = web_card(app, rw, s)
    v = web_viewing(card, s)
    assert v.get("state") in VIEWING_STATES + (None,), f"unknown state {v.get('state')!r}"
    return card, v


# ---- the mini app card --------------------------------------------------------------------------------------------------------

def test_before_the_hour_the_card_says_booked(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    card, v = card_state(app, rw, s)
    assert v["status_label"] == BOOKED and seen_ids(card) == [], "guard"
    assert v.get("state") == "scheduled", "spec 4: every viewing on the card carries its state"


def test_answered_viewing_is_seen_on_the_card(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "may_close"])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "done" and v["status_label"] == DONE
    assert v["status"] == "scheduled", "the stored status is not rewritten (spec 3: worked out when read)"
    assert sorted(map(str, seen_ids(card))) == answered_homes(rw, s), "both homes count as seen"


def test_only_the_homes_actually_seen_are_counted(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "liked"])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "done"
    seen = sorted(map(str, seen_ids(card)))
    assert seen == answered_homes(rw, s) and len(seen) == 1, f"the 'could not view' home is not seen: {seen}"


def test_an_unanswered_home_is_not_counted(app, rw):
    s = booked(app, rw)
    answer(app, s, ["disliked", None])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "done"
    assert len(seen_ids(card)) == 1


def test_answering_twice_does_not_count_a_home_twice(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    answer(app, s, ["disliked", "may_close"])
    card, _ = card_state(app, rw, s)
    ids = list(map(str, seen_ids(card)))
    assert len(ids) == len(set(ids)) == 2, ids


def test_past_with_no_answer_is_not_booked_and_not_seen(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    card, v = card_state(app, rw, s)
    assert v.get("state") == "past", "Tự áp: over, renter has not answered"
    assert v["status_label"] not in (BOOKED, DONE) and "qua" in v["status_label"].lower(), v["status_label"]
    assert seen_ids(card) == []


def test_every_home_not_viewed_is_past_and_not_seen(app, rw):
    s = booked(app, rw)
    answer(app, s, ["not_viewed", "not_viewed"])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "past" and v["status_label"] != DONE
    assert seen_ids(card) == []


def test_inside_the_hour_the_card_still_says_booked(app, rw):
    s = booked(app, rw)
    after(s, HOUR - 60)
    _, v = card_state(app, rw, s)
    assert v.get("state") == "scheduled" and v["status_label"] == BOOKED


def test_cancelled_viewing_stays_cancelled(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    assert prod("listings.write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
    after(s, 2 * HOUR)
    card, v = card_state(app, rw, s)
    assert v.get("state") == "cancelled" and v["status_label"] not in (BOOKED, DONE)
    assert seen_ids(card) == []


def test_closing_the_request_after_the_visit_keeps_it_seen(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", None])
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    card, v = card_state(app, rw, s)
    # M1/S12 (đặc tả ux-fix-2026-11-23 §7.1/7.2): MG giữ số trừ khi khách tự huỷ trước giờ xem (đóng sau giờ xem: số còn).
    assert card.get("phone"), "control (M1/S12): the number is kept, the visit was already behind us"
    assert v.get("state") == "done" and len(seen_ids(card)) == 1


def test_closing_the_request_before_the_hour_cancels_the_viewing_on_the_card(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    end_closed(rw, s.rid)
    after(s, 2 * HOUR)
    card, v = card_state(app, rw, s)
    assert v.get("state") == "cancelled" and seen_ids(card) == []


def test_the_broker_can_still_mark_the_viewing_done(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    assert card_state(app, rw, s)[1].get("state") == "past", "control"
    out = prod("listings.write_core").close_viewing(L, s.viewing_id, "done")
    assert out["ok"] and out["kind"] == "done", out
    _, v = card_state(app, rw, s)
    assert v["status"] == "done" and v.get("state") == "done" and v["status_label"] == DONE


def test_the_broker_marks_done_after_the_renter_answered(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    out = prod("listings.write_core").close_viewing(L, s.viewing_id, "done")
    assert out["ok"] and out["kind"] == "done", "the stored status was still scheduled, the broker flow is unchanged"
    card, v = card_state(app, rw, s)
    assert v.get("state") == "done" and len(seen_ids(card)) == 2


# ---- the bot card says the same ------------------------------------------------------------------------------------------------

def test_bot_card_before_the_hour_lists_the_booked_viewing(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    assert BOOKED in bot_card(rw, s), "control: the bot lists the coming viewing as booked"


def test_bot_card_after_an_answered_visit_matches_the_web(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "not_viewed"])
    card, _ = card_state(app, rw, s)
    text = bot_card(rw, s)
    assert BOOKED not in text, "run10: the bot card still said the viewing was booked"
    n = len(seen_ids(card))
    assert n == 1 and bot_seen_numbers(text) == [n], f"bot and web count the same seen homes: web {n}, bot {text!r}"
    assert BOOKED not in upcoming_line(text)


def upcoming_line(text):
    lines = [x for x in text.splitlines() if "Lịch sắp tới" in x]
    assert len(lines) <= 1, lines
    return lines[0] if lines else ""


def test_bot_card_past_with_no_answer_is_not_booked(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    text = bot_card(rw, s)
    assert BOOKED not in upcoming_line(text), "a viewing that is over is not under 'Lịch sắp tới'"
    assert BOOKED not in text
    assert bot_seen_numbers(text) == [], f"nothing seen, no count line: {text!r}"


def test_bot_and_web_agree_after_close(app, rw):
    s = booked(app, rw)
    answer(app, s, ["may_close", "liked"])
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    card, _ = card_state(app, rw, s)
    text = bot_card(rw, s)
    assert BOOKED not in text
    assert len(seen_ids(card)) == 2 and bot_seen_numbers(text) == [2], text


# ---- the mini app page -----------------------------------------------------------------------------------------------------------

def _tile_value(page, label):
    tile = page.locator(".tn-client-stats:not(.tn-client-stats--sk) > div", has_text=label)
    assert tile.count() == 1, f"one stat '{label}'"
    return tile.locator(".tn-num").inner_text().strip()


def test_page_counts_the_seen_homes_and_drops_booked(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    p = phone(tg=L, token=BROKER_TOKEN)
    p.go("/v2/clients/" + card_id(rw, s), ".tn-client-stats:not(.tn-client-stats--sk)")
    assert _tile_value(p.page, "Căn đã xem") == "2"
    shown = p.page.locator("main, body").first.inner_text()
    assert BOOKED not in shown and DONE in shown
    assert _tile_value(p.page, "Căn đã xem") != "0", "the old zero-seen hint is gone: the count is a number"


# ---- G12 cross-check 07/11 ------------------------------------------------------------------------------------------------

def test_exactly_one_hour_after_is_past(app, rw):
    s = booked(app, rw)
    after(s, HOUR)                            # 10:00 for the 09:00 viewing
    _, v = card_state(app, rw, s)
    assert v.get("state") == "past" and v["status_label"] != BOOKED


def test_a_pending_viewing_on_the_card_says_waiting(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    vid = broker_viewing(rw, s, SLOTS[2], status="pending")
    v = viewing_of(web_card(app, rw, s), vid)
    assert v["status_label"] == "Chờ xác nhận", "guard"
    assert v.get("state") == "pending"


def test_two_viewings_answers_follow_the_viewing_not_the_person(app, rw):
    """Viewing A (renter bot, answered) and viewing B (same card, booked by hand, never answered)."""
    s = booked(app, rw)
    rw.at(0, 12)
    extra = other_listing(rw, s)
    b = broker_viewing(rw, s, SLOTS[2], listing_ids=[extra] if extra else None)
    answer(app, s, ["liked", "liked"])
    rw.clock.t = SLOTS[2] + HOUR + 60        # B is over too
    card = web_card(app, rw, s)
    assert viewing_of(card, s.viewing_id).get("state") == "done"
    assert viewing_of(card, b).get("state") == "past", "B has no answer of its own"
    seen = sorted(map(str, seen_ids(card)))
    assert seen == answered_homes(rw, s), f"only A's homes are seen: {seen}"
    if extra:
        assert str(extra) not in seen


def test_two_answered_viewings_count_each_home_once(app, rw):
    s = booked(app, rw)
    rw.at(0, 12)
    b = broker_viewing(rw, s, SLOTS[2], listing_ids=list(answered_homes_all(rw, s)))
    answer(app, s, ["liked", "disliked"])
    rw.clock.t = SLOTS[2] + 2 * HOUR
    assert prod("listings.write_core").close_viewing(L, b, "done")["ok"], "the broker marks B done by hand"
    card = web_card(app, rw, s)
    ids = list(map(str, seen_ids(card)))
    assert len(ids) == len(set(ids)) == 2, f"union of the viewings, each home once: {ids}"


def answered_homes_all(rw, s):
    return [r["listing_id"] for r in rw.q("SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?"
                                          " ORDER BY listing_id", s.rid, L)]


def test_a_home_already_in_viewed_listings_is_not_counted_twice(app, rw):
    s = booked(app, rw)
    first = answered_homes_all(rw, s)[0]
    assert prod("db").link_listing(card_id(rw, s), first, broker_id=L), "control: the column already has the home"
    before = len(seen_ids(web_card(app, rw, s)))
    assert before == 1, "guard: the column is read as before"
    answer(app, s, ["liked", "liked"])
    ids = list(map(str, seen_ids(web_card(app, rw, s))))
    assert len(ids) == len(set(ids)) == 2, ids


def test_changing_the_answers_on_the_card(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "done" and len(seen_ids(card)) == 2, "control"
    answer(app, s, ["not_viewed", "not_viewed"])
    card, v = card_state(app, rw, s)
    assert v.get("state") == "past" and seen_ids(card) == [], "worked out from the answers as they are now"


def test_a_viewing_the_broker_booked_by_hand_also_shows_past(app, rw):
    """Tự áp 8: no renter bot involved."""
    s = booked(app, rw)
    rw.at(0, 12)
    b = broker_viewing(rw, s, SLOTS[2])
    rw.clock.t = SLOTS[2] + HOUR + 60
    v = viewing_of(web_card(app, rw, s), b)
    assert v.get("state") == "past" and v["status_label"] not in (BOOKED, DONE)
    rw.clock.t = SLOTS[2] - 60
    assert viewing_of(web_card(app, rw, s), b)["status_label"] == BOOKED, "before its hour it is booked"
