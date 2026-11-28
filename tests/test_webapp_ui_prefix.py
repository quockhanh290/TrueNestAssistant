"""WEBAPP_UI: tien to /v2 hay /v3 cho mini app moi gioi (mac dinh v2)."""
import ast
import importlib

import pytest

from core import config
from core.utils import webapp_url


def test_default_prefix_is_v2(monkeypatch):
    monkeypatch.delenv("WEBAPP_UI", raising=False)
    importlib.reload(config)
    try:
        assert config.WEBAPP_UI == "v2"
        assert webapp_url().endswith("/v2/")
    finally:
        importlib.reload(config)


def test_v3_prefix_with_params(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")
    assert webapp_url("/listings", a=1) == "https://x.example/v3/listings?a=1"


@pytest.mark.parametrize("raw,expected", [("v3", "v3"), ("V3", "v3"), ("v9", "v2"), ("", "v2")])
def test_env_value_validated(monkeypatch, raw, expected):
    monkeypatch.setenv("WEBAPP_UI", raw)
    importlib.reload(config)
    try:
        assert config.WEBAPP_UI == expected
    finally:
        monkeypatch.delenv("WEBAPP_UI", raising=False)
        importlib.reload(config)


class _FakeHandler:
    def _send(self, status, body, ctype, headers):
        self.status, self.headers = status, headers


def _redirect(query):
    from webapp import server
    h = _FakeHandler()
    server.Handler._legacy_v1_redirect(h, query)
    return h.headers["Location"]


def test_legacy_redirect_uses_v3(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    loc = _redirect({"view": "listing", "id": "abc"})
    assert loc.startswith("/v3/listings/")
    assert _redirect({"view": "shares"}) == "/v3/shares"
    assert _redirect({}) == "/v3/"


def test_legacy_redirect_default_v2(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v2")
    assert _redirect({"view": "listing", "id": "abc"}).startswith("/v2/listings/")


def test_explicit_ui_overrides_config(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")
    assert webapp_url("/me", ui="v2") == "https://x.example/v2/me"
    assert webapp_url("/me", ui="v9") == "https://x.example/v3/me"
    assert webapp_url("/me", ui="v2", a=1) == "https://x.example/v2/me?a=1"


RENTER_FILES = ["renter/renter_menu.py", "renter/feat_renter.py",
                "renter/feat_renter_outbox.py", "renter/feat_renter_dispatch.py"]

# PENDVIEW d7e93a21 (Khanh 23/11): these /viewings buttons are sent to brokers and follow WEBAPP_UI.
RENTER_WEBAPP_UI_EXEMPTIONS = {("renter/feat_renter_dispatch.py", "/viewings")}


# Khanh 28/11: renter pages follow RENTER_WEBAPP_UI (default v2); broker pages sent from renter code stay on v2.
RENTER_BROKER_PAGES_PIN_V2 = {"renter/feat_renter_dispatch.py"}


def _is_renter_ui(node):
    return (isinstance(node, ast.Attribute) and node.attr == "RENTER_WEBAPP_UI"
            and isinstance(node.value, ast.Name) and node.value.id == "config")


def test_renter_calls_pin_v2():
    total = 0
    for path in RENTER_FILES:
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "webapp_url":
                total += 1
                kws = {k.arg: k.value for k in n.keywords}
                first_arg = n.args[0] if n.args else None
                constant_path = first_arg.value if isinstance(first_arg, ast.Constant) else None
                if (path, constant_path) in RENTER_WEBAPP_UI_EXEMPTIONS:
                    assert "ui" not in kws, f"{path}:{n.lineno} broker /viewings button must follow WEBAPP_UI"
                    continue
                ui = kws.get("ui")
                if path in RENTER_BROKER_PAGES_PIN_V2:
                    assert isinstance(ui, ast.Constant) and ui.value == "v2",                         f"{path}:{n.lineno} broker page from renter code must pin ui=\"v2\""
                else:
                    assert _is_renter_ui(ui), f"{path}:{n.lineno} renter page must use ui=config.RENTER_WEBAPP_UI"
    assert total >= 17


def test_renter_ui_default_is_v2(monkeypatch):
    monkeypatch.delenv("RENTER_WEBAPP_UI", raising=False)
    importlib.reload(config)
    try:
        assert config.RENTER_WEBAPP_UI == "v2"
    finally:
        importlib.reload(config)


@pytest.mark.parametrize("raw,expected", [("v3", "v3"), (" V3 ", "v3"), ("v9", "v2"), ("", "v2")])
def test_renter_ui_env_validated(monkeypatch, raw, expected):
    monkeypatch.setenv("RENTER_WEBAPP_UI", raw)
    importlib.reload(config)
    try:
        assert config.RENTER_WEBAPP_UI == expected
    finally:
        monkeypatch.delenv("RENTER_WEBAPP_UI", raising=False)
        importlib.reload(config)


def test_send_tick_chot_gio_uses_default_ui_prefix(monkeypatch):
    import asyncio
    import sqlite3
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import db
    from db import send_queue
    from renter import feat_renter_dispatch as dispatch
    from renter import renter_schedule

    assert config.WEBAPP_UI == "v2"
    monkeypatch.setattr(config, "WEBAPP_URL", "https://x.example")
    db.init_db()
    db.get_or_create_broker(7, "broker7", "Broker 7")
    sent = AsyncMock()
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=sent))

    async def fake_due(sender):
        await sender(7, {"request_id": "rr:abc123", "listing_count": 1})
        return 1

    monkeypatch.setattr(send_queue, "send_due", fake_due)
    monkeypatch.setattr(renter_schedule, "broker_lines", lambda conn, request_id, broker_id: [])
    monkeypatch.setattr("db.core.connect", lambda *a, **k: sqlite3.connect(":memory:"))
    asyncio.run(dispatch.send_tick(ctx))

    call = sent.await_args
    assert call.kwargs["chat_id"] == 7
    # renter/renter_text.py:1186 is the exact template, with the broker's default pronoun applied.
    assert call.kwargs["text"] == "Khách đã chọn 1 căn của bạn. Bạn chọn một giờ xem phù hợp nhé."
    button = call.kwargs["reply_markup"].inline_keyboard[0][0]
    # docs/design/v3-pending-viewings-spec-2026-11-23.md:57-60 defines this broker button target.
    assert button.text == "Chọn giờ xem"
    assert button.web_app.url == "https://x.example/v2/viewings?tab=pending"
