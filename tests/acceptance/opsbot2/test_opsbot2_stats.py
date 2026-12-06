"""OPSBOT2 spec mục 2: shared numbers in db/ops_stats.py (no telegram).

RED on main (reason): db/ops_stats.py does not exist.
"""
import sqlite3
import time

import pytest

from opsbot2_harness import (ADMIN, BROKER, BROKER2, MON_0800, need, seed_ai_calls, seed_ai_notice, seed_report,
                             seed_unpaid_deal)


def _stats():
    return need("db.ops_stats")


# ---------------------------------------------------------------- ai_days (spec 2, row 1)

def test_ai_days_sums_one_vn_day_from_ai_calls_and_reads_the_cap_notices(dbp):
    seed_ai_calls(dbp, [("2026-11-22", 0.5, 1), ("2026-11-22", 0.25, 0), ("2026-11-22", 1.0, 1),
                        ("2026-11-23", 9.0, 1), ("2026-11-21", 0.1, 1)])
    seed_ai_notice(dbp, "admin_cap", ADMIN, "2026-11-22")          # ai/ai_budget.py:318
    seed_ai_notice(dbp, "user", BROKER, "2026-11-22")              # ai/ai_budget.py:314
    seed_ai_notice(dbp, "user", BROKER2, "2026-11-22")
    seed_ai_notice(dbp, "user", BROKER, "2026-11-21")
    seed_ai_notice(dbp, "admin_warn", ADMIN, "2026-11-22")         # 80% warning is not "cap reached"
    (day,) = _stats().ai_days(["2026-11-22"], path=dbp)
    assert day["day"] == "2026-11-22"
    assert day["calls"] == 3
    assert day["failed"] == 1
    assert day["cost_usd"] == pytest.approx(1.75)
    assert day["budget_usd"] == pytest.approx(5.0)                  # db/settings.py:166 default
    assert day["system_cap"] is True
    assert day["users_capped"] == 2


def test_ai_days_keeps_the_requested_order_and_reports_quiet_days(dbp):
    seed_ai_calls(dbp, [("2026-11-21", 0.1, 1)])
    days = _stats().ai_days(["2026-11-20", "2026-11-21"], path=dbp)
    assert [d["day"] for d in days] == ["2026-11-20", "2026-11-21"]
    assert (days[0]["calls"], days[0]["cost_usd"], days[0]["system_cap"]) == (0, 0, False)
    assert days[1]["calls"] == 1


def test_ai_days_budget_follows_the_admin_setting(dbp, monkeypatch):
    from core import config
    from db import settings
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    settings.set("AI_DAILY_BUDGET_USD", 8, actor=ADMIN, path=dbp)
    (day,) = _stats().ai_days(["2026-11-22"], path=dbp)
    assert day["budget_usd"] == pytest.approx(8.0)


def test_ai_days_on_a_db_without_ai_tables_is_zero_not_an_error(tmp_path):
    path = str(tmp_path / "bare.db")
    sqlite3.connect(path).close()
    (day,) = _stats().ai_days(["2026-11-22"], path=path)
    assert (day["calls"], day["failed"], day["cost_usd"], day["system_cap"], day["users_capped"]) == (0, 0, 0, False, 0)


# ---------------------------------------------------------------- kho_summary (spec 2, row 3)

def test_kho_summary_counts_cards_and_cards_older_than_14_days(dbp, monkeypatch):
    from db import public_stock
    now = MON_0800
    entries = [{"id": "a", "updated_at": now - 15 * 86400}, {"id": "b", "updated_at": now - 13 * 86400},
               {"id": "c", "updated_at": now - 14 * 86400 - 60}, {"id": "d", "updated_at": None}]
    seen = []
    monkeypatch.setattr(public_stock, "public_stock", lambda path=None, lang="vi": seen.append(path) or entries)
    out = _stats().kho_summary(now, path=dbp)
    assert out["cards"] == 4
    assert out["stale"] == 2
    assert out["views"] is None                      # no kho_metrics table yet (đo 21/11)
    assert seen == [dbp]


def test_kho_stale_threshold_is_14_days():
    assert _stats().KHO_STALE_DAYS == 14             # Khanh 21/11 (gộp kho + tuổi tin)


# ---------------------------------------------------------------- business (spec 2, row 2)

def test_business_adds_debt_totals_to_the_metrics_summary(dbp):
    seed_unpaid_deal(dbp, BROKER, 1_500_000, MON_0800 - 3600)
    seed_unpaid_deal(dbp, BROKER, 500_000, MON_0800 - 7200)
    seed_unpaid_deal(dbp, BROKER2, 300_000, MON_0800 - 7200)
    out = _stats().business(MON_0800 - 86400, path=dbp)
    assert out["debt_brokers"] == 2
    assert out["debt_total"] == 2_300_000
    assert out["deals_count"] == 3                    # db/core.py get_metrics_summary key
    assert out["commission_total"] == 2_300_000


def test_business_window_is_the_since_argument(dbp):
    seed_unpaid_deal(dbp, BROKER, 1_500_000, MON_0800 - 3 * 86400)
    assert _stats().business(MON_0800 - 86400, path=dbp)["deals_count"] == 0
    assert _stats().business(MON_0800 - 7 * 86400, path=dbp)["deals_count"] == 1


# ---------------------------------------------------------------- report_page / report_action (spec 2)

def test_report_page_empty(dbp):
    out = _stats().report_page(0, path=dbp)
    assert out == {"text": "📭 Chưa có báo cáo nào từ trang giới thiệu căn.", "buttons": []}  # VICOPY đợt 2 dòng 31, Khanh duyệt 05/12


def test_report_page_shows_an_unreviewed_report_with_pen_and_dismiss(dbp):
    import db
    rid = seed_report(dbp)
    out = _stats().report_page(0, path=dbp)
    lines = out["text"].split("\n")
    assert lines[0] == "🚩 1 báo cáo gần nhất — trang 1/1"
    body = out["text"]
    assert f"#{rid} · " in body
    assert f"môi giới Lan Anh ({BROKER})" in body
    assert "Lý do: " + db.REPORT_REASON_VI["price_wrong"] in body      # db/share.py:420
    assert body.rstrip().endswith("không phạt")                          # feat_metrics.py:187
    assert "<" not in body                                               # plain text, no HTML
    assert out["buttons"] == [[{"text": f"⚠️ Phạt #{rid}", "action": "pen", "id": rid},
                               {"text": f"✅ Bỏ qua #{rid}", "action": "dismiss", "id": rid}]]


def test_report_page_pages_five_at_a_time_with_navigation(dbp):
    for _ in range(6):
        seed_report(dbp)
    first = _stats().report_page(0, path=dbp)
    assert first["text"].split("\n")[0] == "🚩 6 báo cáo gần nhất — trang 1/2"
    assert first["buttons"][-1] == [{"text": "➡️ Xem thêm", "action": "page", "id": 1}]
    assert sum(1 for row in first["buttons"] for b in row if b["action"] == "pen") == 5
    second = _stats().report_page(1, path=dbp)
    assert second["text"].split("\n")[0] == "🚩 6 báo cáo gần nhất — trang 2/2"
    assert second["buttons"][-1] == [{"text": "⬅️", "action": "page", "id": 0}]
    assert _stats().report_page(99, path=dbp)["text"].split("\n")[0] == "🚩 6 báo cáo gần nhất — trang 2/2"


def test_pen_then_pen_again_then_unpen_then_unpen_again(dbp):
    s = _stats()
    rid = seed_report(dbp)
    assert s.report_action("pen", rid, path=dbp) == {"ok": True, "text": "Đã phạt môi giới."}
    assert s.report_action("pen", rid, path=dbp) == {"ok": False, "text": "Báo cáo đã xử lý hoặc không thể phạt."}
    page = s.report_page(0, path=dbp)
    assert page["buttons"] == [[{"text": f"↩️ Gỡ phạt #{rid}", "action": "unpen", "id": rid}]]
    assert "⚠️ đã phạt" in page["text"]
    out = s.report_action("unpen", rid, path=dbp)
    assert out["ok"] is True
    # feat_metrics.py:265-267 without HTML
    assert out["text"] == f"↩️ Đã gỡ phạt báo cáo #{rid} cho môi giới {BROKER}: còn 0 lượt phạt."
    assert s.report_action("unpen", rid, path=dbp) == {"ok": False,
                                                       "text": "Báo cáo này không còn lượt phạt để gỡ."}
    assert "↩️ đã gỡ phạt" in s.report_page(0, path=dbp)["text"]


def test_dismiss_once_then_already_handled(dbp):
    s = _stats()
    rid = seed_report(dbp)
    assert s.report_action("dismiss", rid, path=dbp) == {"ok": True, "text": "Đã bỏ qua báo cáo."}
    assert s.report_action("dismiss", rid, path=dbp) == {"ok": False, "text": "Báo cáo đã xử lý."}
    conn = sqlite3.connect(dbp)
    try:
        assert conn.execute("SELECT reviewed FROM listing_reports WHERE id=?", (rid,)).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM report_penalties WHERE report_id=?", (rid,)).fetchone()[0] == 0
    finally:
        conn.close()


def test_dismiss_of_a_missing_report_and_unknown_action(dbp):
    s = _stats()
    assert s.report_action("dismiss", 987654, path=dbp) == {"ok": False, "text": "Báo cáo đã xử lý."}
    assert s.report_action("drop", 1, path=dbp) == {"ok": False, "text": "Lệnh không hợp lệ."}


def test_ops_stats_imports_no_telegram():
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[3] / "db" / "ops_stats.py")
    if not src.exists():
        pytest.fail("db/ops_stats.py chưa có (OPSBOT2 spec 2)")
    text = src.read_text(encoding="utf-8")
    assert "telegram" not in text and "webapp" not in text
