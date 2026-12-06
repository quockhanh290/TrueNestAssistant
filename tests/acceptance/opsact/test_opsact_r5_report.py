"""OPSACT turn 5: morning/weekly report (S22, S24, S28) and "Việc hôm nay" (spec-5 sections 1, 4, 5).

ACCEPTANCE FILE: written by the gate. Do not edit, skip or xfail.
"""
import datetime as dt
import json

import pytest

from opsact_r2_harness import ADMIN, BROKER, DAY, HOUR, NOW, VN
from opsact_r3_harness import r3  # noqa: F401
from opsact_r5_harness import buttons_of, need5, paragraphs, r5  # noqa: F401

AREA = {
    "ssh_login": "security", "ssh_password": "security", "webapp_dev": "security",
    "queue_stuck": "reliability", "web_slow": "reliability", "web_5xx": "reliability",
    "restore_fail": "reliability", "service_silent": "reliability",
    "bill_wait": "money", "premium_wait": "money", "premium_due": "money", "fee_overdue": "money",
    "ai_spend": "ai", "ai_cap": "ai", "ai_new_broker": "ai", "ai_share": "ai",
    "spam_lock": "abuse", "report_fake": "abuse", "report_wait": "abuse",
    "kho_wait": "data", "photo_fail": "data",
}
EMPTY = "Việc hôm nay: không có việc cần làm."


def vn(day, hour, minute=0):
    return dt.datetime(2026, 11, day, hour, minute, tzinfo=VN).timestamp()


class Sent:
    def __init__(self, monkeypatch):
        from tgkit import admin_notify
        self.reports, self.ops, self.ok = [], [], True

        def send_sync(text, *a, **kw):
            self.reports.append(text)
            return self.ok

        def send_ops_sync(text, buttons):
            self.ops.append((text, buttons))
            return True
        monkeypatch.setattr(admin_notify, "send_sync", send_sync)
        monkeypatch.setattr(admin_notify, "send_ops_sync", send_ops_sync)


@pytest.fixture
def sent(monkeypatch):
    return Sent(monkeypatch)


def report(w, tmp_path, kind="daily"):
    from tgkit import ops_report
    return ops_report.main(["--env", w.env, "report", "--kind", kind,
                            "--registry", str(tmp_path / "no-registry.toml"), "--var", str(tmp_path)])


def block(text, head):
    for part in paragraphs(text):
        if part.splitlines()[0].startswith(head):
            return part.splitlines()
    pytest.fail(f"report has no block {head!r}:\n{text}")


# ------------------------------------------------------------------ open_tasks: the order of areas

def insert(w, signal, created, status="open"):
    from db import ops_act
    ops_act.ensure_tables(w.path)
    w.sql("INSERT INTO ops_alerts (key, signal, target, data, created_at, status) VALUES (?, ?, '', '{}', ?, ?)",
          (f"{signal}:{created}:{status}", signal, created, status))
    return w.sql("SELECT id FROM ops_alerts WHERE key=?", (f"{signal}:{created}:{status}",))[0]["id"]


def test_every_known_signal_has_its_area():
    areas = need5("db.ops_act", "AREAS")
    mapping = need5("db.ops_act", "SIGNAL_AREA")
    assert tuple(areas) == ("security", "reliability", "money", "ai", "abuse", "data")
    assert {s: mapping.get(s) for s in AREA} == AREA


def test_open_tasks_order_area_then_oldest_then_id(w):
    open_tasks = need5("db.ops_act", "open_tasks")
    t = w.t
    ids = {
        "bill": insert(w, "bill_wait", t - 10),
        "ssh": insert(w, "ssh_login", t - 1),
        "queue": insert(w, "queue_stuck", t - 5),
        "kho": insert(w, "kho_wait", t - 100),
        "photo": insert(w, "photo_fail", t - 100),          # same time as kho: id decides
        "ai": insert(w, "ai_cap", t - 50),
        "spam": insert(w, "spam_lock", t - 60),
        "5xx": insert(w, "web_5xx", t - 20),
        "odd": insert(w, "mystery", t - 9999),
    }
    insert(w, "ssh_password", t - 1000, "dismissed")
    insert(w, "webapp_dev", t - 1000, "stale")
    insert(w, "bill_wait", t - 1000, "done")
    every = [r["id"] for r in open_tasks(limit=50, path=w.path)]
    assert every == [ids[k] for k in ("ssh", "5xx", "queue", "bill", "ai", "spam", "kho", "photo", "odd")]
    assert [r["id"] for r in open_tasks(path=w.path)] == [ids["ssh"], ids["5xx"], ids["queue"]]


def test_open_tasks_empty(w):
    open_tasks = need5("db.ops_act", "open_tasks")
    from db import ops_act
    ops_act.ensure_tables(w.path)
    assert open_tasks(path=w.path) == []


# ------------------------------------------------------------------ "Việc hôm nay" in the morning report

def four_alerts(r5):
    """photo_fail (t0), kho_wait (t0+60), bill_wait (t0+120), premium_wait (t0+180): one scan each."""
    need5("account.ops_signals_data")
    r5.photo_failures(5, age=60)
    r5.scan()
    r5.after(60)
    r5.pair(4 * DAY)
    r5.scan()
    r5.after(60)
    r5.seed("bill_wait")
    r5.scan()
    r5.after(60)
    r5.seed("premium_wait")
    r5.scan()
    r5.after(60)
    got = {}
    for signal in ("photo_fail", "kho_wait", "bill_wait", "premium_wait"):
        rows = r5.alerts(signal)
        assert len(rows) == 1, f"{signal}: {rows}"
        aid = rows[0]["id"]
        for text, buttons in r5.sink.delivered:
            if any(isinstance(d, str) and d.startswith(f"act:{r5.env}:{aid}:") for _, d in buttons_of(buttons)):
                got[signal] = (text, buttons_of(buttons))
        assert signal in got, f"{signal} was not sent by scan"
    return got


def test_morning_report_ends_with_three_tasks_in_area_order(r5, sent, tmp_path):
    alerts = four_alerts(r5)
    before = r5.alerts()
    assert report(r5, tmp_path) == 0
    assert len(sent.reports) == 1
    last = paragraphs(sent.reports[0])[-1].splitlines()
    want = ["bill_wait", "premium_wait", "photo_fail"]          # money first, older first; kho_wait is 4th
    assert last == ["📌 Việc hôm nay"] + [f"{i}. {paragraphs(alerts[s][0])[0]}" for i, s in enumerate(want, 1)]
    assert [(t, buttons_of(b)) for t, b in sent.ops] == [alerts[s] for s in want]
    assert r5.alerts() == before, "the report must not change ops_alerts"


def test_morning_report_without_open_tasks_says_so_and_sends_no_buttons(r5, sent, tmp_path):
    need5("account.ops_signals_data")
    r5.pair(4 * DAY)
    r5.scan()
    (row,) = r5.alerts("kho_wait")
    r5.act(row["id"], "dismiss")
    assert report(r5, tmp_path) == 0
    assert paragraphs(sent.reports[0])[-1] == EMPTY
    assert sent.ops == []


def test_weekly_report_has_no_tasks_block(r5, sent, tmp_path):
    four_alerts(r5)
    assert report(r5, tmp_path, kind="weekly") == 0
    assert "Việc hôm nay" not in sent.reports[0]
    assert sent.ops == []


def test_report_and_tasks_are_sent_once_per_day(r5, sent, tmp_path):
    four_alerts(r5)
    assert report(r5, tmp_path) == 0
    r5.after(HOUR)
    report(r5, tmp_path)
    assert len(sent.reports) == 1
    assert len(sent.ops) == 3


def test_failed_report_sends_no_tasks_and_the_next_run_sends_both(r5, sent, tmp_path):
    four_alerts(r5)
    sent.ok = False
    assert report(r5, tmp_path) == 1
    assert sent.ops == []
    sent.ok = True
    assert report(r5, tmp_path) == 0
    assert len(sent.reports) == 2 and len(sent.ops) == 3


# ------------------------------------------------------------------ S22, S24, S28: report only, no ops_alerts

def test_expired_duplicate_questions_counted_in_the_morning_report(r5, sent, tmp_path):
    need5("account.ops_signals_data")
    r5.expired_question(2 * HOUR)
    r5.expired_question(20 * HOUR)
    r5.expired_question(30 * HOUR)                     # older than 24 hours
    r5.expired_question(HOUR, status="stale")          # closed because the listing was deleted
    r5.expired_question(HOUR, status="answered")
    r5.scan()
    assert r5.alerts() == []
    assert report(r5, tmp_path) == 0
    assert "• Câu hỏi trùng hết hạn 24 giờ: 2" in block(sent.reports[0], "🏠 Danh mục")


def seed_deals(w):
    import db
    a = w.deal(BROKER, age=2 * HOUR, fee=1_234_567, commission=47_000_000)
    b = w.deal(BROKER, age=5 * HOUR, fee=300_000, commission=1_000_000)
    w.deal(BROKER, age=3 * HOUR, fee=500_000, commission=2_000_000)              # unpaid
    d = w.deal(BROKER, age=30 * HOUR, fee=900_000, commission=3_000_000)         # paid, outside 24 hours
    e = w.deal(BROKER, age=HOUR, fee=700_000, commission=4_000_000)              # paid but waived
    w.waive(e)
    for did in (a, b, d, e):
        assert db.mark_deal_paid(did, path=w.path)


@pytest.mark.parametrize("kind,want", [("daily", "• Doanh thu TrueNest (phí đã thu): 2 deal · 1.534.567đ"),
                                       ("weekly", "• Doanh thu TrueNest (phí đã thu): 3 deal · 2.434.567đ")])
def test_revenue_is_the_fee_collected_on_its_own_line_before_commission(r5, sent, tmp_path, kind, want):
    need5("account.ops_signals_data")
    seed_deals(r5)
    r5.scan()
    assert [a["signal"] for a in r5.alerts()] == []
    assert report(r5, tmp_path, kind=kind) == 0
    lines = block(sent.reports[0], "💼 Kinh doanh")
    assert want in lines, lines
    i = lines.index(want)
    assert lines[i + 1].startswith("• Hoa hồng: "), lines
    commission = {"daily": "• Hoa hồng: 4 deal · ", "weekly": "• Hoa hồng: 5 deal · "}[kind]
    assert lines[i + 1].startswith(commission), lines


def test_weekly_ai_total_is_in_the_weekly_report_only(r3, r5, sent, tmp_path):
    need5("account.ops_signals_data")
    r5.at(vn(16, 10))
    r3.spend(0.30)
    r5.at(vn(20, 9))
    r3.spend(0.25)
    r5.at(NOW)
    r3.spend(1.00)                                     # today: not in the 7 days before the report
    r5.scan()
    assert r5.alerts() == []
    assert report(r5, tmp_path, kind="weekly") == 0
    lines = block(sent.reports[0], "💸 Chi phí AI 7 ngày")
    assert "• 16/11: 1 lượt, 0.30 USD" in lines and "• 20/11: 1 lượt, 0.25 USD" in lines
    assert lines[-1] == "• Cộng: 2 lượt, 0.55 USD"
