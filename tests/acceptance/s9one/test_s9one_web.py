"""S9ONE spec 5-6: the mini app closes a viewing the same way as the bot (bot = web, one shared function).

API: POST /api/renter/debrief/{request} takes an optional "finish": true (the web [Xong]); GET marks each viewing with
"closed". Page: on the last home of a viewing the detail step's single bottom button reads "Xong" instead of
"Căn tiếp ›"; pressing it saves the points and closes the viewing.
"""
import pathlib
import re

import pytest

from s9one_harness import (DONE, EARLY, END, LATE, NEXT, L, ROOT, Session, app, booked_one, booked_two, homes,
                           page_ok, phone, post, rows, rw)

DEBRIEF = "/api/renter/debrief/"


def _post_finish(app, rid, home, verdict, tags=(), reason=None, note=None):
    body = {"home": home, "verdict": verdict, "tags": list(tags), "finish": True}
    if reason is not None:
        body["reason"] = reason
    if note is not None:
        body["note"] = note
    return app.call("POST", DEBRIEF + rid, uid=__import__("s9one_harness").RENTER_TG, body=body)


# ---- API ------------------------------------------------------------------------------------------------------------

def test_web_answer_without_finish_waits_like_the_bot(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked", tags=["quiet"])[0] == 200
    sess.at(t0 + EARLY).run()
    assert sess.ends() == [] and sess.broker_summaries() == []
    assert page_ok(app, s.rid)["viewings"][0].get("closed") is False, "GET tells the page the viewing is still open"
    sess.at(t0 + LATE).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1
    assert page_ok(app, s.rid)["viewings"][0].get("closed") is True


def test_web_finish_closes_at_once_with_the_points(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked")[0] == 200
    status, body = _post_finish(app, s.rid, key, "liked", tags=["as_photos", "broker_helpful"])
    assert status == 200, (status, body)
    assert body["viewings"][0].get("closed") is True
    sess.run()
    assert len(sess.ends()) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Đúng như ảnh" in got[0] and "Môi giới nhiệt tình" in got[0], got
    assert "as_photos" in rows(rw, s.rid)[0]["tags"]


def test_web_finish_twice_and_bot_done_after_web_finish_send_nothing_again(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    sess.press("Ưng")                            # the bot message now shows Xong
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert _post_finish(app, s.rid, key, "liked")[0] == 200
    sess.run()
    assert _post_finish(app, s.rid, key, "liked", tags=["bright"])[0] == 200, "a later save is still accepted"
    sess.press(DONE)
    sess.at(rw.clock.t + LATE).run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1


def test_web_finish_on_a_home_that_is_not_the_last_does_not_close(app, rw):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    first = homes(page_ok(app, s.rid))[0]["key"]
    status, body = _post_finish(app, s.rid, first, "liked", tags=["bright"])
    assert status == 200, ("finish on a home that is not the last is still a normal save", status, body)
    stored = [r for r in rows(rw, s.rid) if r["verdict"]]
    assert len(stored) == 1 and stored[0]["verdict"] == "liked" and "bright" in stored[0]["tags"], stored
    sess.at(t0 + 3 * LATE).run()
    assert sess.ends() == [] and sess.broker_summaries() == [], "a viewing with an unanswered home never closes"
    assert page_ok(app, s.rid)["viewings"][0].get("closed") is False


@pytest.mark.parametrize("bad", ["true", 1, "yes"])
def test_web_finish_must_be_a_real_boolean(app, rw, bad):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    key = homes(page_ok(app, s.rid))[0]["key"]
    body = {"home": key, "verdict": "liked", "tags": [], "finish": bad}
    status, answer = app.call("POST", DEBRIEF + s.rid, uid=__import__("s9one_harness").RENTER_TG, body=body)
    assert status == 400 and answer.get("error") == "bad_field", (status, answer)
    assert rows(rw, s.rid) == [], "a refused body writes nothing"
    sess.at(t0 + EARLY).run()
    assert sess.ends() == [] and sess.broker_summaries() == []


def test_page_done_holds_during_the_wait_and_finished_follows_the_close(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked")[0] == 200
    sess.at(t0 + 60)
    body = page_ok(app, s.rid)
    assert body["done"] is True, "spec Tự áp 8: the page's done keeps its old meaning during the 2-minute wait"
    assert body.get("finished") is False, "finished waits for the close"
    sess.at(t0 + LATE).run()
    assert page_ok(app, s.rid).get("finished") is True


def test_web_could_not_view_on_the_last_home_closes_at_the_reason(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "not_viewed", reason="broker_moved")[0] == 200
    sess.run()
    assert len(sess.ends()) == 1 and len(sess.broker_summaries()) == 1, "same rule as the bot reason tap"


def test_a_stranger_cannot_finish(app, rw):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked")[0] == 200
    body = {"home": key, "verdict": "liked", "tags": [], "finish": True}
    status, _ = app.call("POST", DEBRIEF + s.rid, uid=__import__("s9one_harness").RENTER_TG + 1, body=body)
    assert status in (403, 404)
    sess.run()
    assert sess.ends() == [] and sess.broker_summaries() == []


# ---- texts ----------------------------------------------------------------------------------------------------------

def test_the_done_label_exists_in_five_languages():
    from renter import renter_text
    assert "debrief_finish" in renter_text.DEBRIEF_KINDS
    for lang in ("vi", "en", "ru", "zh", "ko"):
        value = renter_text._TEXT[lang].get("debrief_finish")
        assert value and "{" not in value, (lang, value)
    assert renter_text._TEXT["vi"]["debrief_finish"] == DONE
    assert renter_text._TEXT["en"]["debrief_finish"].strip().lower() == "done"
    no_answer = renter_text.BROKER_VIEWING_TEXT.get("debrief_no_answer")
    assert no_answer and "chưa trả lời" in no_answer and "{" not in no_answer, no_answer


# ---- the page (Playwright) ------------------------------------------------------------------------------------------

def _run_outside_the_browser_loop(sess):
    """Playwright's sync API keeps an asyncio loop running in this thread; the send tick uses asyncio.run, so run it
    in a worker thread (coordinator fix 07/11, harness only)."""
    import threading
    err = []

    def work():
        try:
            sess.run()
        except BaseException as e:  # re-raised below in the test thread
            err.append(e)
    t = threading.Thread(target=work)
    t.start()
    t.join(120)
    assert not t.is_alive(), "the send tick hung"
    if err:
        raise err[0]


def _open(p, rid):
    p.go("/v2/debrief/" + rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="ready"]')


def test_page_last_home_bottom_button_is_done_and_closes(app, rw, phone):
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    p = phone()
    _open(p, s.rid)
    p.tap('[data-verdict="liked"]')
    p.wait("[data-tag]")
    assert (p.main_button() or "").strip() == DONE, "the only home: the bottom button is Xong"
    p.tap('[data-tag="quiet"]')
    p.tap(".actionbar[data-chrome] .actionbar__btn--main")
    p.wait("[data-summary-line]")
    _run_outside_the_browser_loop(sess)
    assert len(sess.ends()) == 1
    got = sess.broker_summaries()
    assert len(got) == 1 and "Yên tĩnh" in got[0], got


def test_page_first_of_two_keeps_next_home(app, rw, phone):
    s = booked_two(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    p = phone()
    _open(p, s.rid)
    p.tap('[data-verdict="liked"]')
    p.wait("[data-tag]")
    assert (p.main_button() or "").strip() == NEXT
    p.tap(".actionbar[data-chrome] .actionbar__btn--main")
    p.wait("[data-verdict]")
    p.tap('[data-verdict="disliked"]')
    p.wait("[data-tag]")
    assert (p.main_button() or "").strip() == DONE


def test_page_source_has_no_written_done_label():
    source = pathlib.Path(ROOT, "webapp", "static", "v2", "pages-debrief.js").read_text("utf-8")
    assert "debrief_finish" in source, "the page reads the label from the texts"
    assert not re.search(r"['\"]Xong['\"]|['\"]Done['\"]", source), "no label written into the page code"
