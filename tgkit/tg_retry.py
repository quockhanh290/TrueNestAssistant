"""Retry Bot API calls on short network trouble (Khanh 20/11, TGNETRETRY).

Staging 20/11 11:37-11:38 UTC: api.telegram.org timed out, the /start reply and even the
"error reply" were lost, so the renter saw a dead bot.  One shared HTTP request class for both
bots: a call that ends in TimedOut / NetworkError (e.g. "Bad Gateway") / RetryAfter is repeated
up to 3 times after 1 s, 2 s, 4 s (RetryAfter waits the time Telegram asked for).
BadRequest, Forbidden, Unauthorized, ChatMigrated... are NOT retried: they are answers, not trouble.
BadRequest is a subclass of NetworkError in PTB, hence the exact-type check below.
At startup, getMe is different: TimedOut / NetworkError is retried forever after
5, 10, 20, 40, 80, then at most 120 seconds, so a Telegram outage cannot leave systemd failed.
Timeouts: read/write 10 s (PTB default 5 s) so a slow second does not count as a failure; connect 1.5 s
with 2 immediate connect-only retries (TGCONNECT 08/12, see CONNECT_TIMEOUT).
"""
from __future__ import annotations

import asyncio
import logging
import os
import time

from tgkit import bot_health

from telegram.error import NetworkError, RetryAfter, TimedOut
from telegram.request import BaseRequest, HTTPXRequest

log = logging.getLogger(__name__)

RETRY_DELAYS = (1.0, 2.0, 4.0)
STARTUP_RETRY_DELAYS = (5.0, 10.0, 20.0, 40.0, 80.0, 120.0)
MAX_RETRY_AFTER = 30.0
# TGCONNECT 08/12: from the VPS ~0.2-4 % of new connections to api.telegram.org lose the SYN, and Linux resends it
# after 1 s / 3 s / 7 s, so one call took 1.2 / 3.3 / 7.4 s. A short connect timeout plus an immediate new
# attempt (connect stage ONLY: nothing was sent yet, so no message can go out twice) caps that at ~1.5 s.
# Env: TG_CONNECT_TIMEOUT (seconds), TG_CONNECT_RETRIES (extra attempts); read/write timeouts are unchanged.
def _env_num(name, default, cast):
    try:
        value = cast(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default
    return value if value >= 0 else default


CONNECT_TIMEOUT = _env_num("TG_CONNECT_TIMEOUT", 1.5, float) or 1.5
CONNECT_RETRIES = _env_num("TG_CONNECT_RETRIES", 2, int)
READ_TIMEOUT = 10.0
WRITE_TIMEOUT = 10.0
POOL_TIMEOUT = 3.0
POOL_SIZE = 256  # same as PTB's builder default
# RANUT 08/12: httpx drops an idle connection after 5 s by default, so a reply sent after a pause opened
# a new TCP+TLS connection to Telegram -- and from the VPS a handshake now and then stalls 5-20 s
# (08/12: renter /me answered after >20 s, "retry 1/3" on TimedOut in the same minute). Telegram keeps
# an idle connection at least 240 s (measured 08/12 from the VPS), so keep ours 110 s.
KEEPALIVE_EXPIRY = 110.0


def _make_connect_retry_transport():
    import httpx

    class ConnectRetryTransport(httpx.AsyncHTTPTransport):
        """Repeats a request ONLY when opening the connection failed (ConnectTimeout / ConnectError):
        the request has not been sent then. ReadTimeout, WriteError, pool timeouts... are never repeated here."""

        def __init__(self, *args, connect_retries=CONNECT_RETRIES, **kwargs):
            super().__init__(*args, **kwargs)
            self._connect_retries = connect_retries

        async def handle_async_request(self, request):
            attempt = 0
            started = time.monotonic()
            while True:
                try:
                    return await super().handle_async_request(request)
                except (httpx.ConnectTimeout, httpx.ConnectError) as exc:
                    if attempt >= self._connect_retries:
                        raise
                    attempt += 1
                    log.warning("Bot API connect failed (%s) to %s; retry %d/%d after %d ms",
                                type(exc).__name__, request.url.host, attempt, self._connect_retries,
                                int((time.monotonic() - started) * 1000))

    return ConnectRetryTransport


def _keepalive_kwargs(connect_retries=None, max_connections=None):
    import httpx
    limits = httpx.Limits(max_connections=max_connections or POOL_SIZE, keepalive_expiry=KEEPALIVE_EXPIRY)
    retries = CONNECT_RETRIES if connect_retries is None else connect_retries
    transport = _make_connect_retry_transport()(limits=limits, connect_retries=retries, http1=True, http2=False)
    return {"limits": limits, "transport": transport}

_sleep = asyncio.sleep  # tests replace it
_bot_kind = None


def set_bot_kind(kind):
    """Select the process identity before make_request(); retained by each request."""
    global _bot_kind
    if kind not in bot_health.BOT_KINDS:
        raise ValueError("unknown bot kind")
    _bot_kind = kind


def is_transient(exc):
    """True for trouble worth repeating; False for Telegram's real answers."""
    if isinstance(exc, (TimedOut, RetryAfter)):
        return True
    return type(exc) is NetworkError


def _is_startup_get_me(args, kwargs):
    """Whether PTB is checking the token during Application.initialize()."""
    url = kwargs.get("url", args[0] if args else "")
    return str(url).rstrip("/").endswith("/getMe")


class _RetryMixin:
    """The retry loop around PTB's BaseRequest._request_wrapper (it must sit on the OUTERMOST request object:
    a wrapper that only forwards do_request() to a delegate never runs the delegate's _request_wrapper)."""
    bot_kind = None
    heartbeat_only = False

    async def _request_wrapper(self, *args, **kwargs):
        if self.heartbeat_only:
            try:
                result = await super()._request_wrapper(*args, **kwargs)
            except Exception:
                if self.bot_kind:
                    bot_health.record_result(self.bot_kind, False)
                raise
            if self.bot_kind:
                bot_health.record_result(self.bot_kind, True)
            return result
        attempt = 0
        startup_attempt = 0
        startup_get_me = _is_startup_get_me(args, kwargs)
        while True:
            try:
                result = await super()._request_wrapper(*args, **kwargs)
                if self.bot_kind:
                    bot_health.record_result(self.bot_kind, True)
                return result
            except Exception as exc:
                # Record the first failed attempt, not the moment retries are exhausted.
                # A later success clears this same continuous-failure episode.
                if self.bot_kind:
                    bot_health.record_result(self.bot_kind, False)
                # InvalidToken and other Telegram answers do not satisfy this exact
                # transient check, so they still leave startup immediately.
                if startup_get_me and (isinstance(exc, TimedOut) or
                                       type(exc) is NetworkError):
                    wait = STARTUP_RETRY_DELAYS[min(startup_attempt,
                                                    len(STARTUP_RETRY_DELAYS) - 1)]
                    startup_attempt += 1
                    log.warning("Bot API startup check failed (%r); retry %d in %.1fs",
                                exc, startup_attempt, wait)
                    await _sleep(wait)
                    continue
                if not is_transient(exc) or attempt >= len(RETRY_DELAYS):
                    raise
                if isinstance(exc, RetryAfter):
                    ra = exc.retry_after
                    wait = ra.total_seconds() if hasattr(ra, "total_seconds") else float(ra)
                    wait = min(max(wait, 0.0), MAX_RETRY_AFTER)
                else:
                    wait = RETRY_DELAYS[attempt]
                attempt += 1
                log.warning("Bot API call failed (%r); retry %d/%d in %.1fs",
                            exc, attempt, len(RETRY_DELAYS), wait)
                await _sleep(wait)


class RetryingHTTPXRequest(_RetryMixin, HTTPXRequest):
    def __init__(self, *args, bot_kind=None, heartbeat_only=False, **kwargs):
        self.bot_kind = bot_kind
        self.heartbeat_only = heartbeat_only  # getUpdates: PTB's Updater already retries; only record
        super().__init__(*args, **kwargs)


class OuterRetryRequest(_RetryMixin, BaseRequest):
    """MGFIX 14/12: staging 15/12 08:04 a photo ack died on httpx.ReadError with no "retry" line. Since the
    language / relay / group / reply-log layers wrap the transport (each forwards do_request only), the retry
    loop of RetryingHTTPXRequest was never reached for the broker bot (last "Bot API call failed" line: 21/11).
    This class goes OUTSIDE all of them so a send is repeated exactly as TGNETRETRY intended."""

    def __init__(self, delegate, bot_kind=None):
        self.delegate = delegate
        self.bot_kind = bot_kind

    @property
    def read_timeout(self):
        return self.delegate.read_timeout

    async def initialize(self):
        await self.delegate.initialize()

    async def shutdown(self):
        await self.delegate.shutdown()

    async def do_request(self, url, method, request_data=None, **kwargs):
        return await self.delegate.do_request(url, method, request_data=request_data, **kwargs)


def wrap_builder_request(builder) -> None:
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, OuterRetryRequest):
        builder._request = OuterRetryRequest(current, bot_kind=_bot_kind)


def make_get_updates_request():
    """Long-polling request: same defaults as PTB's own (pool 1, 5 s timeouts), but every
    successful getUpdates is a heartbeat, so an idle bot with no outgoing message stays alive."""
    return RetryingHTTPXRequest(bot_kind=_bot_kind, heartbeat_only=True, connection_pool_size=1,
                                read_timeout=5.0, write_timeout=5.0, connect_timeout=CONNECT_TIMEOUT,
                                pool_timeout=1.0, httpx_kwargs=_keepalive_kwargs(max_connections=1))


def builder_request_unset(builder):
    """True when the builder still has PTB's default (a DefaultValue wrapping None)."""
    from telegram._utils.defaultvalue import DefaultValue
    value = getattr(builder, "_request", None)
    return value is None or isinstance(value, DefaultValue)


def make_request():
    if _bot_kind:
        bot_health.start_tracking(_bot_kind)
    return RetryingHTTPXRequest(bot_kind=_bot_kind, connection_pool_size=POOL_SIZE,
                                read_timeout=READ_TIMEOUT, write_timeout=WRITE_TIMEOUT,
                                connect_timeout=CONNECT_TIMEOUT, pool_timeout=POOL_TIMEOUT,
                                httpx_kwargs=_keepalive_kwargs())
