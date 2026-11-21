"""OPSBOT2 spec mục 3 + 4.4: the pull commands the ops bot runs (`metrics`, `reports`, `report-action`).

RED on main (reason): tgkit/ops_report.py does not exist.
These print to stdout and never send Telegram (spec 3).
"""
import json
import sqlite3

from opsbot2_harness import BROKER, BROKER2, MON_0800, seed_report, seed_unpaid_deal


def _out(capsys):
    return capsys.readouterr().out


def test_metrics_is_the_7_day_business_view_with_debt_per_broker(rep, capsys):
    seed_unpaid_deal(rep.path, BROKER, 1_500_000, MON_0800 - 3 * 86400)
    seed_unpaid_deal(rep.path, BROKER2, 300_000, MON_0800 - 9 * 86400)
    rep.clock(MON_0800)
    assert rep.main("--env", "staging", "metrics") == 0
    lines = _out(capsys).strip("\n").split("\n")
    assert lines[0] == "📊 Số liệu kinh doanh 7 ngày (staging)"
    assert "• Hoa hồng: 1 deal · 1,5tr" in lines                      # closed 3 days ago: inside 7 days
    assert "• Công nợ: 2 môi giới · 1,8tr chưa thanh toán" in lines   # debt is all-time
    debt = [line for line in lines if line.startswith("  └ ")]
    assert debt[0].startswith("  └ Lan Anh: 1,5tr (1 deal, quá hạn ")
    assert debt[1].startswith("  └ Minh: 300k (1 deal, quá hạn ")
    assert rep.wire.calls == []                                       # nothing sent


def test_metrics_without_data_says_none(rep, capsys):
    rep.clock(MON_0800)
    rep.main("--env", "staging", "metrics")
    lines = _out(capsys).split("\n")
    assert "• Công nợ: không có" in lines
    assert "• Không có deal nào cần xác nhận" in lines
    assert "• Không có môi giới vi phạm" in lines


def test_reports_prints_the_page_as_json(rep, capsys):
    rid = seed_report(rep.path)
    assert rep.main("--env", "staging", "reports", "--page", "0") == 0
    data = json.loads(_out(capsys))
    assert data["text"].split("\n")[0] == "🚩 1 báo cáo gần nhất — trang 1/1"
    assert data["buttons"] == [[{"text": f"⚠️ Phạt #{rid}", "action": "pen", "id": rid},
                                {"text": f"✅ Bỏ qua #{rid}", "action": "dismiss", "id": rid}]]
    assert rep.wire.calls == []


def test_report_action_twice_is_decided_by_the_db(rep, capsys):
    rid = seed_report(rep.path)
    assert rep.main("--env", "staging", "report-action", "pen", str(rid)) == 0
    assert json.loads(_out(capsys)) == {"ok": True, "text": "Đã phạt môi giới."}
    assert rep.main("--env", "staging", "report-action", "pen", str(rid)) == 0
    assert json.loads(_out(capsys)) == {"ok": False, "text": "Báo cáo đã xử lý hoặc không thể phạt."}
    assert rep.main("--env", "staging", "report-action", "unpen", str(rid)) == 0
    assert json.loads(_out(capsys))["ok"] is True
    conn = sqlite3.connect(rep.path)
    try:
        assert conn.execute("SELECT revoked_at IS NOT NULL FROM report_penalties WHERE report_id=?",
                            (rid,)).fetchone()[0] == 1
    finally:
        conn.close()


def test_report_action_bad_id_is_a_usage_error(rep, capsys):
    assert rep.main("--env", "staging", "report-action", "pen", "abc") == 2
    assert rep.main("--env", "staging", "nonsense") == 2


def test_report_action_unknown_report_is_ok_false_exit_0(rep, capsys):
    assert rep.main("--env", "staging", "report-action", "unpen", "424242") == 0
    assert json.loads(_out(capsys)) == {"ok": False, "text": "Báo cáo này không còn lượt phạt để gỡ."}
