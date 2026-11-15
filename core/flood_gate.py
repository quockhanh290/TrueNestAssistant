"""Per-person message flood gate shared by the Telegram bots.

SECFIX15b M11 (renter bot, 20 messages/minute, every message counts) and BROKERFLOOD (Khanh 16/11: broker bot,
60 messages/minute, one album counts once so a broker forwarding albums is not cut).

A FloodGate sits in a handler group that runs before every other group and matches ONLY a message over the
limit, so a normal message still reaches the handler that matches it first. The bot's own callback tells the
person (at most once per window, via FloodCounter.notice_due) and raises ApplicationHandlerStop.
"""
from telegram.ext import BaseHandler

from core.rate_window import SlidingWindow


class FloodCounter:
    def __init__(self, limit, clock, *, window=60, album_as_one=False, max_keys=20000):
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
        now = self._clock()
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
