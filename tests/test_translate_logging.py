import io
import json
import logging
import urllib.error

import pytest

from ai import translate


ERROR_BODY = {
    "type": "error",
    "error": {"type": "invalid_request_error", "message": "SECRET-MSG"},
}
API_KEY = "SECRET-ANTHROPIC-KEY"


class _Response:
    def __init__(self, status, body):
        self.status = status
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _error_bytes():
    return json.dumps(ERROR_BODY).encode("utf-8")


@pytest.mark.parametrize("status", [400, 401])
def test_anthropic_http_error_logs_safe_status_and_type(status, monkeypatch, caplog):
    def urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, status, "provider failure", {}, io.BytesIO(_error_bytes())
        )

    monkeypatch.setenv("ANTHROPIC_API_KEY", API_KEY)
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)

    with caplog.at_level(logging.WARNING, logger="linh"):
        result = translate._anthropic("Xin chao", "en")

    assert result is None
    # Brief item 1: the warning contains only the safe HTTP status and error.type.
    assert f"Anthropic translation request failed: HTTP {status} invalid_request_error" in caplog.text
    assert "SECRET-MSG" not in caplog.text
    assert API_KEY not in caplog.text


def test_anthropic_status_response_logs_safe_status_and_type(monkeypatch, caplog):
    monkeypatch.setenv("ANTHROPIC_API_KEY", API_KEY)
    monkeypatch.setattr(
        translate.urllib.request,
        "urlopen",
        lambda request, timeout: _Response(400, _error_bytes()),
    )

    with caplog.at_level(logging.WARNING, logger="linh"):
        result = translate._anthropic("Xin chao", "en")

    assert result is None
    # Brief item 1: a non-exception 4xx response uses the same safe warning format.
    assert "Anthropic translation request failed: HTTP 400 invalid_request_error" in caplog.text
    assert "SECRET-MSG" not in caplog.text
    assert API_KEY not in caplog.text


def test_anthropic_429_still_retries(monkeypatch):
    calls = []
    waits = []
    success = json.dumps({
        "usage": {"input_tokens": 2, "output_tokens": 1},
        "content": [{"type": "text", "text": "Hello"}],
    }).encode("utf-8")

    def urlopen(request, timeout):
        calls.append(request.full_url)
        if len(calls) < 3:
            raise urllib.error.HTTPError(
                request.full_url, 429, "rate limited", {}, io.BytesIO(_error_bytes())
            )
        return _Response(200, success)

    monkeypatch.setenv("ANTHROPIC_API_KEY", API_KEY)
    monkeypatch.setattr(translate, "_sleep", waits.append)
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)

    result = translate._call_provider(translate._anthropic, "Xin chao", "en")

    assert result == "Hello"
    assert waits == [2, 5]  # translate.py:267-269 defines the preserved retry delays.
    assert len(calls) == 3  # translate.py:267 defines three provider attempts.
