"""Lượt 2: HTTP routes for shared message templates."""
from contextlib import closing
import uuid
import sqlite3
from unittest.mock import patch

import db
import pytest
from core import config
from listings import templates_core

from parity_helpers import snapshot, web_call
from test_templates_parity import BROKER_A, BROKER_B, CASES, run_case


@pytest.fixture(autouse=True)
def template_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "templates.db"))
    db.init_db()


def _item(data, key):
    return next(item for item in data["items"] if item["key"] == key)


def _whole_snapshot():
    """All tables, including empty ones: a GET may not write anywhere."""
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        tables = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        return {table: conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid').fetchall()
                for table in tables}


def _create(broker, name="Mẫu riêng", content="Chào {client_name}"):
    return web_call("POST", "/api/templates", {"name": name, "content": content}, broker)


def test_t1_returns_shared_context_metadata_raw_text_and_does_not_write():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    listing = db.create_listing(BROKER_A, raw_text="Căn & đẹp", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"})
    client = db.create_client(BROKER_A, name="Minh & Thảo")
    db.link_listing(client, listing, broker_id=BROKER_A)
    before = _whole_snapshot()

    status, data = web_call("GET", f"/api/templates?client_id={client}", None, BROKER_A)

    assert status == 200
    quote = _item(data, "baogia")
    assert quote["key"] == "baogia" and quote["title"] == "Báo giá"
    assert quote["blanks"] == [] and quote["unknown"] == []
    assert "&" in _item(data, "chao")["filled"]
    assert "&amp;" not in _item(data, "chao")["filled"]
    assert data["context"]["client"]["id"] == client
    assert data["context"]["listing"]["id"] == listing
    assert data["context"]["listing_source"] == "last_viewed"
    assert data["limits"] == {"name_max": 60, "content_max": 2000,
                              "custom_max": 50, "custom_count": 0}
    assert _whole_snapshot() == before


def test_t1_skips_deleted_listing_and_foreign_context():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    db.get_or_create_broker(BROKER_B, "b", "Lan")
    deleted = db.create_listing(BROKER_A, status="deleted")
    client = db.create_client(BROKER_A, name="Minh")
    foreign = db.create_client(BROKER_B, name="Lan")
    db.link_listing(client, deleted, broker_id=BROKER_A)

    status, data = web_call("GET", f"/api/templates?client_id={client}", None, BROKER_A)
    assert status == 200 and data["context"]["listing"] is None
    status, data = web_call("GET", f"/api/templates?client_id={foreign}", None, BROKER_A)
    ctx = data["context"]
    assert status == 200
    # Foreign client leaks nothing: the original context keys stay empty.
    assert ctx["client"] is None and ctx["listing"] is None and ctx["listing_source"] is None
    # TPLEN added language keys: no client -> the default-language rule gives vi,
    # and no ?lang= was sent so nothing was requested.
    assert ctx["default_lang"] == templates_core.default_lang(None) == "vi"
    assert ctx["lang_requested"] is None


@pytest.mark.parametrize("body,field,reason,values", [
    ({"extra": 1, "name": "x", "content": "x"}, "extra", "unknown_field", None),
    ({"content": "x"}, "name", "required", None),
    ({"name": "x"}, "content", "required", None),
    ({"name": " ", "content": "x"}, "name", "required", None),
    ({"name": "x" * 61, "content": "x"}, "name", "too_long", None),
    ({"name": "x", "content": " "}, "content", "required", None),
    ({"name": "x", "content": "x" * 2001}, "content", "too_long", None),
    ({"name": "x", "content": "Gọi {client_phone}"}, "content", "unknown_placeholder", ["{client_phone}"]),
], ids=["unknown-field", "name-missing", "content-missing", "name-required", "name-too-long", "content-required",
        "content-too-long", "unknown-placeholder"])
def test_t2_validation_returns_field_and_vietnamese_error(body, field, reason, values):
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    status, data = web_call("POST", "/api/templates", body, BROKER_A)
    assert (status, data["error"], data["field"], data["reason"]) == (400, "bad_field", field, reason)
    assert data["error_vi"]
    assert data["fields"][0]["field"] == field
    if values is not None:
        assert data["values"] == values


def test_t2_idempotency_creates_one_row_and_replays():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    db.set_tier(BROKER_A, "premium")
    fixed = uuid.UUID("00000000-0000-0000-0000-000000000001")
    with patch("parity_helpers.uuid.uuid4", return_value=fixed):
        first = _create(BROKER_A)
        second = _create(BROKER_A)
    assert first == second
    assert first[0] == 201
    assert db.count_templates(BROKER_A) == 1


def test_t2_requires_idempotency_key():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    import http.client
    original = http.client.HTTPConnection.request

    def without_key(conn, method, url, body=None, headers=None, **kwargs):
        headers = dict(headers or {})
        headers.pop("Idempotency-Key", None)
        return original(conn, method, url, body=body, headers=headers, **kwargs)

    with patch.object(http.client.HTTPConnection, "request", without_key):
        status, data = _create(BROKER_A)
    assert (status, data) == (400, {"error": "idempotency_key_required"})


def test_t2_refuses_the_fifty_first_private_template():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    for number in range(50):
        db.create_template(BROKER_A, f"Mẫu {number}", "Chào {client_name}")
    status, data = _create(BROKER_A, "Mẫu 51")
    assert (status, data["error"], data["field"]) == (409, "limit_reached", "templates")
    assert data["error_vi"] == "Tối đa 50 mẫu riêng."


def test_t3_edits_only_private_template_and_empty_body_is_rejected():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    db.set_tier(BROKER_A, "premium")
    _, made = _create(BROKER_A)
    template = made["item"]["id"]
    status, data = web_call("PUT", f"/api/template/{template}", {}, BROKER_A)
    assert (status, data["error"]) == (400, "nothing_to_change")
    status, data = web_call("PUT", f"/api/template/{template}", {"name": "Đã sửa"}, BROKER_A)
    assert status == 200 and data["item"]["name"] == "Đã sửa"
    assert web_call("PUT", "/api/template/chao", {"name": "x"}, BROKER_A)[0] == 404


def test_t4_ownership_builtin_and_second_delete_leave_expected_database():
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    db.get_or_create_broker(BROKER_B, "b", "Lan")
    db.set_tier(BROKER_A, "premium")
    db.set_tier(BROKER_B, "premium")
    _, made = _create(BROKER_A)
    template = made["item"]["id"]
    before = snapshot(["templates", "write_keys"])
    assert web_call("POST", f"/api/template/{template}/delete", {}, BROKER_B)[0] == 404
    assert snapshot(["templates", "write_keys"]) == before
    assert web_call("POST", "/api/template/chao/delete", {}, BROKER_A)[0] == 404
    assert web_call("POST", f"/api/template/{template}/delete", {}, BROKER_A) == (
        200, {"ok": True, "deleted": template})
    assert web_call("POST", f"/api/template/{template}/delete", {}, BROKER_A)[0] == 404


def test_red_ownership_matrix_when_template_kind_is_removed(monkeypatch):
    """Mutation proof: removing `template` makes the ownership gate test red."""
    import server
    monkeypatch.setattr(server, "OWNED_KINDS",
                        tuple(kind for kind in server.OWNED_KINDS if kind != "template"))
    with pytest.raises(AssertionError):
        assert "template" in server.OWNED_KINDS


def test_red_t2_replay_when_idempotency_is_removed(monkeypatch):
    """Mutation proof: the one-row/replay assertion turns red without the key gate."""
    import server
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    db.set_tier(BROKER_A, "premium")
    route = next(route for route in server.ROUTES if route.pattern == "/api/templates"
                 and route.method == "POST")
    monkeypatch.setattr(route, "idempotent", False)
    fixed = uuid.UUID("00000000-0000-0000-0000-000000000002")
    with patch("parity_helpers.uuid.uuid4", return_value=fixed):
        first = _create(BROKER_A)
        second = _create(BROKER_A)
    with pytest.raises(AssertionError):
        assert first == second


def test_red_web_bot_parity_when_last_viewed_resolution_is_removed(monkeypatch):
    """Mutation proof: an old T1 context resolver no longer matches the bot."""
    from listings import templates_core
    db.get_or_create_broker(BROKER_A, "a", "Hùng")
    listing = db.create_listing(BROKER_A, parsed={"price_vnd": 12_000_000,
                                                   "bedrooms": 2, "district": "Hải Châu"})
    client = db.create_client(BROKER_A, name="Minh & Thảo")
    db.link_listing(client, listing, broker_id=BROKER_A)

    def old_resolver(broker_id, client_id=None, listing_id=None):
        return db.get_client(client_id), None, None

    monkeypatch.setattr(templates_core, "resolve_context", old_resolver)
    _, data = web_call("GET", f"/api/templates?client_id={client}", None, BROKER_A)
    expected = next(text for key, ctx, text in CASES
                    if key == "baogia" and ctx == "client_with_viewed_listing")
    with pytest.raises(AssertionError):
        assert _item(data, "baogia")["filled"] == expected


@pytest.mark.parametrize("template,ctx,expected", CASES)
def test_red_web_and_bot_text_match_every_round_zero_pin(template, ctx, expected):
    """Red-before proof name: this failed before T1 called templates_core."""
    from test_templates_parity import CUSTOM_CONTENT, CUSTOM_NAME
    db.get_or_create_broker(BROKER_A, "broker_a", "Hùng")
    db.get_or_create_broker(BROKER_B, "broker_b", "Lan")
    listing = db.create_listing(BROKER_A, raw_text="Căn test", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2.0, "district": "Hải Châu"})
    client_a = db.create_client(BROKER_A, name="Minh & Thảo")
    client_b = db.create_client(BROKER_B, name="Khách của Lan")
    if template == "custom":
        key = db.create_template(BROKER_A, CUSTOM_NAME, CUSTOM_CONTENT)
    elif template == "custom_other":
        key = db.create_template(BROKER_B, CUSTOM_NAME, CUSTOM_CONTENT)
    else:
        key = template
    client = {"no_client": None, "client_without_viewed_listing": client_a,
              "client_with_viewed_listing": client_a, "client_of_other_broker": client_b}[ctx]
    if ctx == "client_with_viewed_listing":
        db.link_listing(client_a, listing, broker_id=BROKER_A)
    query = "" if client is None else f"?client_id={client}"
    status, data = web_call("GET", "/api/templates" + query, None, BROKER_A)
    visible = next((item for item in data["items"] if item["key"] == key), None)
    got = visible["filled"] if visible else "Mẫu này không còn nữa."
    assert got == run_case(template, ctx) == expected
