"""VIEWDONE, the broker's client card (owner popup 07/11 after run10): a viewing behind us that the renter answered in S9
(any home with a verdict other than "could not view") counts as seen; the card counts those homes under "Căn đã xem" and
no longer says "Đã hẹn" for a viewing that is over. Bot card and mini app card show the same thing (one shared rule).
Spec: .coord/viewdone/spec.md sections 2, 3 and 4."""
from viewdone_harness import *  # noqa: F401,F403
from viewdone_harness import (BROKER_TOKEN, HOUR, L, VIEWING_STATES, after, answer, app, booked, bot_card,  # noqa: F401
                              bot_seen_numbers, card_id, client_row, end_closed, phone, prod, rw, seen_ids, web_card,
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
    assert prod("write_core").close_viewing(L, s.viewing_id, "cancelled")["ok"]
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
    assert not card.get("phone"), "control (S5): the number is gone"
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
    out = prod("write_core").close_viewing(L, s.viewing_id, "done")
    assert out["ok"] and out["kind"] == "done", out
    _, v = card_state(app, rw, s)
    assert v["status"] == "done" and v.get("state") == "done" and v["status_label"] == DONE


def test_the_broker_marks_done_after_the_renter_answered(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    out = prod("write_core").close_viewing(L, s.viewing_id, "done")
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
    assert n == 1 and n in bot_seen_numbers(text), f"bot and web count the same seen homes: web {n}, bot {text!r}"


def test_bot_card_past_with_no_answer_is_not_booked(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    text = bot_card(rw, s)
    assert BOOKED not in text, "a viewing that is over is not 'coming' on the bot card"
    assert all(n == 0 for n in bot_seen_numbers(text)), "nothing seen"


def test_bot_and_web_agree_after_close(app, rw):
    s = booked(app, rw)
    answer(app, s, ["may_close", "liked"])
    after(s, 7 * HOUR)
    end_closed(rw, s.rid)
    card, _ = card_state(app, rw, s)
    text = bot_card(rw, s)
    assert BOOKED not in text
    assert len(seen_ids(card)) == 2 and 2 in bot_seen_numbers(text), text


# ---- the mini app page -----------------------------------------------------------------------------------------------------------

def _tile_value(page, label):
    tile = page.locator(".tn-nt", has_text=label)
    assert tile.count() == 1, f"one tile '{label}'"
    return tile.locator(".tn-num").inner_text().strip()


def test_page_counts_the_seen_homes_and_drops_booked(app, rw, phone):
    s = booked(app, rw)
    answer(app, s, ["liked", "liked"])
    p = phone(tg=L, token=BROKER_TOKEN)
    p.go("/v2/clients/" + card_id(rw, s), ".tn-tiles")
    assert _tile_value(p.page, "Căn đã xem") == "2"
    shown = p.page.locator("main, body").first.inner_text()
    assert BOOKED not in shown and DONE in shown
    assert "chưa đi xem" not in shown
