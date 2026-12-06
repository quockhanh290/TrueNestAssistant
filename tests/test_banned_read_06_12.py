"""06/12: a banned broker is refused on GET too; muted, admin, owner and normal accounts are not."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HERE, "acceptance", "sec1"), os.path.join(HERE, "acceptance", "rawdesc")):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import ADMIN, BROKER, KEVIN, app, ban, sec, world  # noqa: E402,F401


def test_banned_get_is_403(app):
    ban(app, BROKER, banned=True)
    status, data = app.call("GET", "/api/listings", BROKER)
    assert status == 403 and data.get("error") == "account_blocked", (status, data)


def test_banned_post_is_403(app):
    ban(app, BROKER, banned=True)
    status, data = app.call("POST", "/api/clients", BROKER, {"name": "x"})
    assert status == 403 and data.get("error") == "account_blocked", (status, data)


def test_banned_profile_still_readable(app):
    ban(app, BROKER, banned=True)
    status, data = app.call("GET", "/api/profile", BROKER)
    assert status != 403 or data.get("error") != "account_blocked", (status, data)


def test_muted_get_is_200(app):
    ban(app, BROKER, muted_for=3600)
    status, data = app.call("GET", "/api/listings", BROKER)
    assert status == 200, (status, data)


def test_admin_banned_get_is_200(app):
    ban(app, ADMIN, banned=True)
    status, data = app.call("GET", "/api/listings", ADMIN)
    assert status == 200, (status, data)


def test_unlimited_banned_get_is_200(app):
    ban(app, KEVIN, banned=True)
    status, data = app.call("GET", "/api/listings", KEVIN)
    assert status == 200, (status, data)


def test_normal_get_is_200(app):
    status, data = app.call("GET", "/api/listings", BROKER)
    assert status == 200, (status, data)
