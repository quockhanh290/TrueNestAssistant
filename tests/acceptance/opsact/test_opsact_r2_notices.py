"""OPSACT turn 2, spec 3: what reaches the broker. Two sentences approved by Khanh word for word, plus the four
sentences account/admin_billing.py already had.

RED on main (reason): account/ops_act.py does not exist; _send_admin_action_notice ignores payload `button`.
Every expected sentence is typed here in full on purpose; never import one from product code.
"""
import pytest

from opsact_r2_harness import (ADMIN, BROKER, BROKER2, BROKER3, COMMISSION, DAY, FEE, HOUR, NOW, FakeBot, broker_ctx,
                               broker_row, deal_row, run)

RENEW_ANH = ("Anh ơi, gói Premium của anh hết hạn ngày 24/11/2026 ạ.\n"
             "Anh gia hạn trước ngày đó để không bị gián đoạn nhé.")
RENEW_CHI = ("Chị ơi, gói Premium của chị hết hạn ngày 24/11/2026 ạ.\n"
             "Chị gia hạn trước ngày đó để không bị gián đoạn nhé.")
RENEW_BAN = ("Bạn ơi, gói Premium của bạn hết hạn ngày 24/11/2026 ạ.\n"
             "Bạn gia hạn trước ngày đó để không bị gián đoạn nhé.")


# C18 of docs/design/debtgate-spec-2026-12-01.md (approved 01/12/2026, commit a3b63106): the debt reminder a fee_overdue
# tap sends. "quá N ngày" counts the days PAST the 7-day grace, so a deal closed 8 days ago says 1.
def pay_sentence(P, count, total, overdue):
    return (f"Nhắc phí chưa thanh toán.\n"
            f"{P} còn {count} khoản quá hạn, tổng {total} (cũ nhất quá {overdue} ngày). "
            f"Từ lúc này tin mới sẽ được giữ ở nháp cho tới khi thanh toán.")


PAY_ANH = pay_sentence("Anh", 1, "1.234.567 ₫", 1)
PAY_CHI = pay_sentence("Chị", 1, "1.234.567 ₫", 1)
PAY_BAN = pay_sentence("Bạn", 1, "1.234.567 ₫", 1)


def only_notice(w, broker):
    notices = w.notices()
    assert len(notices) == 1, notices
    assert notices[0]["broker_id"] == broker
    return notices[0]


@pytest.mark.parametrize("broker,sentence", [(BROKER, RENEW_ANH), (BROKER2, RENEW_CHI), (BROKER3, RENEW_BAN)],
                         ids=["anh", "chi", "chua-chon"])
def test_renew_reminder_is_word_for_word_and_shown_before_sending(w, broker, sentence):
    w.broker(BROKER3, "Hà")
    w.premium(broker, left=2 * DAY)
    row, _, _ = w.raised("premium_due")
    asked = w.press(row["id"], "remind")
    assert sentence in asked["text"], "the question must show the very sentence that will be sent"
    assert w.notices() == []
    done = w.press(row["id"], "remind.ok")
    assert done["kind"] == "done"
    assert "Đã xếp gửi" in done["text"].splitlines()[-1]
    assert "Đã gửi" not in done["text"]
    n = only_notice(w, broker)
    assert n["text"] == sentence
    assert n.get("parse_mode") is None
    assert n.get("button") == "premium_plans"
    assert set(n) <= {"broker_id", "text", "parse_mode", "button"}


@pytest.mark.parametrize("broker,sentence", [(BROKER, PAY_ANH), (BROKER2, PAY_CHI), (BROKER3, PAY_BAN)],
                         ids=["anh", "chi", "chua-chon"])
def test_fee_reminder_is_word_for_word_and_shown_before_sending(w, broker, sentence):
    w.broker(BROKER3, "Hà")
    w.deal(broker, age=8 * DAY, fee=FEE, commission=COMMISSION)
    row, _, _ = w.raised("fee_overdue")
    asked = w.press(row["id"], "remind")
    assert sentence in asked["text"], "the question must show the very sentence that will be sent"
    assert w.notices() == []
    done = w.press(row["id"], "remind.ok")
    assert done["kind"] == "done"
    assert "Đã xếp gửi" in done["text"].splitlines()[-1]
    assert "Đã gửi" not in done["text"]
    n = only_notice(w, broker)
    assert n["text"] == sentence
    assert n.get("parse_mode") is None
    assert not n.get("button"), "the fee reminder has no premium_plans/deal_new button"
    # DEBTGATE C18 (a3b63106): one web_app button "Thanh toán phí" that opens /v3/pay.
    rows = n["reply_markup"]["inline_keyboard"]
    assert [[b["text"] for b in row] for row in rows] == [["Thanh toán phí"]]
    assert rows[0][0]["web_app"]["url"].endswith("/v3/pay")
    assert set(n) <= {"broker_id", "text", "parse_mode", "button", "reply_markup"}


def test_renew_reminder_date_is_the_vietnam_date(w):
    w.premium(BROKER, left=1)          # 00:30 22/11 in Viet Nam, 17:30 21/11 UTC
    row, _, _ = w.raised("premium_due")
    w.do(row["id"], "remind")
    assert only_notice(w, BROKER)["text"] == (
        "Anh ơi, gói Premium của anh hết hạn ngày 22/11/2026 ạ.\n"
        "Anh gia hạn trước ngày đó để không bị gián đoạn nhé.")


def test_fee_reminder_uses_the_numbers_of_the_moment_of_the_tap(w):
    w.deal(BROKER, age=8 * DAY, fee=1_200_000, commission=88_000_000)
    row, text, _ = w.raised("fee_overdue")
    assert "1.200.000đ" in text
    w.deal(BROKER, age=5 * DAY, fee=700_000, commission=19_000_000)     # 8 days old at the tap: also overdue
    w.after(3 * DAY)
    asked = w.press(row["id"], "remind")
    expected = pay_sentence("Anh", 2, "1.900.000 ₫", 4)
    assert expected in asked["text"]
    w.press(row["id"], "remind.ok")
    assert only_notice(w, BROKER)["text"] == expected


def test_fee_reminder_leaves_out_what_got_a_bill_since_the_alert(w):
    import db
    w.deal(BROKER, age=12 * DAY, fee=1_200_000)
    younger = w.deal(BROKER, age=9 * DAY, fee=2_500_000)
    row, _, _ = w.raised("fee_overdue")
    assert db.set_deal_bill_sent(younger, sent_at=NOW, path=w.path)
    w.do(row["id"], "remind")
    # DEBTGATE: a fee whose bill waits for review is still overdue (it still blocks), so the debt reminder keeps it
    # (db.overdue_fees docstring, a3b63106 spec C18); only approval removes it.
    assert only_notice(w, BROKER)["text"] == pay_sentence("Anh", 2, "3.700.000 ₫", 5)


def test_30_day_fee_reminder_says_30_days(w):
    w.deal(BROKER2, age=30 * DAY, fee=950_000)
    row, _, _ = w.raised("fee_overdue")
    w.do(row["id"], "remind")
    assert only_notice(w, BROKER2)["text"] == pay_sentence("Chị", 1, "950.000 ₫", 23)


def test_fee_reminder_changes_no_money_row(w):
    deal, aid, _, _ = w.ready("fee_overdue")
    before = deal_row(w.path, deal)
    w.do(aid, "remind")
    assert deal_row(w.path, deal) == before


def test_renew_reminder_does_not_extend_the_plan(w):
    exp, aid, _, _ = w.ready("premium_due")
    w.do(aid, "remind")
    assert broker_row(w.path, BROKER)["tier_expires_at"] == exp


# ---------------------------------------------------------------- the four existing decisions

def test_bill_confirm_uses_the_shared_rule_and_sentence(w):
    deal, aid, _, _ = w.ready("bill_wait")
    assert w.do(aid, "confirm")["kind"] == "done"
    assert deal_row(w.path, deal)["paid"] == 1
    n = only_notice(w, BROKER)
    assert n["text"] == "✅ Đã xác nhận thanh toán, cảm ơn anh!\nCông nợ đã được xóa. Anh tiếp tục nhé 🎉"
    assert not n.get("button")


def test_bill_reject_uses_the_shared_rule_and_sentence(w):
    deal, aid, _, _ = w.ready("bill_wait", BROKER2)
    assert w.do(aid, "reject")["kind"] == "done"
    row = deal_row(w.path, deal)
    assert (row["paid"], row["bill_sent_at"]) == (0, None)
    n = only_notice(w, BROKER2)
    assert n["text"] == "Chị kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nChị up lại bill giúp em 📸"
    assert not n.get("button")


def test_a_bill_tap_touches_only_that_deal(w):
    deal, aid, _, _ = w.ready("bill_wait")
    other = w.bill(BROKER, age=HOUR)
    before = deal_row(w.path, other)
    w.do(aid, "confirm")
    assert deal_row(w.path, deal)["paid"] == 1
    assert deal_row(w.path, other) == before


@pytest.mark.parametrize("asked_tier", ["premium", "p" + "ro"])
def test_premium_approve_uses_the_shared_rule_and_sentence(w, asked_tier):
    rid = w.request(BROKER)
    w.sql("UPDATE premium_requests SET tier_requested=? WHERE id=?", (asked_tier, rid))
    row, _, _ = w.raised("premium_wait")
    assert w.do(row["id"], "approve")["kind"] == "done"
    assert w.sql("SELECT status FROM premium_requests WHERE id=?", (rid,))[0]["status"] == "approved"
    b = broker_row(w.path, BROKER)
    assert b["tier"] == "premium" and b["tier_expires_at"] == pytest.approx(NOW + 30 * DAY, abs=5)
    n = only_notice(w, BROKER)
    assert n["text"] == ("🎉 Gói <b>Premium 💎</b> của anh đã được kích hoạt!\n"
                         "Dùng tới 22/12/2026. Dùng /premium để xem chi tiết nhé 😊")
    assert n["parse_mode"] == "HTML", "admin_billing's own sentence keeps its parse mode"


def test_premium_reject_uses_the_shared_rule_and_sentence(w):
    rid, aid, _, _ = w.ready("premium_wait", BROKER2)
    assert w.do(aid, "reject")["kind"] == "done"
    assert w.sql("SELECT status FROM premium_requests WHERE id=?", (rid,))[0]["status"] == "rejected"
    assert broker_row(w.path, BROKER2).get("tier") in (None, "free")
    assert only_notice(w, BROKER2)["text"] == (
        "Chị ơi, em chưa xác nhận được chuyển khoản cho gói Premium 💎. "
        "Chị kiểm tra lại giúp em, hoặc gửi lại yêu cầu bằng /premium nhé.")


# ---------------------------------------------------------------- broker bot delivery

def deliver(bot=None):
    from broker_clients import feat_match
    bot = bot or FakeBot()
    run(feat_match.send_outbox_notifications(broker_ctx(bot)))
    return bot


def keyboard(kw):
    markup = kw.get("reply_markup")
    data = markup.to_dict() if hasattr(markup, "to_dict") else markup
    return [[(b.get("text"), b.get("callback_data")) for b in row] for row in data["inline_keyboard"]]


MENU = [[("☰ Trang chính", "menu:home")]]
PLANS = [[("💎 Xem gói", "premium:plans")]]
PAYBTN = [[("Thanh toán phí", None)]]          # DEBTGATE C18: a web_app button, so it has no callback_data


def test_premium_plans_button_becomes_the_plans_button(w):
    import db
    db.queue_notification("admin_action_notice", path=w.path, payload={
        "broker_id": BROKER, "text": RENEW_ANH, "parse_mode": None, "button": "premium_plans"})
    sent = deliver().sent
    assert [(c, t, kw.get("parse_mode")) for c, t, kw in sent] == [(BROKER, RENEW_ANH, None)]
    assert keyboard(sent[0][2]) == PLANS


@pytest.mark.parametrize("extra", [
    {}, {"button": None}, {"button": ""}, {"button": "premium:plans"}, {"button": "PREMIUM_PLANS"},
    {"button": "admin:approve"}, {"button": "premium_plans "}, {"button": True}, {"button": ["premium_plans"]},
    {"button": {"text": "x", "callback_data": "pay:confirm:deal:x"}},
    {"callback_data": "pay:confirm:deal:x"}, {"buttons": [[["x", "pay:confirm:deal:x"]]]},
    {"reply_markup": {"inline_keyboard": [[{"text": "x", "callback_data": "pay:confirm:deal:x"}]]}},
])
def test_any_other_payload_keeps_the_menu_button(w, extra):
    """Regression: green before turn 2. The payload can never choose a callback."""
    import db
    db.queue_notification("admin_action_notice", path=w.path, payload={
        "broker_id": BROKER, "text": "Tin", "parse_mode": None, **extra})
    sent = deliver().sent
    assert [(c, t) for c, t, _ in sent] == [(BROKER, "Tin")]
    assert keyboard(sent[0][2]) == MENU


@pytest.mark.parametrize("signal,sentence,board", [("premium_due", RENEW_ANH, PLANS), ("fee_overdue", PAY_ANH, PAYBTN)])
def test_from_the_tap_to_the_brokers_chat_exactly_once(w, signal, sentence, board):
    _, aid, _, _ = w.ready(signal)
    w.do(aid, "remind")
    bot = deliver()
    deliver(bot)
    w.press(aid, "remind.ok", actor=ADMIN)
    deliver(bot)
    assert [(c, t) for c, t, _ in bot.sent] == [(BROKER, sentence)]
    assert keyboard(bot.sent[0][2]) == board
    assert bot.sent[0][2].get("parse_mode") is None


# ---------------------------------------------------------------- parse_mode (spec 2.8)

@pytest.mark.parametrize("signal,code,mode", [
    ("bill_wait", "confirm", None), ("bill_wait", "reject", None), ("premium_wait", "approve", "HTML"),
    ("premium_wait", "reject", None), ("premium_due", "remind", None), ("fee_overdue", "remind", None)])
def test_parse_mode_reaches_the_brokers_chat(w, signal, code, mode):
    _, aid, _, _ = w.ready(signal)
    w.do(aid, code)
    assert only_notice(w, BROKER).get("parse_mode") == mode
    assert [kw.get("parse_mode") for _, _, kw in deliver().sent] == [mode]


def test_fee_reminder_writes_the_sum_to_the_dong(w):
    w.deal(BROKER2, age=9 * DAY, fee=1_234_567)
    w.deal(BROKER2, age=8 * DAY, fee=7_777)
    row, _, _ = w.raised("fee_overdue")
    w.do(row["id"], "remind")
    assert only_notice(w, BROKER2)["text"] == pay_sentence("Chị", 2, "1.242.344 ₫", 2)
