import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest


pytestmark = pytest.mark.real_init_db
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pilot_exit_report.py"
VN = dt.timezone(dt.timedelta(hours=7))


def _ts(day_offset=0, hour=9):
    now = dt.datetime.now(VN)
    day = now.date() + dt.timedelta(days=day_offset)
    return dt.datetime.combine(day, dt.time(hour), VN).timestamp()


def _make_db(path):
    from db import core, pilot_log
    from ai import ai_budget

    core.init_db(str(path))
    with sqlite3.connect(path) as conn:
        pilot_log.ensure(conn)
        ai_budget._migrate(conn)
        conn.execute("INSERT OR REPLACE INTO settings(key,value,updated_at,updated_by) VALUES(?,?,?,?)",
                     ("AI_DAILY_BUDGET_USD", "10.0", _ts(), 1))
        conn.execute(
            "INSERT OR REPLACE INTO pilot_mode(id,enabled,changed_by,changed_at,round_no) VALUES(1,1,1,?,2)",
            (_ts(-8),),
        )
        conn.commit()


def _broker(conn, bid, name, messages=3, listing=False, replies=True):
    now = _ts()
    conn.execute(
        "INSERT INTO brokers(user_id,display_name,name,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
        (bid, name, name, "active", now, now),
    )
    for i in range(messages):
        at = now + i * 60
        conn.execute(
            "INSERT INTO intake_events(broker_id,chat_id,kind,received_at,status,meta,purge_after) "
            "VALUES(?,?,?,?,?,?,?)",
            (bid, bid, "text", at, "open", "{}", at + 86400),
        )
        if replies:
            conn.execute("INSERT INTO bot_reply_log(broker_id,chat_id,at,kind,text) VALUES(?,?,?,?,?)",
                         (bid, bid, at + 2, "send", "ok"))
    if listing:
        conn.execute(
            "INSERT INTO tg_listings(id,broker_id,created_at,updated_at) VALUES(?,?,?,?)",
            (f"listing-{bid}", bid, now, now),
        )


def _ai_calls(conn, count, costs=None):
    costs = costs or [0.0] * count
    today = dt.datetime.now(VN).date().isoformat()
    for i in range(count):
        conn.execute(
            "INSERT INTO ai_calls(actor_id,role,module,called_at,cost_usd,ok,vn_day) VALUES(?,?,?,?,?,?,?)",
            (1, "broker", "test", _ts(), costs[i] if i < len(costs) else 0.0, 1, today),
        )


def _error(conn, bid, source, kind, n=1):
    conn.executemany(
        "INSERT INTO pilot_errors(at,broker_id,source,step,kind,detail) VALUES(?,?,?,?,?,?)",
        [(_ts(), bid, source, "test", kind, "x")] * n,
    )


def _run(db, var_dir, *extra):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cp = subprocess.run(
        [sys.executable, str(SCRIPT), "--db", str(db), "--var-dir", str(var_dir), "--json", *extra],
        cwd=ROOT, env=env, text=True, encoding="utf-8", capture_output=True, check=False,
    )
    return cp, json.loads(cp.stdout) if cp.returncode == 0 else None


def _statuses(data):
    return {r["criterion"]: r for r in data["criteria"]}


def test_all_computable_criteria_pass_and_db_is_byte_for_byte_unchanged(tmp_path):
    db = tmp_path / "pilot.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        for bid in range(1, 11):
            _broker(conn, bid, f"Môi giới {bid}")
        _ai_calls(conn, 100, [1.0] + [0.0] * 99)
        _error(conn, 1, "ai", "BadAI", 2)  # exactly 2% passes
        _error(conn, 1, "bot", "NetworkError", 30)  # explicitly excluded
        _error(conn, 2, "webapp", "TimedOut", 30)   # explicitly excluded
        conn.commit()
    before = db.read_bytes()
    mtime = db.stat().st_mtime_ns
    cp, data = _run(db, tmp_path / "var")
    assert cp.returncode == 0, cp.stderr
    rows = _statuses(data)
    assert rows["Số MG"]["status"] == "DAT"
    assert rows["Lỗi hệ thống"]["status"] == "DAT"
    assert rows["Lỗi AI"]["status"] == "DAT" and "2.00%" in rows["Lỗi AI"]["measured"]
    assert rows["Không im lặng"]["status"] == "DAT" and "XẤP XỈ" in rows["Không im lặng"]["measured"]
    assert rows["Chi phí AI"]["status"] == "DAT"
    assert db.read_bytes() == before
    assert db.stat().st_mtime_ns == mtime


def test_each_computable_threshold_fails_on_bad_fixture(tmp_path):
    db = tmp_path / "bad.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        for bid in range(1, 10):
            _broker(conn, bid, f"MG {bid}", replies=(bid != 1))
        # Repeated kind independently fails even though its raw rate is well below 1/MG/day.
        for bid in (1, 2, 3):
            _error(conn, bid, "bot", "SameBug")
        _ai_calls(conn, 10, [20.0] + [0.0] * 9)
        _error(conn, 1, "ai", "BadAI")
        conn.commit()
    cp, data = _run(db, tmp_path)
    assert cp.returncode == 0
    rows = _statuses(data)
    assert rows["Số MG"]["status"] == "TRUOT"
    assert rows["Lỗi hệ thống"]["status"] == "TRUOT" and "SameBug" in rows["Lỗi hệ thống"]["measured"]
    assert rows["Lỗi AI"]["status"] == "TRUOT"
    assert rows["Không im lặng"]["status"] == "TRUOT"
    assert rows["Chi phí AI"]["status"] == "TRUOT"


def test_active_broker_union_and_test_account_exclusions(tmp_path):
    db = tmp_path / "active.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        for bid in range(1, 10):
            _broker(conn, bid, f"MG {bid}")
        _broker(conn, 10, "Chỉ lưu căn", messages=0, listing=True)
        _broker(conn, 11, "Demo Account", listing=True)
        _broker(conn, 12, "Kevin Nguyen", listing=True)
        _broker(conn, -13, "MG âm", listing=True)
        _broker(conn, 14, "Chỉ hai tin", messages=2)
        _ai_calls(conn, 1)
        conn.commit()
    _, data = _run(db, tmp_path)
    row = _statuses(data)["Số MG"]
    assert row["status"] == "DAT"
    assert "10 MG" in row["measured"] and "loại 3" in row["measured"]
    assert data["excluded_test_accounts"] == 3


def test_vietnam_window_excludes_event_before_local_midnight(tmp_path):
    db = tmp_path / "vn.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        now = dt.datetime.now(VN)
        old_day = now.date() - dt.timedelta(days=1)
        old = dt.datetime.combine(old_day, dt.time(23, 59, 59), VN).timestamp()
        _broker(conn, 1, "MG Một", messages=0)
        conn.executemany(
            "INSERT INTO intake_events(broker_id,chat_id,kind,received_at,status,meta,purge_after) VALUES(?,?,?,?,?,?,?)",
            [(1, 1, "text", old, "open", "{}", old + 86400)] * 3,
        )
        _ai_calls(conn, 1)
        conn.commit()
    _, data = _run(db, tmp_path, "--days", "1")
    assert _statuses(data)["Số MG"]["status"] == "TRUOT"


def test_unmeasurable_deploy_and_backup_history_are_explicit(tmp_path):
    db = tmp_path / "unknown.db"
    _make_db(db)
    logs = tmp_path / "var" / "logs"
    logs.mkdir(parents=True)
    (logs / "backup_r2.last_ok").write_text("2026-12-12 03:00:00\nkey\n", encoding="utf-8")
    (logs / "restore_r2.last_ok").write_text("2026-12-11\nkey\n", encoding="utf-8")
    _, data = _run(db, tmp_path / "var")
    rows = _statuses(data)
    assert rows["Số ngày"]["status"] == "CHUA DO" and "lịch sử deploy" in rows["Số ngày"]["measured"]
    assert rows["Sao lưu"]["status"] == "CHUA DO"
    assert "2026-12-12" in rows["Sao lưu"]["measured"] and "7 bản liên tiếp" in rows["Sao lưu"]["measured"]


def test_missing_tables_and_columns_never_crash(tmp_path):
    db = tmp_path / "tiny.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE intake_events(broker_id INTEGER)")
        conn.commit()
    cp, data = _run(db, tmp_path)
    assert cp.returncode == 0
    assert len(data["criteria"]) == 7
    assert all(r["status"] == "CHUA DO" for r in data["criteria"])
    assert any("thiếu cột" in str(r["measured"]) for r in data["criteria"])


def test_unopenable_database_is_the_only_exit_2(tmp_path):
    cp, data = _run(tmp_path / "missing.db", tmp_path)
    assert data is None
    assert cp.returncode == 2
    assert "chỉ-đọc" in cp.stderr


def _active_fixture(conn, n=10):
    for bid in range(1, n + 1):
        _broker(conn, bid, f"MG {bid}")


def test_errors_from_broker_who_is_no_longer_active_are_still_counted(tmp_path):
    db = tmp_path / "inactive.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        _active_fixture(conn)
        _broker(conn, 50, "MG bỏ đi", messages=0)  # real broker, not active in window
        _error(conn, 50, "bot", "Crash", 4)
        conn.commit()
    _, data = _run(db, tmp_path)
    row = _statuses(data)["Lỗi hệ thống"]
    assert row["measured"].startswith("4 lỗi / 10 MG")
    assert "4 lỗi từ MG không còn hoạt động" in row["measured"]


def test_inactive_broker_errors_can_fail_the_criterion_through_repeated_kind(tmp_path):
    db = tmp_path / "inactive_kind.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        _active_fixture(conn)
        for bid in (50, 51, 52):
            _broker(conn, bid, f"MG bỏ {bid}", messages=0)
            _error(conn, bid, "webapp", "SameBug")
        conn.commit()
    _, data = _run(db, tmp_path)
    row = _statuses(data)["Lỗi hệ thống"]
    assert row["status"] == "TRUOT" and "SameBug" in row["measured"]


def test_errors_from_test_accounts_are_not_counted(tmp_path):
    db = tmp_path / "testacct.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        _active_fixture(conn)
        _broker(conn, 60, "Demo User", messages=0)
        _broker(conn, 61, "Kevin", messages=0)
        _broker(conn, -62, "Âm", messages=0)
        for bid in (60, 61, -62):
            _error(conn, bid, "bot", "SameBug", 5)
        conn.commit()
    _, data = _run(db, tmp_path)
    row = _statuses(data)["Lỗi hệ thống"]
    assert row["status"] == "DAT"
    assert row["measured"].startswith("0 lỗi / 10 MG")


def test_errors_without_broker_id_are_reported_separately(tmp_path):
    db = tmp_path / "nobroker.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        _active_fixture(conn)
        _error(conn, None, "outbox", "Orphan", 3)
        conn.commit()
    _, data = _run(db, tmp_path)
    row = _statuses(data)["Lỗi hệ thống"]
    assert row["measured"].startswith("0 lỗi / 10 MG")
    assert "3 lỗi không có broker_id" in row["measured"]


def test_ai_cost_last_three_days_are_counted_even_when_window_is_one_day(tmp_path):
    db = tmp_path / "cost1.db"
    _make_db(db)
    with sqlite3.connect(db) as conn:
        yesterday = (dt.datetime.now(VN).date() - dt.timedelta(days=1)).isoformat()
        conn.execute(
            "INSERT INTO ai_calls(actor_id,role,module,called_at,cost_usd,ok,vn_day) VALUES(?,?,?,?,?,?,?)",
            (1, "broker", "test", _ts(-1), 9.0, 1, yesterday),
        )
        conn.commit()
    _, data = _run(db, tmp_path, "--days", "1")
    # (9 + 0 + 0) / 3 = 3.0, under 50% of 10; but the figure must be there, not 0.
    assert _statuses(data)["Chi phí AI"]["measured"]["average_3d_usd"] == 3.0
