"""B8 spec 1-3: one review per viewing, first write wins, Skip locks it too, bot = web through broker_review.

Khanh Q1: 1-5 stars + optional chips. Q4: no free text. The chips are the 8 review codes only (the home chip
broker_helpful stays a home chip, Q5). Stars outside 1..5 and unknown chips are refused and write nothing.
"""
import pytest

from b8_harness import (  # noqa: F401
    DAY, L, LATE, RENTER_TG, REVIEW_TAGS, app, auto_closed, bot_done, data_of_star, is_review_ask, need, on_screen_ask,
    post_review, press_chip, press_star, press_words, prod, record_stars, review_asks, review_due, reviews, rw,
    tags_of, web_done)


def _rated_on_bot(app, rw, stars=4, chips=("on_time",), send=True):
    sess, t0 = bot_done(app, rw)
    press_star(sess, stars)
    for code in chips:
        press_chip(sess, code)
    if send:
        press_words(sess, "gửi")
    return sess, t0


# ---- the bot path ------------------------------------------------------------------------------------------------------

def test_bot_stars_and_chips_are_stored_once_with_source_bot(app, rw):
    sess, _ = _rated_on_bot(app, rw, 2, ("late", "pushy_deposit"))
    found = reviews(rw, sess.s.viewing_id)
    assert len(found) == 1, found
    row = found[0]
    assert row["stars"] == 2 and tags_of(row) == ["late", "pushy_deposit"] and row["source"] == "bot", row
    assert int(row["broker_id"]) == L and row["request_id"] == sess.s.rid, row
    assert not is_review_ask(sess.screen), "after Gửi the question is gone (thanks line)"


def test_bot_chip_step_offers_all_eight_chips_at_any_star(app, rw):
    sess, _ = bot_done(app, rw)
    press_star(sess, 5)
    labels = [label.lower() for label in sess.buttons()]
    from b8_harness import CHIP_WORD
    for code, word in CHIP_WORD.items():
        assert any(word in label for label in labels), (f"chip {code} ({word}) missing at 5★", labels)
    assert not any("nhiệt tình" in label and "môi giới" in label for label in labels), \
        "the home chip 'Môi giới nhiệt tình' is not a review chip (Q5)"


def test_bot_star_alone_is_a_review_without_chips(app, rw):
    sess, _ = bot_done(app, rw)
    press_star(sess, 5)
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 5 and tags_of(row[0]) == [], "the star tap alone is stored (chips optional)"


def test_bot_chip_tapped_twice_is_off_again(app, rw):
    sess, _ = bot_done(app, rw)
    press_star(sess, 3)
    press_chip(sess, "extra_fees")
    press_chip(sess, "extra_fees")
    press_words(sess, "gửi")
    assert tags_of(reviews(rw, sess.s.viewing_id)[0]) == []


def test_bot_skip_stores_a_locked_row_without_stars(app, rw):
    sess, _ = bot_done(app, rw)
    press_words(sess, "bỏ qua")
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] is None and tags_of(row[0]) == [], row
    assert not is_review_ask(sess.screen)


def test_chips_are_locked_ten_minutes_after_the_stars(app, rw):
    sess, t0 = bot_done(app, rw)
    press_star(sess, 4)
    sess.at(rw.clock.t + 11 * 60)
    press_chip(sess, "pushy_deposit")
    assert tags_of(reviews(rw, sess.s.viewing_id)[0]) == [], "spec 3: chips only within 10 minutes of the stars"


# ---- first write wins, across bot and web -----------------------------------------------------------------------------

def test_old_star_button_after_rating_changes_nothing(app, rw):
    sess, _ = bot_done(app, rw)
    old = data_of_star(sess, 1)
    press_star(sess, 5)
    press_words(sess, "gửi")
    sess.tapper.tap(old)
    rows = reviews(rw, sess.s.viewing_id)
    assert len(rows) == 1 and rows[0]["stars"] == 5, "the first answer stays"


def test_bot_then_web_web_is_told_already_rated(app, rw):
    sess, _ = _rated_on_bot(app, rw, 4, ("on_time",))
    assert review_due(app, sess.s.rid) == [], "the page no longer offers the step"
    status, body = post_review(app, sess.s.rid, sess.s.viewing_id, 1, ["extra_fees"])
    assert status in (200, 409), (status, body)
    assert body.get("already") is True or body.get("error") == "already", ("the page is told it was rated", body)
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 4 and tags_of(row[0]) == ["on_time"] and row[0]["source"] == "bot"


def test_web_then_bot_old_question_changes_nothing(app, rw):
    sess, _ = bot_done(app, rw)                    # the bot question is on screen, not answered
    old = data_of_star(sess, 1)
    status, body = post_review(app, sess.s.rid, sess.s.viewing_id, 5, ["helpful"])
    assert status == 200, (status, body)
    out = sess.tapper.tap(old)
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 5 and row[0]["source"] == "web", row
    assert out, "the old message answers the tap (already rated)"


def test_skip_also_locks_the_web(app, rw):
    sess, _ = bot_done(app, rw)
    press_words(sess, "bỏ qua")
    assert review_due(app, sess.s.rid) == []
    post_review(app, sess.s.rid, sess.s.viewing_id, 5)
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] is None, "Skip is final (spec 5: no rating after Skip)"


def test_web_review_is_stored_with_source_web(app, rw):
    s = web_done(app, rw)
    status, body = post_review(app, s.rid, s.viewing_id, 3, ["as_described", "late"])
    assert status == 200, (status, body)
    row = reviews(rw, s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 3 and tags_of(row[0]) == ["as_described", "late"], row
    assert row[0]["source"] == "web"
    assert review_due(app, s.rid) == []


def test_web_skip_is_stored(app, rw):
    s = web_done(app, rw)
    status, body = post_review(app, s.rid, s.viewing_id, None)
    assert status == 200, (status, body)
    row = reviews(rw, s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] is None and tags_of(row[0]) == []


def test_domain_second_write_is_already_and_keeps_the_first(app, rw):
    s = web_done(app, rw)
    first = record_stars(rw, s, 2, "web")
    assert first[1] == 200, first
    second = record_stars(rw, s, 5, "bot")
    body = second[0]
    assert body.get("already") is True or body.get("error") == "already", second
    row = reviews(rw, s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 2 and row[0]["source"] == "web"


def test_old_bot_button_after_seven_days_writes_nothing(app, rw):
    sess, _ = bot_done(app, rw)
    slot = rw.intent(sess.s.rid, L)["slot_at"]
    sess.at(slot + 8 * DAY)
    press_star(sess, 5)
    assert reviews(rw, sess.s.viewing_id) == [], "spec 5: an old button after 7 days is expired"


def test_web_after_seven_days_writes_nothing(app, rw):
    s = web_done(app, rw)
    slot = rw.intent(s.rid, L)["slot_at"]
    rw.clock.t = slot + 8 * DAY
    status, body = post_review(app, s.rid, s.viewing_id, 5)
    assert status != 200 or body.get("error"), (status, body)
    assert reviews(rw, s.viewing_id) == []


# ---- refused input -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stars", [0, 6, -1, 3.5, "5", True])
def test_stars_outside_one_to_five_are_refused(app, rw, stars):
    s = web_done(app, rw)
    status, body = post_review(app, s.rid, s.viewing_id, stars)
    assert status == 400, (stars, status, body)
    assert reviews(rw, s.viewing_id) == []


@pytest.mark.parametrize("tags", [["great"], ["broker_helpful"], ["on_time", "nope"], "on_time", [1]])
def test_unknown_chips_are_refused(app, rw, tags):
    s = web_done(app, rw)
    status, body = app.call("POST", "/api/renter/review/" + s.rid, uid=RENTER_TG,
                            body={"viewing": s.viewing_id, "stars": 4, "tags": tags})
    assert status == 400, (tags, status, body)
    assert reviews(rw, s.viewing_id) == []


def test_free_text_is_not_stored(app, rw):
    """Khanh Q4: no free-text box; a note sent anyway never lands in the row."""
    s = web_done(app, rw)
    secret = "MG nay 0905123456 qua te"
    app.call("POST", "/api/renter/review/" + s.rid, uid=RENTER_TG,
             body={"viewing": s.viewing_id, "stars": 2, "tags": [], "note": secret})
    for row in reviews(rw, s.viewing_id):
        assert secret not in str(dict(row)) and "0905123456" not in str(dict(row))


def test_skip_with_chips_keeps_no_chips(app, rw):
    s = web_done(app, rw)
    post_review(app, s.rid, s.viewing_id, None, ["late"])
    for row in reviews(rw, s.viewing_id):
        assert row["stars"] is None and tags_of(row) == [], "a skipped review has no chips (schema CHECK)"


def test_review_chip_codes_are_the_eight_of_the_spec(app, rw):
    assert tuple(need("renter.broker_review", "REVIEW_TAGS")) == REVIEW_TAGS
    assert "broker_helpful" in prod("renter.renter_debrief").TAGS, "Q5: the home chip stays"


# ---- ownership ---------------------------------------------------------------------------------------------------------

def test_another_renter_cannot_rate(app, rw):
    s = web_done(app, rw)
    status, _ = post_review(app, s.rid, s.viewing_id, 1, uid=RENTER_TG + 7)
    assert status in (403, 404), status
    assert reviews(rw, s.viewing_id) == []
    res = record_stars(rw, s, 1, "web", tg=RENTER_TG + 7)
    assert res[1] in (403, 404), res
    assert reviews(rw, s.viewing_id) == []


def test_a_viewing_of_another_request_is_refused(app, rw):
    s = web_done(app, rw)
    status, _ = post_review(app, s.rid, "vw:0123456789ab", 4)
    assert status in (400, 404), status
    assert reviews(rw) == []


def test_someone_else_tapping_the_bot_star_writes_nothing(app, rw):
    sess, _ = bot_done(app, rw)
    press_star_data = data_of_star(sess, 1)
    sess.tapper.tap(press_star_data, uid=RENTER_TG + 7)
    assert reviews(rw, sess.s.viewing_id) == []


# ---- bot = web: one shared function ------------------------------------------------------------------------------------

def _spy(monkeypatch):
    mod = prod("renter.broker_review")
    real = need("renter.broker_review", "record_stars")
    seen = []

    def spy(*args, **kw):
        seen.append(args[4] if len(args) > 4 else kw.get("source"))
        return real(*args, **kw)

    monkeypatch.setattr(mod, "record_stars", spy)
    return seen


def test_the_bot_star_goes_through_broker_review_record_stars(app, rw, monkeypatch):
    seen = _spy(monkeypatch)
    sess, _ = bot_done(app, rw)
    press_star(sess, 4)
    assert seen == ["bot"], f"one call of the shared broker_review.record_stars with source bot, saw {seen}"
    assert reviews(rw, sess.s.viewing_id)[0]["stars"] == 4


def test_the_web_save_goes_through_broker_review_record_stars(app, rw, monkeypatch):
    seen = _spy(monkeypatch)
    s = web_done(app, rw)
    status, body = post_review(app, s.rid, s.viewing_id, 3, ["late"])
    assert status == 200, (status, body)
    assert seen == ["web"], f"one call of the shared broker_review.record_stars with source web, saw {seen}"


def test_auto_question_star_is_stored_like_the_bot(app, rw):
    sess, calls = auto_closed(app, rw)
    ask = review_asks(calls)
    assert len(ask) == 1, len(ask)
    on_screen_ask(sess, ask[0])
    press_star(sess, 1)
    row = reviews(rw, sess.s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] == 1 and row[0]["source"] == "bot", row
