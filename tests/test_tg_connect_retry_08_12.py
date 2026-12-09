"""TGCONNECT 08/12: a lost SYN made one Bot API call take 1.2 / 3.3 / 7.4 s. Connect failures are repeated at once
(connect stage only); anything after the request was sent is never repeated (no double message)."""
import asyncio
import time

import httpx

from tgkit import tg_retry


def _run(monkeypatch, exc, fail_times, retries=2):
    calls = {"n": 0}

    async def inner(self, request):  # the real network layer, under the retry loop
        calls["n"] += 1
        if calls["n"] <= fail_times:
            raise exc("x", request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", inner)
    transport = tg_retry._make_connect_retry_transport()(connect_retries=retries)

    async def go():
        async with httpx.AsyncClient(transport=transport) as c:
            t = time.monotonic()
            try:
                r = await c.post("https://api.telegram.org/bot1:x/sendMessage", content=b"{}")
                return r.status_code, time.monotonic() - t
            except Exception as e:
                return e, time.monotonic() - t
    return asyncio.run(go()), calls["n"]


def test_connect_timeout_twice_then_success(monkeypatch, caplog):
    caplog.set_level("WARNING")
    (status, took), n = _run(monkeypatch, httpx.ConnectTimeout, 2)
    assert status == 200 and n == 3
    assert took < 2 * tg_retry.CONNECT_TIMEOUT
    lines = [r.getMessage() for r in caplog.records if "connect failed" in r.getMessage()]
    assert len(lines) == 2 and all("api.telegram.org" in m and " ms" in m for m in lines)


def test_connect_error_is_retried_but_only_twice(monkeypatch):
    (res, _), n = _run(monkeypatch, httpx.ConnectError, 5)
    assert isinstance(res, httpx.ConnectError) and n == 3


def test_failure_after_the_request_was_sent_is_not_retried(monkeypatch):
    for exc in (httpx.ReadTimeout, httpx.WriteTimeout, httpx.ReadError, httpx.RemoteProtocolError):
        (res, _), n = _run(monkeypatch, exc, 1)
        assert isinstance(res, exc) and n == 1, exc


def test_requests_use_short_connect_timeout_and_retry_transport():
    for req in (tg_retry.make_request(), tg_retry.make_get_updates_request()):
        assert req._client.timeout.connect == tg_retry.CONNECT_TIMEOUT == 1.5
        assert req._client._transport._connect_retries == 2
