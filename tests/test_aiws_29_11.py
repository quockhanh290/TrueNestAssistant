"""AIWS 29/11: every Anthropic call carries anthropic-workspace-id when ANTHROPIC_WORKSPACE_ID is set, and only then."""
import datetime as dt
import json

import pytest

from ai import (demand_ai, desc_ai, line_ai, listing_ai, offtopic_ai, reply_ai, translate)
from ai.anthropic_headers import anthropic_headers as build


@pytest.fixture(autouse=True)
def _own_budget_ledger(monkeypatch, tmp_path):
    from ai import ai_budget
    from core import config
    from db import core
    path = str(tmp_path / "aiws_budget.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    core.init_db(path)
    token = ai_budget._ACTOR.set(None)
    yield
    ai_budget._ACTOR.reset(token)


class _Response:
    status = 200

    def __init__(self, text='{"a": 1}'):
        self._body = json.dumps({"usage": {"input_tokens": 1, "output_tokens": 1},
                                 "content": [{"type": "text", "text": text}]}).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._body


def test_helper_adds_header_only_with_a_value(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "  wrkspc_123 ")
    h = build("k", "2023-06-01")
    assert h["anthropic-workspace-id"] == "wrkspc_123"
    assert h["x-api-key"] == "k" and h["anthropic-version"] == "2023-06-01"
    for blank in ("", "   "):
        monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", blank)
        assert "anthropic-workspace-id" not in build("k", "v")
    monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
    assert "anthropic-workspace-id" not in build("k", "v")


CALLS = {
    "demand_ai": lambda: demand_ai._read_demand("can thue phong 2 ngu gia 8 trieu", dt.datetime(2026, 11, 29), []),
    "desc_ai": lambda: desc_ai.call_model("phong dep", {}),
    "line_ai": lambda: line_ai.classify(["phong dep", "lien he"]),
    "listing_ai": lambda: listing_ai._call_model("Tin cho thue"),
    "offtopic_ai": lambda: offtopic_ai.classify("xin chao"),
    "reply_ai": lambda: reply_ai.call_model({}, "xin chao"),
    "translate": lambda: translate._anthropic("Xin chao", "en"),
}


def _capture(monkeypatch, name):
    seen = []

    def fake_urlopen(request, timeout=None, **kw):
        seen.append(request)
        return _Response()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    try:
        CALLS[name]()
    except Exception:
        pass            # the reply is a stub; only the request that left matters
    assert seen, f"{name} sent nothing"
    return seen[0]


@pytest.mark.parametrize("name", sorted(CALLS))
def test_module_sends_header_with_env(monkeypatch, name):
    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_abc")
    req = _capture(monkeypatch, name)
    assert req.get_header("Anthropic-workspace-id") == "wrkspc_abc"
    assert req.get_header("X-api-key") == "test-key"


@pytest.mark.parametrize("name", sorted(CALLS))
def test_module_sends_no_header_without_env(monkeypatch, name):
    monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
    assert _capture(monkeypatch, name).get_header("Anthropic-workspace-id") is None
