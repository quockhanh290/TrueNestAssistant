"""OPSACT turn 2, spec 0.9 + 2.7: money to the dong, and decide exactly what the admin saw.

RED on main (reason): no format_vnd_full, no request_id / expected_sent_at, no account/ops_act.py.
The tests named *_without_* / *_old_* are regressions and are green before turn 2.
"""
import inspect

import pytest

from opsact_r2_harness import (BROKER, BROKER2, DAY, HOUR, NOW, BeforeSQL, broker_row, deal_row, flat, need,
                               on_entry)


def core(name, param):
    fn = need("account.admin_billing", name)
    if param not in inspect.signature(fn).parameters:
        pytest.fail(f"OPSACT r2: admin_billing.{name}({param}=) chưa có")
    return fn


def statuses(w):
    return {r["id"]: r["status"] for r in w.sql("SELECT id, status FROM premium_requests")}


def refused(res, kind="changed"):
    assert (res["ok"], res["kind"]) == (False, kind), res
    assert not res.get("notice"), "a refusal tells the broker nothing"


# ---------------------------------------------------------------- money

@pytest.mark.parametrize("value,shown", [
    (1_234_567, "1.234.567đ"), (1_234_567.0, "1.234.567đ"), (0, "0đ"), (None, "0đ"), ("", "0đ"), (1, "1đ"),
    (999, "999đ"), (1000, "1.000đ"), (950_000, "950.000đ"), (3_600_000, "3.600.000đ"),
    (1_000_000_000, "1.000.000.000đ"),
    (1_234_567.4, "1.234.567đ"), (1_234_567.6, "1.234.568đ"), (999_999.7, "1.000.000đ"), (0.6, "1đ"), (0.4, "0đ"),
    (-1, "0đ"), (-1_234_567, "0đ"), (-0.6, "0đ"), (float("inf"), "0đ"), (float("-inf"), "0đ"), (float("nan"), "0đ"),
])
def test_format_vnd_full_writes_every_dong(value, shown):
    assert need("db.money", "format_vnd_full")(value) == shown


@pytest.mark.parametrize("value,shown", [(1_234_567, "1,2tr"), (3_600_000, "3,6tr"), (950_000, "950k"), (0, ""),
                                         (None, ""), ("", ""), (True, "")])
def test_old_format_vnd_is_unchanged(value, shown):
    from db.money import format_vnd
    assert format_vnd(value) == shown


# ---------------------------------------------------------------- Premium by request id

PREMIUM = ["approve_premium", "reject_premium"]


def _rejected(w, rid):
    import db
    assert db.decide_premium_request(rid, False, path=w.path)["decided_now"]


def _approved(w, rid):
    import db
    assert db.decide_premium_request(rid, True, path=w.path)["decided_now"]


def _approved_and_free_again(w, rid):
    import db
    _approved(w, rid)
    db.update_broker(BROKER, path=w.path, tier="free", tier_expires_at=None)


def _deleted(w, rid):
    w.sql("DELETE FROM premium_requests WHERE id=?", (rid,))


GONE = [_rejected, _approved, _approved_and_free_again, _deleted]


@pytest.mark.parametrize("other_pending", [False, True], ids=["alone", "another-pending"])
@pytest.mark.parametrize("gone", GONE, ids=lambda f: f.__name__)
@pytest.mark.parametrize("name", PREMIUM)
def test_a_request_that_is_gone_is_changed_and_grants_nothing(w, name, gone, other_pending):
    fn = core(name, "request_id")
    rid = w.request(BROKER)
    gone(w, rid)
    if other_pending:
        w.request(BROKER, age=0)
    before = w.business()
    refused(fn(BROKER, request_id=rid, path=w.path))
    assert w.business() == before, "no 30 days by hand, no other request decided"


@pytest.mark.parametrize("tier", ["free", "premium"])
@pytest.mark.parametrize("bad", ["khong-co", "", 0])
@pytest.mark.parametrize("name", PREMIUM)
def test_an_id_that_does_not_exist_is_changed_even_when_falsy(w, name, bad, tier):
    fn = core(name, "request_id")
    if tier == "premium":
        w.premium(BROKER, left=2 * DAY)
    w.request(BROKER)
    before = w.business()
    refused(fn(BROKER, request_id=bad, path=w.path))
    assert w.business() == before


@pytest.mark.parametrize("own_pending", [False, True])
@pytest.mark.parametrize("name", PREMIUM)
def test_the_request_of_another_broker_is_changed(w, name, own_pending):
    fn = core(name, "request_id")
    theirs = w.request(BROKER2)
    if own_pending:
        w.request(BROKER)
    before = w.business()
    refused(fn(BROKER, request_id=theirs, path=w.path))
    assert w.business() == before


@pytest.mark.parametrize("pick", ["older", "newer"])
@pytest.mark.parametrize("name", PREMIUM)
def test_with_two_pending_exactly_the_named_one_is_decided(w, name, pick):
    fn = core(name, "request_id")
    ids = {"older": w.request(BROKER, age=30 * HOUR), "newer": w.request(BROKER, age=HOUR)}
    res = fn(BROKER, request_id=ids[pick], path=w.path)
    assert res["ok"] is True
    other = ids["newer" if pick == "older" else "older"]
    done = "approved" if name == "approve_premium" else "rejected"
    assert statuses(w) == {ids[pick]: done, other: "pending"}
    assert res["notice"]["broker_id"] == BROKER
    if name == "approve_premium":
        assert broker_row(w.path, BROKER)["tier_expires_at"] == pytest.approx(NOW + 30 * DAY, abs=5)
        assert res["notice"]["parse_mode"] == "HTML"
    else:
        assert broker_row(w.path, BROKER).get("tier") in (None, "free")


def test_approve_by_id_stacks_on_running_premium_like_before(w):
    fn = core("approve_premium", "request_id")
    exp = w.premium(BROKER, left=2 * DAY)
    rid = w.request(BROKER)
    assert fn(BROKER, request_id=rid, path=w.path)["ok"]
    assert broker_row(w.path, BROKER)["tier_expires_at"] == pytest.approx(exp + 30 * DAY, abs=5)


@pytest.mark.parametrize("change", [_rejected, _approved, _deleted], ids=lambda f: f.__name__)
@pytest.mark.parametrize("name", PREMIUM)
def test_a_request_decided_just_before_the_update_is_changed(w, monkeypatch, name, change):
    fn = core(name, "request_id")
    rid = w.request(BROKER)
    after = {}

    def meanwhile():
        change(w, rid)
        after.update(w.business())

    hook = BeforeSQL(monkeypatch, "update premium_requests", meanwhile)
    res = fn(BROKER, request_id=rid, path=w.path)
    assert hook.fired, "no UPDATE of premium_requests was seen"
    refused(res)
    assert w.business() == after


# ---------------------------------------------------------------- bill by the time it was sent

BILL = ["confirm_bill", "reject_bill"]


def _resent(w, deal):
    import db
    assert db.set_deal_bill_sent(deal, sent_at=w.t, path=w.path)


def _resent_half_a_second(w, deal):
    import db
    assert db.set_deal_bill_sent(deal, sent_at=deal_row(w.path, deal)["bill_sent_at"] + 0.5, path=w.path)


def _cleared(w, deal):
    import db
    assert db.clear_deal_bill_sent(deal, path=w.path)


def _paid(w, deal):
    import db
    assert db.mark_deal_paid(deal, path=w.path)


def _deal_deleted(w, deal):
    w.sql("DELETE FROM deals WHERE id=?", (deal,))


BILL_CHANGES = [(_deal_deleted, "not_found"), (_resent, "changed"), (_resent_half_a_second, "changed"), (_cleared, "changed"),
                (_paid, "already_paid")]


@pytest.mark.parametrize("change,kind", BILL_CHANGES, ids=lambda v: getattr(v, "__name__", v))
@pytest.mark.parametrize("name", BILL)
def test_a_bill_that_changed_is_refused_and_untouched(w, name, change, kind):
    fn = core(name, "expected_sent_at")
    deal = w.bill()
    seen = deal_row(w.path, deal)["bill_sent_at"]
    change(w, deal)
    before = w.business()
    refused(fn(deal, expected_sent_at=seen, path=w.path), kind)
    assert w.business() == before


@pytest.mark.parametrize("change,kind", BILL_CHANGES, ids=lambda v: getattr(v, "__name__", v))
@pytest.mark.parametrize("name", BILL)
def test_a_bill_that_changes_just_before_the_update_is_refused(w, monkeypatch, name, change, kind):
    """The condition must be inside the UPDATE: SELECT, compare, then UPDATE fails here."""
    fn = core(name, "expected_sent_at")
    deal = w.bill()
    seen = deal_row(w.path, deal)["bill_sent_at"]
    after = {}

    def meanwhile():
        change(w, deal)
        after.update(w.business())

    hook = BeforeSQL(monkeypatch, "update deals", meanwhile)
    res = fn(deal, expected_sent_at=seen, path=w.path)
    assert hook.fired, "no UPDATE of deals was seen"
    refused(res, kind)
    assert w.business() == after


@pytest.mark.parametrize("name", BILL)
def test_a_falsy_time_is_still_a_condition(w, name):
    fn = core(name, "expected_sent_at")
    deal = w.bill()
    before = w.business()
    refused(fn(deal, expected_sent_at=0, path=w.path))
    assert w.business() == before


@pytest.mark.parametrize("name", BILL)
def test_the_bill_that_was_seen_is_decided_with_the_old_sentence(w, name):
    fn = core(name, "expected_sent_at")
    deal, other = w.bill(age=30 * HOUR + 0.25), w.bill(age=40 * HOUR)
    untouched = deal_row(w.path, other)
    res = fn(deal, expected_sent_at=deal_row(w.path, deal)["bill_sent_at"], path=w.path)
    row = deal_row(w.path, deal)
    if name == "confirm_bill":
        assert row["paid"] == 1
        # OPSACT 2c D4 (Khanh 22/11): `other` is still owed here, so the debt is not said to be cleared.
        assert res["notice"]["text"] == (
            "✅ Đã xác nhận thanh toán, cảm ơn anh!\nAnh tiếp tục nhé 🎉")
    else:
        assert (row["paid"], row["bill_sent_at"]) == (0, None)
        assert res["notice"]["text"] == (
            "Anh kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nAnh up lại bill giúp em 📸")
    assert res["ok"] and deal_row(w.path, other) == untouched


@pytest.mark.parametrize("change", [None, _resent, _cleared], ids=["same", "resent", "cleared"])
def test_mark_deal_paid_has_the_condition_in_the_update(w, monkeypatch, change):
    import db
    if "expected_sent_at" not in inspect.signature(db.mark_deal_paid).parameters:
        pytest.fail("OPSACT r2: db.mark_deal_paid(expected_sent_at=) chưa có")
    deal = w.bill()
    seen = deal_row(w.path, deal)["bill_sent_at"]
    hook = BeforeSQL(monkeypatch, "update deals", lambda: change and change(w, deal))
    assert bool(db.mark_deal_paid(deal, expected_sent_at=seen, path=w.path)) is (change is None)
    assert hook.fired
    assert deal_row(w.path, deal)["paid"] == (1 if change is None else 0)


# ---------------------------------------------------------------- no new argument: exactly as before

@pytest.mark.parametrize("name", PREMIUM)
def test_premium_without_id_still_takes_the_newest(w, name):
    from account import admin_billing
    old, new = w.request(BROKER, age=30 * HOUR), w.request(BROKER, age=HOUR)
    assert getattr(admin_billing, name)(BROKER, path=w.path)["ok"]
    assert statuses(w) == {old: "pending", new: "approved" if name == "approve_premium" else "rejected"}


def test_approve_without_id_still_grants_30_days_by_hand(w):
    from account import admin_billing
    assert admin_billing.approve_premium(BROKER, path=w.path) == {
        "ok": True, "kind": "approved",
        "text": f"Đã kích hoạt Premium 💎 cho {BROKER} (hết hạn 22/12/2026) ✅",
        "notice": {"broker_id": BROKER, "parse_mode": "HTML",
                   "text": "🎉 Gói <b>Premium 💎</b> của anh đã được kích hoạt!\n"
                           "Dùng tới 22/12/2026. Dùng /premium để xem chi tiết nhé 😊"}}
    assert broker_row(w.path, BROKER)["tier_expires_at"] == pytest.approx(NOW + 30 * DAY, abs=5)


def test_approve_without_id_still_refuses_running_premium(w):
    from account import admin_billing
    w.premium(BROKER, left=2 * DAY)
    assert admin_billing.approve_premium(BROKER, path=w.path) == {
        "ok": False, "kind": "already_active", "notice": None,
        "text": "Môi giới này đang dùng Premium tới 24/11/2026, không cộng thêm."}


def test_reject_without_id_and_without_request_is_as_before(w):
    from account import admin_billing
    assert admin_billing.reject_premium(BROKER, path=w.path) == {
        "ok": False, "kind": "no_request", "notice": None,
        "text": "Môi giới này không có yêu cầu Premium nào đang chờ."}


def test_confirm_without_time_still_takes_a_bill_sent_again(w, monkeypatch):
    from account import admin_billing
    deal = w.bill()
    BeforeSQL(monkeypatch, "update deals", lambda: _resent(w, deal))
    assert admin_billing.confirm_bill(deal, path=w.path) == {
        "ok": True, "kind": "confirmed", "text": "Đã xác nhận nhận tiền.",
        "notice": {"broker_id": BROKER, "parse_mode": None,
                   "text": "✅ Đã xác nhận thanh toán, cảm ơn anh!\nCông nợ đã được xóa. Anh tiếp tục nhé 🎉"}}
    assert admin_billing.confirm_bill(deal, path=w.path) == {
        "ok": False, "kind": "already_paid", "notice": None, "text": "Deal này đã xác nhận thanh toán rồi."}


def test_confirm_without_time_still_works_without_a_bill(w):
    from account import admin_billing
    deal = w.deal()
    assert admin_billing.confirm_bill(deal, path=w.path)["kind"] == "confirmed"


def test_reject_without_time_is_as_before(w):
    from account import admin_billing
    deal = w.bill()
    _resent(w, deal)
    assert admin_billing.reject_bill(deal, path=w.path)["kind"] == "rejected"
    assert admin_billing.reject_bill(deal, path=w.path) == {
        "ok": False, "kind": "already_rejected", "notice": None, "text": "Bill này đã xử lý rồi."}


# ---------------------------------------------------------------- act, between its check and the write

BILL_TAPS = [("confirm", "confirm_bill"), ("reject", "reject_bill")]
PREMIUM_TAPS = [("approve", "approve_premium"), ("reject", "reject_premium")]


def stale_and_silent(w, aid, res, after):
    assert (res["ok"], res["kind"]) == (False, "stale"), res
    assert w.alert(aid)["status"] == "stale"
    assert w.business() == after, "no money row moved and no broker was told"


@pytest.mark.parametrize("change", [_resent, _resent_half_a_second, _cleared, _paid, _deal_deleted],
                         ids=lambda f: f.__name__)
@pytest.mark.parametrize("code,name", BILL_TAPS)
@pytest.mark.parametrize("moment", ["entering-core", "before-update"])
def test_act_never_decides_a_bill_sent_after_its_check(w, monkeypatch, moment, code, name, change):
    fn = need("account.admin_billing", name)
    deal, aid, _, _ = w.ready("bill_wait")
    assert w.act(aid, code)["kind"] == "confirm"
    after = {}

    def meanwhile():
        change(w, deal)
        after.update(w.business())

    if moment == "entering-core":
        with on_entry(fn, meanwhile) as fired:
            res = w.act(aid, code + ".ok")
        assert fired, f"act must use admin_billing.{name}"
    else:
        hook = BeforeSQL(monkeypatch, "update deals", meanwhile)
        res = w.act(aid, code + ".ok")
        assert hook.fired
    stale_and_silent(w, aid, res, after)


@pytest.mark.parametrize("replaced", [False, True], ids=["none-left", "new-one-pending"])
@pytest.mark.parametrize("change", GONE, ids=lambda f: f.__name__)
@pytest.mark.parametrize("code,name", PREMIUM_TAPS)
def test_act_never_falls_back_when_the_request_goes_after_its_check(w, code, name, change, replaced):
    fn = need("account.admin_billing", name)
    rid, aid, _, _ = w.ready("premium_wait")
    assert w.act(aid, code)["kind"] == "confirm"
    after = {}

    def meanwhile():
        change(w, rid)
        if replaced:
            w.request(BROKER, age=0)
        after.update(w.business())

    with on_entry(fn, meanwhile) as fired:
        res = w.act(aid, code + ".ok")
    assert fired, f"act must use admin_billing.{name}"
    stale_and_silent(w, aid, res, after)


@pytest.mark.parametrize("code,name", PREMIUM_TAPS)
def test_act_loses_to_a_decision_just_before_the_update(w, monkeypatch, code, name):
    rid, aid, _, _ = w.ready("premium_wait")
    assert w.act(aid, code)["kind"] == "confirm"
    after = {}

    def meanwhile():
        _rejected(w, rid)
        after.update(w.business())

    hook = BeforeSQL(monkeypatch, "update premium_requests", meanwhile)
    res = w.act(aid, code + ".ok")
    assert hook.fired
    stale_and_silent(w, aid, res, after)


# ---------------------------------------------------------------- why the core refused (spec 2.4-10)

TAPS = [("bill_wait",) + t for t in BILL_TAPS] + [("premium_wait",) + t for t in PREMIUM_TAPS]
GONE_KINDS = ["changed", "not_found", "already_paid", "already_decided", "no_request", "no_broker"]


def core_answers(monkeypatch, name, kind):
    """The core refuses with `kind`, however act imported it."""
    fn = need("account.admin_billing", name)
    space = {}
    exec(f"def fake(*a, **k):\n    return dict(ok=False, kind={kind!r}, text='Lõi từ chối.', notice=None)\n", space)
    monkeypatch.setattr(fn, "__code__", space["fake"].__code__)


@pytest.mark.parametrize("kind", GONE_KINDS)
@pytest.mark.parametrize("signal,code,name", TAPS)
def test_every_reason_that_means_it_is_gone_becomes_stale(w, monkeypatch, signal, code, name, kind):
    _, aid, _, _ = w.ready(signal)
    assert w.act(aid, code)["kind"] == "confirm"
    before = w.business()
    core_answers(monkeypatch, name, kind)
    res = w.act(aid, code + ".ok")
    stale_and_silent(w, aid, res, before)
    assert not res["buttons"]
    assert not w.log()[-1]["ok"]


@pytest.mark.parametrize("kind", ["bad_tier", "a_reason_nobody_listed"])
@pytest.mark.parametrize("signal,code,name", TAPS)
def test_any_other_reason_is_failed_and_stays_open(w, monkeypatch, signal, code, name, kind):
    _, aid, _, first = w.ready(signal)
    assert w.act(aid, code)["kind"] == "confirm"
    before = w.business()
    core_answers(monkeypatch, name, kind)
    res = w.act(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (False, "failed")
    assert flat(res["buttons"]) == flat(first)
    assert w.alert(aid)["status"] == "open" and w.business() == before
    assert not w.log()[-1]["ok"]


@pytest.mark.parametrize("code,name", PREMIUM_TAPS[:1])
def test_a_broker_deleted_after_the_check_is_stale(w, code, name):
    _, aid, _, _ = w.ready("premium_wait")
    assert w.act(aid, code)["kind"] == "confirm"
    after = {}

    def meanwhile():
        w.sql("DELETE FROM brokers WHERE user_id=?", (BROKER,))
        after.update(w.business())

    with on_entry(need("account.admin_billing", name), meanwhile) as fired:
        res = w.act(aid, code + ".ok")
    assert fired
    stale_and_silent(w, aid, res, after)


@pytest.mark.parametrize("signal,code,name", TAPS)
def test_losing_to_another_tap_of_the_same_row_is_already(w, signal, code, name):
    """The second tap comes while the first is inside the core: `changed` must not turn the row stale."""
    _, aid, _, _ = w.ready(signal)
    assert w.act(aid, code)["kind"] == "confirm"
    second = []
    with on_entry(need("account.admin_billing", name), lambda: second.append(w.act(aid, code + ".ok"))) as fired:
        first = w.act(aid, code + ".ok")
    assert fired
    assert sorted([first["kind"], second[0]["kind"]]) == ["already", "done"]
    assert w.alert(aid)["status"] == "done"
    assert len(w.notices()) == 1


# ---------------------------------------------------------------- core won, outbox failed (spec 2.4-9)

WARNING = "⚠ Chưa xếp được tin báo môi giới, cần tự nhắn."


@pytest.mark.parametrize("signal,code,name", TAPS)
def test_core_won_but_the_message_could_not_be_queued(w, signal, code, name):
    import db
    made, aid, text, _ = w.ready(signal)
    assert w.press(aid, code)["kind"] == "confirm"
    db.pop_unsent_notifications(path=w.path)            # makes sure the outbox table exists
    lines = len(w.log())
    w.sql("CREATE TRIGGER no_outbox BEFORE INSERT ON outbox_notifications BEGIN SELECT RAISE(ABORT, 'no outbox'); END")
    res = w.press(aid, code + ".ok")
    assert (res["ok"], res["kind"]) == (True, "done")
    shown = res["text"].splitlines()
    assert res["text"].startswith(text + "\n")
    assert shown.count(WARNING) == 1, shown
    assert any(line.startswith("✓ ") and line.endswith(" · 00:30 22/11") for line in shown), shown
    assert not res["buttons"]
    assert w.alert(aid)["status"] == "done"
    log = w.log()
    assert len(log) == lines + 1 and log[-1]["result"] == "notice_failed"

    if signal == "bill_wait":
        row = deal_row(w.path, made)
        assert (row["paid"] == 1) if code == "confirm" else (row["paid"] == 0 and row["bill_sent_at"] is None)
    else:
        assert statuses(w)[made] == ("approved" if code == "approve" else "rejected")
        if code == "approve":
            assert broker_row(w.path, BROKER)["tier_expires_at"] == pytest.approx(NOW + 30 * DAY, abs=5)

    w.sql("DROP TRIGGER no_outbox")
    once = w.business()
    for again in (code + ".ok", code):
        assert w.press(aid, again)["kind"] == "already"
    w.after(300)
    w.scan()
    assert w.business() == once, "no second decision and no automatic resend"
    assert w.notices() == []


@pytest.mark.parametrize("signal,code,name", TAPS)
def test_no_warning_when_the_message_was_queued(w, signal, code, name):
    _, aid, _, _ = w.ready(signal)
    res = w.do(aid, code)
    assert res["kind"] == "done" and WARNING not in res["text"]
    assert w.log()[-1]["result"] != "notice_failed"
