"""RENTERTIMESACK (Khanh approved the Vietnamese wording 02/12/2026): after the renter sends her free times in the mini
app, the renter bot (Ember) tells her:

    Đã gửi <b>N giờ rảnh</b> của bạn tới <b>M môi giới</b> (K căn bạn chọn) ✅
    Môi giới sẽ chọn một giờ trong số đó. Có lịch xem là mình nhắn bạn ngay.
    [<b>X căn</b> chưa gửi được vì môi giới tạm thời không nhận lịch.]   <- only when X > 0
    Muốn đổi giờ: bấm <b>Sửa giờ rảnh</b> bên dưới.

N = times she just sent; M = agents whose invitation carries them (renter_viewing_ask queued in this save, or a still
pending invitation updated); K = their homes; X = homes of agents who could not take them (fee block, refresh
cooldown, cancelled and not reopened). Button "Sửa giờ rảnh" opens the v3 times screen /schedule/<request>.
A second save before the first notice went out replaces it (one message, newest numbers). no_broker = no message.

Real road: POST /api/renter/schedule/<rid> on the real threaded server (CB3 harness), then the real renter outbox tick
with the fake bot. Ground truth for M / K / X is read from send_queue and renter_shortlist, not from the payload.
"""
import json
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_CB3 = str(_HERE.parent / "cb3")
if _CB3 not in sys.path:
    sys.path.insert(0, _CB3)

from cb3_harness import (  # noqa: E402,F401  (app, rw are fixtures)
    CONTACT, H, L, M, SLOTS, T, app, buttons, confirm, decline, page_of, pick_homes, post_times, prod, rw, vn_ts,
)

KIND = "notice:times_sent"
LANGS = ("en", "vi", "ru", "zh", "ko")


def _ready(app, rw, *uids, lang="vi"):
    rid, _mr, _ids = rw.scene(lang=lang)
    pick_homes(app, rid, *uids)
    return rid


def _homes_of(rw, rid, *uids):
    return sum(1 for r in rw.shortlist(rid) if r["broker_id"] in uids)


def _times_rows(rw, rid):
    return rw.notices(rid, kind=KIND)


def _times_calls(rw, bot, rid):
    """Messages to the renter whose web button opens the times screen of this request."""
    out = []
    for call in rw.told_calls(bot, acks=True):
        urls = [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]
        if any(u.endswith("/v3/schedule/" + rid) for u in urls):
            out.append(call)
    return out


def _sent_once(rw, rid):
    bot = rw.tick()
    calls = _times_calls(rw, bot, rid)
    assert len(calls) == 1, rw.told(bot, acks=True)
    return calls[0]


# ---- queued once, with the numbers of the database -------------------------------------------------------------

def test_one_notice_is_queued_with_times_agents_and_homes_from_the_database(app, rw):
    rid = _ready(app, rw, L, T)
    status, body = post_times(app, rid)
    assert status == 200 and body == {"ok": True, "rebook_refused": 0}, (status, body)
    rows = _times_rows(rw, rid)
    assert len(rows) == 1, rows
    payload = json.loads(rows[0]["payload"])
    asked = {r["broker_id"] for r in rw.asks()}
    assert asked == {L, T}
    assert payload == {"slots": len(SLOTS), "brokers": len(asked), "homes": _homes_of(rw, rid, L, T), "held": 0}
    assert payload["homes"] == 3


def test_vi_text_is_the_approved_wording_and_the_button_opens_the_times_screen(app, rw):
    rid = _ready(app, rw, L, T)
    assert post_times(app, rid)[0] == 200
    call = _sent_once(rw, rid)
    assert call["text"] == (
        "Đã gửi <b>4 giờ rảnh</b> của bạn tới <b>2 môi giới</b> (3 căn bạn chọn) ✅\n"
        "Môi giới sẽ chọn một giờ trong số đó. Có lịch xem là mình nhắn bạn ngay.\n"
        "Muốn đổi giờ: bấm <b>Sửa giờ rảnh</b> bên dưới."), call["text"]
    assert (call.get("kw") or {}).get("parse_mode") == "HTML" or call.get("parse_mode") == "HTML"
    web = [b for b in buttons(call) if getattr(b, "web_app", None)]
    assert len(web) == 1 and web[0].text == "Sửa giờ rảnh"
    assert web[0].web_app.url.endswith("/v3/schedule/" + rid)
    assert "chưa gửi được" not in call["text"], "no held line when nobody was skipped"
    assert _times_rows(rw, rid)[0]["sent_at"] is not None


def test_en_text_singular_one_time_one_agent_one_home(app, rw):
    rid = _ready(app, rw, T, lang="en")
    assert _homes_of(rw, rid, T) == 1
    assert post_times(app, rid, [SLOTS[0]])[0] == 200
    call = _sent_once(rw, rid)
    assert call["text"] == (
        "Sent your <b>1 free time</b> to <b>1 agent</b> (1 home you picked) ✅\n"
        "The agent will pick one of these times. Once a viewing is booked, we'll message you right away.\n"
        "To change your times: tap <b>Edit free times</b> below."), call["text"]
    web = [b for b in buttons(call) if getattr(b, "web_app", None)]
    assert len(web) == 1 and web[0].text == "Edit free times"


def test_en_text_plural(app, rw):
    rid = _ready(app, rw, L, T, lang="en")
    assert post_times(app, rid)[0] == 200
    call = _sent_once(rw, rid)
    assert call["text"].startswith("Sent your <b>4 free times</b> to <b>2 agents</b> (3 homes you picked) ✅\n"), call["text"]


# ---- sending again ---------------------------------------------------------------------------------------------

def test_a_second_save_before_the_notice_went_out_replaces_it(app, rw):
    rid = _ready(app, rw, L, T)
    assert post_times(app, rid)[0] == 200
    assert post_times(app, rid, [vn_ts(3, 9), vn_ts(3, 10)])[0] == 200
    rows = _times_rows(rw, rid)
    assert len(rows) == 1, "two saves, one unsent notice"
    assert json.loads(rows[0]["payload"])["slots"] == 2
    call = _sent_once(rw, rid)
    assert call["text"].startswith("Đã gửi <b>2 giờ rảnh</b> của bạn tới <b>2 môi giới</b> (3 căn bạn chọn) ✅"), call["text"]


def test_a_save_after_the_notice_was_sent_queues_a_new_one(app, rw):
    rid = _ready(app, rw, L, T)
    assert post_times(app, rid)[0] == 200
    _sent_once(rw, rid)
    rw.clock.t += 600
    assert post_times(app, rid, [vn_ts(3, 9)])[0] == 200
    rows = _times_rows(rw, rid)
    assert len(rows) == 2 and [r["sent_at"] is None for r in rows] == [False, True]
    payload = json.loads(rows[1]["payload"])
    # both agents are still pending: the new times reach them too (no second renter_viewing_ask is queued)
    assert payload == {"slots": 1, "brokers": 2, "homes": 3, "held": 0}
    call = _sent_once(rw, rid)
    assert call["text"].startswith("Đã gửi <b>1 giờ rảnh</b> của bạn tới <b>2 môi giới</b>"), call["text"]


def test_sent_at_night_the_receipt_still_goes_out_at_once(app, rw):
    """TIMESACKNIGHT (Khanh 03/12/2026): the receipt answers a tap the renter just made, so 22:00-07:00 does not hold it."""
    rid = _ready(app, rw, L)
    rw.at(0, 23)
    assert post_times(app, rid)[0] == 200
    bot = rw.tick()
    assert len(_times_calls(rw, bot, rid)) == 1, rw.told(bot, acks=True)
    rows = _times_rows(rw, rid)
    assert len(rows) == 1 and rows[0]["sent_at"] is not None


def test_other_notices_still_wait_for_seven(app, rw):
    """Only the receipt is exempt: a booking made at night still waits out the quiet hours."""
    rid = _ready(app, rw, L)
    rw.at(0, 23)
    assert post_times(app, rid)[0] == 200
    rw.tick()
    assert confirm(app, rid, L, SLOTS[0])[0] == 200
    bot = rw.tick()
    for _ in range(3):              # one priority tier per tick
        rw.tick(bot)
    texts = rw.told(bot, acks=True)
    assert not any(("đã xác nhận lịch xem" in t.split("\n")[0]) for t in texts), texts
    rw.at(1, 7, 1)
    for _ in range(4):
        rw.tick(bot)
    texts = rw.told(bot, acks=True)
    assert any(("đã xác nhận lịch xem" in t.split("\n")[0]) for t in texts), "fixture: the booking does go out at 07:00"


def test_a_decline_in_the_same_tick_goes_out_together_with_the_receipt(app, rw):
    rid = _ready(app, rw, L, T)
    assert post_times(app, rid)[0] == 200
    assert decline(app, rid, T)[0] == 200
    bot = rw.tick()
    assert len(_times_calls(rw, bot, rid)) == 1
    assert len(rw.told(bot)) == 1, "the declined notice is not held back by the receipt"
    texts = rw.told(bot, acks=True)
    assert len(texts) == 2 and sum(t.startswith("Đã gửi") for t in texts) == 1, texts


# ---- agents that cannot take the times ---------------------------------------------------------------------------

@pytest.mark.parametrize("lock", ["in_debt", "ban"])
def test_a_locked_agent_adds_the_held_line_with_his_homes(app, rw, lock):
    rid = _ready(app, rw, L, T)
    getattr(rw, lock)(T)
    assert post_times(app, rid)[0] == 200
    asked = {r["broker_id"] for r in rw.asks()}
    assert asked == {L}
    held = _homes_of(rw, rid, T)
    payload = json.loads(_times_rows(rw, rid)[0]["payload"])
    assert payload == {"slots": 4, "brokers": 1, "homes": _homes_of(rw, rid, L), "held": held}
    assert held == 1
    call = _sent_once(rw, rid)
    assert call["text"] == (
        "Đã gửi <b>4 giờ rảnh</b> của bạn tới <b>1 môi giới</b> (2 căn bạn chọn) ✅\n"
        "Môi giới sẽ chọn một giờ trong số đó. Có lịch xem là mình nhắn bạn ngay.\n"
        "<b>1 căn</b> chưa gửi được vì môi giới tạm thời không nhận lịch.\n"
        "Muốn đổi giờ: bấm <b>Sửa giờ rảnh</b> bên dưới."), call["text"]


def test_en_held_line(app, rw):
    rid = _ready(app, rw, L, T, lang="en")
    rw.in_debt(L)
    assert post_times(app, rid)[0] == 200
    call = _sent_once(rw, rid)
    assert "\n<b>2 homes</b> could not be sent yet because the agent is temporarily not taking viewings.\n" in call["text"]


def test_no_broker_queues_no_notice(app, rw):
    rid = _ready(app, rw, L, T)
    rw.ban(L)
    rw.in_debt(T)
    before = rw.notices(rid)
    status, body = post_times(app, rid)
    assert status == 409 and body.get("error") == "no_broker", (status, body)
    assert _times_rows(rw, rid) == [] and rw.notices(rid) == before
    bot = rw.tick()
    assert _times_calls(rw, bot, rid) == []


# ---- the words in every language ---------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_every_language_has_the_words_and_counts(lang):
    text = prod("renter.renter_text")
    one = text.notice_times_sent_text(1, 1, 1, 0, lang)
    many = text.notice_times_sent_text(5, 3, 7, 2, lang)
    for body in (one, many):
        assert "{" not in body and "}" not in body and "—" not in body.split("\n")[0], body
        assert body.count("<b>") == body.count("</b>")
        assert "<b>%s</b>" % text.get("btn_edit_times", lang) in body.split("\n")[-1], "the edit line names the button"
    assert len(one.split("\n")) == 3 and len(many.split("\n")) == 4
    assert all(str(n) in many for n in (5, 3, 7, 2))
    assert lang == "en" or text.get("btn_edit_times", lang) != text.get("btn_edit_times", "en"), "translated"
