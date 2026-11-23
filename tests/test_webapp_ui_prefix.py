"""WEBAPP_UI: tien to /v2 hay /v3 cho mini app moi gioi (mac dinh v2)."""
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


def test_renter_calls_pin_v2():
    import ast
    total = 0
    for path in RENTER_FILES:
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "webapp_url":
                total += 1
                kws = {k.arg: k.value for k in n.keywords}
                assert isinstance(kws.get("ui"), ast.Constant) and kws["ui"].value == "v2", \
                    f"{path}:{n.lineno} webapp_url without ui=\"v2\""
    assert total >= 17
