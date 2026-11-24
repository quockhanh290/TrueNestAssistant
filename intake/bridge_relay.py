"""One Bot API interception point that mirrors broker bot text to bridges."""
from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from html.parser import HTMLParser
from urllib.parse import urlparse

from telegram.request import BaseRequest
from telegram.request._requestparameter import RequestParameter

from db import bridge as bridge_db

log = logging.getLogger(__name__)
_suppressed = ContextVar("bridge_relay_suppressed", default=False)
_TEXT_ENDPOINTS = {"sendMessage": "text", "editMessageText": "text",
                   "editMessageCaption": "caption", "sendPhoto": "caption"}


class _PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain_text(value) -> str:
    parser = _PlainText()
    parser.feed(str(value or ""))
    parser.close()
    return "".join(parser.parts)


def _dict(value):
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def relay_content(data: dict) -> tuple[str, list]:
    text = plain_text(data.get("text") or data.get("caption"))
    options, links = [], []
    markup = _dict(data.get("reply_markup"))
    for row in markup.get("inline_keyboard", []) or []:
        for raw in row or []:
            button = _dict(raw)
            label = plain_text(button.get("text"))
            url = button.get("url")
            web_app = _dict(button.get("web_app"))
            if not url:
                url = web_app.get("url")
            if url:
                links.append(f"{label}: {url}")
            elif button.get("callback_data") is not None:
                options.append({"n": len(options) + 1, "label": label,
                                "data": button.get("callback_data")})
    if links:
        text = (text + "\n" if text else "") + "\n".join(links)
    return text, options


@contextmanager
def suppress_relay():
    token = _suppressed.set(True)
    try:
        yield
    finally:
        _suppressed.reset(token)


def _result_message_id(payload: bytes, fallback=None):
    try:
        result = json.loads(payload).get("result") or {}
        if isinstance(result, dict):
            return result.get("message_id") or fallback
    except (TypeError, ValueError, UnicodeDecodeError):
        pass
    return fallback


class RelayRequest(BaseRequest):
    """Delegate transport; after one successful send, persist its visible text."""
    def __init__(self, delegate):
        self.delegate = delegate

    @property
    def read_timeout(self):
        return self.delegate.read_timeout

    async def initialize(self):
        await self.delegate.initialize()

    async def shutdown(self):
        await self.delegate.shutdown()

    @staticmethod
    def _make_silent(url, request_data):
        """S1: while the broker's bridge session is open, every send* to that chat is silent."""
        try:
            endpoint = urlparse(url).path.rsplit("/", 1)[-1]
            if not endpoint.startswith("send") or request_data is None:
                return
            data = request_data.parameters
            if data.get("disable_notification") in (True, "true", "True"):
                return
            broker_id = int(data.get("chat_id"))
            if bridge_db.active_channel(broker_id) is None:
                return
            request_data._parameters = [
                p for p in request_data._parameters if p.name != "disable_notification"]
            request_data._parameters.append(RequestParameter.from_input("disable_notification", True))
        except Exception:
            log.debug("bridge silent copy failed", exc_info=True)

    async def do_request(self, url, method, request_data=None, **kwargs):
        self._make_silent(url, request_data)
        result = await self.delegate.do_request(
            url, method, request_data=request_data, **kwargs)
        try:
            endpoint = urlparse(url).path.rsplit("/", 1)[-1]
            data = request_data.parameters if request_data else {}
            if (_suppressed.get() or endpoint not in _TEXT_ENDPOINTS
                    or not isinstance(data, dict)):
                return result
            broker_id = int(data.get("chat_id"))
            channel = bridge_db.active_channel(broker_id)
            if channel is None:
                return result
            text, options = relay_content(data)
            if not text:
                return result
            status, payload = result
            if int(status) < 200 or int(status) >= 300:
                return result
            mid = _result_message_id(payload, data.get("message_id"))
            bridge_db.add_relay(broker_id, channel, text, options, mid)
        except Exception:
            log.debug("bridge relay capture failed", exc_info=True)
        return result


def wrap_builder_request(builder) -> None:
    """Install the relay around the already selected broker Bot API request."""
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, RelayRequest):
        builder._request = RelayRequest(current)
