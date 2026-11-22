"""OPSBOT2b spec 15.3-15.4: the broker bot keeps pay:confirm / pay:reject / /approve for one week, on the shared rule;
outbox kind admin_action_notice; Premium request notices and bill photos go through the ops bot.

RED on main (reason): pay_confirm_cb ignores mark_deal_paid's result, so a second tap (in a row or at the same time)
messages the broker again; pay_reject_cb messages a broker whose deal is already paid; a second /approve messages
the broker again; the outbox has no admin_action_notice sender; premium_request notices are sent with via="broker";
forward_receipt_to_admin always sends the photo through the broker bot.
"""
import asyncio

import pytest

from opsbot2b_harness import (ADMIN, BROKER, OPS_TOKEN, STRANGER, FakeBot, bill_tok, broker_ctx, cb, cmd, deal_row, run,
                              seed_deal)

CONFIRM_TEXT = "✅ Đã xác nhận thanh toán, cảm ơn bạn!\nCông nợ đã được xóa. Bạn tiếp tục nhé 🎉"


def _pay():
    from account import feat_payment
    return feat_payment


async def _tap(fn, uid, data, bot):
    u, q = cb(uid, data)
    await fn(u, broker_ctx(bot))
    return q


# ---------------------------------------------------------------- pay:confirm

def test_tapping_confirm_twice_tells_the_broker_once(dbp):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    bot = FakeBot()
    fp = _pay()
    q1 = run(_tap(fp.pay_confirm_cb, ADMIN, f"pay:confirm:{deal}.{tok}", bot))
    q2 = run(_tap(fp.pay_confirm_cb, ADMIN, f"pay:confirm:{deal}.{tok}", bot))
    assert bot.to(BROKER) == [CONFIRM_TEXT], f"broker got {len(bot.to(BROKER))} messages"
    assert len(q1.captions) == 1 and q2.captions == []
    assert ("Deal này đã xác nhận thanh toán rồi.", True) in q2.answers
    assert deal_row(dbp, deal)["paid"] == 1


def test_two_simultaneous_confirm_taps_tell_the_broker_once(dbp):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    bot = FakeBot()
    fp = _pay()

    async def both():
        return await asyncio.gather(_tap(fp.pay_confirm_cb, ADMIN, f"pay:confirm:{deal}.{tok}", bot),
                                    _tap(fp.pay_confirm_cb, ADMIN, f"pay:confirm:{deal}.{tok}", bot))
    q1, q2 = run(both())
    assert len(bot.to(BROKER)) == 1, f"broker got {len(bot.to(BROKER))} messages"
    assert len(q1.captions) + len(q2.captions) == 1


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_a_stranger_cannot_confirm_or_reject_a_bill(dbp, action):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    before = deal_row(dbp, deal)
    bot = FakeBot()
    fp = _pay()
    fn = fp.pay_confirm_cb if action == "confirm" else fp.pay_reject_cb
    q = run(_tap(fn, STRANGER, f"pay:{action}:{deal}.{tok}", bot))
    assert deal_row(dbp, deal) == before
    assert bot.sent == [] and q.captions == []
    assert ("Chỉ admin mới xác nhận được ạ.", True) in q.answers


# ---------------------------------------------------------------- pay:reject

def test_reject_after_confirm_does_not_tell_a_paid_broker_the_money_is_missing(dbp):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    bot = FakeBot()
    fp = _pay()
    run(_tap(fp.pay_confirm_cb, ADMIN, f"pay:confirm:{deal}.{tok}", bot))
    q = run(_tap(fp.pay_reject_cb, ADMIN, f"pay:reject:{deal}.{tok}", bot))
    assert bot.to(BROKER) == [CONFIRM_TEXT]
    assert q.captions == []
    assert ("Deal này đã xác nhận thanh toán rồi, không từ chối được.", True) in q.answers
    assert deal_row(dbp, deal)["paid"] == 1


def test_reject_twice_does_not_mark_paid_and_tells_the_broker_once(dbp):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    bot = FakeBot()
    fp = _pay()
    run(_tap(fp.pay_reject_cb, ADMIN, f"pay:reject:{deal}.{tok}", bot))
    q2 = run(_tap(fp.pay_reject_cb, ADMIN, f"pay:reject:{deal}.{tok}", bot))
    assert len(bot.to(BROKER)) == 1
    assert "chưa thấy tiền về" in bot.to(BROKER)[0]
    assert ("Bill này đã xử lý rồi.", True) in q2.answers
    row = deal_row(dbp, deal)
    assert row["paid"] == 0 and row["bill_sent_at"] is None


# ---------------------------------------------------------------- /approve in the broker bot

def _approve(uid, args, bot):
    from account import feat_premium
    u, m = cmd(uid, "/approve " + " ".join(args))
    run(feat_premium.cmd_approve(u, broker_ctx(bot, args)))
    return m


def test_second_approve_without_a_request_is_refused_and_sends_nothing(dbp):
    """Spec 15.8-1 default (Khanh to confirm)."""
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    bot = FakeBot()
    _approve(ADMIN, [str(BROKER), "premium"], bot)
    m2 = _approve(ADMIN, [str(BROKER), "premium"], bot)
    assert len(bot.to(BROKER)) == 1, f"broker got {len(bot.to(BROKER))} activation messages"
    assert m2.replies[-1][0].startswith("Môi giới này đang dùng Premium tới ")


def test_a_stranger_cannot_approve_premium(dbp):
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    bot = FakeBot()
    m = _approve(STRANGER, [str(BROKER), "premium"], bot)
    assert db.get_tier(BROKER, path=dbp) == "free"
    assert bot.sent == []
    assert m.replies[-1][0] == "Lệnh này chỉ dành cho admin ạ 😊"


# ---------------------------------------------------------------- outbox

def _send_outbox(bot):
    from broker_clients import feat_match
    run(feat_match.send_outbox_notifications(broker_ctx(bot)))


def test_admin_action_notice_is_delivered_to_the_broker_exactly_once(dbp):
    import db
    db.queue_notification("admin_action_notice", payload={"broker_id": BROKER, "text": "🎉 Gói <b>Premium 💎</b>",
                                                          "parse_mode": "HTML"}, path=dbp)
    bot = FakeBot()
    _send_outbox(bot)
    _send_outbox(bot)
    sent = [(c, t, kw.get("parse_mode")) for c, t, kw in bot.sent]
    assert sent == [(BROKER, "🎉 Gói <b>Premium 💎</b>", "HTML")]


def test_web_premium_request_notice_goes_through_the_ops_bot(dbp, wire):
    import db
    db.queue_notification("premium_request", payload={"broker_id": BROKER, "tier": "premium",
                                                      "request_id": "pr:x", "broker_name": "Lan Anh"}, path=dbp)
    bot = FakeBot()
    _send_outbox(bot)
    assert bot.to(ADMIN) == [], "notice still sent by the broker bot"
    ops = [p for t, m, p in wire.calls if t == OPS_TOKEN and m == "sendMessage"]
    assert len(ops) == 1
    assert f"/approve {BROKER} premium" in ops[0]["text"]
    assert "Duyệt trong bot điều hành" in ops[0]["text"]


# ---------------------------------------------------------------- bill photo to the ops bot

def _forward(dbp, bot, deal):
    import db
    fp = _pay()
    run(fp.forward_receipt_to_admin(broker_ctx(bot), BROKER, db.get_deal(deal, path=dbp), "FILEID-broker"))


def _datas(markup):
    return [[b["callback_data"] for b in row] for row in (markup or {}).get("inline_keyboard", [])]


def test_bill_photo_goes_to_the_ops_bot_with_ops_buttons(dbp, wire):
    deal = seed_deal(dbp, bill_sent=False)
    bot = FakeBot()
    _forward(dbp, bot, deal)
    assert bot.photos == [], "photo still sent through the broker bot"
    assert len(wire.photos) == 1
    token, payload, photo = wire.photos[0]
    assert token == OPS_TOKEN and photo == bot.file_bytes
    assert payload["chat_id"] == ADMIN
    assert payload["caption"].startswith("[Bản thử] ")
    assert _datas(payload.get("reply_markup")) == [[f"bill:staging:confirm:{deal}.{bill_tok(dbp, deal)}"],
                                                     [f"bill:staging:reject:{deal}.{bill_tok(dbp, deal)}"]]
    assert deal_row(dbp, deal)["bill_sent_at"] is not None


def test_bill_photo_falls_back_to_the_broker_bot_when_the_ops_bot_fails(dbp, wire):
    deal = seed_deal(dbp, bill_sent=False)
    wire.fail = True
    bot = FakeBot()
    _forward(dbp, bot, deal)
    assert len(bot.photos) == 1
    kb = bot.photos[0][3]["reply_markup"]
    assert [[b.callback_data for b in row] for row in kb.inline_keyboard] == [[f"pay:confirm:{deal}.{bill_tok(dbp, deal)}"],
                                                                              [f"pay:reject:{deal}.{bill_tok(dbp, deal)}"]]
    assert deal_row(dbp, deal)["bill_sent_at"] is not None


def test_bill_photo_uses_the_broker_bot_when_there_is_no_ops_token(dbp, wire, monkeypatch):
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    deal = seed_deal(dbp, bill_sent=False)
    bot = FakeBot()
    _forward(dbp, bot, deal)
    assert len(bot.photos) == 1 and wire.photos == []
