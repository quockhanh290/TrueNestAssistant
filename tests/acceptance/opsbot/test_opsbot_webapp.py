"""OPSBOT spec 3.2: initData signed by the ops bot opens ONLY the admin routes, ONLY for ADMIN_TELEGRAM_ID.

RED on main (reason): webapp/server.py only checks the broker-bot token, so an ops-signed admin gets 401.
GREEN on main (must stay green): every other route, every other user, expired data, no ops token -> 401.
"""
import time

import pytest

from opsbot_harness import ADMIN, BROKER_TOKEN, OPS_TOKEN, OTHER, sign_init_data, web  # noqa: F401


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/api/admin/settings", None),
    ("GET", "/api/admin/reviews", None),
    ("GET", "/api/admin/reports", None),
])
def test_ops_signed_admin_can_read_the_admin_routes(web, method, path, body):
    status, data = web.call(method, path, token=OPS_TOKEN, uid=ADMIN, body=body)
    assert status == 200, (status, data)


def test_ops_signed_admin_can_change_a_setting_and_it_is_audited_once(web):
    import sqlite3
    from contextlib import closing
    status, data = web.call("PUT", "/api/admin/settings", token=OPS_TOKEN, uid=ADMIN,
                            body={"key": "PILOT_MODE", "value": True})
    assert status == 200, (status, data)
    with closing(sqlite3.connect(web.path)) as conn:
        rows = conn.execute("SELECT key, actor_id FROM settings_audit").fetchall()
    assert rows == [("PILOT_MODE", ADMIN)]


def test_ops_signed_admin_can_read_the_profile_flag(web):
    status, data = web.call("GET", "/api/profile", token=OPS_TOKEN, uid=ADMIN)
    assert status == 200, (status, data)
    assert data["is_admin"] is True


def test_ops_signed_admin_does_not_count_as_broker_bot_use(web):
    """spec 3.2: opening Quản trị from the ops bot is not a pilot 'bot use' marker."""
    import db
    calls = []
    original = db.gate.note_bot_use
    db.gate.note_bot_use = lambda uid, *a, **k: calls.append(uid)
    try:
        status, _ = web.call("GET", "/api/admin/settings", token=OPS_TOKEN, uid=ADMIN)
    finally:
        db.gate.note_bot_use = original
    assert status == 200
    assert calls == []


# ---------------------------------------------------------------- must stay closed (green on main)

@pytest.mark.parametrize("method,path,body", [
    ("GET", "/api/listings", None),
    ("GET", "/api/clients", None),
    ("PUT", "/api/profile", {"fields": {"phone": "0900000000"}}),
    ("GET", "/api/today", None),
    ("GET", "/api/deals", None),
])
def test_ops_signed_admin_is_refused_on_broker_routes(web, method, path, body):
    status, _ = web.call(method, path, token=OPS_TOKEN, uid=ADMIN, body=body)
    assert status == 401


@pytest.mark.parametrize("path", ["/api/admin/settings", "/api/profile"])
def test_ops_signed_stranger_is_refused_with_401(web, path):
    status, _ = web.call("GET", path, token=OPS_TOKEN, uid=OTHER)
    assert status == 401


def test_expired_ops_init_data_is_refused(web):
    init = sign_init_data(OPS_TOKEN, ADMIN, auth_date=time.time() - 3 * 86400)
    status, _ = web.call("GET", "/api/admin/settings", init=init)
    assert status == 401


def test_without_an_ops_token_on_the_server_ops_signed_data_is_refused(web, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "OPS_BOT_TOKEN", "", raising=False)
    status, _ = web.call("GET", "/api/admin/settings", token=OPS_TOKEN, uid=ADMIN)
    assert status == 401


def test_data_signed_by_an_unknown_bot_is_refused(web):
    status, _ = web.call("GET", "/api/admin/settings", token="333333:SOME_OTHER_BOT_TOKEN_cccccccccccc", uid=ADMIN)
    assert status == 401


def test_broker_signed_admin_still_works(web):
    status, data = web.call("GET", "/api/admin/settings", token=BROKER_TOKEN, uid=ADMIN)
    assert status == 200, data
    status, _ = web.call("GET", "/api/admin/settings", token=BROKER_TOKEN, uid=OTHER)
    assert status == 403
