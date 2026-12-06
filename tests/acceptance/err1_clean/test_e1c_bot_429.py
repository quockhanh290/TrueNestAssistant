"""ERR1-CLEAN acceptance, owner answers Q5 and Q7 (23/10): the bot shows the same
line as the mini app when a broker reaches the hourly limit, from the same
single domain source: the data is kept, and the real strike level.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Owner rule: chị -> chị, anh -> anh, never chosen -> bạn. The line holds
"những gì <p> đã nhập vẫn còn" and, for a fresh broker, strike level 1
(warning 1/3, next one locks 1 hour); never "không bị phạt"
Sources (rule R8):
  feat_intake.py:94-110 on_new_listing_prompt and feat_write.py:646-658
  on_write_new: both answer a refused gate with refusal["text_vi"] only.
  db/listing_rules.py:123-133 listing_create_gate: the one source of that text.
Path (rule R7): the real bot handlers run against a real temp database where
the broker already used this hour's allowance; only the Telegram objects are
fakes, and the text the handler sends is read back.
The typed listing text (bot.py:858-866) is covered in test_e1c_strike.py.
"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import e1c_pron_harness as P
from intake import feat_intake
from listings import feat_write

CASES = [("chị", "chị", 7651), ("anh", "anh", 7652), (None, "anh/chị", 7653)]
SITES = {"new_listing_button": feat_intake.on_new_listing_prompt,
         "write_new_button": feat_write.on_write_new}


def _press(handler, uid):
    q = SimpleNamespace(answer=AsyncMock(), from_user=SimpleNamespace(id=uid),
                        edit_message_text=AsyncMock(), message=SimpleNamespace(chat_id=uid))
    update = SimpleNamespace(callback_query=q, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid), message=None)
    ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace())
    asyncio.run(handler(update, ctx))
    assert q.edit_message_text.await_count == 1, q.edit_message_text.await_args_list
    call = q.edit_message_text.await_args
    return call.args[0] if call.args else call.kwargs.get("text")


@pytest.mark.parametrize("site", list(SITES))
@pytest.mark.parametrize("pronoun,word,uid", CASES, ids=["chi", "anh", "unset"])
def test_bot_hour_limit_reply_has_the_fixed_line(monkeypatch, tmp_path, site, pronoun, word, uid):
    P.fresh_db(monkeypatch, tmp_path, f"e1c_bot_{site}_{uid}.db")
    P.make_broker(uid, pronoun)
    limit = P.fill_hour_limit(uid)
    text = _press(SITES[site], uid) or ""
    assert str(limit) in text, text                                 # guard: the hourly refusal was sent
    P.assert_strike_line(text, word, 1)
    P.assert_pronoun(text, pronoun)
