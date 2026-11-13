"""Owner-only, side-effect-free test-tier controls keep bot and web in parity."""
import asyncio
import os
import time

from core import config
import db
import db.brokers as brokers
from account import feat_premium
from parity_helpers import bot_call, snapshot, web_call


ADMIN = 900001
OTHER = 900002


def setup_function():
    db.init_db()
    db.get_or_create_broker(ADMIN, "owner", "Owner")
    db.get_or_create_broker(OTHER, "other", "Other")
    db.update_broker(ADMIN, tier="free", tier_expires_at=None)
    db.update_broker(OTHER, tier="free", tier_expires_at=None)


def test_owner_switches_free_pro_max_free_without_premium_request(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    for tier, expected in (("pro", "premium"), ("max", "premium"),
                           ("premium", "premium"), ("free", "free")):
        before = time.time()
        result = brokers.set_test_tier(ADMIN, tier)
        assert result["kind"] == "ok"
        assert result["tier"] == expected
        if expected == "free":
            assert result["expires_at"] is None
        else:
            assert before + 365 * 86400 <= result["expires_at"] <= time.time() + 365 * 86400
        assert db.get_broker(ADMIN)["tier"] == expected
    with db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM premium_requests").fetchone()[0] == 0


def test_non_admin_is_refused_and_other_broker_is_untouched(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    before = db.get_broker(OTHER)
    result = brokers.set_test_tier(OTHER, "premium")
    assert result == {"kind": "not_admin", "text_vi": brokers.TEST_TIER_REFUSALS["not_admin"]}
    assert db.get_broker(OTHER)["tier"] == before["tier"]
    assert db.get_broker(ADMIN)["tier"] == "free"


def test_bot_and_web_have_same_success_and_refusal(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setattr(brokers, "_now", lambda: 1_800_000_000.0)
    chooser = asyncio.run(bot_call(feat_premium.cmd_test_tier, ADMIN))
    assert "Chọn gói muốn thử" in chooser[-1]["text"]
    outbox = asyncio.run(bot_call(feat_premium.test_tier_cb, ADMIN, callback="testtier:premium"))
    assert "Đã chuyển sang gói Premium (test)" in outbox[-1]["text"]
    bot_rows = snapshot(["brokers"])
    db.update_broker(ADMIN, tier="free", tier_expires_at=None)
    status, body = web_call("PUT", "/api/admin/test-tier", {"tier": "premium"}, ADMIN)
    assert (status, body["kind"], body["tier"]) == (200, "ok", "premium")
    assert snapshot(["brokers"]) == bot_rows
    bot_denied = asyncio.run(bot_call(feat_premium.test_tier_cb, OTHER, callback="testtier:premium"))
    status, web_denied = web_call("PUT", "/api/admin/test-tier", {"tier": "premium"}, OTHER)
    assert status == 403
    assert bot_denied[-1]["text"] == web_denied["error_vi"]


def test_bad_tier_is_refused(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    result = brokers.set_test_tier(ADMIN, "enterprise")
    assert result == {"kind": "bad_tier", "text_vi": brokers.TEST_TIER_REFUSALS["bad_tier"]}


def test_profile_marks_only_admin(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    assert web_call("GET", "/api/profile", None, ADMIN)[1]["is_admin"] is True
    assert web_call("GET", "/api/profile", None, OTHER)[1]["is_admin"] is False


def test_start_script_and_ignore_admin_id_file():
    root = os.path.dirname(os.path.dirname(__file__))
    script = open(os.path.join(root, "start-all.ps1"), encoding="utf-8").read()
    ignored = open(os.path.join(root, ".gitignore"), encoding="utf-8").read()
    assert "admin_id.txt" in script and "ADMIN_TELEGRAM_ID" in script
    assert "admin_id.txt" in ignored


def test_miniapp_uses_the_admin_profile_flag_and_shared_api_call():
    # ADMINCFG 07/11: Settings keeps one "Quan tri" row (admin only, from /api/profile is_admin);
    # the test-tier switch lives on the admin money page and still goes through the shared API call.
    root = os.path.dirname(os.path.dirname(__file__))
    lists = open(os.path.join(root, "webapp", "static", "v2", "pages-lists.js"), encoding="utf-8").read()
    more = open(os.path.join(root, "webapp", "static", "v2", "pages-more.js"), encoding="utf-8").read()
    admin = open(os.path.join(root, "webapp", "static", "v2", "pages-admin.js"), encoding="utf-8").read()
    api = open(os.path.join(root, "webapp", "static", "v2", "api2.js"), encoding="utf-8").read()
    assert "p.is_admin" in more and "Quản trị" in more
    assert "data-test-tier" not in more and "Gói test" not in more   # the old Settings block is gone
    assert "data-test-tier" not in lists
    assert "Gói test" in admin and "API.setTestTier" in admin and "PF.haptic.success()" in admin
    assert "/api/admin/test-tier" in api
