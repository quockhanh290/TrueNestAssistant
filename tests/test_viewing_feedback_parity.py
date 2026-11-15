"""Feedback close parity: bot flow and the real mini-app HTTP route."""
import asyncio
import os
import sqlite3
import time

import pytest

import bot
from core import config
import db
from broker_clients import feat_viewings
from core import hints
from listings import write_core
from parity_helpers import bot_call, snapshot, web_call


A = 98201


@pytest.fixture(autouse=True)
def fresh_db():
    db.init_db()
    # Do not replace the database file between tests: the real HTTP server
    # used by web_call may have only just released a Windows file handle.
    conn = sqlite3.connect(config.DB_PATH)
    try:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        conn.execute("PRAGMA foreign_keys = OFF")
        for (name,) in tables:
            conn.execute("DELETE FROM " + name)
    finally:
        conn.close()
    db.get_or_create_broker(A, str(A), "Broker")
    db.update_broker(A, tier="pro")
    for key in hints.HINTS:
        db.mark_hint_seen(A, key)


def _listing():
    return db.create_listing(A, status="submitted", parsed={"district": "Sơn Trà"})


def _client():
    return db.create_client(A, name="Lan")


def _viewing(client_id, listing_ids):
    vid = write_core.schedule_viewing(A, client_id=client_id, listing_ids=listing_ids,
                                      scheduled_at=time.time() + 3600)["viewing_id"]
    db.update_viewing(vid, scheduled_at=time.time() - 3600)
    return vid


def _bot_callback(data, state):
    def call(update, ctx):
        ctx.user_data = state
        return bot.on_callback(update, ctx)
    return asyncio.run(bot_call(call, A, callback=data))


def _bot_text(text, state):
    def call(update, ctx):
        ctx.user_data = state
        return bot.on_text(update, ctx)
    return asyncio.run(bot_call(call, A, text=text))


def _row(vid):
    v = db.get_viewing(vid)
    c = db.get_client(v["client_id"], broker_id=A)
    return {"viewing": {k: v.get(k) for k in ("status", "feedback")},
            "client": {k: c.get(k) for k in ("status", "last_contact_at")}}


def test_bot_and_web_store_the_same_feedback_map_and_close_effects():
    cid = _client(); lids = [_listing(), _listing()]
    bot_vid, web_vid = _viewing(cid, lids), _viewing(cid, lids)
    state = {}
    _bot_callback("vw:fb:" + bot_vid, state)
    _bot_text("Khách thích vị trí", state)
    _bot_text("bỏ qua", state)
    bot_row = _row(bot_vid)
    status, body = web_call("POST", "/api/viewing/" + web_vid + "/done",
                            {"feedback": {lids[0]: "Khách thích vị trí"}}, A)
    assert (status, body["status"]) == (200, "done")
    web_row = _row(web_vid)
    assert bot_row["viewing"] == web_row["viewing"]
    assert bot_row["client"]["status"] == web_row["client"]["status"] == "viewed"
    assert snapshot(["viewings", "clients"])


def test_bot_refuses_a_too_long_answer_then_keeps_the_same_feedback_step():
    cid = _client(); vid = _viewing(cid, [])
    state = {}
    _bot_callback("vw:fb:" + vid, state)
    before = snapshot(["viewings"])

    refused = _bot_text("x" * 1001, state)
    assert refused[-1]["text"] == write_core.VIEWING_FEEDBACK_TOO_LONG_TEXT
    assert state["viewing_feedback"]["viewing_id"] == vid
    assert state["viewing_feedback"]["idx"] == 0
    assert snapshot(["viewings"]) == before

    saved = _bot_text("Khách muốn xem lại cuối tuần", state)
    assert "Cảm ơn" in saved[-1]["text"]
    assert "viewing_feedback" not in state
    assert feat_viewings.parse_feedback_map(db.get_viewing(vid)) == {
        "_all": "Khách muốn xem lại cuối tuần"}


@pytest.mark.parametrize("feedback,kind,text", [
    ({"foreign": "x"}, "feedback_foreign_listing", write_core.VIEWING_FEEDBACK_FOREIGN_TEXT),
    ({"_all": "x" * 1001}, "feedback_too_long", write_core.VIEWING_FEEDBACK_TOO_LONG_TEXT),
])
def test_web_refusal_is_the_shared_rule_and_writes_nothing(feedback, kind, text):
    vid = _viewing(_client(), [])
    before = snapshot(["viewings"])
    status, body = web_call("POST", "/api/viewing/" + vid + "/done", {"feedback": feedback}, A)
    assert (status, body["error"], body["error_vi"]) == (400, kind, text)
    assert snapshot(["viewings"]) == before


def test_no_body_keeps_done_without_feedback_and_monkeypatch_proves_shared_call(monkeypatch):
    vid = _viewing(_client(), [])
    status, body = web_call("POST", "/api/viewing/" + vid + "/done", None, A)
    assert (status, body["status"], db.get_viewing(vid)["feedback"]) == (200, "done", "")
    vid2 = _viewing(_client(), [])
    monkeypatch.setattr(write_core, "close_viewing_with_feedback",
                        lambda *_: {"ok": False, "kind": "feedback_too_long",
                                    "text_vi": "đã bị monkeypatch"})
    status, body = web_call("POST", "/api/viewing/" + vid2 + "/done", {"feedback": {"_all": "x"}}, A)
    # Red-before proof: without the shared call this assertion turns red.
    assert (status, body["error_vi"], db.get_viewing(vid2)["status"]) == (400, "đã bị monkeypatch", "scheduled")


def test_v2_done_sheet_markup_has_one_textarea_per_listing_builder():
    page = open(os.path.join(os.path.dirname(__file__), "..", "webapp", "static", "v2", "pages-lists.js"), encoding="utf-8").read()
    assert "function feedbackSheet(v)" in page
    assert "ids.map(function (id, i)" in page
    assert 'data-feedback="_all"' in page
    assert "Lưu phản hồi" in page and "Bỏ qua, chỉ ghi đã xem" in page
