"""RUIFIX9 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_ruifix9.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
Worlds are borrowed from RUIFIX8 (matchcode fresh temp DB; renterui6 / s9one CB3 world with fake bots).
"""
import asyncio
import pathlib
import sys
import types

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("ruifix8", "ruifix7", "matchcode", "renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone",
            "s5s12", "cb3", "contactlog", "clientbot", "compare", "deal30", "groupb"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import rf8_harness  # noqa: E402,F401
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402


class Msg(FakeMessage):
    """A chat message with its own id and an optional reply_to_message, as Telegram sends them."""
    _ids = [1000]

    def __init__(self, env, chat, user, text=None, reply_to=None, log=None):
        super().__init__(env, chat, user, text=text)
        Msg._ids[0] += 1
        self.message_id = Msg._ids[0]
        self.reply_to_message = reply_to
        self._log = log if log is not None else []

    async def reply_text(self, text, reply_markup=None, **_k):
        self.env.out.append({"kind": "reply", "uid": self.chat.id, "text": text, "markup": reply_markup})
        sent = Msg(self.env, self.chat, self.from_user, text=text, log=self._log)
        self._log.append(sent)
        return sent


class Renter:
    """One renter whose context (user_data) lives across updates, as in python-telegram-bot."""

    def __init__(self, sess, uid):
        self.sess, self.uid = sess, uid
        self.out = sess.tapper.out
        self.sent = []                                   # bot messages sent through reply_text, in order
        self.ctx = types.SimpleNamespace(bot=FakeBot(sess.tapper), user_data={}, chat_data={}, application=None, args=[])
        self.screen = self._msg("verdict screen")        # the bot message that carried the buttons

    def _msg(self, text, reply_to=None):
        return Msg(self.sess.tapper, FakeChat(self.uid), FakeUser(self.uid, "vi"), text=text, reply_to=reply_to,
                   log=self.sent)

    def _run(self, fn, update):
        self.sess.rw.bind()
        start = len(self.out)
        asyncio.run(fn(update, self.ctx))
        return self.out[start:]

    def tap(self, data):
        from renter import feat_renter
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        return self._run(feat_renter.on_callback,
                         FakeUpdate(user, chat, query=FakeQuery(self.sess.tapper, data, user, self.screen)))

    def say(self, text, reply_to=None):
        from renter import feat_renter
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        return self._run(feat_renter.on_text, FakeUpdate(user, chat, message=self._msg(text, reply_to)))

    def command(self, name):
        from renter import feat_renter
        user, chat = FakeUser(self.uid, "vi"), FakeChat(self.uid)
        return self._run(getattr(feat_renter, "on_" + name),
                         FakeUpdate(user, chat, message=self._msg("/" + name)))
