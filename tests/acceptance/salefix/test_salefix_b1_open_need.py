"""B1 — typing a new need while one is open: say why nothing new was made, and offer "Close request".

Spec: .coord/clientbot/salefix-spec.md B1. NEW TEXT KEY proposed (Codex must use this exact name, add it to
renter_text.KINDS and to all five language tables, no placeholders in it):
    open_need_first   "You already have an open request. To search for something else, close this one first."
The reply to the new text must contain that sentence (renter_text.get("open_need_first", lang)) and a button with
callback data "rb:close:<request id>". Nothing new may be saved (no second request, no draft).
"""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import env, lang_ok, prod
from cb_harness import FULL_EN, FULL_VI, data_with, buttons  # noqa: F401

LANGS5 = ("vi", "en", "ru", "zh", "ko")


def key_text(lang):
    rt = prod("renter.renter_text")
    try:
        return rt.get("open_need_first", lang)
    except KeyError:
        raise AssertionError("text key open_need_first does not exist yet (B1)") from None


@pytest.mark.parametrize("lang", LANGS5)
def test_the_key_exists_in_every_language_and_is_in_that_language(lang):
    value = key_text(lang)
    assert value.strip() and "{" not in value, value
    assert lang_ok(value, lang), f"{lang}: {value!r}"


@pytest.mark.parametrize("lang,first,second", [("vi", FULL_VI, FULL_VI), ("en", FULL_EN, FULL_EN)])
def test_a_new_text_with_an_open_need_explains_and_offers_close(env, lang, first, second):
    uid = 88001001
    rid = env.post(uid, first, code=lang)
    out = env.say(uid, second, code=lang)
    assert out, "the bot said nothing"
    body = "\n".join(e["text"] or "" for e in out)
    # Copy 07/12 (approved table): the line now quotes the open need's summary, so check both halves around it.
    head, tail = key_text(lang).split("—", 1)
    assert head in body and tail in body, f"no explanation that the open need must be closed first: {body[:300]!r}"
    assert data_with(out, "rb:close:" + rid), "no Close request button on the reply"
    assert len(env.reqs(uid)) == 1 and env.draft(uid) is None, "a new need or draft was created"
