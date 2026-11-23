"""OPSACT turn 2, spec 3: when each of the four money alerts exists, its key, and the exact admin message.

RED on main (reason): account/ops_act.py does not exist.
The expected texts are written out here on purpose; never import them from product code.
"""
import pytest

from opsact_r2_harness import (BROKER, BROKER2, BROKER3, BUTTONS, COMMISSION, DAY, FEE, HOUR, NOW, SIGNALS, coded)


@pytest.fixture(autouse=True)
def _money_signals_only(monkeypatch):
    """Lượt 2 đo riêng bốn tín hiệu tiền. Từ lượt 4, S15 báo đúng dòng outbox test cố ý để chưa gửi
    (tin nhắc đã xếp, không có bộ gửi), làm lệch số 'sent'. Chỉ nạp mô-đun tiền cho các test này."""
    from account import ops_act
    monkeypatch.setattr(ops_act, "MODULES", ("account.ops_signals_money",))


def keys(w, signal):
    return [r["key"] for r in w.alerts(signal)]


# ---------------------------------------------------------------- S07a bill_wait

@pytest.mark.parametrize("age,count", [(DAY - 1, 0), (DAY, 1), (DAY + 1, 1), (40 * DAY, 1)])
def test_bill_wait_starts_at_24_hours(w, age, count):
    deal = w.bill(age=age, closed=41 * DAY)
    w.scan()
    assert keys(w, "bill_wait") == [f"bill_wait:{deal}:{int(NOW - age)}"] * count


def test_bill_wait_ignores_paid_deals_and_deals_without_a_bill(w):
    import db
    paid = w.bill()
    assert db.mark_deal_paid(paid, path=w.path)
    w.deal(BROKER2, age=2 * DAY)
    w.scan()
    assert keys(w, "bill_wait") == []


def test_bill_wait_message_has_four_parts_and_shows_the_fee(w):
    w.bill(age=30 * HOUR, fee=FEE, commission=COMMISSION)
    row, text, buttons = w.raised("bill_wait")
    assert text == (
        "🧾 Bill của Lan Anh đã chờ 30 giờ, số phí 1.234.567đ.\n\n"
        "Nếu bỏ mặc: môi giới đã chuyển tiền nhưng vẫn bị tính còn nợ.\n\n"
        "Nên làm: đối chiếu tài khoản rồi xác nhận hoặc từ chối bill.")
    assert coded(buttons, row["id"]) == BUTTONS["bill_wait"]


def test_bill_wait_message_at_exactly_24_hours(w):
    w.bill(age=DAY, fee=950_000)
    _, text, _ = w.raised("bill_wait")
    assert text.startswith("🧾 Bill của Lan Anh đã chờ 24 giờ, số phí 950.000đ.\n\n")


def test_every_waiting_bill_of_one_broker_is_its_own_alert(w):
    a, b = w.bill(age=30 * HOUR), w.bill(age=50 * HOUR)
    w.scan()
    assert sorted(keys(w, "bill_wait")) == sorted(
        [f"bill_wait:{a}:{int(NOW - 30 * HOUR)}", f"bill_wait:{b}:{int(NOW - 50 * HOUR)}"])


def test_a_bill_sent_again_is_a_new_alert_after_its_own_24_hours(w):
    import db
    deal = w.bill(age=30 * HOUR)
    w.scan()
    first = w.alerts("bill_wait")[0]
    assert db.set_deal_bill_sent(deal, sent_at=NOW, path=w.path)
    assert w.scan()["stale"] == 1
    assert w.alert(first["id"])["status"] == "stale"
    assert len(w.alerts("bill_wait")) == 1
    w.after(DAY)
    w.scan()
    assert keys(w, "bill_wait") == [first["key"], f"bill_wait:{deal}:{int(NOW)}"]


# ---------------------------------------------------------------- S07b premium_wait

@pytest.mark.parametrize("age,count", [(DAY - 1, 0), (DAY, 1), (DAY + 1, 1), (40 * DAY, 1)])
def test_premium_wait_starts_at_24_hours(w, age, count):
    rid = w.request(age=age)
    w.scan()
    assert keys(w, "premium_wait") == [f"premium_wait:{rid}"] * count


@pytest.mark.parametrize("approve", [True, False])
def test_premium_wait_ignores_decided_requests(w, approve):
    import db
    rid = w.request()
    assert db.decide_premium_request(rid, approve, path=w.path)["decided_now"]
    w.scan()
    assert keys(w, "premium_wait") == []


def test_premium_wait_message_has_four_parts(w):
    w.request(BROKER2, age=49 * HOUR)
    row, text, buttons = w.raised("premium_wait")
    assert text == (
        "💎 Minh xin Premium đã chờ 49 giờ.\n\n"
        "Nếu bỏ mặc: môi giới đã trả tiền nhưng chưa được dùng gói.\n\n"
        "Nên làm: đối chiếu tiền rồi duyệt hoặc từ chối.")
    assert coded(buttons, row["id"]) == BUTTONS["premium_wait"]


# ---------------------------------------------------------------- S08 premium_due

@pytest.mark.parametrize("left,count", [(-DAY, 0), (-1, 0), (0, 0), (1, 1), (3 * DAY - 1, 1), (3 * DAY, 1),
                                        (3 * DAY + 1, 0), (30 * DAY, 0)])
def test_premium_due_is_between_now_and_3_days(w, left, count):
    exp = w.premium(left=left)
    w.scan()
    assert keys(w, "premium_due") == [f"premium_due:{BROKER}:{int(exp)}"] * count


@pytest.mark.parametrize("tier,count", [("premium", 1), ("p" + "ro", 1), ("m" + "ax", 1), ("free", 0)])
def test_premium_due_takes_paid_and_legacy_tier_names_only(w, tier, count):
    w.premium(left=2 * DAY, tier=tier)
    w.scan()
    assert len(keys(w, "premium_due")) == count


def test_premium_due_ignores_no_expiry_and_the_personal_trial(w):
    import db
    w.premium(BROKER, left=None)
    db.update_broker(BROKER2, path=w.path, trial_ends_at=NOW + 2 * DAY)
    w.scan()
    assert keys(w, "premium_due") == []


@pytest.mark.parametrize("pilot,count", [(False, 1), (True, 0)])
def test_premium_due_is_silent_during_the_global_trial(w, pilot, count):
    w.premium(left=2 * DAY)
    w.pilot(pilot)
    w.scan()
    assert len(keys(w, "premium_due")) == count


@pytest.mark.parametrize("left,days,date", [
    (1, 1, "22/11/2026"),              # still 21/11 in UTC and in Calgary
    (DAY, 1, "23/11/2026"),
    (DAY + 1, 2, "23/11/2026"),
    (2 * DAY, 2, "24/11/2026"),
    (2 * DAY + 1, 3, "24/11/2026"),
    (3 * DAY, 3, "25/11/2026"),
])
def test_premium_due_message_rounds_days_up_and_dates_in_vietnam(w, left, days, date):
    w.premium(left=left)
    row, text, buttons = w.raised("premium_due")
    assert text == (
        f"⏳ Premium của Lan Anh còn {days} ngày, hết hạn {date}.\n\n"
        "Nếu bỏ mặc: tài khoản về gói Free, mất một khoản gia hạn.\n\n"
        "Nên làm: nhắc gia hạn.")
    assert coded(buttons, row["id"]) == BUTTONS["premium_due"]


def test_premium_due_is_once_per_expiry(w):
    first = w.premium(left=3 * DAY)
    w.scan()
    w.after(DAY)
    w.scan()
    assert len(w.sink.delivered) == 1
    second = w.premium(left=2 * DAY + 600)
    res = w.scan()
    assert keys(w, "premium_due") == [f"premium_due:{BROKER}:{int(first)}", f"premium_due:{BROKER}:{int(second)}"]
    assert [r["status"] for r in w.alerts("premium_due")] == ["stale", "open"]
    assert (res["created"], res["stale"], res["sent"]) == (1, 1, 1)


# ---------------------------------------------------------------- S09 fee_overdue

@pytest.mark.parametrize("age,mark", [(DAY, None), (7 * DAY - 1, None), (7 * DAY, 7), (7 * DAY + 1, 7),
                                      (30 * DAY - 1, 7), (30 * DAY, 30), (30 * DAY + 1, 30), (95 * DAY, 30)])
def test_fee_overdue_marks_are_7_and_30_days_and_only_the_higher_one(w, age, mark):
    deal = w.deal(age=age)
    w.scan()
    assert keys(w, "fee_overdue") == ([] if mark is None else [f"fee_overdue:{BROKER}:{deal}:{mark}"])


@pytest.mark.parametrize("age,days", [(7 * DAY, 7), (8 * DAY - 1, 7), (8 * DAY, 8), (30 * DAY - 1, 29),
                                      (30 * DAY, 30)])
def test_fee_overdue_message_counts_whole_days_and_shows_the_fee(w, age, days):
    w.deal(age=age, fee=FEE, commission=COMMISSION)
    row, text, buttons = w.raised("fee_overdue")
    assert text == (
        f"💰 Lan Anh còn nợ 1.234.567đ phí TrueNest, khoản cũ nhất {days} ngày (1 deal).\n\n"
        "Nếu bỏ mặc: khoản phí càng cũ càng khó thu.\n\n"
        "Nên làm: nhắc gửi bill chuyển khoản.")
    assert coded(buttons, row["id"]) == BUTTONS["fee_overdue"]


def test_fee_overdue_sums_the_fees_of_one_broker_young_ones_too(w):
    w.deal(age=2 * DAY, fee=700_000, commission=19_000_000)
    oldest = w.deal(age=12 * DAY, fee=1_200_000, commission=88_000_000)
    w.deal(age=9 * DAY, fee=2_500_000, commission=61_000_000)
    _, text, _ = w.raised("fee_overdue")
    assert text.startswith("💰 Lan Anh còn nợ 4.400.000đ phí TrueNest, khoản cũ nhất 12 ngày (3 deal).\n\n")
    assert keys(w, "fee_overdue") == [f"fee_overdue:{BROKER}:{oldest}:7"]


def test_fee_overdue_never_mixes_two_brokers(w):
    a = w.deal(BROKER, age=8 * DAY, fee=1_200_000)
    b = w.deal(BROKER2, age=33 * DAY, fee=2_500_000)
    w.scan()
    assert sorted(keys(w, "fee_overdue")) == sorted(
        [f"fee_overdue:{BROKER}:{a}:7", f"fee_overdue:{BROKER2}:{b}:30"])
    heads = sorted(t.split("\n")[0] for t, _ in w.sink.delivered)
    assert heads == sorted(["💰 Lan Anh còn nợ 1.200.000đ phí TrueNest, khoản cũ nhất 8 ngày (1 deal).",
                            "💰 Minh còn nợ 2.500.000đ phí TrueNest, khoản cũ nhất 33 ngày (1 deal)."])


NOT_A_DEBT = ["waived", "bill_waiting", "zero_fee", "no_commission", "paid"]


def not_a_debt(w, kind, age):
    import db
    if kind == "zero_fee":
        return w.deal(age=age, fee=0, commission=COMMISSION)
    if kind == "no_commission":
        # create_deal refuses an empty commission today, older rows can still hold NULL
        deal = w.deal(age=age, fee=FEE)
        w.sql("UPDATE deals SET commission_vnd=NULL WHERE id=?", (deal,))
        return deal
    deal = w.deal(age=age, fee=FEE)
    if kind == "waived":
        w.waive(deal)
    elif kind == "bill_waiting":
        assert db.set_deal_bill_sent(deal, sent_at=NOW - HOUR, path=w.path)
    else:
        assert db.mark_deal_paid(deal, path=w.path)
    return deal


@pytest.mark.parametrize("kind", NOT_A_DEBT)
def test_fee_overdue_ignores_what_is_not_a_debt(w, kind):
    not_a_debt(w, kind, 40 * DAY)
    w.scan()
    assert keys(w, "fee_overdue") == []


@pytest.mark.parametrize("kind", NOT_A_DEBT)
def test_what_is_not_a_debt_changes_neither_sum_count_nor_oldest(w, kind):
    not_a_debt(w, kind, 40 * DAY)
    real = w.deal(age=9 * DAY, fee=1_200_000)
    _, text, _ = w.raised("fee_overdue")
    assert text.startswith("💰 Lan Anh còn nợ 1.200.000đ phí TrueNest, khoản cũ nhất 9 ngày (1 deal).\n\n")
    assert keys(w, "fee_overdue") == [f"fee_overdue:{BROKER}:{real}:7"]


@pytest.mark.parametrize("pilot,count", [(False, 1), (True, 0)])
def test_fee_overdue_is_silent_during_the_global_trial(w, pilot, count):
    w.deal(age=8 * DAY)
    w.pilot(pilot)
    w.scan()
    assert len(keys(w, "fee_overdue")) == count


def test_the_30_day_mark_replaces_an_open_7_day_mark(w):
    deal = w.deal(age=7 * DAY)
    assert w.scan()["sent"] == 1
    w.at(NOW + 23 * DAY - 1)
    quiet = w.scan()
    assert (quiet["created"], quiet["sent"], quiet["stale"]) == (0, 0, 0)
    w.at(NOW + 23 * DAY)
    res = w.scan()
    assert (res["created"], res["sent"], res["stale"]) == (1, 1, 1)
    assert [(r["key"], r["status"]) for r in w.alerts("fee_overdue")] == [
        (f"fee_overdue:{BROKER}:{deal}:7", "stale"), (f"fee_overdue:{BROKER}:{deal}:30", "open")]
    assert "khoản cũ nhất 30 ngày" in w.sink.delivered[-1][0]
    w.after(60 * DAY)
    assert w.scan()["sent"] == 0


@pytest.mark.parametrize("code,status", [("dismiss", "dismissed"), ("remind", "done")])
def test_a_handled_7_day_mark_still_gets_the_30_day_mark(w, code, status):
    deal = w.deal(age=7 * DAY)
    row, _, _ = w.raised("fee_overdue")
    if code == "dismiss":
        w.press(row["id"], code)
    else:
        w.do(row["id"], code)
    w.after(23 * DAY)
    assert w.scan()["sent"] == 1
    assert [(r["key"], r["status"]) for r in w.alerts("fee_overdue")] == [
        (f"fee_overdue:{BROKER}:{deal}:7", status), (f"fee_overdue:{BROKER}:{deal}:30", "open")]


def test_when_the_oldest_debt_is_paid_the_next_oldest_gets_its_own_alert(w):
    import db
    old = w.deal(age=12 * DAY)
    next_one = w.deal(age=9 * DAY)
    w.scan()
    assert db.mark_deal_paid(old, path=w.path)
    res = w.scan()
    assert (res["created"], res["stale"]) == (1, 1)
    assert [(r["key"], r["status"]) for r in w.alerts("fee_overdue")] == [
        (f"fee_overdue:{BROKER}:{old}:7", "stale"), (f"fee_overdue:{BROKER}:{next_one}:7", "open")]


# ---------------------------------------------------------------- all four

@pytest.mark.parametrize("signal", ["bill_wait", "premium_wait"])
def test_waiting_bills_and_requests_are_still_reported_during_the_global_trial(w, signal):
    w.seed(signal)
    w.pilot(True)
    w.scan()
    assert len(keys(w, signal)) == 1


FIRST_LINE = {
    "bill_wait": "🧾 Bill của {} đã chờ 30 giờ, số phí 1.234.567đ.",
    "premium_wait": "💎 {} xin Premium đã chờ 30 giờ.",
    "premium_due": "⏳ Premium của {} còn 2 ngày, hết hạn 24/11/2026.",
    "fee_overdue": "💰 {} còn nợ 1.234.567đ phí TrueNest, khoản cũ nhất 8 ngày (1 deal).",
}


@pytest.mark.parametrize("signal", SIGNALS)
@pytest.mark.parametrize("display,username,shown", [
    ("<b>Hà</b> _A_ & [x](http://x)", "ha", "<b>Hà</b> _A_ & [x](http://x)"),
    (None, "ha_dn", "ha_dn"),
    ("", "ha_dn", "ha_dn"),
    (None, None, str(BROKER3)),
], ids=["markup", "username", "empty", "id"])
def test_name_is_display_name_then_username_then_id_as_plain_text(w, signal, display, username, shown):
    w.broker(BROKER3, display, username)
    w.seed(signal, BROKER3)
    _, text, _ = w.raised(signal)
    assert text.split("\n\n")[0] == FIRST_LINE[signal].format(shown)


@pytest.mark.parametrize("fee,shown", [(1_234_567, "1.234.567đ"), (0, "0đ"), (999, "999đ"), (1_999_999, "1.999.999đ")])
def test_bill_wait_writes_the_fee_to_the_dong(w, fee, shown):
    w.bill(fee=fee)
    _, text, _ = w.raised("bill_wait")
    assert text.startswith(f"🧾 Bill của Lan Anh đã chờ 30 giờ, số phí {shown}.\n\n")


def test_fee_overdue_adds_to_the_dong(w):
    w.deal(age=9 * DAY, fee=1_234_567)
    w.deal(age=8 * DAY, fee=7_777)
    _, text, _ = w.raised("fee_overdue")
    assert text.startswith("💰 Lan Anh còn nợ 1.242.344đ phí TrueNest, khoản cũ nhất 9 ngày (2 deal).\n\n")


@pytest.mark.parametrize("signal,head", [("bill_wait", "🧾 Bill của Lan Anh đã chờ 30 giờ"),
                                         ("premium_wait", "💎 Lan Anh xin Premium đã chờ 30 giờ")])
def test_waiting_hours_are_the_whole_part(w, signal, head):
    age = 30 * HOUR + HOUR - 1
    w.bill(age=age) if signal == "bill_wait" else w.request(age=age)
    _, text, _ = w.raised(signal)
    assert text.startswith(head)
