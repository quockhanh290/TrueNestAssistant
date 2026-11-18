"""RENTERFIX1 (walk 17/11) K5, K6: the renter bot's text and /my answers. Behaviour only, no wording pinned."""
import asyncio
import pathlib
import sqlite3
import sys
import types
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9"):
    sys.path.insert(0, str(_ACC / _sub))

from cb3_harness import app, prod, rw  # noqa: E402,F401
from cb_harness import FakeBot as TgBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser, SAMPLES  # noqa: E402

UID = 885000


class Env:
    def __init__(self, rw):
        self.rw, self.out, self.ud = rw, [], {}
        self.answers = []

    def _run(self, fn, update):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=TgBot(self), user_data=self.ud, chat_data={}, application=None, args=[],
                                    job_queue=None)
        start = len(self.out)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        return self.out[start:]

    def say(self, text, code="en"):
        user, ch = FakeUser(UID, code), FakeChat(UID)
        return self._run("on_text", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text=text)))

    def cmd(self, name, code="en"):
        user, ch = FakeUser(UID, code), FakeChat(UID)
        return self._run({"start": "on_start", "my": "on_my"}[name],
                         FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/" + name)))

    def tap(self, data, code="en"):
        user, ch = FakeUser(UID, code), FakeChat(UID)
        msg = FakeMessage(self, ch, user, text="old")
        return self._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(self, data, user, msg)))


def datas(entries):
    out = []
    for e in entries:
        for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def _mode_menu(entries):
    return any(d.startswith("rb:mode:") for d in datas(entries))


# ---- K5 -------------------------------------------------------------------------------------------------------------

def test_k5_first_junk_gets_one_redirect_line_and_the_menu(rw):
    env = Env(rw)
    out = env.say("hello")
    assert len(out) == 1 and _mode_menu(out)
    menu_only = prod("renter.renter_text").get("mode_prompt", "en")
    assert out[0]["text"].strip() != menu_only.strip() and menu_only in out[0]["text"], "a line before the menu"


def test_k5_repeated_junk_is_not_met_with_the_menu_again(rw):
    env = Env(rw)
    env.say("hello")
    for word in ("hello", "asdf", "BUY CHEAP WATCHES http://x.com/a now!!!"):
        out = env.say(word)
        assert len(out) == 1, out
        assert not _mode_menu(out), word
        assert datas(out) == [], "plain sentence, no buttons"


def test_k5_real_demand_after_junk_still_works(rw):
    env = Env(rw)
    env.say("hello")
    env.say("asdf")
    out = env.say(SAMPLES["en"][0])
    assert any(d.startswith("rb:ok:") for d in datas(out)), "a real request is read as before"


def test_k5_junk_redirect_exists_in_all_five_languages():
    t = prod("renter.renter_text")
    lines = {lang: t.get("junk_redirect", lang) for lang in ("en", "vi", "ko", "zh", "ru")}
    assert len(set(lines.values())) == 5 and all(lines.values())


# ---- K6 -------------------------------------------------------------------------------------------------------------

def _open_request(env):
    out = env.say(SAMPLES["en"][0])
    ok = next(d for d in datas(out) if d.startswith("rb:ok:"))
    env.tap(ok)


def _expire_without_sweep(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET expires_at=?", (rw.clock.t - 60,))
        conn.commit()


def test_k6_request_past_its_end_date_does_not_say_zero_days(rw):
    env = Env(rw)
    _open_request(env)
    _expire_without_sweep(rw)
    out = env.cmd("my")
    body = out[0]["text"]
    assert "Days left" not in body and "left: 0" not in body, body


def test_k6_empty_my_offers_a_new_request_button_that_starts_one(rw):
    env = Env(rw)
    out = env.cmd("my")
    assert len(out) == 1
    new = [d for d in datas(out) if d.startswith("rb:new")]
    assert new, datas(out)
    out = env.tap(new[0])
    assert _mode_menu(out)
