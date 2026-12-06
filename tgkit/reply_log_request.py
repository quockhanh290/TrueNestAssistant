"""PILOTLOG (06/12): the ONE point where the broker bot's outgoing messages are recorded (db.pilot_log.bot_reply_log).

Wraps the Bot API transport like intake.bridge_relay.RelayRequest and core.group_intake.GroupMidRequest: every call
of the broker bot (handlers, jobs, outbox, error handler) goes through do_request, so no send site is touched.
Only an answer with HTTP 200 is recorded (a refused or failed send never reached the broker); a send the rate
limiter's group gate replaced by a stand-in never reaches this layer. The rule of what counts as a reply lives in
db.pilot_log.reply_from_request. Recording never changes the request, the answer or raises.
"""
import logging
from urllib.parse import urlparse

from telegram.request import BaseRequest

from db import pilot_log

log = logging.getLogger(__name__)


class ReplyLogRequest(BaseRequest):
    def __init__(self, delegate):
        self.delegate = delegate

    @property
    def read_timeout(self):
        return self.delegate.read_timeout

    async def initialize(self):
        await self.delegate.initialize()

    async def shutdown(self):
        await self.delegate.shutdown()

    async def do_request(self, url, method, request_data=None, **kwargs):
        result = await self.delegate.do_request(url, method, request_data=request_data, **kwargs)
        try:
            if request_data is not None and result and result[0] == 200:
                endpoint = urlparse(url).path.rsplit("/", 1)[-1]
                hit = pilot_log.reply_from_request(endpoint, request_data.parameters)
                if hit is not None:
                    chat_id, kind, text = hit
                    pilot_log.record_reply(chat_id, chat_id, kind, text)
        except Exception:  # noqa: BLE001 - the log never breaks a send
            log.debug("reply log failed", exc_info=True)
        return result


def wrap_builder_request(builder) -> None:
    """Install the recorder around the broker bot's already selected request (not get_updates)."""
    current = getattr(builder, "_request", None)
    if current is not None and not isinstance(current, ReplyLogRequest):
        builder._request = ReplyLogRequest(current)
