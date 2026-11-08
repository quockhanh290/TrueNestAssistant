"""ADMINCFG spec 3: GET/PUT /api/admin/settings through the real server, the real initData check, the real routes.

Red on main: the two routes do not exist (a signed request gets 404, not 403/200/400).
"""
import json

import pytest

from admincfg_harness import app, world, ADMIN, BROKER_TOKEN, GROUPS, OTHER, audit_rows, settings_rows

URL = "/api/admin/settings"


def _items(data):
    return {item["key"]: item for group in data["groups"] for item in group["items"]}


def test_both_routes_are_declared_authenticated_broker_routes():
    import webapp.server as server
    routes = {(r.method, r.pattern): r for r in server.ROUTES}
    for key in (("GET", URL), ("PUT", URL)):
        assert key in routes, key
        assert routes[key].public is False and routes[key].role == "broker"


def test_no_initdata_is_401_on_both(app):
    assert app.call("GET", URL)[0] == 401
    assert app.call("PUT", URL, body={"key": "BROADCAST_DAILY_LIMIT", "value": 9})[0] == 401


def test_a_signed_in_broker_who_is_not_the_admin_gets_403_and_learns_nothing(app):
    status, data, raw = app.call("GET", URL, uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin", (status, data)
    assert "BROADCAST_DAILY_LIMIT" not in raw and "groups" not in data
    status, data, _ = app.call("PUT", URL, uid=OTHER, body={"key": "BROADCAST_DAILY_LIMIT", "value": 9})
    assert status == 403 and data.get("error") == "not_admin", (status, data)
    assert settings_rows(app.world.path) == {} and audit_rows(app.world.path) == []


def test_demo_mode_never_opens_the_admin_settings(app, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "DEV_MODE", True)
    status, _, raw = app.call("GET", f"{URL}?demo=1&broker_id={ADMIN}")
    assert status in (401, 403), (status, raw[:200])
    status, _, _ = app.call("PUT", f"{URL}?demo=1&broker_id={ADMIN}",
                            body={"key": "BROADCAST_DAILY_LIMIT", "value": 9})
    assert status in (401, 403)
    assert settings_rows(app.world.path) == {}


def test_the_admin_gets_four_groups_with_values_and_sources(app):
    status, data, _ = app.call("GET", URL, uid=ADMIN)
    assert status == 200, data
    assert {g["id"] for g in data["groups"]} == GROUPS
    items = _items(data)
    daily = items["BROADCAST_DAILY_LIMIT"]
    assert daily["value"] == 3 and daily["default"] == 3 and daily["source"] == "code"
    assert daily["type"] == "int" and daily["min"] == 0 and daily["max"] == 100
    assert items["TRUENEST_FEE_RATE"]["money"] is True and items["BROADCAST_DAILY_LIMIT"]["money"] is False
    assert items["TRANSLATION_ENABLED"]["value"] is True
    assert items["TRUENEST_FEE_ENABLED"]["type"] == "bool" and items["TRUENEST_FEE_RATE"]["type"] == "float"
    assert items["TRUENEST_FEE_RATE"]["value"] == 0.30 and "PLATFORM_FEE_RATE" not in items
    assert isinstance(data.get("audit"), list)


def test_secrets_never_leave_the_server(app, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-ADMINCFG-SECRET")
    monkeypatch.setenv("RENTER_BOT_TOKEN", "333333:RENTER_SECRET")
    status, data, raw = app.call("GET", URL, uid=ADMIN)
    assert status == 200, data
    for needle in ("sk-ant-ADMINCFG-SECRET", "RENTER_SECRET", BROKER_TOKEN, app.world.path,
                   "ANTHROPIC_API_KEY", "TELEGRAM_BOT_TOKEN", "ADMIN_TELEGRAM_ID", "BOT_DB_PATH"):
        assert needle not in raw and needle.replace("\\", "\\\\") not in raw, needle


@pytest.mark.parametrize("key", ["ANTHROPIC_API_KEY", "TELEGRAM_BOT_TOKEN", "ADMIN_TELEGRAM_ID", "WEBAPP_DEV",
                                 "PLATFORM_FEE_RATE"])
def test_a_secret_key_cannot_be_written(app, key):
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": key, "value": "1"})
    assert status == 400 and data.get("error") == "not_editable", (status, data)
    assert settings_rows(app.world.path) == {} and audit_rows(app.world.path) == []


@pytest.mark.parametrize("body,code", [
    ({"key": "BROADCAST_DAILY_LIMIT", "value": "abc"}, "bad_type"),
    ({"key": "BROADCAST_DAILY_LIMIT", "value": -1}, "out_of_range"),
    ({"key": "TRANSLATION_ENABLED", "value": "true"}, "bad_type"),
    ({"key": "TRUENEST_FEE_RATE", "value": 0.9}, "out_of_range"),
    ({"key": "NOPE", "value": 1}, "unknown_key"),
    ({"value": 1}, "bad_request"),
])
def test_wrong_values_are_400_with_a_vietnamese_reason_and_change_nothing(app, body, code):
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body=body)
    assert status == 400 and data.get("error") == code, (status, data)
    assert data.get("error_vi", "").strip()
    assert settings_rows(app.world.path) == {} and audit_rows(app.world.path) == []


def test_a_good_put_is_saved_logged_and_shown_on_the_next_get(app):
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": "BROADCAST_DAILY_LIMIT", "value": 5})
    assert status == 200, data
    assert data["old"] == 3 and data["new"] == 5 and data["changed"] is True
    status, data, _ = app.call("GET", URL, uid=ADMIN)
    item = _items(data)["BROADCAST_DAILY_LIMIT"]
    assert item["value"] == 5 and item["source"] == "db"
    first = data["audit"][0]
    assert (first["key"], first["old_value"], first["new_value"], first["actor_id"], first["source"]) == \
        ("BROADCAST_DAILY_LIMIT", 3, 5, ADMIN, "webapp")
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": "BROADCAST_DAILY_LIMIT", "reset": True})
    assert status == 200, data
    assert _items(app.call("GET", URL, uid=ADMIN)[1])["BROADCAST_DAILY_LIMIT"]["value"] == 3
    assert json.loads(json.dumps([r[2] for r in audit_rows(app.world.path)])) == ["5", None]
