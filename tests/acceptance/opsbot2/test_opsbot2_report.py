"""OPSBOT2 spec mục 3–4: `python -m tgkit.ops_report --env E report` (morning report 08:00 VN, weekly on Monday VN).

RED on main (reason): tgkit/ops_report.py does not exist (every test fails in need()).
Telegram is the Wire (admin_notify._post); systemctl is FakeSystem (ops_report._run); the clock is ops_report._now.
"""
import os
import pathlib
import re
import time

import pytest

from opsbot2_harness import (ADMIN, BROKER, BROKER2, MON_0800, OPS_TOKEN, SUN_0800, TUE_0030, need,
                             seed_ai_calls, seed_ai_notice, seed_unpaid_deal)


def _lines(text):
    return text.split("\n")


def _sent(rep):
    return [c for c in rep.wire.calls if c[1] == "sendMessage"]


def _last_text(rep):
    calls = _sent(rep)
    assert calls, "không có tin nào được gửi"
    return calls[-1][2]["text"]


def _log_line(ts, level, msg):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
    return f"{stamp},123 {level} bot [123] {msg}"      # db/logsetup.py:23 FORMAT, host local time


# ---------------------------------------------------------------- timing: daily every day, weekly on VN Monday (R12)

def test_monday_in_vietnam_sends_daily_then_weekly_even_when_the_host_is_still_on_sunday(rep):
    rep.clock(MON_0800)        # Calgary: Sunday 22/11 18:00
    assert rep.report() == 0
    texts = [c[2]["text"] for c in _sent(rep)]
    assert len(texts) == 2
    assert _lines(texts[0])[0] == "📋 Báo cáo sáng 23/11/2026 — 24 giờ tới 08:00 giờ VN"
    assert _lines(texts[1])[0] == "📊 Tổng tuần 16/11–22/11/2026 (7 ngày tới 08:00 giờ VN)"
    for token, method, payload in _sent(rep):
        assert token == OPS_TOKEN and payload["chat_id"] == ADMIN
        assert "parse_mode" not in payload            # plain text (spec 3)


def test_sunday_in_vietnam_sends_only_the_daily_report(rep):
    rep.clock(SUN_0800)
    assert rep.report() == 0
    texts = [c[2]["text"] for c in _sent(rep)]
    assert len(texts) == 1
    assert _lines(texts[0])[0] == "📋 Báo cáo sáng 22/11/2026 — 24 giờ tới 08:00 giờ VN"


def test_host_monday_but_vietnam_tuesday_is_not_a_weekly_day(rep):
    rep.clock(TUE_0030)        # Calgary: Monday 23/11 10:30
    assert rep.report() == 0
    texts = [c[2]["text"] for c in _sent(rep)]
    assert len(texts) == 1
    assert _lines(texts[0])[0] == "📋 Báo cáo sáng 24/11/2026 — 24 giờ tới 00:30 giờ VN"


def test_kind_daily_on_monday_sends_only_daily(rep):
    rep.clock(MON_0800)
    assert rep.report("--kind", "daily") == 0
    assert len(_sent(rep)) == 1


# ---------------------------------------------------------------- once per VN day

def test_second_run_the_same_vn_day_sends_nothing_and_force_sends_again(rep):
    rep.clock(SUN_0800)
    assert rep.report() == 0
    assert rep.report() == 0
    assert len(_sent(rep)) == 1
    assert rep.report("--force") == 0
    assert len(_sent(rep)) == 2
    marker = rep.alerts / "report-daily-staging-2026-11-22"
    assert marker.exists()
    assert not any(":" in p.name for p in rep.alerts.iterdir())


def test_next_vn_day_sends_again(rep):
    rep.clock(SUN_0800)
    rep.report()
    rep.clock(SUN_0800 + 86400 + 3600)     # Monday 09:00 VN -> daily + weekly
    rep.report()
    assert len(_sent(rep)) == 3


def test_undelivered_report_is_sent_on_the_next_run(rep):
    rep.clock(SUN_0800)
    rep.wire.fail = True                    # ops and broker fallback both refuse
    assert rep.report() == 1
    assert not (rep.alerts / "report-daily-staging-2026-11-22").exists()
    rep.wire.fail = False
    n = len(rep.wire.calls)
    assert rep.report() == 0
    assert len(rep.wire.calls) == n + 1


def test_staging_reports_carry_the_test_label(rep, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    rep.clock(SUN_0800)
    rep.report()
    assert _last_text(rep).startswith("[Bản thử] 📋 Báo cáo sáng 22/11/2026")   # admin_notify 1.2.7


# ---------------------------------------------------------------- AI section (spec 4.1)

def test_daily_ai_section_is_yesterday_in_vietnam(rep):
    seed_ai_calls(rep.path, [("2026-11-22", 0.5, 1), ("2026-11-22", 0.25, 0), ("2026-11-22", 1.0, 1),
                             ("2026-11-23", 9.0, 1)])
    seed_ai_notice(rep.path, "admin_cap", ADMIN, "2026-11-22")
    seed_ai_notice(rep.path, "user", BROKER, "2026-11-22")
    seed_ai_notice(rep.path, "user", BROKER2, "2026-11-22")
    rep.clock(MON_0800)
    rep.report("--kind", "daily")
    lines = _lines(_last_text(rep))
    i = lines.index("💸 Chi phí AI hôm qua (22/11)")
    assert lines[i + 1] == "• 3 lượt gọi, 1 lỗi, 1.75 USD / trần 5.00 USD"
    assert lines[i + 2] == "• Chạm trần hệ thống: có · tài khoản chạm trần riêng: 2"


def test_weekly_ai_section_lists_seven_vn_days_and_a_total(rep):
    seed_ai_calls(rep.path, [("2026-11-22", 0.5, 1), ("2026-11-22", 1.25, 1), ("2026-11-16", 0.2, 1),
                             ("2026-11-15", 3.0, 1), ("2026-11-23", 4.0, 1)])
    seed_ai_notice(rep.path, "admin_cap", ADMIN, "2026-11-22")
    rep.clock(MON_0800)
    rep.report("--kind", "weekly")
    lines = _lines(_last_text(rep))
    i = lines.index("💸 Chi phí AI 7 ngày")
    assert lines[i + 1:i + 9] == [
        "• 16/11: 1 lượt, 0.20 USD", "• 17/11: 0 lượt, 0.00 USD", "• 18/11: 0 lượt, 0.00 USD",
        "• 19/11: 0 lượt, 0.00 USD", "• 20/11: 0 lượt, 0.00 USD", "• 21/11: 0 lượt, 0.00 USD",
        "• 22/11: 2 lượt, 1.75 USD — chạm trần", "• Cộng: 3 lượt, 1.95 USD"]


# ---------------------------------------------------------------- business section

def _seed_paid_deal(path, broker, fee_vnd, commission_vnd, closed_at):
    """A paid deal with a stored fee (bed41827 OPSACT 5, S28: the revenue line counts paid fees by close date)."""
    import sqlite3
    conn = sqlite3.connect(path)
    try:
        conn.execute("INSERT INTO deals (id, broker_id, client_name, commission_vnd, fee_vnd, paid, closed_at,"
                     " created_at, updated_at) VALUES (?,?,?,?,?,1,?,?,?)",
                     (f"p{broker}{int(fee_vnd)}", broker, "Khách", commission_vnd, fee_vnd, closed_at, closed_at,
                      closed_at))
        conn.commit()
    finally:
        conn.close()


def test_daily_business_is_24_hours_weekly_is_7_days(rep):
    # Unpaid deals feed the commission and debt lines (unchanged meaning).
    seed_unpaid_deal(rep.path, BROKER, 1_500_000, MON_0800 - 3600)
    seed_unpaid_deal(rep.path, BROKER, 500_000, MON_0800 - 3 * 86400)
    seed_unpaid_deal(rep.path, BROKER2, 300_000, MON_0800 - 7200)
    # Paid deals feed "Doanh thu TrueNest (phí đã thu)" (S28): inside 24 h, inside 7 days only, outside both.
    _seed_paid_deal(rep.path, BROKER, 150_000, 4_000_000, MON_0800 - 5400)          # 1.5 h ago: daily + weekly
    _seed_paid_deal(rep.path, BROKER2, 70_000, 2_000_000, MON_0800 - 4 * 86400)     # 4 days ago: weekly only
    _seed_paid_deal(rep.path, BROKER, 900_000, 9_000_000, MON_0800 - 10 * 86400)    # 10 days ago: neither
    rep.clock(MON_0800)
    rep.report()
    daily, weekly = (c[2]["text"] for c in _sent(rep))
    d = _lines(daily)
    i = d.index("💼 Kinh doanh 24 giờ")
    assert d[i + 2] == "• Căn (chưa xóa): 0"
    assert d[i + 4] == "• Doanh thu TrueNest (phí đã thu): 1 deal · 150.000đ"
    assert d[i + 5] == "• Hoa hồng: 3 deal · 5,8tr"                   # 1,5 + 0,3 unpaid + 4 paid, db.money.format_vnd
    assert d[i + 6] == "• Công nợ: 2 môi giới · 2,3tr chưa thanh toán"   # all-time, get_metrics_summary debts
    w = _lines(weekly)
    j = w.index("💼 Kinh doanh 7 ngày")
    assert w[j + 4] == "• Doanh thu TrueNest (phí đã thu): 2 deal · 220.000đ"
    assert w[j + 5] == "• Hoa hồng: 5 deal · 8,3tr"                    # 2,3 unpaid + 4 + 2 paid
    assert w[j + 6] == "• Công nợ: 2 môi giới · 2,3tr chưa thanh toán"


def test_no_debt_line(rep):
    rep.clock(SUN_0800)
    rep.report()
    lines = _lines(_last_text(rep))
    assert "• Công nợ: không có" in lines
    assert "• Hoa hồng: 0 deal · 0đ" in lines
    assert "• Doanh thu TrueNest (phí đã thu): 0 deal · 0đ" in lines
    assert any(re.fullmatch(r"• Ghép khách: \d+ yêu cầu MG · \d+ yêu cầu khách · \d+ giữ chỗ · \d+ gửi căn · \d+ khách chọn",
                            line) for line in lines)
    assert any(re.fullmatch(r"• Môi giới hoạt động: \d+ · mới: \d+", line) for line in lines)


# ---------------------------------------------------------------- kho section

def test_kho_section(rep, monkeypatch):
    from db import public_stock
    entries = [{"id": "a", "updated_at": SUN_0800 - 20 * 86400}, {"id": "b", "updated_at": SUN_0800 - 86400}]
    monkeypatch.setattr(public_stock, "public_stock", lambda path=None, lang="vi": entries)
    rep.clock(SUN_0800)
    rep.report()
    lines = _lines(_last_text(rep))
    i = lines.index("🏠 Danh mục")
    assert lines[i + 1] == "• Thẻ trên danh mục công khai: 2 · tin cũ hơn 14 ngày: 1"
    assert lines[i + 2] == "• Lượt xem danh mục công khai: chưa đủ dữ liệu"


# ---------------------------------------------------------------- Radar: placeholder only, off by default (spec 4.3)

def test_radar_is_absent_by_default_and_a_placeholder_when_enabled(rep, monkeypatch):
    rep.clock(SUN_0800)
    rep.report()
    assert "Radar" not in _last_text(rep)
    monkeypatch.setenv("OPS_REPORT_RADAR", "1")
    rep.report("--force")
    assert "📡 Radar: chưa nối (chờ phiên Radar đồng ý)" in _lines(_last_text(rep))


def test_report_code_reads_nothing_of_radar():
    src = pathlib.Path(__file__).resolve().parents[3] / "tgkit" / "ops_report.py"
    if not src.exists():
        pytest.fail("tgkit/ops_report.py chưa có (OPSBOT2 spec 3)")
    text = src.read_text(encoding="utf-8")
    assert "radar-" not in text and "gap-fwd" not in text
    assert not re.search(r"^\s*(from|import)\s+telegram\b", text, re.M)


# ---------------------------------------------------------------- operations section (spec 4.1 sources)

def test_services_line_counts_registry_units_of_this_env(rep):
    rep.clock(SUN_0800)
    rep.report()
    assert "• Dịch vụ: 3/3 đang chạy" in _lines(_last_text(rep))
    rep.sys.active["truenest-renter@staging.service"] = "failed"
    rep.report("--force")
    assert "• Dịch vụ: 2/3 đang chạy; không chạy: renter-staging" in _lines(_last_text(rep))
    asked = {c[2] for c in rep.sys.calls if c[:2] == ["systemctl", "is-active"]}
    assert asked == {"truenest-web@staging.service", "truenest-bot@staging.service",
                     "truenest-renter@staging.service"}             # not prod, not ops


def test_restart_line_is_the_increase_since_the_last_report(rep):
    rep.sys.restarts = {"truenest-bot@staging.service": 4, "truenest-web@staging.service": 1}
    rep.clock(SUN_0800)
    rep.report()
    assert "• Tự khởi động lại sau lỗi: chưa có mốc (lần đầu đo)" in _lines(_last_text(rep))
    rep.sys.restarts["truenest-bot@staging.service"] = 6
    rep.clock(SUN_0800 + 86400)
    rep.report("--kind", "daily")
    assert "• Tự khởi động lại sau lỗi: 2" in _lines(_last_text(rep))
    rep.sys.restarts = {"truenest-bot@staging.service": 1}          # counter reset by a deploy
    rep.clock(SUN_0800 + 2 * 86400)
    rep.report("--kind", "daily")
    assert "• Tự khởi động lại sau lỗi: 1" in _lines(_last_text(rep))
    assert (rep.alerts / "report-restarts-staging.json").exists()


def test_error_lines_in_logs_count_only_the_last_24_hours(rep):
    now = SUN_0800
    logs = rep.var / "staging" / "logs"
    (logs / "bot.log").write_text("\n".join([
        _log_line(now - 30 * 3600, "ERROR", "old failure"),
        _log_line(now - 3600, "INFO", "fine"),
        _log_line(now - 1800, "ERROR", "send failed"),
        "Traceback (most recent call last):",
        '  File "x.py", line 1, in <module>',
        _log_line(now - 600, "INFO", "done"),
    ]) + "\n", encoding="utf-8")
    (logs / "webapp.log").write_text(_log_line(now - 60, "INFO", "GET /api/health 200") + "\n", encoding="utf-8")
    rep.clock(now)
    rep.report()
    assert "• Dòng lỗi trong log: bot.log 2 · renter_bot.log không có tệp · webapp.log 0" in _lines(_last_text(rep))


def test_backup_restore_and_disk_lines(rep, monkeypatch):
    logs = rep.var / "staging" / "logs"
    ok = logs / "backup_r2.last_ok"
    ok.write_text("2026-11-22\nstaging/db/2026-11-22.db.zst.enc\n", encoding="utf-8")
    os.utime(ok, (SUN_0800 - 5 * 3600, SUN_0800 - 5 * 3600))
    rep.clock(SUN_0800)
    rep.report()
    lines = _lines(_last_text(rep))
    assert "• Sao lưu R2: 2026-11-22 (5 giờ trước)" in lines
    assert "• Thử khôi phục: chưa chạy" in lines
    assert "• Ổ đĩa: còn 40 GB / 80 GB" in lines
    (logs / "restore_r2.last_ok").write_text("2026-11-20\nkey\n", encoding="utf-8")
    ok.unlink()
    monkeypatch.setattr(rep.mod, "_disk", lambda p: (10 * 2 ** 30, 80 * 2 ** 30))
    rep.report("--force")
    lines = _lines(_last_text(rep))
    assert "• Sao lưu R2: chưa có bản nào" in lines
    assert "• Thử khôi phục: 2026-11-20" in lines
    assert "• Ổ đĩa: còn 10 GB / 80 GB — dưới ngưỡng 15 GB" in lines


def test_open_incidents_of_this_env_are_listed_in_plain_words(rep):
    an = need("tgkit.admin_notify")
    rep.clock(SUN_0800)
    rep.report()
    assert "• Sự cố đang mở: không có" in _lines(_last_text(rep))
    assert an.incident("web-down:staging", "x")
    assert an.incident("disk", "y")
    assert an.incident("bots-down:prod", "z")                      # another env: not listed
    rep.report("--force")
    assert "• Sự cố đang mở: web không phản hồi, ổ đĩa đầy" in _lines(_last_text(rep))


def test_weekly_has_no_restart_or_log_lines(rep):
    rep.clock(MON_0800)
    rep.report("--kind", "weekly")
    text = _last_text(rep)
    assert "Tự khởi động lại" not in text and "Dòng lỗi trong log" not in text
    assert "⚙️ Vận hành" in _lines(text) and "🏠 Danh mục" in _lines(text)


def test_bad_or_missing_env_is_a_usage_error(rep):
    assert rep.main("--env", "Bad;x", "report") == 2
    assert rep.main("report") == 2
    assert rep.wire.calls == []
