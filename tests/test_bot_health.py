"""BOTHEALTH 20/11: five-minute deadman, one-shot notices and status API."""
from __future__ import annotations

import asyncio
import http.client
import json
import threading
from types import SimpleNamespace

import pytest
from telegram.error import Forbidden
from telegram.request import BaseRequest

from core import config
from tgkit import bot_health, bot_health_monitor, tg_retry
from webapp import server


@pytest.fixture
def health_world(tmp_path, monkeypatch):
    monkeypatch.setenv("BOT_HEALTH_DIR", str(tmp_path))
    bot_health._runtime.clear()
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 7001)
    return tmp_path


def _success(kind, at):
    bot_health.start_tracking(kind, now=at - 30)
    bot_health.record_result(kind, True, now=at)


def _failure_after_success(kind, success_at, failure_at):
    _success(kind, success_at)
    bot_health.record_result(kind, False, now=failure_at)


def test_four_minutes_is_not_delayed_but_six_minutes_is(health_world):
    _failure_after_success("renter", 30, 60)
    # tgkit/bot_health.py: DELAY_SECONDS — owner-approved threshold is strictly over five minutes.
    assert bot_health.status("renter", now=300)["delayed"] is False
    six = bot_health.status("renter", now=420)
    assert six["delayed"] is True
    assert six["silence_seconds"] == 360


def test_threshold_oracle_detects_a_four_minute_mutation(health_world, monkeypatch):
    _failure_after_success("renter", 30, 60)
    monkeypatch.setattr(bot_health, "DELAY_SECONDS", 3 * 60)
    # Mutation proof for the preceding boundary test: a three-minute product threshold changes its result.
    assert bot_health.status("renter", now=300)["delayed"] is True


def test_down_once_then_recovered_once_with_exact_recipient_and_text(health_world, monkeypatch):
    _success("broker", 390)
    _failure_after_success("renter", 30, 60)
    sent = []

    class Bot:
        async def send_message(self, recipient, text):
            sent.append((recipient, text))

    context = SimpleNamespace(job=SimpleNamespace(data={"bot_kind": "broker"}), bot=Bot())
    monkeypatch.setattr(bot_health_monitor.time, "time", lambda: 420)
    asyncio.run(bot_health_monitor.monitor_job(context))
    asyncio.run(bot_health_monitor.monitor_job(context))
    # tgkit/bot_health.py: down_text — exact admin alert contract.
    assert sent == [(7001, "⚠️ Bot khách đã im hơn 5 phút.")]

    bot_health.record_result("renter", True, now=420)
    asyncio.run(bot_health_monitor.monitor_job(context))
    asyncio.run(bot_health_monitor.monitor_job(context))
    # tgkit/bot_health.py: recovered_text — exact recovery template and six-minute duration.
    assert sent == [
        (7001, "⚠️ Bot khách đã im hơn 5 phút."),
        (7001, "✅ Bot khách đã hồi, im 6 phút."),
    ]


def test_both_delayed_only_log_without_attempting_telegram(health_world, monkeypatch, caplog):
    _failure_after_success("broker", 30, 60)
    _failure_after_success("renter", 30, 60)
    sent = []

    class Bot:
        async def send_message(self, recipient, text):
            sent.append((recipient, text))

    monkeypatch.setattr(bot_health_monitor.time, "time", lambda: 420)
    context = SimpleNamespace(job=SimpleNamespace(data={"bot_kind": "broker"}), bot=Bot())
    asyncio.run(bot_health_monitor.monitor_job(context))
    assert sent == []
    assert "no live bot can notify admin" in caplog.text


def test_public_status_routes_return_corresponding_bot(health_world, monkeypatch):
    _success("broker", 390)
    _failure_after_success("renter", 30, 60)
    monkeypatch.setattr(bot_health, "_now", lambda: 420)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        results = []
        for path in ("/api/bot-status", "/api/renter/bot-status"):
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request("GET", path)
            response = conn.getresponse()
            results.append((response.status, json.loads(response.read())))
            conn.close()
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    assert results[0] == (200, {"bot": "broker", "known": True, "delayed": False,
                                "silence_seconds": 0, "last_success_at": 390.0})
    assert results[1] == (200, {"bot": "renter", "known": True, "delayed": True,
                                "silence_seconds": 360, "last_success_at": 30.0})


def test_request_results_are_written_at_most_once_per_thirty_seconds(health_world):
    bot_health.start_tracking("broker", now=0)
    # HBFIX 21/11: the first success after start (failure -> success) is written at once.
    assert bot_health.record_result("broker", True, now=1) is True
    assert bot_health.record_result("broker", True, now=29) is False
    assert bot_health.record_result("broker", True, now=31) is True
    assert json.loads((health_world / "telegram-heartbeat-broker.json").read_text())["last_success"] == 31.0


def test_shared_request_records_success_and_first_continuous_failure(health_world, monkeypatch):
    stamps = iter((0, 30))
    monkeypatch.setattr(bot_health, "_now", lambda: next(stamps))
    monkeypatch.setattr(tg_retry, "_bot_kind", None)
    tg_retry.set_bot_kind("renter")

    async def succeeds(self, *args, **kwargs):
        return b'{"ok":true}'

    monkeypatch.setattr(BaseRequest, "_request_wrapper", succeeds)
    request = tg_retry.make_request()
    asyncio.run(request._request_wrapper("https://api.telegram.org/botx/getUpdates", "POST"))
    assert bot_health.status("renter", now=31)["last_success_at"] == 30.0

    monkeypatch.setattr(bot_health, "_now", lambda: 60)

    async def fails(self, *args, **kwargs):
        raise Forbidden("token suspended")

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fails)
    with pytest.raises(Forbidden):
        asyncio.run(request._request_wrapper("https://api.telegram.org/botx/getUpdates", "POST"))
    # tgkit/tg_retry.py: exception adapter records the first final-call failure at 60, before monitoring.
    assert bot_health.status("renter", now=361)["silence_seconds"] == 301


def test_getme_within_one_second_of_start_reaches_disk(health_world):
    bot_health.start_tracking("renter", now=100)
    bot_health.record_result("renter", True, now=101)
    on_disk = json.loads((health_world / "telegram-heartbeat-renter.json").read_text())
    assert on_disk["last_success"] == 101.0 and on_disk["failure_started"] is None


def test_failure_after_success_is_written_immediately(health_world):
    bot_health.start_tracking("renter", now=100)
    bot_health.record_result("renter", True, now=101)
    assert bot_health.record_result("renter", False, now=102) is True
    assert bot_health.record_result("renter", False, now=103) is False
    on_disk = json.loads((health_world / "telegram-heartbeat-renter.json").read_text())
    assert on_disk["failure_started"] == 102.0


def _polling_request(monkeypatch, kind, outcomes):
    monkeypatch.setattr(tg_retry, "_bot_kind", None)
    tg_retry.set_bot_kind(kind)
    calls = []

    async def fake(self, *args, **kwargs):
        calls.append(1)
        out = outcomes(len(calls))
        if isinstance(out, Exception):
            raise out
        return b'{"ok":true}'

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake)
    return tg_retry.make_get_updates_request(), calls


def test_idle_bot_with_only_getupdates_stays_alive_for_six_minutes(health_world, monkeypatch):
    clock = {"t": 1000.0}
    monkeypatch.setattr(bot_health, "_now", lambda: clock["t"])
    request, _ = _polling_request(monkeypatch, "renter", lambda n: None)
    bot_health.start_tracking("renter", now=clock["t"])
    for _ in range(36):  # one long poll every 10 s for 6 minutes
        clock["t"] += 10
        asyncio.run(request._request_wrapper("https://api.telegram.org/botx/getUpdates", "POST"))
    st = bot_health.status("renter", now=clock["t"])
    assert st["delayed"] is False and st["last_success_at"] >= clock["t"] - bot_health.WRITE_INTERVAL_SECONDS


def test_getupdates_failing_for_six_minutes_is_delayed_and_not_retried(health_world, monkeypatch):
    from telegram.error import NetworkError
    clock = {"t": 1000.0}
    monkeypatch.setattr(bot_health, "_now", lambda: clock["t"])
    request, calls = _polling_request(monkeypatch, "renter", lambda n: None if n == 1 else NetworkError("down"))
    bot_health.start_tracking("renter", now=clock["t"])
    asyncio.run(request._request_wrapper("https://api.telegram.org/botx/getUpdates", "POST"))
    for _ in range(36):
        clock["t"] += 10
        with pytest.raises(NetworkError):
            asyncio.run(request._request_wrapper("https://api.telegram.org/botx/getUpdates", "POST"))
    assert len(calls) == 37  # one attempt each: no stacked retry on top of PTB's Updater
    assert bot_health.status("renter", now=clock["t"])["delayed"] is True


def test_both_bots_build_a_heartbeat_get_updates_request():
    import inspect
    from telegram.ext import Application
    import bot
    from renter import feat_renter
    assert "make_get_updates_request" in inspect.getsource(bot.main)
    assert "make_get_updates_request" in inspect.getsource(feat_renter)
    # PTB's unset builder holds DefaultValue(None): the old `is None` check skipped the broker request (no heartbeat file).
    assert tg_retry.builder_request_unset(Application.builder())
    assert not tg_retry.builder_request_unset(Application.builder().request(tg_retry.make_request()))
