"""CONSENTGATE group 3: mini app API (spec section 4), through the real HTTP server and the real _auth.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

"An ordinary broker API" = GET /api/listings (an existing broker route that answers 200 today).
The flag-off tests also read db.consent.state() == "off", so they are red until db.consent exists and then guard
that nothing changes while the flag is off (spec 10, last line).
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    ADMIN, BROKER_TOKEN, HOUR, L, NEWB, T, app, consent, count, flag_off, flag_on, need_fn, new_broker, old_broker,
    prod, rule_on, rw, state, versions,
)

ORDINARY = ("GET", "/api/listings")
OLD_KEYS = {"version", "accepted", "last_version", "accepted_at", "numbers", "articles", "fee_overdue"}
NEW_KEYS = {"tos_version", "tos_accepted", "privacy_version", "privacy_accepted", "consent_state", "grace_until",
            "consent_accepted_at"}


def call(app, method, path, uid, body=None):
    return app.call(method, path, uid=uid, token=BROKER_TOKEN, body=body)


def good_body():
    tos, privacy = versions()
    return {"tos_version": tos, "privacy_version": privacy, "checks": {"tos": True, "privacy": True}}


def consent_rows(rw, uid):
    return count(rw, "broker_consent", "broker_id=?", uid)


# ---- GET /api/terms, GET /api/legal ------------------------------------------------------------------------------

def test_get_terms_keeps_the_old_keys_and_adds_the_consent_keys(rw, app):
    new_broker(rw)
    code, data = call(app, "GET", "/api/terms", NEWB)
    assert code == 200
    assert OLD_KEYS <= set(data), OLD_KEYS - set(data)
    assert NEW_KEYS <= set(data), NEW_KEYS - set(data)
    tos, privacy = versions()
    assert (data["tos_version"], data["privacy_version"]) == (tos, privacy)
    assert data["tos_accepted"] is False and data["privacy_accepted"] is False
    assert data["consent_state"] == "required"
    assert data["version"] == prod("db.broker_terms").CURRENT_VERSION


def test_get_terms_of_a_broker_in_grace_gives_the_deadline(rw, app):
    since = old_broker(rw, L)
    code, data = call(app, "GET", "/api/terms", L)
    assert code == 200 and data["consent_state"] == "grace"
    assert abs(float(data["grace_until"]) - (since + 7 * 86400)) < 2


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_get_legal_returns_the_document(rw, app, lang):
    new_broker(rw)
    code, data = call(app, "GET", f"/api/legal?doc=tos&lang={lang}", NEWB)
    assert code == 200
    assert data == prod("account.legal_docs").doc("tos", lang)
    code, data = call(app, "GET", "/api/legal?doc=privacy&lang=fr", NEWB)
    assert code == 200 and data == prod("account.legal_docs").doc("privacy", "vi")


# ---- POST /api/terms/accept --------------------------------------------------------------------------------------

@pytest.mark.parametrize("checks", [None, {"tos": True}, {"privacy": True}, {"tos": True, "privacy": False},
                                    {"tos": False, "privacy": True}])
def test_accept_without_both_boxes_is_refused_and_writes_nothing(rw, app, checks):
    new_broker(rw)
    body = good_body()
    if checks is None:
        body.pop("checks")
    else:
        body["checks"] = checks
    code, data = call(app, "POST", "/api/terms/accept", NEWB, body)
    assert (code, data.get("error")) == (400, "checks_required")
    assert consent_rows(rw, NEWB) == 0
    assert count(rw, "broker_terms_acceptance", "broker_id=?", NEWB) == 0
    assert state(NEWB) == "required"


@pytest.mark.parametrize("field", ["tos_version", "privacy_version"])
def test_accept_with_an_old_version_is_409(rw, app, field):
    new_broker(rw)
    body = dict(good_body(), **{field: "2026-11-01"})
    code, data = call(app, "POST", "/api/terms/accept", NEWB, body)
    assert (code, data.get("error")) == (409, "stale_version")
    assert consent_rows(rw, NEWB) == 0


def test_accept_with_both_boxes_and_versions_is_ok_once(rw, app):
    new_broker(rw)
    code, data = call(app, "POST", "/api/terms/accept", NEWB, good_body())
    assert code == 200 and data.get("ok") is True and data.get("consent_state") == "ok"
    assert consent_rows(rw, NEWB) == 2
    code, data = call(app, "POST", "/api/terms/accept", NEWB, good_body())
    assert code == 200 and data.get("consent_state") == "ok"
    assert consent_rows(rw, NEWB) == 2
    assert count(rw, "broker_terms_acceptance", "broker_id=?", NEWB) == 1
    assert state(NEWB) == "ok"


def test_flag_on_the_old_body_is_refused(rw, app):
    new_broker(rw)
    old = {"version": prod("db.broker_terms").CURRENT_VERSION}
    code, data = call(app, "POST", "/api/terms/accept", NEWB, old)
    assert (code, data.get("error")) == (400, "checks_required")
    assert count(rw, "broker_terms_acceptance", "broker_id=?", NEWB) == 0


def test_flag_off_the_old_body_keeps_todays_behaviour(rw, app):
    rw.named_broker(L)
    flag_off(rw)
    assert state(L) == "off"
    bt = prod("db.broker_terms")
    code, data = call(app, "POST", "/api/terms/accept", L, {"version": bt.CURRENT_VERSION})
    assert code == 200 and data.get("ok") is True
    assert bt.has_accepted(L) is True
    assert consent_rows(rw, L) == 0


def test_flag_off_the_new_body_is_accepted_and_recorded(rw, app):
    """For trying the screen on staging before the flag is on."""
    rw.named_broker(L)
    flag_off(rw)
    code, data = call(app, "POST", "/api/terms/accept", L, good_body())
    assert code == 200 and data.get("ok") is True
    assert consent_rows(rw, L) == 2
    assert prod("db.broker_terms").has_accepted(L) is True
    assert state(L) == "off"


# ---- the shared stop in server.py --------------------------------------------------------------------------------

def test_a_broker_who_must_agree_gets_403_on_an_ordinary_api(rw, app):
    new_broker(rw)
    code, data = call(app, *ORDINARY, NEWB)
    assert (code, data.get("error")) == (403, "consent_required")


def test_the_four_allowed_routes_are_not_stopped(rw, app):
    new_broker(rw)
    for method, path in (("GET", "/api/terms"), ("GET", "/api/legal?doc=tos&lang=vi"), ("GET", "/api/profile")):
        code, data = call(app, method, path, NEWB)
        assert data.get("error") != "consent_required" and code != 403, (path, code, data)
    code, data = call(app, "POST", "/api/terms/accept", NEWB, good_body())
    assert code == 200, data
    code, data = call(app, *ORDINARY, NEWB)
    assert code == 200, "after agreeing the ordinary API opens again"


def test_grace_is_not_stopped(rw, app):
    old_broker(rw, L)
    assert state(L) == "grace"
    code, data = call(app, *ORDINARY, L)
    assert code == 200, data


def test_the_admin_is_not_stopped(rw, app):
    rule_on(rw)
    rw.clock.advance(HOUR)
    rw.named_broker(ADMIN, name="Admin")
    code, data = call(app, *ORDINARY, ADMIN)
    assert code == 200, data


def test_flag_off_changes_nothing(rw, app):
    rw.named_broker(T)
    flag_off(rw)
    assert state(T) == "off"
    code, data = call(app, *ORDINARY, T)
    assert code == 200, data
    code, data = call(app, "GET", "/api/terms", T)
    assert code == 200 and data.get("consent_state") == "off"
