"""OPSACT turn 5: data signals S20 kho_wait, S23 photo_fail, S06b report_wait (spec-5 sections 2, 1).

ACCEPTANCE FILE: written by the gate. Do not edit, skip or xfail.
"""
import datetime as dt

import pytest

from opsact_r2_harness import ADMIN, DAY, HOUR, VN
from opsact_r5_harness import REVIEW_URL, buttons_of, codes, need5, paragraphs, r5  # noqa: F401


def vn(day, hour, minute=0):
    return dt.datetime(2026, 11, day, hour, minute, tzinfo=VN).timestamp()


# ------------------------------------------------------------------ S20 kho_wait

def test_kho_pair_waiting_over_three_days_raises_one_alert_with_web_app_button(r5):
    r5.pair(3 * DAY + HOUR)
    r5.pair(3 * DAY + 2 * HOUR)
    r5.pair(DAY)                                   # younger pair: not counted
    row, text, buttons = r5.raise_one("kho_wait")
    assert row["key"] == "kho_wait:2026-11-22"
    parts = paragraphs(text)
    assert len(parts) == 3, text
    oldest = dt.datetime.fromtimestamp(r5.t - 3 * DAY - 2 * HOUR, VN).strftime("%d/%m")
    assert parts[0] == f"🧩 Danh mục có 2 cặp tin chờ chấm quá 3 ngày, cũ nhất từ {oldest}."
    assert parts[1].startswith("Nếu bỏ mặc: ") and parts[2].startswith("Nên làm: ")
    web = [(label, data) for label, data in buttons if label == "Chấm ngay"]
    assert web == [("Chấm ngay", {"web_app": {"url": REVIEW_URL}})], buttons
    assert codes(buttons, row["id"]) == [("Bỏ qua", "dismiss")]


@pytest.mark.parametrize("age", [3 * DAY - 60, 3 * DAY])
def test_kho_pair_not_yet_over_three_days_raises_nothing(r5, age):
    need5("account.ops_signals_data")
    r5.pair(age)
    r5.scan()
    assert r5.alerts("kho_wait") == []


def test_kho_wait_reports_once_per_day_then_again_next_day(r5):
    r5.pair(4 * DAY)
    first, _, _ = r5.raise_one("kho_wait")
    sent = len(r5.sink.delivered)
    r5.after(6 * HOUR)
    r5.scan()
    assert len(r5.sink.delivered) == sent, "kho_wait sent twice the same VN day"
    r5.at(vn(23, 8))
    r5.scan()
    rows = r5.alerts("kho_wait")
    assert [r["key"] for r in rows] == ["kho_wait:2026-11-22", "kho_wait:2026-11-23"]
    assert r5.alert(first["id"])["status"] == "stale"
    assert len(r5.sink.delivered) == sent + 1


def test_kho_wait_goes_stale_once_the_pair_is_labeled(r5):
    a, b = r5.pair(4 * DAY)
    row, _, _ = r5.raise_one("kho_wait")
    r5.label(a, b, "different")
    sent = len(r5.sink.delivered)
    r5.after(60)
    r5.scan()
    assert r5.alert(row["id"])["status"] == "stale"
    assert len(r5.sink.delivered) == sent


def test_kho_wait_without_https_webapp_has_only_dismiss(r5, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "WEBAPP_URL", "", raising=False)
    r5.pair(4 * DAY)
    row, _, buttons = r5.raise_one("kho_wait")
    assert buttons == [("Bỏ qua", f"act:staging:{row['id']}:dismiss")]


# ------------------------------------------------------------------ S23 photo_fail

def test_five_failed_photos_in_one_hour_raise_photo_fail(r5):
    r5.photo_failures(3, age=10 * 60)
    r5.photo_failures(2, age=50 * 60)
    row, text, buttons = r5.raise_one("photo_fail")
    assert row["key"] == "photo_fail:2026-11-22"
    parts = paragraphs(text)
    assert parts[0] == "📷 5 ảnh lỗi hẳn trong 1 giờ qua (đã hết lượt thử)."
    assert parts[1].startswith("Nếu bỏ mặc: ") and parts[2].startswith("Nên làm: ")
    assert codes(buttons, row["id"]) == [("Xem log", "logs"), ("Khởi động lại bot", "restart"), ("Bỏ qua", "dismiss")]


def test_four_failures_or_old_failures_raise_nothing(r5):
    need5("account.ops_signals_data")
    r5.photo_failures(4, age=5 * 60)
    r5.photo_failures(3, age=61 * 60)              # outside the hour
    r5.scan()
    assert r5.alerts("photo_fail") == []


def test_pending_retries_are_not_failures(r5):
    from db import photo_retry
    need5("account.ops_signals_data")
    lid = r5.listing()
    for i in range(6):
        photo_retry.record(lid, f"p{i}", "fetch", error="download failed", now=r5.t - 60)
    r5.scan()
    assert r5.alerts("photo_fail") == []


def test_photo_fail_once_per_day_and_stale_when_the_hour_passes(r5):
    r5.photo_failures(5, age=60)
    row, _, _ = r5.raise_one("photo_fail")
    sent = len(r5.sink.delivered)
    r5.after(2 * HOUR)
    r5.scan()
    assert r5.alert(row["id"])["status"] == "stale"
    r5.photo_failures(6, age=0)                    # a second burst the same VN day
    r5.scan()
    assert len(r5.alerts("photo_fail")) == 1
    assert len(r5.sink.delivered) == sent


def test_photo_fail_logs_runs_at_once_and_keeps_the_alert_open(r5):
    r5.photo_failures(5, age=60)
    row, _, _ = r5.raise_one("photo_fail")
    got = r5.act(row["id"], "logs")
    assert got["ok"] is True and got["kind"] == "run", got
    assert got["run"] == {"op": "logs", "target": "broker"}
    assert r5.alert(row["id"])["status"] == "open"


def test_photo_fail_restart_asks_first_then_runs_and_keeps_open(r5):
    r5.photo_failures(5, age=60)
    row, _, _ = r5.raise_one("photo_fail")
    asked = r5.act(row["id"], "restart")
    assert asked["kind"] == "confirm", asked
    assert "run" not in asked
    got = r5.act(row["id"], "restart.ok")
    assert got["ok"] is True and got["kind"] == "run", got
    assert got["run"] == {"op": "restart", "target": "broker"}
    assert r5.alert(row["id"])["status"] == "open"


# ------------------------------------------------------------------ S06b report_wait

def test_report_waiting_24_hours_raises_one_alert_per_listing(r5):
    lid = r5.listing(district="Hải Châu")
    rid = r5.report(lid, age=26 * HOUR)
    r5.report(lid, age=2 * HOUR, reason="price_wrong")          # same listing: still one alert
    row, text, buttons = r5.raise_one("report_wait")
    assert row["key"] == f"report_wait:{rid}"
    parts = paragraphs(text)
    assert parts[0] == "🏚️ Căn Hải Châu của Lan Anh bị báo ảo (Đã cho thuê rồi), chờ duyệt 26 giờ."
    assert parts[1].startswith("Nếu bỏ mặc: ") and parts[2].startswith("Nên làm: ")
    assert codes(buttons, row["id"]) == [("Ẩn căn", "hide"), ("Bỏ qua", "dismiss")]
    data = __import__("json").loads(row["data"])
    assert data["listing_id"] == lid and data["listing_status"] == "submitted"


def test_report_younger_than_24_hours_raises_nothing(r5):
    need5("account.ops_signals_data")
    lid = r5.listing()
    r5.report(lid, age=23 * HOUR)
    r5.scan()
    assert r5.alerts("report_wait") == []


@pytest.mark.parametrize("status", ["rented", "expired", "deleted", "draft"])
def test_report_on_a_listing_not_live_raises_nothing(r5, status):
    need5("account.ops_signals_data")
    lid = r5.listing(status=status)
    r5.report(lid, age=30 * HOUR)
    r5.scan()
    assert r5.alerts("report_wait") == []


def test_report_wait_goes_stale_when_reviewed_elsewhere(r5):
    from db import share
    lid = r5.listing()
    rid = r5.report(lid, age=30 * HOUR)
    row, _, _ = r5.raise_one("report_wait")
    share.dismiss_listing_report(rid, path=r5.path)
    r5.after(60)
    r5.scan()
    assert r5.alert(row["id"])["status"] == "stale"


def test_applied_penalty_is_report_fake_not_report_wait(r5):
    from db import share
    need5("account.ops_signals_data")
    lid = r5.listing()
    rid = r5.report(lid, age=30 * HOUR)
    assert share.approve_listing_report_penalty(rid, path=r5.path)
    r5.scan()
    assert r5.alerts("report_wait") == []
