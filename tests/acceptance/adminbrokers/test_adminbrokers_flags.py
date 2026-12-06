"""ADMINBROKERS: the nine «Cần chú ý» signs, each switched on and off exactly at its edge (spec section 1).

Clock: every call passes now=NOW to db.admin_brokers.rows (no sleeping, no wall clock).
"""
import importlib

import pytest

from adminbrokers_harness import (ADMIN, DAY, HOUR, NOW, FLAG_CODES, codes, flag, need, row_of, rows,  # noqa: F401
                                  world)

B = 8001
B2 = 8002


def test_flag_codes_constant_is_the_spec_order(world):
    assert tuple(need("db.admin_brokers", "FLAG_CODES")) == FLAG_CODES


def test_clean_broker_has_no_flag(world):
    world.broker(B, "Sạch Sẽ")
    world.listing(B)
    r = row_of(world, B)
    assert r["flags"] == [], r["flags"]


def test_every_flag_entry_has_code_label_tone(world):
    world.broker(B, "Nhiều Dấu", seen=NOW - 9 * DAY)
    world.report(B)
    for f in row_of(world, B)["flags"]:
        assert set(f) >= {"code", "label_vi", "tone"}, f
        assert f["code"] in FLAG_CODES and f["tone"] in ("urgent", "soon", "muted"), f


# ---------------------------------------------------------------- 1. debt (db.deals.overdue_fees is the only rule)
def _fake_overdue(owing, seen):
    def fake(broker_id, now=None, path=None):
        seen.append((broker_id, now))
        if broker_id in owing:
            return {"count": 1, "total_vnd": 3_000_000, "oldest_overdue_days": 2, "deal_ids": ["D"]}
        return {"count": 0, "total_vnd": 0, "oldest_overdue_days": 0, "deal_ids": []}
    return fake


def test_debt_flag_follows_overdue_fees_and_passes_now(world, monkeypatch):
    world.broker(B, "Nợ Phí")
    world.broker(B2, "Có Deal Chưa Quá Hạn")
    world.deal(B)
    world.deal(B2)
    seen = []
    import db.deals
    monkeypatch.setattr(db.deals, "overdue_fees", _fake_overdue({B}, seen))
    assert "debt" in codes(row_of(world, B))
    assert "debt" not in codes(row_of(world, B2))
    assert (B, NOW) in seen, "phải gọi db.deals.overdue_fees(bid, now=now, ...) với đúng now"
    assert flag(row_of(world, B), "debt")["label_vi"] == "Nợ phí 3,0tr"


def test_debt_not_asked_for_broker_without_unpaid_deal(world, monkeypatch):
    world.broker(B, "Không Deal")
    world.deal(B, paid=1)
    world.deal(B, commission=0)
    seen = []
    import db.deals
    monkeypatch.setattr(db.deals, "overdue_fees", _fake_overdue({B}, seen))
    assert "debt" not in codes(row_of(world, B))
    assert all(bid != B for bid, _ in seen), "chỉ hỏi overdue_fees cho MG có deal paid=0 AND commission_vnd>0"


def test_debt_flag_equals_real_overdue_fees(world):
    world.broker(B, "Nợ Thật")
    did = world.deal(B, closed=NOW - 30 * DAY)
    cols = {r["name"] for r in world.sql("PRAGMA table_info(deals)")}
    if "fee_vnd" in cols:
        world.sql("UPDATE deals SET fee_vnd=3000000 WHERE id=?", (did,))
    if "fee_reason" in cols:
        world.sql("UPDATE deals SET fee_reason='charged' WHERE id=?", (did,))
    from db.deals import overdue_fees
    real = overdue_fees(B, now=NOW, path=world.path)["count"] > 0
    assert ("debt" in codes(row_of(world, B))) == real


# ---------------------------------------------------------------- 2. quiet (> N days, N = ADMIN_QUIET_DAYS)
@pytest.mark.parametrize("idle,on", [(7 * DAY, False), (7 * DAY + 1, True), (7 * DAY + 60, True), (6 * DAY, False)])
def test_quiet_edge_at_seven_days(world, idle, on):
    world.broker(B, "Im Lặng", seen=NOW - idle)
    assert ("quiet" in codes(row_of(world, B))) is on


def test_quiet_label_counts_whole_days(world):
    world.broker(B, "Im Tám", seen=NOW - 8 * DAY - 5 * HOUR)
    assert flag(row_of(world, B), "quiet")["label_vi"] == "Im 8 ngày"


def test_quiet_follows_the_setting(world):
    world.broker(B, "Im Bốn", seen=NOW - 4 * DAY)
    assert "quiet" not in codes(row_of(world, B))
    world.set_setting("ADMIN_QUIET_DAYS", 3)
    assert "quiet" in codes(row_of(world, B))


def test_quiet_uses_bridge_activity_and_join_date(world):
    world.broker(B, "Qua Cầu", seen=NOW - 20 * DAY)
    world.bridge(B, "zalo", NOW - 2 * DAY)
    r = row_of(world, B)
    assert "quiet" not in codes(r) and r["last_active_at"] == pytest.approx(NOW - 2 * DAY)
    world.broker(B2, "Mới Vào", created=NOW - 2 * DAY, seen=None)
    r2 = row_of(world, B2)
    assert "quiet" not in codes(r2) and r2["last_active_at"] == pytest.approx(NOW - 2 * DAY)


# ---------------------------------------------------------------- 3. reports (listing_reports.reviewed = 0)
def test_reports_open_only(world):
    world.broker(B, "Bị Báo")
    world.report(B, reviewed=1)
    assert "reports" not in codes(row_of(world, B))
    world.report(B, reviewed=0)
    world.report(B, reviewed=0)
    f = flag(row_of(world, B), "reports")
    assert f and f["label_vi"] == "Báo sai ×2", f


# ---------------------------------------------------------------- 4. outside_group (waits for GROUPGATE on main)
def _group_gate_or_skip():
    try:
        return importlib.import_module("core.group_gate")
    except ImportError:
        pytest.skip("CHỜ GROUPGATE: core/group_gate.py chưa có trên main (spec §1 dấu 4, lượt 3)")


def test_outside_group_from_telegram_answer(world):
    gg = _group_gate_or_skip()
    world.broker(B, "Rời Nhóm")
    world.broker(B2, "Trong Nhóm")
    world.set_setting("GROUPGATE_ENABLED", True)
    world.set_setting("GROUPGATE_CHAT_ID", "-1001234567890")
    gg.reset_state()
    assert gg.allowed(B, fetch=lambda chat, uid: ("left", None)) is False
    assert gg.allowed(B2, fetch=lambda chat, uid: ("member", None)) is True
    assert "outside_group" in codes(row_of(world, B))
    assert "outside_group" not in codes(row_of(world, B2))


def test_outside_group_unknown_and_switch_off_show_nothing(world):
    gg = _group_gate_or_skip()
    world.broker(B, "Chưa Kiểm")
    world.set_setting("GROUPGATE_ENABLED", True)
    world.set_setting("GROUPGATE_CHAT_ID", "-1001234567890")
    gg.reset_state()
    assert "outside_group" not in codes(row_of(world, B)), "chưa có câu trả lời Telegram = chưa kiểm, không bật dấu"
    gg.allowed(B, fetch=lambda chat, uid: ("kicked", None))
    world.set_setting("GROUPGATE_ENABLED", False)
    assert "outside_group" not in codes(row_of(world, B)), "tắt GROUPGATE thì không ai ngoài nhóm"


def test_outside_group_network_error_records_nothing(world):
    gg = _group_gate_or_skip()
    world.broker(B, "Mạng Lỗi")
    world.set_setting("GROUPGATE_ENABLED", True)
    world.set_setting("GROUPGATE_CHAT_ID", "-1001234567890")
    gg.reset_state()

    def boom(chat, uid):
        raise RuntimeError("telegram down")
    gg.allowed(B, fetch=boom)
    assert "outside_group" not in codes(row_of(world, B))


# ---------------------------------------------------------------- 5. missed_lead (X = ADMIN_LEAD_REPLY_HOURS)
@pytest.mark.parametrize("age,on", [(24 * HOUR, False), (24 * HOUR + 1, True), (3 * DAY, True), (2 * HOUR, False)])
def test_missed_lead_edge_at_x_hours(world, age, on):
    world.broker(B, "Lead")
    world.lead(B, NOW - age)
    assert ("missed_lead" in codes(row_of(world, B))) is on


def test_missed_lead_answered_in_time_is_not_missed(world):
    world.broker(B, "Trả Lời")
    mid = world.lead(B, NOW - 3 * DAY)
    world.respond(mid, B, NOW - 3 * DAY + 23 * HOUR)
    assert "missed_lead" not in codes(row_of(world, B))


def test_missed_lead_hold_history_counts_as_answer(world):
    world.broker(B, "Giữ Chỗ")
    mid = world.lead(B, NOW - 3 * DAY)
    world.hold_history(mid, B, NOW - 3 * DAY + HOUR)
    assert "missed_lead" not in codes(row_of(world, B))


def test_missed_lead_late_answer_is_still_missed(world):
    world.broker(B, "Trả Muộn")
    mid = world.lead(B, NOW - 3 * DAY)
    world.respond(mid, B, NOW - 3 * DAY + 25 * HOUR)
    f = flag(row_of(world, B), "missed_lead")
    assert f and f["label_vi"] == "Bỏ lỡ 1 khách", f


def test_missed_lead_other_broker_answer_does_not_count(world):
    world.broker(B, "Im Lead")
    world.broker(B2, "Người Khác")
    mid = world.lead(B, NOW - 3 * DAY)
    world.respond(mid, B2, NOW - 3 * DAY + HOUR)
    assert "missed_lead" in codes(row_of(world, B))


def test_missed_lead_request_closed_before_deadline_is_not_missed(world):
    world.broker(B, "Khách Đã Đóng")
    world.lead(B, NOW - 3 * DAY, request_status="closed", request_updated=NOW - 3 * DAY + 2 * HOUR)
    assert "missed_lead" not in codes(row_of(world, B))
    world.broker(B2, "Khách Đóng Muộn")
    world.lead(B2, NOW - 3 * DAY, request_status="closed", request_updated=NOW - DAY)
    assert "missed_lead" in codes(row_of(world, B2))


def test_missed_lead_only_sent_and_within_30_days(world):
    world.broker(B, "Chưa Gửi")
    world.lead(B, NOW - 3 * DAY, status="failed")
    world.lead(B, NOW - 31 * DAY)
    assert "missed_lead" not in codes(row_of(world, B))


def test_missed_lead_follows_the_setting(world):
    world.broker(B, "Lead Mười Giờ")
    world.lead(B, NOW - 10 * HOUR)
    assert "missed_lead" not in codes(row_of(world, B))
    world.set_setting("ADMIN_LEAD_REPLY_HOURS", 6)
    assert "missed_lead" in codes(row_of(world, B))


# ---------------------------------------------------------------- 6. deal_gap (open ops alert of the broker)
def test_deal_gap_open_alert_only(world):
    world.broker(B, "Sót Deal")
    world.broker(B2, "Đã Xử Lý")
    world.deal_gap(B)
    world.deal_gap(B2, status="done")
    f = flag(row_of(world, B), "deal_gap")
    assert f and f["label_vi"] == "Sót deal ×1", f
    assert "deal_gap" not in codes(row_of(world, B2))


# ---------------------------------------------------------------- 7. stale_viewing (H = ADMIN_VIEWING_STALE_HOURS)
@pytest.mark.parametrize("past,status,on", [
    (24 * HOUR, "scheduled", False), (24 * HOUR + 1, "scheduled", True), (24 * HOUR + 1, "pending", True),
    (3 * DAY, "done", False), (3 * DAY, "cancelled", False), (31 * DAY, "scheduled", False), (-DAY, "scheduled", False)])
def test_stale_viewing_edges(world, past, status, on):
    world.broker(B, "Lịch")
    world.viewing(B, NOW - past, status=status)
    assert ("stale_viewing" in codes(row_of(world, B))) is on


def test_stale_viewing_follows_the_setting(world):
    world.broker(B, "Lịch Sáu Giờ")
    world.viewing(B, NOW - 10 * HOUR)
    assert "stale_viewing" not in codes(row_of(world, B))
    world.set_setting("ADMIN_VIEWING_STALE_HOURS", 6)
    assert "stale_viewing" in codes(row_of(world, B))


# ---------------------------------------------------------------- 8. low_rating (avg < 3.0 with n >= M in 90 days)
@pytest.mark.parametrize("stars,on", [([3, 3, 3], False), ([2, 3, 3], True), ([1, 1], False), ([5, 1, 1, 4], True),
                                      ([4, 4, 1], False)])
def test_low_rating_edges(world, stars, on):
    world.broker(B, "Điểm")
    for s in stars:
        world.review(B, s)
    assert ("low_rating" in codes(row_of(world, B))) is on


def test_low_rating_ignores_old_and_unstarred(world):
    world.broker(B, "Điểm Cũ")
    for _ in range(3):
        world.review(B, 1, created=NOW - 91 * DAY)
    world.review(B, None)
    assert "low_rating" not in codes(row_of(world, B))


def test_low_rating_label_and_min_count_setting(world):
    world.broker(B, "Hai Lượt")
    world.review(B, 2)
    world.review(B, 3)
    assert "low_rating" not in codes(row_of(world, B))
    world.set_setting("ADMIN_REVIEW_MIN_COUNT", 2)
    f = flag(row_of(world, B), "low_rating")
    assert f and f["label_vi"] == "Điểm 2,5 ★", f


# ---------------------------------------------------------------- 9. premium_ending (now < exp <= now + D days)
@pytest.mark.parametrize("left,tier,on", [
    (3 * DAY, "premium", True), (3 * DAY + 1, "premium", False), (DAY, "premium", True), (-60, "premium", False),
    (2 * DAY, "free", False)])
def test_premium_ending_edges(world, left, tier, on):
    world.broker(B, "Gói", tier=tier, tier_expires_at=NOW + left)
    assert ("premium_ending" in codes(row_of(world, B))) is on


def test_premium_ending_label_and_trial_not_counted(world):
    world.broker(B, "Sắp Hết", tier="premium", tier_expires_at=NOW + 2 * DAY + HOUR)
    assert flag(row_of(world, B), "premium_ending")["label_vi"] == "Premium còn 3 ngày"
    world.broker(B2, "Dùng Thử", trial_ends_at=NOW + DAY)
    assert "premium_ending" not in codes(row_of(world, B2))


def test_premium_ending_follows_the_setting(world):
    world.broker(B, "Năm Ngày", tier="premium", tier_expires_at=NOW + 5 * DAY)
    assert "premium_ending" not in codes(row_of(world, B))
    world.set_setting("ADMIN_PREMIUM_SOON_DAYS", 7)
    assert "premium_ending" in codes(row_of(world, B))


# ---------------------------------------------------------------- order and «Cần chú ý»
def test_flags_keep_spec_order(world, monkeypatch):
    world.broker(B, "Đủ Thứ", seen=NOW - 10 * DAY, tier="premium", tier_expires_at=NOW + DAY)
    world.deal(B)
    import db.deals
    monkeypatch.setattr(db.deals, "overdue_fees", _fake_overdue({B}, []))
    world.report(B)
    world.viewing(B, NOW - 2 * DAY)
    got = codes(row_of(world, B))
    assert got == [c for c in FLAG_CODES if c in got], got
    assert {"debt", "quiet", "reports", "stale_viewing", "premium_ending"} <= set(got), got
