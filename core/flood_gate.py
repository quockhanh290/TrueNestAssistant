"""Per-person message flood gate shared by the Telegram bots.

SECFIX15b M11 (renter bot, 20 messages/minute, every message counts) and BROKERFLOOD (Khanh 16/11: broker bot,
60 messages/minute, one album counts once so a broker forwarding albums is not cut).

A FloodGate sits in a handler group that runs before every other group and matches ONLY a message over the
limit, so a normal message still reaches the handler that matches it first. The bot's own callback tells the
person (at most once per window, via FloodCounter.notice_due) and raises ApplicationHandlerStop.

FLOODFIX (Khanh 16/11, measured on staging: 25 messages in 55 s, 23 answered with a limit of 20): a message is
counted at the time Telegram received it (message.date), not at the time the bot gets to it. A bot that works
through a backlog at 2-3 s per message otherwise slides its own window and lets extra messages through. A send
time in the future, or more than MAX_LAG seconds in the past (wrong clock), is clamped to the bot's own clock,
so a bad time can never open the gate wider.
"""
from datetime import datetime

from telegram.ext import BaseHandler

from core.rate_window import SlidingWindow

MAX_LAG = 600   # seconds; a backlog older than this is a clock problem, not a slow bot


def sent_time(message, now):
    """Telegram's receive time of ``message`` as epoch seconds, clamped into [now - MAX_LAG, now]."""
    date = getattr(message, "date", None)
    if not isinstance(date, datetime) or date.tzinfo is None:
        return now
    sent = date.timestamp()
    if sent > now or sent < now - MAX_LAG:
        return now
    return sent


class FloodCounter:
    def __init__(self, limit, clock, *, window=60, album_as_one=False, max_keys=20000, limit_fn=None):
        self._limit_fn = limit_fn       # ADMINSETTINGS: read each message, so an edit applies at once
        self.limit = int(limit)
        self.window = float(window)
        self._clock = clock
        self._album_as_one = bool(album_as_one)
        self._max_keys = int(max_keys)
        self._hits = SlidingWindow(self.limit, self.window, max_keys=self._max_keys)
        self._albums = {}      # (user id, media_group_id) -> (first seen, dropped)
        self._noticed = {}     # user id -> last notice time

    def over(self, update):
        """Count one incoming message of this person; True when it is over the limit (to be dropped)."""
        message = getattr(update, "message", None)
        user = getattr(update, "effective_user", None)
        if message is None or user is None:
            return False
        if self._limit_fn is not None:
            try:
                live = int(self._limit_fn())
            except Exception:
                live = self.limit
            if live != self.limit:
                self.limit = self._hits.limit = live
        now = sent_time(message, self._clock())
        group = getattr(message, "media_group_id", None) if self._album_as_one else None
        if group:
            key = (user.id, group)
            seen = self._albums.get(key)
            if seen is not None and now - seen[0] < self.window:
                return seen[1]          # the rest of an album follows the verdict of its first item
        dropped = not self._hits.hit(user.id, now)
        if group:
            self._albums[key] = (now, dropped)
            if len(self._albums) > self._max_keys:
                for k in [k for k, v in self._albums.items() if now - v[0] >= self.window]:
                    self._albums.pop(k, None)
        return dropped

    def notice_due(self, user_id):
        """True at most once per window per person: the moment to tell them they are too fast."""
        now = self._clock()
        if now - self._noticed.get(user_id, -1e18) < self.window:
            return False
        self._noticed[user_id] = now
        if len(self._noticed) > self._max_keys:
            for k in [k for k, t in self._noticed.items() if now - t >= self.window]:
                self._noticed.pop(k, None)
        return True

    def clear(self):
        self._hits.clear()
        self._albums.clear()
        self._noticed.clear()


class FloodGate(BaseHandler):
    """Handler that matches only a message over the counter's limit."""

    def __init__(self, counter, callback, exempt=None):
        super().__init__(callback)
        self.counter = counter
        self._exempt = exempt

    def check_update(self, update):
        if self._exempt is not None:
            user = getattr(update, "effective_user", None)
            if user is not None and self._exempt(user.id):
                return False
        return self.counter.over(update)
