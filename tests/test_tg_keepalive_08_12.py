"""RANUT 08/12: «Gửi cho khách» spun 25-30 s with no text.

Staging log: POST /api/share/prepare 200 18781ms; 15.6 s of it was the savePreparedInlineMessage call.
urllib opened a fresh TCP+TLS connection per Bot API call, and from the VPS a handshake now and then
stalls 5-20 s (measured 08/12: Telegram TLS 13.3 s / 20.5 s, Google 15 s, same minutes). The webapp now
keeps Bot API connections alive and opens one in the background while the send-review screen loads.
"""
import http.client
import json

import pytest

from webapp import api


class FakeResponse:
    def __init__(self, status=200, body=None, will_close=False):
        self.status = status
        self.reason = "OK" if status < 400 else "Bad Request"
        self.headers = {}
        self.will_close = will_close
        self._body = json.dumps(body if body is not None else {"ok": True, "result": {"id": "p1"}}).encode()

    def read(self):
        return self._body


class FakeConn:
    made = []

    def __init__(self, host, timeout=None):
        self.host, self.timeout = host, timeout
        self.requests, self.connects, self.closed = 0, 0, False
        self.fail_next = None
        FakeConn.made.append(self)

    def connect(self):
        self.connects += 1

    def request(self, method, path, body=None, headers=None):
        if self.fail_next:
            exc, self.fail_next = self.fail_next, None
            raise exc
        self.requests += 1

    def getresponse(self):
        return FakeResponse()

    def close(self):
        self.closed = True


@pytest.fixture(autouse=True)
def fake_https(monkeypatch):
    FakeConn.made = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:TEST")
    monkeypatch.setattr(api._httpclient, "HTTPSConnection", FakeConn)
    monkeypatch.setattr(api, "_tg_idle", [])
    yield


def test_second_call_reuses_the_first_connection():
    assert api._telegram_api("savePreparedInlineMessage", {}) == ({"id": "p1"}, None)
    assert api._telegram_api("savePreparedInlineMessage", {}) == ({"id": "p1"}, None)
    assert len(FakeConn.made) == 1 and FakeConn.made[0].requests == 2
    assert FakeConn.made[0].host == "api.telegram.org"


def test_connection_telegram_closed_is_retried_once_on_a_new_one():
    api._telegram_api("getMe", {})
    FakeConn.made[0].fail_next = http.client.RemoteDisconnected("closed")
    assert api._telegram_api("savePreparedInlineMessage", {}) == ({"id": "p1"}, None)
    assert len(FakeConn.made) == 2 and FakeConn.made[0].closed and FakeConn.made[1].requests == 1


def test_a_new_connection_that_fails_is_not_retried():
    def broken(host, timeout=None):
        conn = FakeConn(host, timeout)
        conn.fail_next = ConnectionResetError("reset")
        return conn
    api._httpclient.HTTPSConnection = broken
    assert api._telegram_api("savePreparedInlineMessage", {}) == (None, "telegram_failed")
    assert len(FakeConn.made) == 1


def test_idle_connection_older_than_ttl_is_closed_not_reused(monkeypatch):
    api._telegram_api("getMe", {})
    old = FakeConn.made[0]
    monkeypatch.setattr(api, "_tg_idle", [(old, api.time.monotonic() - api._TG_IDLE_TTL - 1)])
    api._telegram_api("getMe", {})
    assert old.closed and len(FakeConn.made) == 2


def test_http_error_body_still_reaches_the_log(caplog):
    class Err(FakeConn):
        def getresponse(self):
            return FakeResponse(400, {"ok": False, "description": "Bad Request: X"})
    api._httpclient.HTTPSConnection = Err
    assert api._telegram_api("savePreparedInlineMessage", {}) == (None, "telegram_failed")
    assert "Bad Request: X" in caplog.text and "123:TEST" not in caplog.text


def test_warm_opens_a_connection_the_send_then_uses(monkeypatch):
    monkeypatch.setenv("TG_WARM_IN_TESTS", "1")
    api.warm_telegram().join(5)
    assert len(FakeConn.made) == 1 and FakeConn.made[0].connects == 1
    assert api.warm_telegram() is None            # one kept connection is enough
    api._telegram_api("savePreparedInlineMessage", {})
    assert len(FakeConn.made) == 1 and FakeConn.made[0].requests == 1


def test_send_review_screen_warms_the_connection(monkeypatch):
    calls = []
    monkeypatch.setattr(api, "warm_telegram", lambda: calls.append(1))
    import db.send_rules as send_rules
    monkeypatch.setattr(send_rules, "preview_send", lambda *a, **k: {"ok": False, "refusal": {"kind": "x", "text_vi": "x"}})
    api.send_preview(1, ["tg:x"])
    assert calls == [1]

