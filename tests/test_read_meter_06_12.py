"""READMETER 06/12: per-account read counts, soft slow-down (default off), percentile script."""
import os
import sqlite3
import sys
from contextlib import closing
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (os.path.join(HERE, "acceptance", "sec1"), os.path.join(HERE, "acceptance", "rawdesc"),
          os.path.join(ROOT, "webapp"), os.path.join(ROOT, "scripts", "dev")):
    if p not in sys.path:
        sys.path.insert(0, p)

import pytest  # noqa: E402
from sec1_harness import ADMIN, BROKER, OTHER, KEVIN, app, sec, world  # noqa: E402,F401

import read_meter  # noqa: E402
import read_percentiles  # noqa: E402


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    read_meter.reset()
    for k in ("READ_SOFT_LIMIT_PER_HOUR", "READ_SOFT_DELAY_SECONDS", "READ_ALERT_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    yield
    read_meter.reset()


def rows(w):
    with closing(sqlite3.connect(w.path)) as conn:
        return conn.execute("SELECT broker_id, n FROM read_counts ORDER BY broker_id").fetchall()


def test_counts_per_account_and_writes_table(app):
    for _ in range(3):
        assert app.call("GET", "/api/listings", BROKER)[0] == 200
    assert app.call("GET", "/api/listings", OTHER)[0] == 200
    read_meter.flush()
    assert dict(rows(app)) == {BROKER: 3, OTHER: 1}


def test_post_not_counted(app):
    app.call("POST", "/api/clients", BROKER, {"name": "x"})
    read_meter.flush()
    assert rows(app) == []


def test_public_route_not_counted(app):
    app.call("GET", "/robots.txt", BROKER)
    app.call("GET", "/v3/", BROKER)
    read_meter.flush()
    assert rows(app) == []


def test_threshold_zero_never_sleeps(app):
    with patch("read_meter.time.sleep") as sl:
        for _ in range(5):
            app.call("GET", "/api/listings", BROKER)
    sl.assert_not_called()


def test_over_threshold_sleeps_but_still_200(app, monkeypatch):
    monkeypatch.setenv("READ_SOFT_LIMIT_PER_HOUR", "2")
    monkeypatch.setenv("READ_SOFT_DELAY_SECONDS", "9")      # clamped to 3
    with patch("read_meter.time.sleep") as sl:
        codes = [app.call("GET", "/api/listings", BROKER)[0] for _ in range(4)]
    assert codes == [200] * 4
    assert [c.args[0] for c in sl.call_args_list] == [3.0, 3.0]


def test_admin_and_unlimited_exempt_from_delay(app, monkeypatch):
    monkeypatch.setenv("READ_SOFT_LIMIT_PER_HOUR", "1")
    with patch("read_meter.time.sleep") as sl:
        for uid in (ADMIN, KEVIN):
            for _ in range(3):
                app.call("GET", "/api/listings", uid)
    sl.assert_not_called()


def test_alert_off_by_default_and_throttled_when_on(monkeypatch):
    sent = []
    import public_rate
    monkeypatch.setattr(public_rate, "_send", sent.append)
    assert read_meter.maybe_alert(123456789, 50, 10) is None and sent == []
    monkeypatch.setenv("READ_ALERT_ENABLED", "1")
    t = read_meter.maybe_alert(123456789, 50, 10)
    assert t == "Cảnh báo đọc nhiều: tài khoản …6789 đọc 50 lượt trong 1 giờ (ngưỡng 10); đã làm chậm." and sent == [t]
    assert read_meter.maybe_alert(123456789, 60, 10) is None


def test_percentile_script_p50_of_1_to_100(tmp_path):
    db = tmp_path / "x.db"
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("CREATE TABLE read_counts (broker_id INTEGER, hour_start INTEGER, n INTEGER)")
        conn.executemany("INSERT INTO read_counts VALUES (?,?,?)", [(i % 10, i, i) for i in range(1, 101)])
        conn.execute("INSERT INTO read_counts VALUES (1, 999, 0)")     # zero-read hours are ignored
        conn.commit()
    s = read_percentiles.summarize(str(db))
    assert s == {"accounts": 10, "account_hours": 100, "p50": 50, "p95": 95, "p99": 99, "max": 100}
