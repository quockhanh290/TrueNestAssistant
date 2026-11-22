"""OPSACT 2b: a bill button decides exactly the receipt it was shown under (.coord/opsact/spec-2b.md)."""
import json
import re
import time

import pytest

from opsbot2b_harness import (ADMIN, BROKER, STRANGER, FakeBot, bill_tok, broker_ctx, cb, deal_row, need,
                              outbox_rows, run, seed_deal)

CHANGED = "Bill này đã thay đổi."
HANDLED = "Bill này đã xử lý rồi."
ACTIONS = ["confirm", "reject"]
DOORS = ["broker", "ops"]


def upload(dbp, wire, door, deal):
    """One receipt upload through the real sender; returns {action: callback_data} of that photo."""
    import db
    from account import feat_payment
    time.sleep(0.005)  # two uploads are never in the same millisecond
    bot = FakeBot()
    wire.fail = door == "broker"
    run(feat_payment.forward_receipt_to_admin(broker_ctx(bot), BROKER, db.get_deal(deal, path=dbp), "FILE"))
    if door == "broker":
        data = [b.callback_data for row in bot.photos[-1][3]["reply_markup"].inline_keyboard for b in row]
    else:
        data = [b["callback_data"] for row in wire.photos[-1][1]["reply_markup"]["inline_keyboard"] for b in row]
    return dict(zip(ACTIONS, data, strict=True))


def press(capsys, door, action, data, uid=ADMIN):
    """Returns (ok, answers, messages to the broker)."""
    if door == "broker":
        from account import feat_payment
        u, q = cb(uid, data)
        bot = FakeBot()
        run(getattr(feat_payment, f"pay_{action}_cb")(u, broker_ctx(bot)))
        return bool(q.captions), q.answers, bot.to(BROKER)
    target = data.split(":", 3)[3]
    deal, _, token = target.partition(".")
    capsys.readouterr()
    argv = ["--env", "staging", f"bill-{action}", deal] + ([token] if token else [])
    assert need("tgkit.ops_report", "main")(argv) == 0
    res = json.loads(capsys.readouterr().out.strip())
    return res["ok"], [(res["text"], not res["ok"])], []


def untouched(dbp, deal, before, result, text):
    ok, answers, told = result
    assert deal_row(dbp, deal) == before
    assert not ok and told == [] and outbox_rows(dbp, "admin_action_notice") == []
    assert answers == [(text, True)], "the refusal must be the one answer Telegram shows"


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("door", DOORS)
def test_button_of_the_first_photo_cannot_decide_the_second_upload(dbp, wire, capsys, door, action):
    deal = seed_deal(dbp, bill_sent=False)
    old = upload(dbp, wire, door, deal)
    upload(dbp, wire, door, deal)
    before = deal_row(dbp, deal)
    untouched(dbp, deal, before, press(capsys, door, action, old[action]), CHANGED)


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("door", DOORS)
def test_button_of_a_rejected_bill_cannot_decide_the_next_one(dbp, wire, capsys, door, action):
    import db
    deal = seed_deal(dbp, bill_sent=False)
    old = upload(dbp, wire, door, deal)
    db.clear_deal_bill_sent(deal, path=dbp)
    upload(dbp, wire, door, deal)
    before = deal_row(dbp, deal)
    untouched(dbp, deal, before, press(capsys, door, action, old[action]), CHANGED)


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("door", DOORS)
def test_button_of_a_rejected_bill_does_nothing(dbp, wire, capsys, door, action):
    import db
    deal = seed_deal(dbp, bill_sent=False)
    old = upload(dbp, wire, door, deal)
    db.clear_deal_bill_sent(deal, path=dbp)
    before = deal_row(dbp, deal)
    untouched(dbp, deal, before, press(capsys, door, action, old[action]), HANDLED)


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("door", DOORS)
def test_button_of_the_newest_photo_works(dbp, wire, capsys, door, action):
    deal = seed_deal(dbp, bill_sent=False)
    upload(dbp, wire, door, deal)
    new = upload(dbp, wire, door, deal)
    ok, answers, told = press(capsys, door, action, new[action])
    row = deal_row(dbp, deal)
    assert ok and len(answers) == 1 and answers[0][1] is False
    assert len(told) + len(outbox_rows(dbp, "admin_action_notice")) == 1
    assert (row["paid"], row["bill_sent_at"] is None) == ((1, False) if action == "confirm" else (0, True))


@pytest.mark.parametrize("door", DOORS)
def test_photo_buttons_carry_the_stored_send_time(dbp, wire, door):
    deal = seed_deal(dbp, bill_sent=False)
    data = upload(dbp, wire, door, deal)
    tok = bill_tok(dbp, deal)
    head = "pay" if door == "broker" else "bill:staging"
    assert data == {a: f"{head}:{a}:{deal}.{tok}" for a in ACTIONS}


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("door", DOORS)
@pytest.mark.parametrize("suffix", ["", ".1", ".zzzzzzzzzz"])
def test_missing_or_foreign_mark_writes_nothing(dbp, wire, capsys, door, action, suffix):
    deal = seed_deal(dbp)
    before = deal_row(dbp, deal)
    head = "pay" if door == "broker" else "bill:staging"
    untouched(dbp, deal, before, press(capsys, door, action, f"{head}:{action}:{deal}{suffix}"), CHANGED)


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("token", ["", "!", "-1", "1.5", "ABC", "x" * 200, None])
def test_broken_mark_is_refused_by_the_shared_rule(dbp, action, token):
    deal = seed_deal(dbp)
    before = deal_row(dbp, deal)
    res = need("account.admin_billing", "decide_bill")(action, deal, token, path=dbp)
    assert (res["ok"], res["kind"], res["text"], res["notice"]) == (False, "changed", CHANGED, None)
    assert deal_row(dbp, deal) == before


@pytest.mark.parametrize("action", ACTIONS)
def test_upload_between_read_and_write_is_not_decided(dbp, monkeypatch, action):
    import db
    decide = need("account.admin_billing", "decide_bill")
    deal = seed_deal(dbp)
    token = bill_tok(dbp, deal)
    real, newer = db.get_deal, {}

    def read_then_new_upload(*a, **kw):
        row = real(*a, **kw)
        if not newer:
            newer["at"] = row["bill_sent_at"] + 5
            db.set_deal_bill_sent(deal, newer["at"], path=dbp)
        return row
    monkeypatch.setattr(db, "get_deal", read_then_new_upload)
    res = decide(action, deal, token, path=dbp)
    row = deal_row(dbp, deal)
    assert (res["ok"], res["kind"], res["notice"]) == (False, "changed", None)
    assert (row["paid"], row["bill_sent_at"]) == (0, newer["at"])


@pytest.mark.parametrize("action", ACTIONS)
def test_stranger_gets_one_visible_refusal(dbp, action):
    from account import feat_payment
    deal = seed_deal(dbp)
    u, q = cb(STRANGER, f"pay:{action}:{deal}.{bill_tok(dbp, deal)}")
    run(getattr(feat_payment, f"pay_{action}_cb")(u, broker_ctx(FakeBot())))
    assert q.answers == [("Chỉ admin mới xác nhận được ạ.", True)]


def test_photo_that_could_not_be_sent_leaves_the_bill_unmarked(dbp, wire):
    import db
    from account import feat_payment
    deal = seed_deal(dbp, bill_sent=False)
    wire.fail = True
    bot = FakeBot()

    async def broken(*a, **kw):
        raise RuntimeError("telegram down")
    bot.send_photo = broken
    run(feat_payment.forward_receipt_to_admin(broker_ctx(bot), BROKER, db.get_deal(deal, path=dbp), "FILE"))
    assert deal_row(dbp, deal)["bill_sent_at"] is None


def test_longest_button_fits_telegram(dbp):
    token = need("account.admin_billing", "bill_token")(4_000_000_000.999)
    assert re.fullmatch(r"[0-9a-z]{1,10}", token)
    data = f"bill:{'e' * 21}:confirm:deal:{'a' * 12}.{token}"
    assert len(data.encode()) <= 64
