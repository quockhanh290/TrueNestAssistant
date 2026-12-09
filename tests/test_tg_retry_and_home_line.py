"""TGNETRETRY + HOMELINE 20/11: the shared Bot API retry and the /start k_<code> home line."""
import asyncio

import pytest
from telegram.error import BadRequest, Forbidden, InvalidToken, NetworkError, RetryAfter, TimedOut
from telegram.ext import Application
from telegram.ext import _updater
from telegram.request import BaseRequest

from tgkit import tg_retry


@pytest.fixture
def waits(monkeypatch):
    seen = []

    async def fake_sleep(seconds):
        seen.append(seconds)

    monkeypatch.setattr(tg_retry, "_sleep", fake_sleep)
    return seen


def _drive(monkeypatch, failures):
    """Run one call whose first len(failures) attempts raise; returns (result, attempts)."""
    calls = []

    async def fake(self, *args, **kwargs):
        calls.append(1)
        if len(calls) <= len(failures):
            raise failures[len(calls) - 1]
        return b'{"ok": true}'

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake)
    request = tg_retry.make_request()
    return asyncio.run(request._request_wrapper("u", "POST")), len(calls)


def _run_polling(app):
    """PTB needs a current loop; earlier asyncio.run tests intentionally close theirs."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return app.run_polling(close_loop=False, stop_signals=None)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def test_two_network_errors_then_success_delivers_once(monkeypatch, waits):
    result, attempts = _drive(monkeypatch, [TimedOut("t"), NetworkError("Bad Gateway")])
    assert result == b'{"ok": true}'
    assert attempts == 3            # two failures + the one success: the message is sent once
    assert waits == [1.0, 2.0]


def test_gives_up_after_three_retries_with_1_2_4_seconds(monkeypatch, waits):
    with pytest.raises(TimedOut):
        _drive(monkeypatch, [TimedOut("t")] * 5)
    assert waits == [1.0, 2.0, 4.0]


@pytest.mark.parametrize("answer", [BadRequest("chat not found"), Forbidden("blocked by the user")])
def test_telegram_answers_are_not_retried(monkeypatch, waits, answer):
    with pytest.raises(type(answer)):
        _drive(monkeypatch, [answer])
    assert waits == []


def test_retry_after_waits_the_time_telegram_asked(monkeypatch, waits):
    result, attempts = _drive(monkeypatch, [RetryAfter(3)])
    assert attempts == 2 and waits == [3.0]


def test_timeouts_are_longer_than_ptb_default():
    request = tg_retry.make_request()
    timeout = request._client.timeout
    assert timeout.read > 5 and timeout.write > 5   # connect is short on purpose: TGCONNECT 08/12


def test_startup_timeouts_retry_until_application_runs(monkeypatch, waits, caplog):
    calls = []
    entered_running_path = []

    async def fake_bot_api(self, url, *args, **kwargs):
        calls.append(url)
        if len(calls) <= 7:
            raise TimedOut("startup outage")
        return (b'{"ok":true,"result":{"id":123,"is_bot":true,'
                b'"first_name":"Test","username":"test_bot"}}')

    async def post_init(app):
        entered_running_path.append(app.bot.username)
        app.stop_running()

    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake_bot_api)
    app = (Application.builder().token("123:test").request(tg_retry.make_request())
           .post_init(post_init).build())
    _run_polling(app)

    assert len(calls) == 8
    # tgkit/tg_retry.py: STARTUP_RETRY_DELAYS and its final capped value.
    assert waits == [5.0, 10.0, 20.0, 40.0, 80.0, 120.0, 120.0]
    assert entered_running_path == ["test_bot"]
    startup_logs = [record for record in caplog.records
                    if "Bot API startup check failed" in record.message]
    assert len(startup_logs) == 7


def test_invalid_token_still_exits_startup(monkeypatch, waits):
    calls = []

    async def invalid_token(self, url, *args, **kwargs):
        calls.append(url)
        raise InvalidToken("bad token")

    monkeypatch.setattr(BaseRequest, "_request_wrapper", invalid_token)
    app = Application.builder().token("123:test").request(tg_retry.make_request()).build()

    # PTB Bot.initialize rewrites InvalidToken before returning it to the entry point.
    with pytest.raises(InvalidToken):
        _run_polling(app)
    assert len(calls) == 1
    assert waits == []


def test_running_polling_recovers_after_timeout_and_502(monkeypatch):
    get_updates_failures = [TimedOut("poll timeout"), NetworkError("502 Bad Gateway")] * 3
    attempts = []
    retry_waits = []
    poll_errors = []
    recovered = asyncio.Event()
    original_sleep = asyncio.sleep

    async def fake_sleep(seconds):
        retry_waits.append(seconds)
        await original_sleep(0)

    async def fake_bot_api(self, url, *args, **kwargs):
        if url.endswith("/getMe"):
            return (b'{"ok":true,"result":{"id":123,"is_bot":true,'
                    b'"first_name":"Test","username":"test_bot"}}')
        if url.endswith("/deleteWebhook"):
            return b'{"ok":true,"result":true}'
        if url.endswith("/getUpdates"):
            attempts.append(url)
            if len(attempts) <= len(get_updates_failures):
                raise get_updates_failures[len(attempts) - 1]
            recovered.set()
            return b'{"ok":true,"result":[]}'
        raise AssertionError(f"unexpected Bot API method: {url}")

    async def post_init(app):
        async def stop_after_recovery():
            await recovered.wait()
            app.stop_running()

        asyncio.create_task(stop_after_recovery())

    async def on_error(update, context):
        poll_errors.append(context.error)

    monkeypatch.setattr(_updater.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(BaseRequest, "_request_wrapper", fake_bot_api)
    app = (Application.builder().token("123:test").post_init(post_init).build())
    app.add_error_handler(on_error)
    _run_polling(app)

    assert len(attempts) >= len(get_updates_failures) + 1
    assert recovered.is_set()
    # PTB 21.6 _updater.py:758-774 retries TimedOut immediately and sleeps 1s after each 502.
    assert retry_waits[:3] == [1, 1, 1]
    assert len(poll_errors) == 3


def test_both_bots_use_the_shared_request():
    import inspect
    import bot
    from renter import feat_renter
    assert "tg_retry.make_request()" in inspect.getsource(bot.main)
    assert "tg_retry.make_request()" in inspect.getsource(feat_renter.build_application)


# ---- HOMELINE: real stock row k_01fddb7feecf (staging 20/11): bedrooms 2.0, price_vnd 25000000.0, Sơn Trà
ROW = {"bedrooms": 2.0, "price_vnd": 25000000.0, "district": "Sơn Trà", "property_type": "apartment"}


@pytest.mark.parametrize("lang,expected", [
    ("en", "2-bed · Sơn Trà · 25M ₫/month"),
    ("vi", "2PN · Sơn Trà · 25 triệu / tháng"),
    ("ru", "2-комн. · Sơn Trà · 25 млн ₫ / месяц"),
    ("zh", "2 室 · Sơn Trà · 2500万 ₫/月"),
    ("ko", "침실 2개 · Sơn Trà · 2,500만 ₫/월"),
])
def test_home_line_whole_beds_and_rent_with_unit(lang, expected):
    from renter import feat_renter
    assert feat_renter._home_line(dict(ROW), lang) == expected


def test_home_line_studio_and_no_price():
    from renter import feat_renter
    line = feat_renter._home_line({"bedrooms": 0, "price_vnd": None, "district": "Hải Châu"}, "en")
    assert line == "studio · Hải Châu"
