"""FLOWFIX-A (Khanh 29/11/2026, popup): a viewing invitation never hangs.
F1  the renter closes / the request expires while a broker still has a pending invitation: the invitation ends, leaves
    the broker's Pending tab, the broker gets one short message, a stale Confirm answers in words, not a bare 409.
F2  the renter unticks a broker: that broker is told, the old invitation message loses its buttons.
F3  12-hour reminder stays; 48 hours without an answer: the invitation expires, renter and broker are told.
Findings: .coord/deadend-2026-11-29/findings.md (F1, F2, F3). The worlds come from the CB3 acceptance harness (real HTTP
routes, the real broker sender with a fake bot, a frozen clock)."""
import json
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _sub in ("cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b", "s9"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb2b_harness import BoardBot  # noqa: E402
from cb3_harness import L, RENTER_TG, T, app, confirm, decline, pick_homes, post_times, prod, rw, stage, view  # noqa: E402,F401

HOUR = 3600


class Bot(BoardBot):
    """BoardBot + the call the product uses to take buttons off an old message."""
    fail_markup = False

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **kw):
        self.calls.append({"method": "edit_message_reply_markup", "chat_id": chat_id, "message_id": message_id,
                           "markup": reply_markup})
        if self.fail_markup:
            raise RuntimeError("message is not modified")


def _to(bot, chat):
    return [c["text"] for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == chat]


def _stripped(bot, chat):
    return [c["message_id"] for c in bot.calls if c["method"] == "edit_message_reply_markup" and c["chat_id"] == chat]


def _invited(app, rw, uids=(L, T)):
    """The renter ticked homes of these brokers and sent times; every invitation message was delivered."""
    s = stage(app, rw, uids=uids)
    rw.deliver(Bot())
    for uid in uids:
        assert rw.q("SELECT status FROM send_queue WHERE kind='renter_viewing_ask' AND broker_id=?", uid)[0][
            "status"] == "sent", "control: the invitation message went out"
    return s


def _ask_message_id(rw, rid, uid):
    row = rw.q("SELECT payload FROM send_queue WHERE kind='renter_viewing_ask' AND request_id=? AND broker_id=?",
               rid, uid)[0]
    return json.loads(row["payload"]).get("message_id")


def _pending_ids(uid):
    return [item["request_id"] for item in prod("db.renter").pending_viewing_requests(uid)]


def _close(rw, rid):
    assert prod("renter.renter_rules").close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"


def _expire_request(rw, rid):
    rw.at(9, 12)
    assert rw.renter.expire_requests(now=rw.clock.t) >= 1
    assert rw.rr(rid)["status"] == "expired"


# ---- F1 -----------------------------------------------------------------------------------------------------------

def test_f1_close_ends_every_pending_invitation_and_clears_the_tab(app, rw):
    s = _invited(app, rw)
    assert _pending_ids(L) == [s.rid] and _pending_ids(T) == [s.rid], "control: both see it in the Pending tab"
    _close(rw, s.rid)
    for uid in (L, T):
        assert rw.intent(s.rid, uid)["status"] == "closed", uid
        assert _pending_ids(uid) == [], "the dead invitation is not in the Pending tab"


def test_f1_close_tells_each_broker_once_and_takes_the_buttons_off(app, rw):
    s = _invited(app, rw)
    ids = {uid: _ask_message_id(rw, s.rid, uid) for uid in (L, T)}
    assert all(ids.values()), "control: the sent invitation kept its Telegram message id"
    _close(rw, s.rid)
    bot = rw.deliver(Bot())
    for uid in (L, T):
        told = _to(bot, uid)
        assert len(told) == 1, told
        # FINAL345 (Khanh 30/11): one message - "closed_proposed_invite"; "Nguyễn" = renter_ended.short_name
        assert "Khách Nguyễn đã đóng nhu cầu." in told[0] and "đã đề xuất" in told[0], told
        assert "cũng không cần phản hồi yêu cầu xem nhà của khách này nữa." in told[0], told
        assert _stripped(bot, uid) == [ids[uid]], "the old invitation message loses its buttons"
    assert rw.deliver(Bot()).calls == [], "nothing is told twice"


def test_f1_failing_to_edit_the_old_buttons_never_blocks_the_message(app, rw):
    s = _invited(app, rw, uids=(L,))
    _close(rw, s.rid)
    bot = Bot()
    bot.fail_markup = True
    rw.deliver(bot)
    assert len(_to(bot, L)) == 1
    # FINAL345: the invitation rode on the one "closed" message (renter_proposal_closed, payload invite=1)
    assert rw.q("SELECT status FROM send_queue WHERE kind='renter_proposal_closed' AND broker_id=?", L)[0]["status"] == "sent"


def test_f1_stale_confirm_and_decline_say_the_renter_closed(app, rw):
    s = _invited(app, rw, uids=(L,))
    _close(rw, s.rid)
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 409 and body["error"] == "not_available", (status, body)   # old code kept for the web client
    assert body["error_vi"] == "Khách đã đóng yêu cầu.", body
    status, body = decline(app, s.rid, L)
    assert status == 409 and body["error_vi"] == "Khách đã đóng yêu cầu.", (status, body)


def test_f1_the_pick_page_says_why(app, rw):
    s = _invited(app, rw, uids=(L,))
    _close(rw, s.rid)
    status, body = view(app, s.rid, L)
    assert status == 200 and body["status"] == "closed" and body["reason"] == "request_closed", (status, body)


def test_f1_expired_request_ends_invitations_too(app, rw):
    s = _invited(app, rw, uids=(L,))
    _expire_request(rw, s.rid)
    assert rw.intent(s.rid, L)["status"] == "closed" and _pending_ids(L) == []
    told = _to(rw.deliver(Bot()), L)
    assert len(told) == 1 and "Nhu cầu thuê của khách Nguyễn đã hết hạn." in told[0], told
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 409 and body["error_vi"] == "Yêu cầu của khách đã hết hạn.", (status, body)


def test_f1_profile_delete_ends_invitations(app, rw):
    s = _invited(app, rw, uids=(L,))
    body, status = prod("renter.renter_profile").delete(RENTER_TG, rw.clock.t)
    assert status == 200, body
    assert _pending_ids(L) == [], "the unreleased invitation row is erased with the profile (PRODFIX K7)"
    told = _to(rw.deliver(Bot()), L)
    assert len(told) == 1 and "Khách Nguyễn đã đóng nhu cầu." in told[0], told
    assert "cũng không cần phản hồi yêu cầu xem nhà" in told[0], told


def test_f1_invitation_never_delivered_is_closed_without_a_message(app, rw):
    s = stage(app, rw, uids=(L,))                      # the invitation message is still queued
    _close(rw, s.rid)
    assert rw.intent(s.rid, L)["status"] == "closed" and _pending_ids(L) == []
    assert rw.q("SELECT * FROM send_queue WHERE kind='renter_invite_ended'") == []
    told = _to(rw.deliver(Bot()), L)
    # SMALLFIX 2 still tells a broker who proposed homes; no invitation sentence (he never saw the invitation)
    assert len(told) == 1 and "yêu cầu xem nhà" not in told[0], told


def test_f1_booked_invitation_keeps_the_old_flow(app, rw):
    """The broker who confirmed keeps the S5/S12 flow (visit cancelled + one 'closed' message); only the other,
    still pending broker gets the new message."""
    s = stage(app, rw, uids=(L, T))
    rw.deliver(Bot())
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 200, (status, body)
    rw.deliver(Bot())
    _close(rw, s.rid)
    bot = rw.deliver(Bot())
    told_l = _to(bot, L)
    assert len(told_l) == 1 and "đã đóng nhu cầu" in told_l[0] and "hủy" in told_l[0], told_l   # test_prodfix_k7_close
    assert "lời mời xem nhà" not in told_l[0], told_l
    assert rw.q("SELECT * FROM send_queue WHERE kind='renter_invite_ended' AND broker_id=?", L) == []
    told_t = _to(bot, T)
    assert len(told_t) == 1 and "cũng không cần phản hồi yêu cầu xem nhà của khách này nữa." in told_t[0], told_t
    assert rw.intent(s.rid, T)["status"] == "closed"


# ---- F2 -----------------------------------------------------------------------------------------------------------

def test_f2_unticking_a_broker_tells_him_and_takes_the_buttons_off(app, rw):
    s = _invited(app, rw)
    ids = {uid: _ask_message_id(rw, s.rid, uid) for uid in (L, T)}
    pick_homes(app, s.rid, L)                          # the renter keeps Linh only
    assert rw.intent(s.rid, T)["status"] == "cancelled" and rw.intent(s.rid, L)["status"] == "pending"
    bot = rw.deliver(Bot())
    told = _to(bot, T)
    assert len(told) == 1, told
    # renter_text.BROKER_INVITE_ENDED_TEXT["withdrawn"]
    assert "Khách Nguyễn không còn chọn " in told[0] and "để xem nhà." in told[0], told
    assert _stripped(bot, T) == [ids[T]], "Tuan's old invitation message loses its buttons"
    assert _to(bot, L) == [] and _stripped(bot, L) == [], "Linh is untouched"
    assert _pending_ids(T) == [] and _pending_ids(L) == [s.rid]


def test_f2_stale_confirm_says_the_renter_changed_his_mind(app, rw):
    s = _invited(app, rw)
    pick_homes(app, s.rid, L)
    status, body = confirm(app, s.rid, T, s.slots[0])
    assert status == 409 and body["error_vi"] == "Khách đã bỏ chọn môi giới cho yêu cầu xem nhà này.", (status, body)
    status, body = view(app, s.rid, T)
    assert status == 200 and body["reason"] == "renter_changed_mind", (status, body)


def test_f2_a_broker_who_confirmed_is_not_withdrawn(app, rw):
    s = stage(app, rw, uids=(L, T))
    rw.deliver(Bot())
    assert confirm(app, s.rid, T, s.slots[0])[0] == 200
    rw.deliver(Bot())
    pick_homes(app, s.rid, L)
    assert rw.q("SELECT * FROM send_queue WHERE kind='renter_invite_ended' AND broker_id=?", T) == []


def test_f2_ask_not_delivered_means_no_withdraw_message(app, rw):
    s = stage(app, rw, uids=(L, T))                    # nothing delivered yet
    pick_homes(app, s.rid, L)
    assert rw.q("SELECT * FROM send_queue WHERE kind='renter_invite_ended'") == []
    assert _to(rw.deliver(Bot()), T) == []


# ---- F3 -----------------------------------------------------------------------------------------------------------

def _renter_notices(rw, rid):
    return rw.q("SELECT * FROM renter_message_queue WHERE request_id=? AND kind='notice:invite_expired'", rid)


def test_f3_reminder_at_12_hours_is_kept_and_nothing_expires_before_48(app, rw):
    s = _invited(app, rw, uids=(L,))
    notified = rw.intent(s.rid, L)["notified_at"]
    rw.clock.t = notified + 13 * HOUR
    rw.dispatch(Bot())
    assert rw.q("SELECT status FROM send_queue WHERE kind='renter_viewing_nudge' AND broker_id=?", L)[0]["status"] == "queued"
    rw.clock.t = notified + 48 * HOUR - 60
    rw.dispatch(Bot())
    assert rw.intent(s.rid, L)["status"] == "pending", "47 hours 59 minutes: still open"
    assert _renter_notices(rw, s.rid) == []


def test_f3_after_48_hours_the_invitation_expires_for_both_sides(app, rw):
    s = _invited(app, rw, uids=(L,))
    notified = rw.intent(s.rid, L)["notified_at"]
    rw.clock.t = notified + 48 * HOUR + 60
    rw.dispatch(Bot())
    assert rw.intent(s.rid, L)["status"] == "expired" and _pending_ids(L) == []
    told = _to(rw.deliver(Bot()), L)
    assert any("Yêu cầu xem nhà của khách Nguyễn đã hết hạn do chưa được phản hồi trong 48 giờ." in t for t in told), told
    assert len(_renter_notices(rw, s.rid)) == 1
    rbot = rw.tick(Bot())
    texts = rw.told(rbot)
    assert any("48 giờ" in t and "môi giới" in t for t in texts), texts      # renter_text notice_invite_expired (vi)
    button = [c for c in rw.told_calls(rbot) if "48 giờ" in c["text"]][0]["kw"]["reply_markup"].inline_keyboard[0][0]
    assert "/offers/" in button.web_app.url, "the way to other agents and homes"
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 409 and body["error_vi"] == "Lời mời xem nhà đã hết hạn.", (status, body)


def test_f3_expiry_runs_once(app, rw):
    s = _invited(app, rw, uids=(L,))
    rw.clock.t = rw.intent(s.rid, L)["notified_at"] + 50 * HOUR
    rw.dispatch(Bot())
    rw.deliver(Bot())
    rw.dispatch(Bot())
    assert _to(rw.deliver(Bot()), L) == []
    assert len(_renter_notices(rw, s.rid)) == 1


def test_f3_two_invitations_one_confirmed_only_the_silent_one_expires(app, rw):
    s = stage(app, rw, uids=(L, T))
    rw.deliver(Bot())
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    rw.deliver(Bot())
    rw.clock.t = rw.intent(s.rid, T)["notified_at"] + 49 * HOUR
    rw.dispatch(Bot())
    assert rw.intent(s.rid, L)["status"] == "booked", "the confirmed viewing is untouched"
    assert rw.intent(s.rid, T)["status"] == "expired"
    bot = rw.deliver(Bot())
    assert len(_to(bot, T)) == 1 and all("quá 48 giờ" not in t for t in _to(bot, L))
    assert len(_renter_notices(rw, s.rid)) == 1


def test_f3_both_silent_both_expire_with_one_renter_notice(app, rw):
    s = _invited(app, rw)
    rw.clock.t = rw.intent(s.rid, L)["notified_at"] + 49 * HOUR
    rw.dispatch(Bot())
    bot = rw.deliver(Bot())
    assert len(_to(bot, L)) == 1 and len(_to(bot, T)) == 1
    assert len(_renter_notices(rw, s.rid)) == 1, "one message to the renter, not one per agent"


def test_f3_expired_invitation_text_in_all_five_languages():
    from renter import renter_text
    seen = set()
    for lang in ("en", "vi", "ko", "zh", "ru"):
        text = renter_text.get("notice_invite_expired", lang)
        assert text and "[[" not in text and "{" not in text, (lang, text)
        seen.add(text)
    assert len(seen) == 5, "five different texts"
