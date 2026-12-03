"""RENTERFIX5 (walk 17/11) K3, T1: renter bot text answers. Behaviour only, no wording pinned."""
import asyncio
import pathlib
import sys
import types

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9"):
    sys.path.insert(0, str(_ACC / _sub))

from cb3_harness import app, prod, rw  # noqa: E402,F401
import re  # noqa: E402

import pytest  # noqa: E402

from test_cb3_gate_r4 import scene_booked, scene_declined, scene_prep_evening, scene_prep_soon, ticks  # noqa: E402
from cb_harness import FakeBot as TgBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser, SAMPLES  # noqa: E402

LANGS = ("en", "vi", "ko", "zh", "ru")


class Env:
    def __init__(self, rw, uid=886000):
        self.rw, self.out, self.ud, self.uid = rw, [], {}, uid

    def _run(self, fn, update):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=TgBot(self), user_data=self.ud, chat_data={}, application=None, args=[],
                                    job_queue=None)
        start = len(self.out)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        return self.out[start:]

    def say(self, text, code="en"):
        user, ch = FakeUser(self.uid, code), FakeChat(self.uid)
        return self._run("on_text", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text=text)))

    def start(self, code="en"):
        user, ch = FakeUser(self.uid, code), FakeChat(self.uid)
        return self._run("on_start", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/start")))


def datas(entries):
    out = []
    for e in entries:
        for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def _mode_menu(entries):
    return any(d.startswith("rb:mode:") for d in datas(entries))


# ---- K3: a full request that nothing could read says so, and keeps the menu --------------------------------------------

def test_k3_unreadable_full_request_gets_a_line_before_the_menu_every_time(rw, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    t = prod("renter.renter_text")
    for n, lang in enumerate(("ko", "zh", "ru")):
        env = Env(rw, 886100 + n)
        menu_only = t.get("mode_prompt", lang).strip()
        for _ in range(2):          # twice in a row: the second one is not met with the off-topic sentence
            out = env.say(SAMPLES[lang][0], lang)
            assert len(out) == 1 and _mode_menu(out), (lang, out)
            body = out[0]["text"]
            assert menu_only in body and body.strip() != menu_only, lang


def test_k3_the_unread_line_is_not_the_junk_line_and_exists_in_five_languages():
    t = prod("renter.renter_text")
    lines = {lang: t.get("unread_request", lang) for lang in LANGS}
    assert len(set(lines.values())) == 5 and all(lines.values())
    assert all(lines[lang] != t.get("junk_redirect", lang) for lang in LANGS)


def test_k3_readable_request_is_untouched(rw, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env = Env(rw)
    out = env.say(SAMPLES["en"][0])
    assert any(d.startswith("rb:ok:") for d in datas(out))


# ---- T1: /start has nothing to finalise yet -----------------------------------------------------------------------------

def test_t1_start_does_not_ask_to_finalise_but_the_confirm_step_does(rw, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    t = prod("renter.renter_text")
    for n, lang in enumerate(LANGS):
        env = Env(rw, 886200 + n)
        body = env.start(lang)[0]["text"]
        assert t.get("edit_note_temp", lang) not in body and t.get("edit_note_miniapp", lang) not in body, lang
    env = Env(rw, 886300)
    confirm = env.say(SAMPLES["en"][0], "en")[0]["text"]
    assert t.get("edit_note_temp", "en") in confirm or t.get("edit_note_miniapp", "en") in confirm


# ---- T3: one spelling of the agent's name in every message, and no particle glued to it --------------------------

_PARTICLE = re.compile(r"\([가-힣]\)")


@pytest.mark.parametrize("scene", [scene_booked, scene_prep_evening, scene_prep_soon],
                         ids=["booked", "prep_evening", "prep_soon"])
@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru", "vi"])
def test_t3_agent_name_keeps_its_spelling_and_has_no_choosable_particle(app, rw, scene, lang):
    scene(app, rw, lang, False)
    told = rw.told(ticks(rw, rw.bot()))
    named = [t for t in told if re.search(r"Linh\s+Tr", t)]
    assert named, told
    for t in named:
        assert "Linh Trần" in t, t                       # the spelling of the source data
        assert not _PARTICLE.search(t), t                 # no "와(과)" style choice left to the reader


# ---- T4: the declined notice says what to do next, without naming the agent ----------------------------------------

@pytest.mark.parametrize("lang", ["en", "vi", "ko", "zh", "ru"])
def test_t4_declined_notice_has_a_next_step_and_no_name(app, rw, lang):
    t = prod("renter.renter_text")
    scene_declined(app, rw, lang, False)
    calls = rw.told_calls(ticks(rw, rw.bot()))
    declined = [c for c in calls if t.get("notice_declined", lang) in c["text"]]
    assert len(declined) == 1, [c["text"] for c in calls]
    body = declined[0]["text"]
    assert t.get("notice_declined_next", lang) in body
    assert "Tuấn" not in body and "Tuan" not in body
    markup = declined[0]["kw"].get("reply_markup")
    assert any("/offers/" in (getattr(b.web_app, "url", "") if getattr(b, "web_app", None) else "")
               for row in markup.inline_keyboard for b in row)


# ---- T2: "moving in November 1" is read, and the date shows as dd/mm ------------------------------------------------

@pytest.mark.parametrize("phrase", ["moving in November 1", "moving in on Nov 1st", "I move in November 1",
                                    "move-in November 1"])
def test_t2_english_move_in_month_day_is_read(phrase):
    import datetime as dt
    from broker_clients import client_request as cr
    now = dt.datetime(2026, 10, 20, 12, 0)
    got = cr.parse_client_request("2 bedroom in Son Tra under 15 million, " + phrase, reference_time=now)
    assert got.get("move_in") == "2026-11-01", got


def test_t2_confirm_summary_shows_the_day_and_month_not_the_iso_date(rw, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    for n, lang in enumerate(("en", "vi")):
        env = Env(rw, 886400 + n)
        body = env.say(SAMPLES[lang][0], lang)[0]["text"]
        # Khanh quyết 03/12: "đầu tháng 11" said on 3/11 (harness clock) is today, 03/11, not the past 01/11.
        assert re.search(r"\b03/11\b", body), body
        assert not re.search(r"\d{4}-\d{2}-\d{2}", body), body
