"""AIKEY 29/11: an Anthropic call that fails is no longer swallowed in silence.

Staging lost its key on 27/11 12:51; for two days every AI call failed, the log only said input_tokens=0 and the
bot fell back to the rules without telling anyone. Now:
- each failure logs ONE warning (module, HTTP status, error type, time), never the key, a header or the prompt;
- failures go to the DB, the ops-act timer (another process) raises `ai_broken` through the ops bot:
  401/403 at once and then at most once an hour; other errors only from 5 in a row inside 10 minutes;
- a success ends the alert; the module still answers None and the rules still read the post.

RED on the code before AIKEY: ai/ai_health.py and the `ai_broken` reader do not exist; offtopic_ai logs
`error=HTTPError` with no status or type, and nothing reaches ops.
"""
import io
import json
import logging
import time
import urllib.error
import urllib.request

import pytest

SECRET = "sk-ant-api03-TESTSECRETdoNotLog0123456789abcdef"
T0 = 1_796_000_000.0           # a fixed epoch, 2026-11-29 in Vietnam
AUTH_BODY = b'{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}'


@pytest.fixture
def world(tmp_path, monkeypatch):
    from ai import ai_budget, ai_health
    from db.core import connect
    db_path = str(tmp_path / "aikey.db")
    clock = {"t": T0}
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    monkeypatch.setattr(ai_health, "_db", lambda path=None: connect(path or db_path))
    monkeypatch.setattr(ai_health, "_now", lambda: clock["t"])
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: (1, "2026-11-29"))
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: 0)
    ai_health._reset_for_tests()
    yield {"path": db_path, "clock": clock, "health": ai_health}
    ai_health._reset_for_tests()


def _http_error(code, body):
    return urllib.error.HTTPError("https://api.anthropic.com/v1/messages", code, "x", {}, io.BytesIO(body))


def _ok_response():
    payload = {"content": [{"type": "text", "text": '{"offtopic": false}'}],
               "usage": {"input_tokens": 10, "output_tokens": 3}}

    class Resp(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False
    return Resp(json.dumps(payload).encode("utf-8"))


def _urlopen(monkeypatch, outcome):
    def fake(req, timeout=None):
        value = outcome() if callable(outcome) else outcome
        if isinstance(value, BaseException):
            raise value
        return value
    monkeypatch.setattr(urllib.request, "urlopen", fake)


def _call_offtopic():
    from ai import offtopic_ai
    return offtopic_ai.classify("trời hôm nay đẹp quá")


def _signal(world, now):
    from account import ops_signals_system
    return ops_signals_system.ai_broken(now, path=world["path"])


def _scan(world, monkeypatch, now):
    from account import ops_act, ops_signals_system
    monkeypatch.setattr(ops_act, "MODULES", ("account.ops_signals_system",))
    monkeypatch.setattr(ops_signals_system, "READERS", (ops_signals_system.ai_broken,))
    sent = []
    ops_act.scan(now=now, path=world["path"], send=lambda text, buttons: sent.append(text) or True)
    return sent


def _warnings(caplog):
    return [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]


def _all_log_text(caplog):
    return "\n".join(r.getMessage() for r in caplog.records) + caplog.text


# --------------------------------------------------------------------------- 401: warning + ops at once

def test_401_logs_one_warning_with_status_and_type(world, monkeypatch, caplog):
    _urlopen(monkeypatch, lambda: _http_error(401, AUTH_BODY))
    with caplog.at_level(logging.INFO):
        assert _call_offtopic() is None                 # behaviour unchanged: no answer, the rules decide
    lines = [w for w in _warnings(caplog) if "ai_error" in w]
    assert len(lines) == 1, _warnings(caplog)
    line = lines[0]
    assert "module=offtopic_ai" in line and "status=401" in line and "kind=authentication_error" in line
    assert "at=" in line
    text = _all_log_text(caplog)
    assert SECRET not in text and "sk-ant-" not in text and "x-api-key" not in text
    assert "trời hôm nay" not in text                   # no prompt in the log


def test_401_raises_the_ops_alert_at_once_then_once_an_hour(world, monkeypatch):
    _urlopen(monkeypatch, lambda: _http_error(401, AUTH_BODY))
    _call_offtopic()
    items = _signal(world, T0 + 60)
    assert len(items) == 1 and items[0]["signal"] == "ai_broken"
    assert items[0]["data"]["kind"] == "auth" and items[0]["data"]["status"] == 401

    sent = _scan(world, monkeypatch, T0 + 60)
    assert len(sent) == 1
    hhmm = time.strftime("%H:%M", time.gmtime(T0 + 7 * 3600))
    assert sent[0] == (f"⚠️ AI hỏng: khoá Anthropic bị từ chối (401) từ {hhmm}. "
                       "Bot đang đọc tin bằng luật. Chạy deploy/vps/set-ai-key.ps1 để đặt khoá mới.")

    for minute in (10, 30, 59):                          # still broken, more failures: no second message
        world["clock"]["t"] = T0 + minute * 60
        _call_offtopic()
        assert _scan(world, monkeypatch, T0 + minute * 60 + 5) == []
    world["clock"]["t"] = T0 + 3600 + 30
    _call_offtopic()
    assert len(_scan(world, monkeypatch, T0 + 3600 + 60)) == 1   # one more after an hour
    assert _scan(world, monkeypatch, T0 + 3600 + 400) == []


def test_403_counts_as_a_key_problem_too(world, monkeypatch):
    body = b'{"type":"error","error":{"type":"permission_error","message":"no"}}'
    _urlopen(monkeypatch, lambda: _http_error(403, body))
    _call_offtopic()
    items = _signal(world, T0 + 1)
    assert items and items[0]["data"]["kind"] == "auth" and items[0]["data"]["status"] == 403


# --------------------------------------------------------------------------- other errors: 5 in 10 minutes

def test_timeouts_alert_only_from_five_in_a_row_within_ten_minutes(world, monkeypatch, caplog):
    _urlopen(monkeypatch, lambda: TimeoutError("timed out"))
    with caplog.at_level(logging.WARNING):
        for i in range(4):
            world["clock"]["t"] = T0 + i * 60
            assert _call_offtopic() is None
    assert all("kind=timeout" in w for w in _warnings(caplog) if "ai_error" in w)
    assert len([w for w in _warnings(caplog) if "ai_error" in w]) == 4
    assert _signal(world, T0 + 241) == []
    world["clock"]["t"] = T0 + 300
    _call_offtopic()
    items = _signal(world, T0 + 301)
    assert len(items) == 1 and items[0]["data"]["kind"] == "other" and items[0]["data"]["n"] == 5
    assert items[0]["data"]["kinds"] == ["timeout"]
    sent = _scan(world, monkeypatch, T0 + 301)
    assert len(sent) == 1 and sent[0].startswith("⚠️ AI hỏng: 5 lỗi liên tiếp trong 10 phút (timeout)")
    assert SECRET not in _all_log_text(caplog)


def test_five_timeouts_spread_over_more_than_ten_minutes_do_not_alert(world, monkeypatch):
    _urlopen(monkeypatch, lambda: TimeoutError("timed out"))
    for i in range(5):
        world["clock"]["t"] = T0 + i * 200               # 0..800 s: only 3 inside the last 10 minutes
        _call_offtopic()
    assert _signal(world, T0 + 801) == []


def test_429_and_529_are_named(world, monkeypatch, caplog):
    from ai import ai_health
    assert ai_health.classify(_http_error(429, b"{}")) == (429, "rate_limit_error")
    assert ai_health.classify(_http_error(529, b'{"error":{"type":"overloaded_error"}}')) == (529, "overloaded_error")
    assert ai_health.classify(urllib.error.URLError(TimeoutError("timed out"))) == (None, "timeout")
    assert ai_health.classify(json.JSONDecodeError("x", "y", 0)) == (None, "json")
    # a provider type that is not a plain word is never copied into the log
    assert ai_health.classify(_http_error(400, b'{"error":{"type":"sk-ant-abc"}}')) == (400, "invalid_request_error")


# --------------------------------------------------------------------------- success: no alert, ends one

def test_success_logs_no_warning_and_raises_nothing(world, monkeypatch, caplog):
    _urlopen(monkeypatch, _ok_response)
    with caplog.at_level(logging.WARNING):
        assert _call_offtopic() is False
    assert not [w for w in _warnings(caplog) if "ai_error" in w]
    assert _signal(world, T0 + 1) == []
    assert _scan(world, monkeypatch, T0 + 1) == []


def test_a_success_after_the_key_is_fixed_ends_the_alert(world, monkeypatch):
    _urlopen(monkeypatch, lambda: _http_error(401, AUTH_BODY))
    _call_offtopic()
    assert len(_scan(world, monkeypatch, T0 + 10)) == 1
    world["clock"]["t"] = T0 + 120
    _urlopen(monkeypatch, _ok_response)
    assert _call_offtopic() is False
    assert _signal(world, T0 + 130) == []
    assert _scan(world, monkeypatch, T0 + 3700) == []


# --------------------------------------------------------------------------- every module reports

@pytest.mark.parametrize("module", ["listing_ai", "demand_ai", "desc_ai", "line_ai", "reply_ai", "translate"])
def test_every_anthropic_module_reports_its_401(world, monkeypatch, caplog, module):
    from db import settings
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, *a, **k: True if key in ("LISTING_AI", "TRANSLATION")
                        else real_get(key, *a, **k))
    monkeypatch.setenv("REPLY_AI", "1")
    _urlopen(monkeypatch, lambda: _http_error(401, AUTH_BODY))
    import importlib
    mod = importlib.import_module("ai." + module)
    with caplog.at_level(logging.WARNING):
        if module == "listing_ai":
            assert mod._call_model("Cho thuê căn hộ 1PN Hải Châu 8 triệu") is None
        elif module == "demand_ai":
            mod.read_demand("cần thuê căn 1 phòng ngủ Hải Châu dưới 8 triệu", T0)
        elif module == "desc_ai":
            assert mod.call_model("Căn hộ có ban công, máy giặt riêng", {}) is None
        elif module == "line_ai":
            assert mod.classify(["Cho thuê căn hộ", "Giá 8 triệu"]) is None
        elif module == "reply_ai":
            assert mod.call_model({}, "còn căn không anh") is None
        else:
            assert mod._anthropic("Căn hộ đẹp", "en") is None
    lines = [w for w in _warnings(caplog) if "ai_error" in w and f"module={module}" in w]
    assert lines and "status=401" in lines[0] and "kind=authentication_error" in lines[0], _warnings(caplog)
    assert SECRET not in _all_log_text(caplog)
    assert _signal(world, T0 + 1), module
