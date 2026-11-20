"""TGNETRETRY + HOMELINE 20/11: the shared Bot API retry and the /start k_<code> home line."""
import asyncio

import pytest
from telegram.error import BadRequest, Forbidden, NetworkError, RetryAfter, TimedOut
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
    assert timeout.connect > 5 and timeout.read > 5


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
