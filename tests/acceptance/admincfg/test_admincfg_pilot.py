"""ADMINCFG spec 4: the old pilot-mode switch keeps working and is the same value as the dashboard's PILOT_MODE.

Mixed on main: the old route tests (200 for the admin, 403 for others) are GREEN regression guards; every check that
touches /api/admin/settings, db.settings or the settings_audit log is RED because none of it exists.
"""
from admincfg_harness import app, world, ADMIN, OTHER, audit_rows, settings_mod

URL = "/api/admin/settings"


def _pilot_item(app):
    status, data, _ = app.call("GET", URL, uid=ADMIN)
    assert status == 200, (status, data)
    items = {i["key"]: i for g in data["groups"] for i in g["items"]}
    return items["PILOT_MODE"]


def test_the_dashboard_switch_drives_the_old_pilot_table(app):
    import db
    assert app.call("PUT", URL, uid=ADMIN, body={"key": "PILOT_MODE", "value": True})[0] == 200
    status, data, _ = app.call("PUT", URL, uid=ADMIN, body={"key": "PILOT_MODE", "value": False})
    assert status == 200, data
    assert db.gate.pilot_mode_status(app.world.path)["enabled"] is False
    status, profile, _ = app.call("GET", "/api/profile", uid=ADMIN)
    assert status == 200 and profile["pilot_mode_enabled"] is False
    assert [r[2] for r in audit_rows(app.world.path) if r[0] == "PILOT_MODE"] == ["true", "false"]


def test_a_non_admin_cannot_flip_pilot_through_the_new_route_either(app):
    import db
    status, data, _ = app.call("PUT", URL, uid=OTHER, body={"key": "PILOT_MODE", "value": True})
    assert status == 403, (status, data)
    assert db.gate.pilot_mode_status(app.world.path)["enabled"] is False
