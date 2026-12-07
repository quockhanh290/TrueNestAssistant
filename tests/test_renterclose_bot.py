"""RENTERCLOSE (Khanh 29/11/2026): the renter bot offers Close request on the saved card and asks why after the close."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, U2, FULL_VI, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402,F401
from cb_harness import all_buttons, data_with, env, prod  # noqa: E402,F401


def tap_on(env, uid, data, message_id):
    """A tap on a bubble with its own message id (the harness tap always uses id 1, like one single message)."""
    user, ch = FakeUser(uid, "vi"), FakeChat(uid)
    msg = FakeMessage(env, ch, user, text="old")
    msg.message_id = message_id
    return env._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(env, data, user, msg)))


def _posted(env):
    out = env.past_move_in(U1, env.say(U1, FULL_VI))      # RENTERCOPY 07/12: the typed road asks the date
    after = env.tap(U1, data_with(out, "rb:ok:"))
    return env.reqs(U1)[-1]["id"], after


def _reason(env, rid):
    return [r["ref"] for r in env.q("SELECT ref FROM renter_notice_log WHERE request_id=? AND kind='close_reason'", rid)]


def test_saved_card_has_close_request_beside_edit_request(env):
    text = prod("renter.renter_text")
    rid, after = _posted(env)
    labels = [label for label, _data in all_buttons(after)]
    # renter_text.py: btn_close = "Đóng nhu cầu" (vi); the callback is the one /me already uses (feat_renter.py rb:close)
    assert text.get("btn_close", "vi") in labels
    assert data_with(after, "rb:close:") == "rb:close:" + rid
    assert text.get("btn_view_edit_request", "vi") in labels      # RENTERMSG2 (02/12): saved card's Edit label


def test_close_then_one_tap_reason_is_recorded_once(env):
    text = prod("renter.renter_text")
    rid, _ = _posted(env)
    env.tap(U1, "rb:close:" + rid)
    assert env.reqs(U1)[0]["status"] == "open"                 # the first tap only asks
    out = env.tap(U1, "rb:closeyes:" + rid)
    assert env.reqs(U1)[0]["status"] == "closed"
    assert data_with(out, "rb:cwf:") == "rb:cwf:" + rid and data_with(out, "rb:cwg:") == "rb:cwg:" + rid
    ask = [e for e in out if data_with([e], "rb:cwf:")]
    assert len(ask) == 1 and text.get("close_why_ask", "vi") in ask[0]["text"]   # a separate message, not the locked one
    assert _reason(env, rid) == []                              # closing never waits for the answer
    tap_on(env, U1, "rb:cwf:" + rid, 2)
    assert _reason(env, rid) == ["found"]
    tap_on(env, U1, "rb:cwg:" + rid, 3)                                # tap on the old message again: first answer stays
    assert _reason(env, rid) == ["found"]


def test_gone_reason_and_another_account_cannot_record(env):
    rid, _ = _posted(env)
    tap_on(env, U2, "rb:cwg:" + rid, 2)                         # still open and not his: nothing
    assert _reason(env, rid) == []
    tap_on(env, U1, "rb:cwg:" + rid, 3)                         # open request: no reason before the close
    assert _reason(env, rid) == []
    env.tap(U1, "rb:closeyes:" + rid)
    tap_on(env, U2, "rb:cwg:" + rid, 4)
    assert _reason(env, rid) == []
    tap_on(env, U1, "rb:cwg:" + rid, 5)
    assert _reason(env, rid) == ["gone"]


def test_closing_twice_is_quiet_and_has_no_reason_buttons(env):
    rid, _ = _posted(env)
    env.tap(U1, "rb:closeyes:" + rid)
    second = env.tap(U1, "rb:closeyes:" + rid)
    assert env.reqs(U1)[0]["status"] == "closed"
    assert not data_with(second, "rb:cw")                      # the locked first message answers with a toast only


def test_no_proposal_or_reminder_is_sent_after_the_close(env):
    notify = prod("renter.renter_notify")
    rid, _ = _posted(env)
    assert [r for r in env.queue() if r["request_id"] == rid and r["sent_at"] is None], "fixture: something waits"
    env.tap(U1, "rb:closeyes:" + rid)
    env.clock.advance(hours=3)
    batch = notify.outbox_batch(env.clock.ts())
    mine = [r for r in batch if r["request_id"] == rid]
    # renter_notify.py ENDED_KINDS: only the end-of-life messages may still go out
    assert all(r["kind"] in notify.ENDED_KINDS for r in mine), [r["kind"] for r in mine]
    pending = env.q("SELECT kind FROM renter_message_queue WHERE request_id=? AND sent_at IS NULL AND failed_at IS NULL", rid)
    # renter_request_created is the bridge job, not a message; the scan below must not reopen anything
    assert all(r["kind"] in notify.ENDED_KINDS + ("renter_request_created",) for r in pending), pending
    prod("db.renter_scan").dispatch_once(now=env.clock.ts())
    assert not env.q("SELECT 1 FROM match_requests WHERE client_id=? AND status='open'", "renter-client:" + rid)


def test_no_offer_notice_carries_close_request_and_it_closes(env):
    outbox = prod("renter.feat_renter_outbox")
    text = prod("renter.renter_text")
    rid, _ = _posted(env)
    request = prod("db.renter").get_request(rid)
    # feat_renter_outbox.py _content(row, request): kind notice:no_offer -> (body, markup)
    body, markup = outbox._content({"kind": "notice:no_offer", "payload": "{}"}, request)
    buttons = [(b.text, b.callback_data) for row in markup.inline_keyboard for b in row]
    assert (text.get("btn_close", "vi"), "rb:close:" + rid) in buttons
    assert len(markup.inline_keyboard) >= 2          # the edit/stock web button stays
    env.tap(U1, "rb:close:" + rid)
    env.tap(U1, "rb:closeyes:" + rid)
    assert env.reqs(U1)[0]["status"] == "closed"


def test_reason_keyboard_never_overflows_in_any_language(env):
    policy = prod("tgkit.keyboard_policy")
    text = prod("renter.renter_text")
    for lang in ("en", "vi", "ru", "zh", "ko"):
        from types import SimpleNamespace as B
        row = [B(text=text.get("btn_close_found", lang)), B(text=text.get("btn_close_gone", lang))]
        assert not policy.labels_overflow([row]), (lang, row)


def test_no_on_the_no_offer_notice_redraws_that_notice_exactly(env):
    outbox = prod("renter.feat_renter_outbox")
    rid, _ = _posted(env)
    request = prod("db.renter").get_request(rid)
    body, markup = outbox._content({"kind": "notice:no_offer", "payload": "{}"}, request)
    user, ch = FakeUser(U1, "vi"), FakeChat(U1)

    def tap(data):
        msg = FakeMessage(env, ch, user, text="x")
        msg.message_id = 77
        msg.text_html, msg.reply_markup = body, markup
        return env._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(env, data, user, msg)))

    tap("rb:close:" + rid)
    out = tap("rb:closeno:" + rid)
    edits = [o for o in out if o["kind"] == "edit"]
    assert edits and edits[-1]["text"] == body
    assert edits[-1]["markup"] is markup
    assert env.reqs(U1)[0]["status"] == "open"
