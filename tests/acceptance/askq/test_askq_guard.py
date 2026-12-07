"""ASKQ: no phone / account / link in a renter question or a broker answer (spec 3, 1.3 step 4, 1.5; T8-T10).
One shared detector db.contact_guard.find_contact (named by the spec: bot = web, one function). Red on main 180d7e0a:
the module, the route and the table do not exist."""
import importlib

import pytest

from askq_harness import (  # noqa: F401
    ANSWER_BLOCKED, BLOCKED, C, E01_HEAD, L, M03, M04_PARTS, NOT_BLOCKED, RENTER_TG, ai, app, ask, ask_ok, asked_and_delivered,
    daisy, dump, ember, is_force_reply, one_home, ops, questions, reply_via_button, rw,
)


def find_contact():
    try:
        mod = importlib.import_module("db.contact_guard")
    except ImportError as exc:
        raise AssertionError("db/contact_guard.py does not exist yet (spec 3): %s" % exc) from None
    fn = getattr(mod, "find_contact", None)
    assert callable(fn), "db.contact_guard.find_contact missing (spec 3)"
    return fn


@pytest.mark.parametrize("text", BLOCKED)
def test_find_contact_catches(text):
    assert find_contact()(text), f"not caught: {text!r}"


@pytest.mark.parametrize("text", NOT_BLOCKED)
def test_find_contact_lets_through(text):
    assert not find_contact()(text), f"blocked by mistake: {text!r}"


# ---- T8 / T9 over the real route --------------------------------------------------------------------------------

@pytest.mark.parametrize("text", BLOCKED)
def test_t8_a_question_with_contact_is_refused_and_not_stored(app, rw, text):
    rid, key, _lid = one_home(app, rw)
    status, body = ask(app, rid, key, text=f"Anh ơi {text} nhé")
    assert status == 400 and body.get("error") == "contact_blocked", (status, body)
    assert C["C07"]["vi"] in dump(body), body
    assert questions(rw, rid) == []


def test_t8_refusal_is_in_the_renter_language(app, rw):
    rid, key, _lid = one_home(app, rw, lang="en")
    status, body = ask(app, rid, key, text="call me 0905 123 456")
    assert status == 400 and C["C07"]["en"] in dump(body), (status, body)
    assert questions(rw, rid) == []


@pytest.mark.parametrize("text", NOT_BLOCKED)
def test_t9_dates_prices_sizes_and_app_names_are_not_blocked(app, rw, text):
    rid, key, _lid = one_home(app, rw)
    status, body = ask(app, rid, key, text=text)
    assert status == 200, (text, status, body)
    assert len(questions(rw, rid)) == 1


# ---- T10: the broker's answer goes through the same check ------------------------------------------------------

@pytest.mark.parametrize("answer", ANSWER_BLOCKED)
def test_t10_a_broker_answer_with_contact_is_not_passed_on(app, rw, monkeypatch, answer):
    bot = daisy(rw)
    rid, key, _lid, m01 = asked_and_delivered(app, rw, bot)
    _tapped, replied = reply_via_button(bot, m01, answer, monkeypatch)
    to_broker = [c for c in replied if c["chat_id"] == L]
    assert any(all(p in c["text"] for p in M04_PARTS) for c in to_broker), [c["text"] for c in to_broker]
    assert any(is_force_reply(c) for c in to_broker), "M04 comes with a new ForceReply prompt"
    assert not any(M03 in c["text"] for c in to_broker)
    row = questions(rw, rid)[0]
    assert row["status"] == "sent_to_broker" and not row["answer_vi"], dict(row)
    ember(rw, bot)
    told = bot.texts_to(RENTER_TG)
    assert not any(E01_HEAD["vi"] in t or answer in t for t in told), told
