"""RENTERCLOSE (Khanh 29/11/2026): the mini app closes the renter's own request through POST .../close."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "reqedit"))
from reqedit_harness import OTHER_TG, RENTER_TG, app, rw  # noqa: E402,F401

PATH = "/api/renter/request/"


def _reason(rw, rid):
    return [r["ref"] for r in rw.q("SELECT ref FROM renter_notice_log WHERE request_id=? AND kind='close_reason'", rid)]


def test_web_close_ends_the_request_like_the_bot_does(app, rw):
    rid = rw.request(lang="en", bridge=True)
    status, body = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={})
    assert status == 200 and body == {"ok": True, "status": "closed", "already": False}, (status, body)
    assert rw.rr(rid)["status"] == "closed"
    assert rw.vclient(rid)["status"] == "cancelled"
    mr = rw.q("SELECT status, closed_reason FROM match_requests WHERE id=?", rw.mr_of(rid))[0]
    assert mr["status"] == "closed" and mr["closed_reason"] == "closed_by_customer", mr
    status, page = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert page["request"]["editable"] is False and page["request"]["reason"] == "closed"


def test_web_close_twice_is_200_and_marked_already(app, rw):
    rid = rw.request(bridge=False)
    first = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={})
    second = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={})
    assert first[0] == 200 and first[1]["already"] is False
    assert second[0] == 200 and second[1]["already"] is True, second
    assert rw.rr(rid)["status"] == "closed"


def test_web_close_of_someone_elses_or_missing_request_is_404_and_changes_nothing(app, rw):
    rid = rw.request(bridge=False)
    status, body = app.call("POST", PATH + rid + "/close", uid=OTHER_TG, body={})
    assert status == 404 and body["error"] == "not_found", (status, body)
    assert rw.rr(rid)["status"] == "open"
    status, _ = app.call("POST", PATH + "rr:nope/close", uid=RENTER_TG, body={})
    assert status == 404


def test_web_close_reason_is_kept_once_and_a_bad_reason_is_400_without_closing(app, rw):
    rid = rw.request(bridge=False)
    status, body = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={"reason": "because"})
    assert status == 400 and body["error"] == "bad_reason" and body["text"], (status, body)
    assert rw.rr(rid)["status"] == "open" and _reason(rw, rid) == []
    status, _ = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={"reason": "found"})
    assert status == 200 and _reason(rw, rid) == ["found"]
    app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={"reason": "gone"})
    assert _reason(rw, rid) == ["found"]


def test_web_close_needs_a_signed_in_renter(app, rw):
    rid = rw.request(bridge=False)
    status, _ = app.call("POST", PATH + rid + "/close", body={})
    assert status == 401 and rw.rr(rid)["status"] == "open"


def test_close_texts_reach_the_edit_page_in_every_language(app, rw):
    for n, lang in enumerate(("vi", "en", "ru", "zh", "ko")):
        tg = 9500000 + n
        rid = rw.request(lang=lang, tg=tg, bridge=False)
        status, body = app.call("GET", PATH + rid, uid=tg)
        texts = body["texts"]
        # renter_text.py CLOSE_EDIT_KINDS
        for key in ("edit_btn_close", "edit_closing", "edit_close_confirm", "edit_close_failed", "edit_closed_title", "edit_closed_body"):
            assert texts[key] and "{" not in texts[key] and "[[" not in texts[key], (lang, key)


def test_record_close_reason_refuses_a_stranger_even_when_called_directly(app, rw):
    from renter import renter_rules
    rid = rw.request(bridge=False)
    renter_rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    assert renter_rules.record_close_reason(OTHER_TG, rid, "found", rw.clock.t) == "not_found"
    assert _reason(rw, rid) == []
    assert renter_rules.record_close_reason(RENTER_TG, rid, "found", rw.clock.t) == "recorded"


def test_request_past_expires_at_but_still_open_closes_like_in_the_bot(app, rw):
    rid = rw.request(bridge=False)
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET expires_at=1 WHERE id=?", (rid,))
        conn.commit()
    status, page = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert page["request"]["status"] == "open" and page["request"]["reason"] == "expired", page["request"]
    status, body = app.call("POST", PATH + rid + "/close", uid=RENTER_TG, body={})
    assert status == 200 and body["status"] == "closed", (status, body)
