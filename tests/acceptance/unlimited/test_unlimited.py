"""UNLIMITED (owner decision 04/11): the owner's two test accounts (config.UNLIMITED_TELEGRAM_IDS = ADMIN_TELEGRAM_ID
+ env UNLIMITED_TELEGRAM_IDS) pass every quota, Premium quotas included; every other account is limited exactly as
before. One function db.gate.is_unlimited(telegram_id) decides, reading config at call time.
Spec: .coord/clientbot/unlimited-spec.md."""
import importlib
import sys

import pytest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "clientbot"))
from cb_harness import FULL_VI, Env, prod  # noqa: E402

ME = 9119079238          # owner's test account
OTHER = 5550001          # an ordinary renter / broker
NOW = 1_800_000_000


@pytest.fixture
def path(tmp_path, monkeypatch):
    core, renter = prod("db.core"), prod("db.renter")
    p = str(tmp_path / "unl.db")
    core.init_db(p)
    renter.migrate(p)
    cfg = prod("core.config")
    monkeypatch.setattr(cfg, "DB_PATH", p)
    monkeypatch.setattr(cfg, "UNLIMITED_TELEGRAM_IDS", frozenset({ME}), raising=False)
    return p


def gate():
    return prod("db.gate")


def make(uid, path, now=NOW, close=False):
    renter = prod("db.renter")
    rid = renter.create_request(uid, "", {"bedrooms": [2], "areas": ["Sơn Trà"], "excluded_areas": []},
                                "2PN Sơn Trà", now=now, path=path)
    if close:
        renter.close_request(rid, path=path)
    return rid


# ---- who -----------------------------------------------------------------------------------------------------------

def test_is_unlimited_reads_the_configured_list(path):
    assert gate().is_unlimited(ME) is True
    assert gate().is_unlimited(OTHER) is False
    assert gate().is_unlimited(None) is False


def test_config_list_is_admin_plus_env(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "111")
    monkeypatch.setenv("UNLIMITED_TELEGRAM_IDS", " 222,333 ,")
    cfg = importlib.reload(prod("core.config"))
    try:
        assert set(cfg.UNLIMITED_TELEGRAM_IDS) == {111, 222, 333}
    finally:
        monkeypatch.undo()
        importlib.reload(prod("core.config"))


def test_no_admin_means_no_zero_in_the_list(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "0")
    monkeypatch.setenv("UNLIMITED_TELEGRAM_IDS", "")
    cfg = importlib.reload(prod("core.config"))
    try:
        assert 0 not in set(cfg.UNLIMITED_TELEGRAM_IDS)
    finally:
        monkeypatch.undo()
        importlib.reload(prod("core.config"))


# ---- 1. three requests in seven days -------------------------------------------------------------------------------

def test_fourth_request_in_seven_days(path):
    rules = prod("renter.renter_rules")
    for uid in (ME, OTHER):
        for i in range(3):
            make(uid, path, now=NOW - 3600 * (i + 1), close=True)
    assert rules.start_gate(ME, NOW) == "ok"
    assert rules.start_gate(OTHER, NOW) == "limit_7d"
    assert make(ME, path)
    with pytest.raises(ValueError, match="renter_request_limit_7_days"):
        make(OTHER, path)


# ---- 3. one open request at a time ---------------------------------------------------------------------------------

def test_two_open_requests_at_once(path):
    rules = prod("renter.renter_rules")
    make(ME, path)
    make(OTHER, path)
    assert rules.start_gate(ME, NOW) == "ok"
    assert rules.start_gate(OTHER, NOW) == "already_open"
    second = make(ME, path, now=NOW + 60)
    assert prod("db.renter").get_request(second, path)["status"] == "open"
    with pytest.raises(ValueError, match="renter_already_has_open_request"):
        make(OTHER, path, now=NOW + 60)


def test_ordinary_renter_still_blocked_by_the_database(path):
    """The rule for everyone else stays enforced by the database, not only by the bot."""
    import sqlite3
    make(OTHER, path)
    conn = sqlite3.connect(path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO renter_requests(id,renter_telegram_id,name,parsed_fields,original_text,status,"
                         "language,created_at,expires_at) VALUES ('rr:x',?,'','{}','','open','vi',?,?)",
                         (OTHER, NOW, NOW + 86400))
    finally:
        conn.close()


# ---- 2. three edits ------------------------------------------------------------------------------------------------

def test_edits_never_run_out(path, monkeypatch):
    rules = prod("renter.renter_rules")
    monkeypatch.setattr(rules, "_match_state", lambda row, *a, **k: (3, 0, 0))
    base = {"status": "open", "expires_at": NOW + 86400}
    mine = rules.edit_status({**base, "renter_telegram_id": ME}, NOW)
    theirs = rules.edit_status({**base, "renter_telegram_id": OTHER}, NOW)
    assert mine["editable"] is True and mine["reason"] is None
    assert mine["edits_left"] != 0
    assert theirs["editable"] is False and theirs["reason"] == "limit"


def test_edit_limit_text_says_unlimited(path, monkeypatch):
    """The edit screen must not tell the owner 'N edits left'."""
    rules, text = prod("renter.renter_rules"), prod("renter.renter_text")
    monkeypatch.setattr(rules, "_match_state", lambda row, *a, **k: (2, 0, 0))
    mine = rules.edit_status({"status": "open", "expires_at": NOW + 86400, "renter_telegram_id": ME}, NOW)
    assert mine.get("unlimited") is True, "edit_status must say the account is unlimited so screens drop the count"
    for lang in ("vi", "en"):
        assert text.get("edit_unlimited", lang).strip(), f"missing edit_unlimited text in {lang}"


# ---- 5. tier --------------------------------------------------------------------------------------------------------

def test_tier_is_premium_without_paying(path):
    brokers = prod("db.brokers")
    for uid in (ME, OTHER):
        brokers.get_or_create_broker(uid, path=path)
    assert gate().effective_tier(ME, path=path) == "premium"
    assert gate().effective_tier(OTHER, path=path) == "free"
    assert gate().tier_allows(ME, "premium", path=path)
    assert gate().personal_trial_refusal(ME, path=path) is None or \
        gate().personal_trial_refusal(ME, path=path)["kind"] != "trial_used", "the owner is never told the trial is used up"


# ---- 6. plan quotas, Premium included -------------------------------------------------------------------------------

def test_hourly_listing_limit_above_premium(path, monkeypatch):
    lr, db = prod("db.listing_rules"), prod("db")
    brokers = prod("db.brokers")
    for uid in (ME, OTHER):
        brokers.get_or_create_broker(uid, path=path)
    monkeypatch.setattr(db, "count_recent_listings", lambda *a, **k: 10_000)
    assert lr.listing_create_gate(ME, source="text") is None
    refused = lr.listing_create_gate(OTHER, source="text")
    assert refused and refused["kind"] == "rate_limited"


def test_broadcast_limits(path, monkeypatch):
    match = prod("db.match")
    monkeypatch.setattr(match, "count_broker_listings", lambda *a, **k: 100)
    monkeypatch.setattr(match, "open_request_for_client", lambda *a, **k: None)
    monkeypatch.setattr(match, "broadcast_stats",
                        lambda *a, **k: {"last_24h": 99, "last_7d": 99, "last_at": match._now()})
    ok, reason, _ = match.can_broadcast(ME, {"urgency": "normal"}, path=path)
    assert ok, f"the owner was refused a broadcast: {reason}"
    ok, reason, _ = match.can_broadcast(OTHER, {"urgency": "normal"}, path=path)
    assert not ok and reason == "daily_limit"


def test_broadcast_qualification_skipped(path, monkeypatch):
    match = prod("db.match")
    monkeypatch.setattr(match, "count_broker_listings", lambda *a, **k: 0)
    monkeypatch.setattr(match, "open_request_for_client", lambda *a, **k: None)
    monkeypatch.setattr(match, "broadcast_stats", lambda *a, **k: {"last_24h": 0, "last_7d": 0, "last_at": None})
    assert match.can_broadcast(ME, {"urgency": "normal"}, path=path)[0]
    # XBROKER2 (17/11): the ">= 10 listings" qualification gate is gone for everyone, so the
    # unlimited exemption no longer differs from a normal broker on it.
    assert match.can_broadcast(OTHER, {"urgency": "normal"}, path=path)[:2] == (True, None)


# ---- bot: the same rules through the renter bot ---------------------------------------------------------------------

@pytest.fixture
def env(monkeypatch, tmp_path):
    e = Env(monkeypatch, str(tmp_path / "unlbot.db"))
    monkeypatch.setattr(prod("core.config"), "UNLIMITED_TELEGRAM_IDS", frozenset({ME}), raising=False)
    return e


def test_bot_owner_opens_a_second_request_by_typing(env):
    first = env.post(ME, FULL_VI)
    second = env.post(ME, FULL_VI.replace("15", "18"))
    assert first != second
    assert [r["status"] for r in env.reqs(ME)] == ["open", "open"]


def test_bot_owner_fourth_request_in_a_week(env):
    for i in range(4):
        env.post(ME, FULL_VI.replace("15", str(11 + i)))
    assert len(env.reqs(ME)) == 4


def test_bot_ordinary_renter_unchanged(env):
    env.post(OTHER, FULL_VI)
    env.say(OTHER, FULL_VI.replace("15", "18"))
    assert len(env.reqs(OTHER)) == 1, "an ordinary renter still has one open request"


def test_bot_my_lists_every_open_request(env):
    env.post(ME, FULL_VI)
    env.post(ME, FULL_VI.replace("15", "18"))
    out = env.cmd(ME, "my")
    blob = repr([(e.get("text"), e.get("reply_markup")) if isinstance(e, dict) else e for e in out])
    for row in env.reqs(ME):
        code = row["id"].split(":")[-1]
        assert code in blob or ("18" in blob and "15" in blob), f"/my does not show request {row['id']}"



# ---- migrate stays read-only once every row is marked (real trial 05/11: renter_tick "database is locked") ----------

def test_migrate_takes_no_write_lock_once_marked(path, monkeypatch):
    """migrate() runs on every renter tick and through _ensure in all three processes; once the owner's rows are
    marked it must not write, or it fails whenever another process holds the write lock."""
    import sqlite3
    renter = prod("db.renter")
    make(ME, path)
    renter.migrate(path)

    def quick(p=None):
        conn = sqlite3.connect(p or path, timeout=0.2)
        conn.row_factory = sqlite3.Row
        return conn
    monkeypatch.setattr(renter, "connect", quick)
    holder = sqlite3.connect(path)
    holder.execute("BEGIN IMMEDIATE")
    try:
        renter.migrate(path)
    finally:
        holder.rollback()
        holder.close()
