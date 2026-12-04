from contextlib import closing
import sqlite3
import pytest
from pathlib import Path
import os
import subprocess
import sys
import time
import importlib.util
import re
import asyncio
import datetime as dt
import ast

import db
from db import core
from db import renter


@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "renter.db")
    core.init_db(path)
    renter.migrate(path)
    return path


def make(path, uid=7, now=1_000_000):
    return renter.create_request(uid, "Lan", {"bedrooms": [1, 2], "areas": ["Sơn Trà"], "excluded_areas": []}, "2PN Sơn Trà", now=now, path=path)


def test_create_close_expire_and_schema(db_path):
    rid = make(db_path)
    created = renter.get_request(rid, db_path)
    assert created["status"] == "open"
    assert created["expires_at"] - created["created_at"] == 7 * 86400
    assert renter.close_request(rid, path=db_path)
    assert renter.get_request(rid, db_path)["status"] == "closed"
    rid2 = renter.create_request(8, "Mai", {}, "cần nhà", expires_at=10, now=0, path=db_path)
    assert renter.expire_requests(now=11, path=db_path) == 1
    assert renter.get_request(rid2, db_path)["status"] == "expired"


def test_one_active_request_and_three_in_seven_days(db_path):
    make(db_path)
    with pytest.raises(ValueError, match="open"):
        make(db_path)
    rid = renter.get_request("missing", db_path)
    assert rid is None
    # Đóng yêu cầu đầu để kiểm tra giới hạn theo cửa sổ bảy ngày.
    first = sqlite3.connect(db_path).execute("SELECT id FROM renter_requests").fetchone()[0]
    renter.close_request(first, path=db_path)
    for uid in (7, 7):
        current = make(db_path, now=1_000_001 + uid)
        renter.close_request(current, path=db_path)
    with pytest.raises(ValueError, match="7_days"):
        make(db_path, now=1_000_010)


@pytest.mark.parametrize("status", ["proposed", "chosen"])
def test_one_request_rule_also_blocks_proposed_and_chosen(db_path, status):
    rid = make(db_path)
    con = sqlite3.connect(db_path)
    con.execute("UPDATE renter_requests SET status=? WHERE id=?", (status, rid))
    if status == "chosen":
        con.execute("UPDATE renter_requests SET chosen_broker_id=123 WHERE id=?", (rid,))
    con.commit(); con.close()
    with pytest.raises(ValueError, match="open"):
        make(db_path, now=1_000_001)


def test_phone_only_after_choice_and_clear_on_close_without_choice(db_path):
    rid = make(db_path)
    with pytest.raises(ValueError, match="phone"):
        renter.set_phone(rid, "0900000000", db_path)
    renter.choose_broker(rid, 123, "0900000000", db_path)
    assert renter.get_request(rid, db_path)["phone"] == "0900000000"
    rid2 = renter.create_request(8, "Mai", {}, "x", path=db_path)
    renter.close_request(rid2, path=db_path)
    assert renter.get_request(rid2, db_path)["phone"] is None

    # Guard test: malformed legacy data with a phone but no choice is cleared
    # exactly when close/expire is called without a chosen broker.
    con = sqlite3.connect(db_path)
    con.execute("UPDATE renter_requests SET phone='0909999999', chosen_broker_id=NULL WHERE id=?", (rid2,))
    con.commit(); con.close()
    renter.close_request(rid2, path=db_path)
    assert renter.get_request(rid2, db_path)["phone"] is None


def test_virtual_owner_is_stored_only_for_internal_matching(db_path):
    rid = make(db_path)
    con = sqlite3.connect(db_path)
    row = con.execute("SELECT broker_id, budget_min, bedrooms, district, requirements_raw FROM clients WHERE id=?", ("renter-client:" + rid,)).fetchone()
    assert row[0] == renter.PLATFORM_BROKER_ID
    assert row[1] is None and row[2] == 1 and row[3] == "Sơn Trà"
    assert '"excluded_areas": []' in row[4]
    assert renter.PLATFORM_BROKER_ID not in {r[0] for r in __import__('db.brokers', fromlist=['list_brokers']).list_brokers(db_path)}
    assert renter.PLATFORM_BROKER_ID not in __import__('db.remindlog', fromlist=['active_broker_ids']).active_broker_ids(1_000_000, path=db_path)
    assert con.execute("SELECT COUNT(*) FROM renter_message_queue").fetchone()[0] == 0
    con.close()


def test_two_open_renter_requests_schedule_zero_negative_reminder_recipients(db_path):
    now = time.time()
    make(db_path, uid=71, now=now)
    make(db_path, uid=72, now=now)
    from db.remindlog import active_broker_ids
    assert renter.PLATFORM_BROKER_ID not in active_broker_ids(now, path=db_path)


def test_real_broker_listing_is_unchanged_by_guard(db_path):
    from db.brokers import get_or_create_broker, list_brokers
    get_or_create_broker(101, "a", "A", path=db_path)
    get_or_create_broker(102, "b", "B", path=db_path)
    con = sqlite3.connect(db_path)
    before = {row[0] for row in con.execute("SELECT user_id FROM brokers WHERE user_id > 0")}
    con.close()
    assert {row["user_id"] for row in list_brokers(db_path)} == before


def test_cross_broker_matching_score_is_unchanged_by_broker_guard(monkeypatch, db_path):
    import db
    import db.matching as matching
    from core import config
    monkeypatch.setattr(config, "DB_PATH", db_path)
    db.get_or_create_broker(201, "owner", "Owner", path=db_path)
    db.get_or_create_broker(202, "receiver", "Receiver", path=db_path)
    listings = [
        {"id": "listing-good", "broker_id": 202, "status": "submitted",
         "parsed": {"bedrooms": 2, "price_vnd": 12_000_000, "district": "Sơn Trà"},
         "photo_file_ids": ["p1"]},
        {"id": "listing-other", "broker_id": 202, "status": "submitted",
         "parsed": {"bedrooms": 1, "price_vnd": 9_000_000, "district": "Hải Châu"},
         "photo_file_ids": ["p2"]},
    ]
    client = {"bedrooms": 2, "budget_max": 15_000_000, "district": "Sơn Trà", "ward": ""}
    monkeypatch.setattr(matching, "list_broker_listings", lambda *args, **kwargs: listings)
    expected = [("listing-good", 81.0)]
    result = matching.responder_candidates(202, {"client": client}, now=1_792_400_000)
    assert [(item["listing"]["id"], item["score"]) for item in result["items"]] == expected

    monkeypatch.setattr(matching, "list_broker_listings", lambda *args, **kwargs: [])
    broken_empty = matching.responder_candidates(202, {"client": client}, now=1_792_400_000)
    assert [(item["listing"]["id"], item["score"]) for item in broken_empty["items"]] != expected

    monkeypatch.setattr(matching, "list_broker_listings", lambda *args, **kwargs: listings)
    monkeypatch.setattr(matching, "score", lambda *args, **kwargs: 0)
    broken_scores = matching.responder_candidates(202, {"client": client}, now=1_792_400_000)
    assert [(item["listing"]["id"], item["score"]) for item in broken_scores["items"]] != expected


def test_real_reminder_jobs_at_10_and_2130_skip_negative_owner_and_probe_red(monkeypatch, db_path):
    from reminders import feat_reminders
    from reminders import feat_remind_backlog
    from reminders import feat_remind_digests
    import db.remindlog as remindlog
    fixed_vn = dt.datetime(2026, 10, 20, 20, 15,
                           tzinfo=feat_reminders.vntime.VN_TZ)
    fixed_ts = fixed_vn.timestamp()
    monkeypatch.setattr(time, "time", lambda: fixed_ts)
    monkeypatch.setattr(feat_reminders.vntime, "now", lambda: fixed_vn)
    now = fixed_ts - 3 * 86400
    from core import config
    monkeypatch.setattr(config, "DB_PATH", db_path)
    db.get_or_create_broker(501, "real-broker", "Real broker", path=db_path)
    db.create_listing(501, raw_text="Synthetic evening listing", status="submitted",
                      path=db_path)
    make(db_path, uid=81, now=now)
    make(db_path, uid=82, now=now)
    sender = feat_reminders.ReminderSender(None, dry_run=True)
    active = remindlog.active_broker_ids(fixed_ts, path=db_path)
    assert 501 in active
    assert renter.PLATFORM_BROKER_ID not in active
    asyncio.run(feat_remind_digests.run(sender, fixed_vn))
    assert len(sender.planned) > 0
    # The virtual renter owner is negative and must never receive a reminder.
    assert all(item["broker_id"] > 0 for item in sender.planned)


def _reader_path(test_file):
    root = Path(test_file).resolve().parents[1]
    path = root / "broker_clients/client_request.py"
    assert path.exists(), f"Thiếu reader bắt buộc trong repo root: {path}"
    return path


def _real_reader():
    path = _reader_path(__file__)
    spec = importlib.util.spec_from_file_location("r3_real_client_request", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_real_reader_output_populates_hidden_client_without_crashing(db_path):
    reader = _real_reader()
    examples = ["2 bedrooms 12tr Son Tra", "1-2 bedrooms 10-15tr Son Tra"]
    for uid, sentence in enumerate(examples, 800):
        parsed = reader.parse_client_request(sentence)
        assert parsed["areas"] and isinstance(parsed["areas"][0], dict)
        rid = renter.create_request(uid, "Reader renter", parsed, sentence, path=db_path)
        con = sqlite3.connect(db_path)
        row = con.execute("SELECT budget_max, bedrooms, district, ward, requirements_raw FROM clients WHERE id=?",
                          ("renter-client:" + rid,)).fetchone()
        con.close()
        assert row[0] > 0
        assert row[1] == min(parsed["bedroom_options"])
        assert row[2] == parsed["areas"][0]["district"]
        assert row[3] == parsed["areas"][0]["ward"]
    assert '"areas"' in row[4]


def test_missing_repo_reader_is_red_even_with_sibling_copy(tmp_path):
    fake_repo = tmp_path / "repo"
    fake_tests = fake_repo / "tests"
    sibling = tmp_path / "sibling"
    fake_tests.mkdir(parents=True)
    sibling.mkdir()
    (sibling / "broker_clients").mkdir() or (sibling / "broker_clients/client_request.py").write_text("# sibling only\n", encoding="utf-8")
    probe = fake_tests / "test_renter_db.py"
    probe.write_text("", encoding="utf-8")
    with pytest.raises(AssertionError, match="Thiếu reader bắt buộc trong repo root"):
        _reader_path(probe)


def test_queue_enqueue_fetch_and_mark_sent(db_path):
    mid = renter.queue_message(7, "proposal", {"x": 1}, path=db_path)
    rows = renter.fetch_unsent_messages(path=db_path)
    assert [r["id"] for r in rows] == [mid]
    assert renter.mark_message_sent(mid, sent_at=10, path=db_path)
    assert renter.fetch_unsent_messages(path=db_path) == []
    assert not renter.mark_message_sent(mid, sent_at=11, path=db_path)


def test_pages_events_shadow_and_expire_one_request(db_path):
    rid = make(db_path, uid=9)
    token = renter.create_suggestion_page(rid, 2, path=db_path)
    renter.record_page_event(token, "open", path=db_path)
    renter.record_page_event(token, "click_listing", "listing-1", path=db_path)
    run = renter.record_shadow_run(rid, [{"listing_id": "listing-1", "score": 55}], run_at=1, path=db_path)
    con = sqlite3.connect(db_path)
    assert con.execute("SELECT COUNT(*) FROM renter_page_events").fetchone()[0] == 2
    assert con.execute("SELECT listing_ids_scores FROM renter_shadow_runs WHERE id=?", (run,)).fetchone()[0].find("listing-1") >= 0
    con.close()
    assert renter.expire_request(rid, now=3, path=db_path)
    assert renter.get_request(rid, db_path)["status"] == "expired"
    con = sqlite3.connect(db_path)
    assert con.execute("SELECT status FROM clients WHERE id=?", ("renter-client:" + rid,)).fetchone()[0] == "cancelled"
    con.close()


@pytest.mark.real_init_db
def test_migration_twice_has_final_trigger_count_on_first_run(tmp_path):
    path = str(tmp_path / "migration.db")
    root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["BOT_DB_PATH"] = path
    subprocess.run([sys.executable, "-m", "db.migrate", path], check=True, env=env,
                   capture_output=True, text=True, cwd=root)
    with closing(sqlite3.connect(path)) as con, con:
        first = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0]
    subprocess.run([sys.executable, "-m", "db.migrate", path], check=True, env=env,
                   capture_output=True, text=True, cwd=root)
    with closing(sqlite3.connect(path)) as con, con:
        second = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0]
    assert first == second


def _whole_broker_read_violations(paths):
    violations = []
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))

        class Scanner(ast.NodeVisitor):
            def __init__(self):
                self.function = None

            def visit_FunctionDef(self, node):
                old = self.function
                self.function = node.name
                self.generic_visit(node)
                self.function = old

            visit_AsyncFunctionDef = visit_FunctionDef

            def visit_Constant(self, node):
                if not isinstance(node.value, str):
                    return
                sql = node.value
                upper = sql.upper()
                full_read = (re.search(r"SELECT\s+\*\s+FROM\s+BROKERS\b", upper)
                             or re.search(r"SELECT\s+USER_ID\s+FROM\s+BROKERS\b", upper)
                             or re.search(r"SELECT\s+COUNT\s*\(\s*\*\s*\)\s+[^\n]*FROM\s+BROKERS\b", upper))
                if not full_read:
                    return
                if self.function == "get_metrics_summary" and path.name == "core.py":
                    return
                # CONSENTGATE 04/12: the one-off scan of every pre-rule broker (two grace reminders) is a deliberate whole read.
                if self.function == "_schedule_grace_notices" and path.name == "consent.py":
                    return
                if "user_id > 0" in sql or re.search(r"(?:\w+\.)?user_id\s*=\s*\?", sql):
                    return
                violations.append(path.as_posix())

        Scanner().visit(tree)
    return violations


def _tracked_python_files(root):
    try:
        result = subprocess.run(
            ["git", "ls-files", "--", "*.py"], cwd=root,
            capture_output=True, text=True, check=False,
        )
    except OSError as exc:
        pytest.fail(f"Không thể chạy git ls-files tại repo root {root}: {exc}")
    assert result.returncode == 0, (
        f"git ls-files thất bại tại repo root {root}: {result.stderr.strip()}"
    )
    return [root / relative for relative in result.stdout.splitlines()
            if relative and "tests" not in Path(relative).parts]


def test_every_repo_broker_read_has_guard_or_explicit_core_exception(tmp_path):
    root = Path(__file__).resolve().parents[1]
    files = _tracked_python_files(root)
    assert _whole_broker_read_violations(files) == []
    bad_star = tmp_path / "new_reader.py"
    bad_star.write_text('SQL = "SELECT * FROM brokers"\n', encoding="utf-8")
    assert _whole_broker_read_violations([bad_star]) == [bad_star.as_posix()]
    bad_count = tmp_path / "core.py"
    bad_count.write_text('def unrelated():\n    SQL = "SELECT COUNT(*) FROM brokers"\n', encoding="utf-8")
    assert _whole_broker_read_violations([bad_count]) == [bad_count.as_posix()]
    allowed_metrics = tmp_path / "core.py"
    allowed_metrics.write_text('def get_metrics_summary():\n    SQL = "SELECT COUNT(*) FROM brokers"\n', encoding="utf-8")
    assert _whole_broker_read_violations([allowed_metrics]) == []

    # Untracked files are outside the product scan; tracked files are not.
    git_root = tmp_path / "git-root"
    git_root.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=git_root, check=True)
    untracked = git_root / "old_copy.py"
    untracked.write_text('SQL = "SELECT * FROM brokers"\n', encoding="utf-8")
    assert _whole_broker_read_violations(_tracked_python_files(git_root)) == []
    tracked = git_root / "new_reader.py"
    tracked.write_text('SQL = "SELECT * FROM brokers"\n', encoding="utf-8")
    subprocess.run(["git", "add", "new_reader.py"], cwd=git_root, check=True)
    assert _whole_broker_read_violations(_tracked_python_files(git_root)) == [tracked.as_posix()]


def test_metrics_excludes_virtual_owner_after_core_lane(tmp_path):
    path = str(tmp_path / "metrics-xfail.db")
    try:
        core.init_db(path)
        renter.migrate(path)
        from db.brokers import get_or_create_broker
        get_or_create_broker(901, "real", "Real", path=path)
        before = core.get_metrics_summary(0, path=path)
        renter.create_request(902, "R", {"bedrooms": [1]}, "1 bedroom", now=1_000_000, path=path)
        after = core.get_metrics_summary(0, path=path)
        assert after["brokers_active"] == before["brokers_active"]
        assert after["brokers_new"] == before["brokers_new"]
    finally:
        Path(path).unlink(missing_ok=True)
