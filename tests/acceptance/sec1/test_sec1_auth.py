"""SEC1 sections 3 and 4: broker gate on mini-app writes, initData auth_date in the future.

Spec: tests/acceptance/sec1/spec.md sections 3-4.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
"""
import time

import pytest

from sec1_harness import (ADMIN, BROKER, PARSED_FULL, KEVIN, STRANGER, BOT_TOKEN, app, ban, count, sec, sign,  # noqa: F401
                          world)

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
       b"\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
POST_TEXT = "Cho thuê căn hộ 2PN Sơn Trà, full nội thất, giá 12 triệu/tháng, tầng 12, 75m2"


@pytest.fixture
def spies(app, monkeypatch):
    """Record the AI parser and the photo store; neither may run for a refused caller."""
    from ai import listing_ai
    orig = listing_ai.read_listing
    ai_calls = []

    def read_listing(text, *a, **k):
        ai_calls.append(text)
        return orig(text, *a, **k)
    monkeypatch.setattr(listing_ai, "read_listing", read_listing)
    stored = []

    def store(raw, ctype, *a, **k):
        stored.append(len(raw))
        return ("/media/sec1-test.png", "0" * 16, "0" * 16)
    monkeypatch.setattr(app.server.photos, "store_photo_bytes", store)
    app.ai_calls, app.stored = ai_calls, stored
    return app


def refused(status, data, code):
    assert status == 403, (status, data)
    assert data.get("error") == code, data
    assert str(data.get("error_vi") or "").strip(), "the refusal must carry a Vietnamese sentence for the UI"


def listing_count(w, uid):
    return count(w, "SELECT COUNT(*) FROM tg_listings WHERE broker_id=?", uid)


def client_count(w, uid):
    return count(w, "SELECT COUNT(*) FROM clients WHERE broker_id=?", uid)


# ---- 3.1 not registered ------------------------------------------------------------------------------------
def test_stranger_cannot_call_the_ai_parser(spies):
    status, data = spies.call("POST", "/api/listings/parse", STRANGER, {"text": POST_TEXT})
    refused(status, data, "not_registered")
    assert spies.ai_calls == [], "no AI call for a Telegram user who never registered"


def test_stranger_cannot_create_a_listing(spies):
    status, data = spies.call("POST", "/api/listings", STRANGER,
                              {"fields": dict(PARSED_FULL, photo_add_urls=["https://example.invalid/sec1-a.jpg"])})
    refused(status, data, "not_registered")
    assert listing_count(spies, STRANGER) == 0


def test_stranger_cannot_create_a_client(spies):
    status, data = spies.call("POST", "/api/clients", STRANGER, {"name": "Khach la", "phone": "0905111222"})
    refused(status, data, "not_registered")
    assert client_count(spies, STRANGER) == 0


def test_stranger_cannot_upload_a_photo(spies):
    status, data = spies.call("POST", "/api/photos", STRANGER, raw=PNG, ctype="image/png")
    refused(status, data, "not_registered")
    assert spies.stored == [], "the photo bytes must not be stored"


def test_after_start_in_the_bot_the_same_user_can_write(spies):
    """Registration path: /start creates the brokers row (db.get_or_create_broker); the mini app then works."""
    spies.db.get_or_create_broker(STRANGER, username="newbie", display_name="Newbie", path=spies.path)
    status, data = spies.call("POST", "/api/listings/parse", STRANGER, {"text": POST_TEXT})
    assert status == 200, data
    assert spies.ai_calls, "a registered broker reaches the parser"


@pytest.mark.parametrize("uid", [ADMIN, KEVIN], ids=["admin", "kevin"])
def test_owner_accounts_are_not_refused_even_without_a_brokers_row(spies, uid):
    assert spies.db.get_broker(uid) is None, "harness: no brokers row for the owner account"
    status, data = spies.call("POST", "/api/listings/parse", uid, {"text": POST_TEXT})
    assert status == 200, data


# ---- 3.1 muted / banned ------------------------------------------------------------------------------------
def test_banned_broker_cannot_call_the_ai_parser(spies):
    ban(spies, BROKER, banned=True)
    status, data = spies.call("POST", "/api/listings/parse", BROKER, {"text": POST_TEXT})
    refused(status, data, "account_blocked")
    assert spies.ai_calls == []


def test_banned_broker_cannot_upload_a_photo(spies):
    ban(spies, BROKER, banned=True)
    status, data = spies.call("POST", "/api/photos", BROKER, raw=PNG, ctype="image/png")
    refused(status, data, "account_blocked")
    assert spies.stored == []


def test_banned_broker_cannot_create_a_listing(spies):
    ban(spies, BROKER, banned=True)
    before = listing_count(spies, BROKER)
    status, data = spies.call("POST", "/api/listings", BROKER,
                              {"fields": dict(PARSED_FULL, photo_add_urls=["https://example.invalid/sec1-a.jpg"])})
    refused(status, data, "account_blocked")
    assert listing_count(spies, BROKER) == before


def test_banned_broker_cannot_edit_a_listing(spies):
    lid = spies.listing(description="")
    ban(spies, BROKER, banned=True)
    status, data = spies.call("PUT", f"/api/listing/{lid}", BROKER, {"fields": {"price_vnd": 1_000_000}})
    refused(status, data, "account_blocked")
    assert (spies.db.get_listing(lid)["parsed"] or {}).get("price_vnd") == 14_000_000


def test_banned_broker_cannot_create_a_client(spies):
    ban(spies, BROKER, banned=True)
    before = client_count(spies, BROKER)
    status, data = spies.call("POST", "/api/clients", BROKER, {"name": "Khach", "phone": "0905111333"})
    refused(status, data, "account_blocked")
    assert client_count(spies, BROKER) == before


def test_banned_broker_cannot_mark_rented(spies):
    lid = spies.listing(description="")
    ban(spies, BROKER, banned=True)
    status, data = spies.call("PUT", f"/api/listing/{lid}/status", BROKER, {"status": "rented"})
    refused(status, data, "account_blocked")
    assert spies.db.get_listing(lid)["status"] != "rented"


# Khanh quyết 10/11: muted = no new listing, no AI read of a post, no photo upload; client work goes on.
def test_muted_broker_cannot_create_a_listing(spies):
    ban(spies, BROKER, muted_for=3600)
    before = listing_count(spies, BROKER)
    status, data = spies.call("POST", "/api/listings", BROKER,
                              {"fields": dict(PARSED_FULL, photo_add_urls=["https://example.invalid/sec1-a.jpg"])})
    refused(status, data, "account_blocked")
    assert listing_count(spies, BROKER) == before


def test_muted_broker_cannot_upload_a_photo(spies):
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("POST", "/api/photos", BROKER, raw=PNG, ctype="image/png")
    refused(status, data, "account_blocked")
    assert spies.stored == []


def test_muted_broker_can_still_edit_an_existing_listing(spies):
    lid = spies.listing(description="")
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("PUT", f"/api/listing/{lid}", BROKER, {"fields": {"price_vnd": 13_000_000}})
    assert status == 200, data
    assert spies.db.get_listing(lid)["parsed"]["price_vnd"] == 13_000_000


def test_muted_broker_can_still_mark_rented(spies):
    lid = spies.listing(description="")
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("PUT", f"/api/listing/{lid}/status", BROKER, {"status": "rented"})
    assert status == 200, data
    assert spies.db.get_listing(lid)["status"] == "rented"


def test_muted_broker_can_still_work_with_clients(spies):
    ban(spies, BROKER, muted_for=3600)
    before = client_count(spies, BROKER)
    status, data = spies.call("POST", "/api/clients", BROKER, {"name": "Khach", "phone": "0905111333"})
    assert status in (200, 201), data
    assert client_count(spies, BROKER) == before + 1


@pytest.mark.parametrize("path", [
    "/api/renter-viewing/rr:000000000000/confirm",
    "/api/viewing/vw:000000000000/reschedule",
    "/api/viewing/vw:000000000000/confirm",
], ids=["renter_viewing_confirm", "viewing_reschedule", "viewing_confirm"])
def test_muted_broker_viewing_actions_are_not_refused_by_the_gate(spies, path):
    """The record does not exist, so the route answers its own 4xx; the mute gate must not answer first."""
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("POST", path, BROKER, {"start_at": "2026-12-01T10:00:00"})
    assert data.get("error") not in ("account_blocked", "not_registered"), (status, data)
    ban(spies, BROKER, banned=True)
    status, data = spies.call("POST", path, BROKER, {"start_at": "2026-12-01T10:00:00"})
    refused(status, data, "account_blocked")


def test_muted_broker_cannot_call_the_ai_parser(spies):
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("POST", "/api/listings/parse", BROKER, {"text": POST_TEXT})
    refused(status, data, "account_blocked")
    assert spies.ai_calls == []


# ---- 3.2 must not be refused --------------------------------------------------------------------------------
def test_mute_that_has_ended_does_not_refuse(spies):
    ban(spies, BROKER, muted_for=-60)
    status, data = spies.call("POST", "/api/listings/parse", BROKER, {"text": POST_TEXT})
    assert status == 200, data


def test_normal_broker_can_create_a_listing(spies):
    """Control for the create-listing refusals: the same body is accepted for a registered, clean broker."""
    before = listing_count(spies, BROKER)
    status, data = spies.call("POST", "/api/listings", BROKER, {"fields": dict(PARSED_FULL, photo_add_urls=["https://example.invalid/sec1-a.jpg"])})
    assert status in (200, 201), data
    assert listing_count(spies, BROKER) == before + 1


def test_normal_broker_writes_and_uploads(spies):
    status, data = spies.call("POST", "/api/listings/parse", BROKER, {"text": POST_TEXT})
    assert status == 200, data
    status, data = spies.call("POST", "/api/photos", BROKER, raw=PNG, ctype="image/png")
    assert status == 201, data
    assert spies.stored, "a normal broker's photo is stored"


def test_banned_broker_cannot_read_own_listings(spies):
    """Khanh quyet 06/12: banned chan ca GET (truoc day doc van duoc)."""
    lid = spies.listing(description="")
    ban(spies, BROKER, banned=True)
    status, data = spies.call("GET", "/api/listings", BROKER)
    refused(status, data, "account_blocked")
    status, data = spies.call("GET", f"/api/listing/{lid}", BROKER)
    refused(status, data, "account_blocked")


def test_muted_broker_can_still_read_own_listings(spies):
    lid = spies.listing(description="")
    ban(spies, BROKER, muted_for=3600)
    status, data = spies.call("GET", "/api/listings", BROKER)
    assert status == 200, data
    status, data = spies.call("GET", f"/api/listing/{lid}", BROKER)
    assert status == 200, data


def test_renter_routes_do_not_need_a_brokers_row(spies):
    """/api/renter/* is the renter bot's mini app: a renter is never a registered broker."""
    assert spies.db.get_broker(STRANGER) is None
    status, data = spies.call("GET", "/api/renter/profile", STRANGER, role="renter")
    assert status == 200, data
    status, data = spies.call("GET", "/api/renter/me", STRANGER, role="renter")
    assert status == 200, data


# ---- 4 auth_date -----------------------------------------------------------------------------------------
def _validate(offset):
    import webapp.server as server
    return server.validate_init_data(sign(BROKER, BOT_TOKEN, time.time() + offset), BOT_TOKEN)


def test_auth_date_far_in_the_future_is_rejected():
    assert _validate(+180) is None, "auth_date 3 minutes ahead of the server clock must be refused"


def test_auth_date_just_over_sixty_seconds_ahead_is_rejected():
    assert _validate(+75) is None


def test_small_clock_skew_is_accepted():
    user = _validate(+30)
    assert user and user.get("id") == BROKER, "a client clock 30 s fast is normal and must still work"


def test_twenty_four_hour_window_is_kept():
    assert _validate(-23 * 3600) is not None, "23 h old initData still valid (owner: keep 24 h)"
    assert _validate(-25 * 3600) is None, "25 h old initData refused"


def test_future_initdata_gets_401_on_a_route(app):
    status, _ = app.call("GET", "/api/listings", BROKER, auth_date=time.time() + 600)
    assert status == 401
    status, _ = app.call("GET", "/api/listings", BROKER)
    assert status == 200, "same broker with a current auth_date is accepted"
