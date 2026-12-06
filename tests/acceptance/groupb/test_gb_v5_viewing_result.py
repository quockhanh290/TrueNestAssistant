"""GROUPB item V5: record "Đã xem, khách thích" in one tap; say the right day.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8):
  - the result question (feat_remind_viewings.py:60-66) has buttons
    "✅ Đã xem" (vw:seen), "🚫 Khách không đến", "❌ Hủy lịch", "Tắt thông báo này"
    (feat_remind_viewings.py:74-80); it goes once (max_attempts=1, line 112);
  - "✅ Đã xem" opens the typing flow (feat_viewings.py:551-557 -> _begin_feedback)
    and the viewing stays "scheduled" until a text arrives; the prompt says
    "Hôm qua {pn} dẫn ..." in fixed text (feat_viewings.py:607 and :619), probe on
    main at 17:05 for a 15:00 viewing the same day: "Hôm qua anh dẫn ...";
  - the right day word already exists for the question itself:
    feat_remind_viewings._day_part (feat_remind_viewings.py:44-57);
  - the mini app sheet (pages-lists.js:285-317) closes a viewing with
    "Bỏ qua, chỉ ghi đã xem" (POST /api/viewing/<id>/done {}) or with typed text;
    the server rule is write_core.close_viewing_with_feedback (write_core.py:324).
Spec: _spec_groupb.md part 4 (stored text V5-T1 "Khách thích", web body
{"liked": true}); plan V5 (e2e-sim-plan-2026-10-25.md:181).
"""
import asyncio
import datetime as dt
import json

import pytest

import db
from db import vntime
from gb_harness import (OTHER, OWNER, XF, Harness, button_with, buttons,
                        labels, to_user)

DAY = (2026, 11, 3)        # a fixed future Vietnam day (Tuesday)
LIKED = "Khách thích"      # spec V5-T1


def at(h_, m_, day=DAY):
    return dt.datetime(*day, h_, m_, tzinfo=vntime.VN_TZ)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    harness.lid = harness.listing(building_name="Toà Xem")
    harness.cid = harness.client(name="Khách Xem", status="scheduled")
    yield harness
    harness.close()


def _tick(h, when):
    from reminders import feat_reminders
    cursor = len(h.outbox)
    asyncio.run(feat_reminders.reminder_tick(h.ctx(0), now=when))
    return [e for e in to_user(h.outbox[cursor:]) if "Khách phản ứng thế nào" in (e.get("text") or "")]


def _question(h, vid):
    out = _tick(h, at(17, 5))
    assert len(out) == 1, f"setup: the 17:05 tick sent {len(out)} result questions"
    return out[0]


def test_result_question_offers_one_tap_liked(h):
    vid = h.viewing(h.cid, h.lid, at=at(15, 0))
    q = _question(h, vid)
    assert button_with(q, "khách thích") is not None, labels(q)
    assert button_with(q, "Không đến") is not None, "keep the no-show button"  # label shortened by 2bbf1372 (24/11, UX-BROKER-REST)
    assert len(buttons(q)) <= 6


def test_one_tap_liked_closes_the_viewing_without_typing(h):
    vid = h.viewing(h.cid, h.lid, at=at(15, 0))
    q = _question(h, vid)
    liked = button_with(q, "khách thích")
    assert liked is not None, labels(q)
    h.pin_clock(at(17, 6))
    h.tap(OWNER, liked.callback_data)
    v = db.get_viewing(vid)
    assert v["status"] == "done", "V5: one tap must record the result"
    assert json.loads(v["feedback"] or "{}") == {"_all": LIKED}, v["feedback"]
    # write_core.py:309-313: done moves an early-pipeline client to "viewed" (Pro).
    assert db.get_client(h.cid, broker_id=OWNER)["status"] == "viewed"
    assert "viewing_feedback" not in h.ctx(OWNER).user_data, "no typing step may stay open"
    assert _tick(h, at(18, 0)) == [] and _tick(h, at(20, 30)) == [], "asked again that evening"


def test_liked_tapped_twice_or_by_another_broker_changes_nothing(h):
    vid = h.viewing(h.cid, h.lid, at=at(15, 0))
    liked = button_with(_question(h, vid), "khách thích")
    assert liked is not None
    h.tap(OTHER, liked.callback_data)
    assert db.get_viewing(vid)["status"] == "scheduled", "another broker closed the viewing"
    h.tap(OWNER, liked.callback_data)
    out = h.tap(OWNER, liked.callback_data)          # old message, second tap
    v = db.get_viewing(vid)
    assert v["status"] == "done" and json.loads(v["feedback"]) == {"_all": LIKED}
    assert to_user(out), "the second tap must answer something visible"


def test_web_liked_gives_the_same_row_as_the_bot(h):
    """Bot = mini app: POST /api/viewing/<id>/done {"liked": true} (spec V5-T2)."""
    vid_bot = h.viewing(h.cid, h.lid, at=at(15, 0))
    cid2 = h.client(name="Khách Web", status="scheduled")
    vid_web = h.viewing(cid2, h.lid, at=at(15, 30))
    questions = [q for q in _tick(h, at(17, 35))
                 if any(vid_bot in (getattr(b, "callback_data", "") or "") for b in buttons(q))]
    assert questions, "setup: no result question for the bot viewing"
    liked = button_with(questions[0], "khách thích")
    assert liked is not None, labels(questions[0])
    h.tap(OWNER, liked.callback_data)
    status, body = h.web("POST", f"/api/viewing/{vid_web}/done", {"liked": True})
    assert status == 200, body
    a, b = db.get_viewing(vid_bot), db.get_viewing(vid_web)
    assert (a["status"], a["feedback"]) == (b["status"], b["feedback"]) == ("done", json.dumps({"_all": LIKED}, ensure_ascii=False))


def test_mini_app_sheet_records_liked_in_one_tap(h):
    """Mini app (rule 25/10: run the real screen): Lịch xem -> Đã xem -> Khách thích."""
    vid = h.viewing(h.cid, h.lid, hours_ago=3)
    res = h.run_page("/viewings", {}, [{"click": "Đã xem"}, {"click": "Khách thích"}])
    posts = [r for r in res["requests"] if r["method"] == "POST" and r["url"].startswith(f"/api/viewing/{vid}/done")]
    assert len(posts) == 1, res["requests"]
    v = db.get_viewing(vid)
    assert v["status"] == "done" and json.loads(v["feedback"] or "{}") == {"_all": LIKED}, v["feedback"]


def test_mini_app_sheet_skip_records_seen_without_feedback(h):
    """Control (green on main): "Bỏ qua, chỉ ghi đã xem" closes the viewing done."""
    vid = h.viewing(h.cid, h.lid, hours_ago=3)
    res = h.run_page("/viewings", {}, [{"click": "Đã xem"}, {"click": "Bỏ qua"}])
    posts = [r for r in res["requests"] if r["method"] == "POST"]
    assert [p["url"].split("?")[0] for p in posts] == [f"/api/viewing/{vid}/done"], res["requests"]
    v = db.get_viewing(vid)
    assert v["status"] == "done" and not (v["feedback"] or ""), v["feedback"]


def test_seen_prompt_for_a_viewing_earlier_today_says_chieu_nay(h):
    vid = h.viewing(h.cid, h.lid, at=at(15, 0))
    h.pin_clock(at(17, 5))
    out = to_user(h.tap(OWNER, f"vw:seen:{vid}"))
    text = out[-1]["text"]
    assert "Hôm qua" not in text, text
    assert "Chiều nay" in text, text


def test_seen_prompt_uses_vietnam_date_when_host_date_differs(h):
    """Rule R12: 06:30 on 03/11 in Vietnam is still 02/11 in Calgary."""
    vid = h.viewing(h.cid, h.lid, at=at(6, 0))
    h.pin_clock(at(6, 30))
    text = to_user(h.tap(OWNER, f"vw:seen:{vid}"))[-1]["text"]
    assert "Sáng nay" in text and "Hôm qua" not in text, text


def test_seen_prompt_for_yesterday_still_says_hom_qua(h):
    """Control (green on main, must stay green)."""
    vid = h.viewing(h.cid, h.lid, at=at(15, 0, day=(2026, 11, 2)))
    h.pin_clock(at(9, 0))
    text = to_user(h.tap(OWNER, f"vw:seen:{vid}"))[-1]["text"]
    assert "Hôm qua" in text, text


def test_result_question_goes_once_that_evening(h):
    """Control (green on main): 16:55 none, 17:05 one, then none (max_attempts=1)."""
    h.viewing(h.cid, h.lid, at=at(15, 0))
    assert _tick(h, at(16, 55)) == []
    assert len(_tick(h, at(17, 5))) == 1
    assert _tick(h, at(17, 10)) == [] and _tick(h, at(18, 0)) == [] and _tick(h, at(20, 30)) == []
