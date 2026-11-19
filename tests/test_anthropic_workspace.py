import json

import pytest

from ai import listing_ai
from ai import translate


@pytest.fixture(autouse=True)
def _own_budget_ledger(monkeypatch, tmp_path):
    """TESTCLEAN: translate/listing_ai write a row to the SEC3a ai_budget ledger (aad5d28e) before every request and
    send nothing when the ledger blocks it.  The ledger lived in the per-session test DB, so a run that had already
    spent 5 USD there (or left an AI caller set) blocked these header tests: green alone, red in the full run
    (reproduced by seeding 3000 ai_calls rows first).  Each test gets an empty ledger and no caller."""
    from ai import ai_budget
    from core import config
    from db import core
    path = str(tmp_path / "ws_budget.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    core.init_db(path)
    token = ai_budget._ACTOR.set(None)
    yield
    ai_budget._ACTOR.reset(token)


class _Response:
    status = 200

    def __init__(self, body):
        self._body = json.dumps(body).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


def _anthropic_response():
    return {"usage": {"input_tokens": 1, "output_tokens": 1},
            "content": [{"type": "text", "text": '{"district": "Hai Chau"}'}]}


def test_translate_sends_workspace_header_when_env_is_set(monkeypatch):
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(request)
        return _Response({"usage": {"input_tokens": 1, "output_tokens": 1},
                          "content": [{"type": "text", "text": "English"}]})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", " workspace-123 ")
    monkeypatch.setattr(translate.urllib.request, "urlopen", fake_urlopen)

    assert translate._anthropic("Xin chao", "en") == "English"  # translate.py:273-277 builds the Anthropic request headers.
    assert captured[0].get_header("Anthropic-workspace-id") == "workspace-123"


def test_translate_omits_workspace_header_when_env_is_empty(monkeypatch):
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(request)
        return _Response({"usage": {"input_tokens": 1, "output_tokens": 1},
                          "content": [{"type": "text", "text": "English"}]})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
    monkeypatch.setattr(translate.urllib.request, "urlopen", fake_urlopen)

    assert translate._anthropic("Xin chao", "en") == "English"  # translate.py:253-270 reads provider env at call time.
    assert captured[0].get_header("Anthropic-workspace-id") is None


def test_listing_ai_sends_workspace_header_when_env_is_set(monkeypatch):
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(request)
        return _Response(_anthropic_response())

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "workspace-456")
    monkeypatch.setattr(listing_ai.urllib.request, "urlopen", fake_urlopen)

    assert listing_ai._call_model("Tin cho thue") == {"district": "Hai Chau"}  # listing_ai.py:60-68 builds the Anthropic request headers.
    assert captured[0].get_header("Anthropic-workspace-id") == "workspace-456"


def test_listing_ai_omits_workspace_header_when_env_is_blank(monkeypatch):
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(request)
        return _Response(_anthropic_response())

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "   ")
    monkeypatch.setattr(listing_ai.urllib.request, "urlopen", fake_urlopen)

    assert listing_ai._call_model("Tin cho thue") == {"district": "Hai Chau"}  # listing_ai.py:48-63 reads and conditionally applies provider env at call time.
    assert captured[0].get_header("Anthropic-workspace-id") is None
