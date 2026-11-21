"""OPSBOT2b spec 15.2: one shared rule (account/admin_billing.py) + the DB-level guard in decide_premium_request.

RED on main (reason): account/admin_billing.py does not exist; decide_premium_request checks `status` in Python and
then runs an unconditional UPDATE, so two approvals processed at the same time both grant 30 stacked days (60).
"""
import time

import pytest

from opsbot2b_harness import BROKER, BROKER2, DAY, Race, add_audit, broker_row, deal_row, dump, need, seed_deal


def ab():
    return need("account.admin_billing")


def _pronoun(path, uid, p):
    import db
    db.update_broker(uid, path=path, pronoun=p)


def _fmt(ts):
    from db import vntime
    return vntime.fmt(ts)


# ---------------------------------------------------------------- Premium: the DB guard

def test_two_simultaneous_approvals_of_one_request_grant_thirty_days_once(dbp, monkeypatch):
    import db
    rid = db.create_premium_request(BROKER, "premium", path=dbp)
    before = time.time()
    race = Race().install(monkeypatch, "premium_requests")
    a, b = race.run(lambda: db.decide_premium_request(rid, True, tier="premium", days=30, path=dbp),
                    lambda: db.decide_premium_request(rid, True, tier="premium", days=30, path=dbp))
    assert race.met == 2, "harness: both approvals must have read the request before either wrote"
    days = (broker_row(dbp, BROKER)["tier_expires_at"] - before) / DAY
    assert days == pytest.approx(30, abs=0.01), f"one paid request granted {days:.1f} days"
    assert sorted([bool(a.get("decided_now")), bool(b.get("decided_now"))]) == [False, True]


def test_a_request_decided_earlier_is_not_granted_again(dbp):
    import db
    rid = db.create_premium_request(BROKER, "premium", path=dbp)
    first = db.decide_premium_request(rid, True, tier="premium", days=30, path=dbp)
    exp = broker_row(dbp, BROKER)["tier_expires_at"]
    second = db.decide_premium_request(rid, True, tier="premium", days=30, path=dbp)
    assert broker_row(dbp, BROKER)["tier_expires_at"] == exp
    assert first.get("decided_now") is True
    assert second.get("decided_now") is False
    assert second["status"] == "approved"


# ---------------------------------------------------------------- Premium: approve_premium

def test_approve_premium_with_a_pending_request_grants_and_tells_the_broker(dbp):
    import db
    _pronoun(dbp, BROKER, "chị")
    db.create_premium_request(BROKER, "premium", path=dbp)
    r = ab().approve_premium(BROKER, "premium", path=dbp)
    exp = broker_row(dbp, BROKER)["tier_expires_at"]
    assert (r["ok"], r["kind"]) == (True, "approved")
    assert r["text"] == f"Đã kích hoạt Premium 💎 cho {BROKER} (hết hạn {_fmt(exp)}) ✅"
    assert r["notice"] == {"broker_id": BROKER, "parse_mode": "HTML",
                           "text": f"🎉 Gói <b>Premium 💎</b> của chị đã được kích hoạt!\n"
                                   f"Dùng tới {_fmt(exp)}. Dùng /premium để xem chi tiết nhé 😊"}
    assert db.list_pending_premium_requests(path=dbp) == []


def test_two_simultaneous_approve_premium_calls_tell_the_broker_once(dbp, monkeypatch):
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    mod = ab()
    before = time.time()
    race = Race().install(monkeypatch, "premium_requests")
    a, b = race.run(lambda: mod.approve_premium(BROKER, "premium", path=dbp),
                    lambda: mod.approve_premium(BROKER, "premium", path=dbp))
    notices = [x["notice"] for x in (a, b) if x["notice"]]
    assert len(notices) == 1, f"broker told {len(notices)} times"
    assert sorted([a["ok"], b["ok"]]) == [False, True]
    days = (broker_row(dbp, BROKER)["tier_expires_at"] - before) / DAY
    assert days == pytest.approx(30, abs=0.01)


def test_approve_twice_in_a_row_reports_already_active(dbp):
    """Spec 15.8-1 default: no pending request + Premium still active -> refuse, no second message."""
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    mod = ab()
    mod.approve_premium(BROKER, "premium", path=dbp)
    exp = broker_row(dbp, BROKER)["tier_expires_at"]
    r = mod.approve_premium(BROKER, "premium", path=dbp)
    assert (r["ok"], r["kind"], r["notice"]) == (False, "already_active", None)
    assert r["text"] == f"Môi giới này đang dùng Premium tới {_fmt(exp)}, không cộng thêm."
    assert broker_row(dbp, BROKER)["tier_expires_at"] == exp


def test_approve_premium_without_a_request_for_a_free_broker_grants_thirty_days(dbp):
    before = time.time()
    r = ab().approve_premium(BROKER2, "premium", path=dbp)
    assert (r["ok"], r["kind"]) == (True, "approved")
    assert r["notice"]["broker_id"] == BROKER2
    assert (broker_row(dbp, BROKER2)["tier_expires_at"] - before) / DAY == pytest.approx(30, abs=0.01)


@pytest.mark.parametrize("target,tier,kind,text", [
    (BROKER, "gold", "bad_tier", "Gói phải là Premium."),
    (123456789, "premium", "no_broker", "Không tìm thấy broker này."),
])
def test_approve_premium_refusals_change_nothing(dbp, target, tier, kind, text):
    before = dump(dbp)
    r = ab().approve_premium(target, tier, path=dbp)
    assert (r["ok"], r["kind"], r["text"], r["notice"]) == (False, kind, text, None)
    assert dump(dbp) == before


def test_pending_premium_text_lists_requests_and_says_when_there_are_none(dbp):
    import db
    mod = ab()
    assert mod.pending_premium_text(path=dbp) == (
        "Không có yêu cầu Premium nào đang chờ.\nCú pháp: /approve <telegram_id> premium")
    db.create_premium_request(BROKER, "premium", path=dbp)
    t = mod.pending_premium_text(path=dbp)
    assert t.startswith("⏳ Yêu cầu Premium đang chờ:")
    assert f"• {BROKER} Lan Anh — /approve {BROKER} premium" in t


# ---------------------------------------------------------------- bills

def test_confirm_bill_marks_paid_once_and_tells_the_broker_once(dbp):
    _pronoun(dbp, BROKER, "anh")
    deal = seed_deal(dbp)
    mod = ab()
    first = mod.confirm_bill(deal, path=dbp)
    second = mod.confirm_bill(deal, path=dbp)
    assert (first["ok"], first["kind"], first["text"]) == (True, "confirmed", "Đã xác nhận nhận tiền.")
    assert first["notice"] == {"broker_id": BROKER, "parse_mode": None,
                               "text": "✅ Đã xác nhận thanh toán, cảm ơn anh!\nCông nợ đã được xóa. Anh tiếp tục nhé 🎉"}
    assert (second["ok"], second["kind"], second["notice"]) == (False, "already_paid", None)
    assert second["text"] == "Deal này đã xác nhận thanh toán rồi."
    assert deal_row(dbp, deal)["paid"] == 1


def test_two_simultaneous_bill_confirmations_tell_the_broker_once(dbp, monkeypatch):
    deal = seed_deal(dbp)
    mod = ab()
    race = Race().install(monkeypatch, "deals")
    a, b = race.run(lambda: mod.confirm_bill(deal, path=dbp), lambda: mod.confirm_bill(deal, path=dbp))
    assert len([x for x in (a, b) if x["notice"]]) == 1
    assert sorted([a["ok"], b["ok"]]) == [False, True]
    assert deal_row(dbp, deal)["paid"] == 1


def test_reject_bill_does_not_mark_paid_and_unlocks_the_deal(dbp):
    deal = seed_deal(dbp)
    r = ab().reject_bill(deal, path=dbp)
    row = deal_row(dbp, deal)
    assert (r["ok"], r["kind"], r["text"]) == (True, "rejected", "Đã báo môi giới kiểm tra lại.")
    assert r["notice"] == {"broker_id": BROKER, "parse_mode": None,
                           "text": "Bạn kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\nBạn up lại bill giúp em 📸"}
    assert row["paid"] == 0 and row["bill_sent_at"] is None


def test_second_reject_of_the_same_bill_says_already_handled(dbp):
    deal = seed_deal(dbp)
    mod = ab()
    mod.reject_bill(deal, path=dbp)
    r = mod.reject_bill(deal, path=dbp)
    assert (r["ok"], r["kind"], r["text"], r["notice"]) == (False, "already_rejected", "Bill này đã xử lý rồi.", None)


def test_reject_after_confirm_keeps_the_deal_paid_and_sends_nothing(dbp):
    deal = seed_deal(dbp)
    mod = ab()
    mod.confirm_bill(deal, path=dbp)
    r = mod.reject_bill(deal, path=dbp)
    assert (r["ok"], r["kind"], r["notice"]) == (False, "already_paid", None)
    assert r["text"] == "Deal này đã xác nhận thanh toán rồi, không từ chối được."
    assert deal_row(dbp, deal)["paid"] == 1


def test_confirm_after_reject_still_records_late_money(dbp):
    deal = seed_deal(dbp)
    mod = ab()
    mod.reject_bill(deal, path=dbp)
    r = mod.confirm_bill(deal, path=dbp)
    assert (r["ok"], r["kind"]) == (True, "confirmed")
    assert deal_row(dbp, deal)["paid"] == 1


@pytest.mark.parametrize("fn", ["confirm_bill", "reject_bill"])
def test_unknown_deal_is_reported_and_nothing_changes(dbp, fn):
    before = dump(dbp)
    r = getattr(ab(), fn)("deal:doesnotexist", path=dbp)
    assert (r["ok"], r["kind"], r["text"], r["notice"]) == (False, "not_found", "Deal này không còn nữa.", None)
    assert dump(dbp) == before


# ---------------------------------------------------------------- deallog

def test_deallog_text_is_plain_and_read_only(dbp):
    deal = seed_deal(dbp)
    add_audit(dbp, deal)
    before = dump(dbp)
    t = ab().deallog_text(time.time(), path=dbp)
    assert dump(dbp) == before
    assert t.startswith("📒 Nhật ký deal — 7 ngày")
    assert "👤 Lan Anh: 1 sửa, 0 xóa" in t
    assert "commission_vnd: 4000000 → 3000000" in t
    assert "<b>" not in t


def test_deallog_text_ignores_entries_older_than_seven_days(dbp):
    deal = seed_deal(dbp)
    add_audit(dbp, deal, at=time.time() - 8 * DAY)
    assert ab().deallog_text(time.time(), path=dbp) == "📭 7 ngày qua chưa có sửa hoặc xóa deal."
