"""ERR1-CLEAN gate round 4 (NEW, G5): the bot answers the same field errors as the mini app
with the broker's own pronoun (owner rule 23/10: chị -> chị, anh -> anh, never chosen -> bạn;
bot = mini app).

Measured on Codex round 4: the web handlers pass the broker to the shared text functions
(webapp/api_clients_deals.py _client_field_error, webapp/api.py update_listing), but the bot
helpers feat_clients._client_field_error_message and feat_intake.bot_field_error_message call
them without a broker, so a broker who chose anh or chị reads "bạn" in the bot (main read
"anh") while the mini app says "anh"/"chị". bot.py _handle_contact_edit was fixed by the gate
(one argument); the two helpers have 17 callers and are left for lane ERR1-CLEAN2 as strict
xfails. Path (R7): the real bot handlers on a real temp database; only Telegram objects are fakes.
"""
import asyncio
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from core import config
import db
import db.brokers as brokers
import db.client_rules as client_rules
import db.listing_rules as listing_rules

CASES = [("chị", 7801), ("anh", 7802)]


@pytest.fixture()
def fresh(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "bot_pronoun.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


def _broker(uid, pronoun):
    db.get_or_create_broker(uid, f"u{uid}", f"User {uid}")
    db.update_broker(uid, pronoun=pronoun)
    assert db.get_broker(uid).get("pronoun") == pronoun


def _message():
    return SimpleNamespace(reply_text=AsyncMock(), chat_id=1)


def _sent(msg):
    assert msg.reply_text.await_count == 1, msg.reply_text.await_args_list
    call = msg.reply_text.await_args
    return call.args[0] if call.args else call.kwargs.get("text")


@pytest.mark.parametrize("pronoun,uid", CASES, ids=["chi", "anh"])
def test_bot_contact_refusal_uses_the_broker_pronoun(fresh, pronoun, uid):
    import bot
    _broker(uid, pronoun)
    msg = _message()
    update = SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=msg)
    asyncio.run(bot._handle_contact_edit(update, SimpleNamespace(user_data={}), "phone", "abc"))
    text = _sent(msg)
    # bot = mini app: same shared function, same broker (webapp/api_clients_deals.py update_profile_api)
    assert text == brokers.contact_refusal_text("phone", "bad_phone", uid), text
    assert f" {pronoun} " in text and "bạn" not in text, text


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ERR1-CLEAN2: feat_intake.bot_field_error_message passes no broker, the bot says bạn")
@pytest.mark.parametrize("pronoun,uid", CASES, ids=["chi", "anh"])
def test_bot_listing_field_error_uses_the_broker_pronoun(fresh, pronoun, uid):
    from listings import feat_refresh
    _broker(uid, pronoun)
    msg = _message()
    update = SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=msg)
    # listing 987654 does not exist: edit_listing_field is refused -> FieldError(price_vnd, required)
    asyncio.run(feat_refresh._handle_refresh_discount(update, SimpleNamespace(user_data={}),
                                                       {"listing_id": 987654}, "11tr"))
    text = _sent(msg)
    # the mini app answers the same field error with listing_error_text(..., broker_id) (webapp/api.py update_listing)
    assert text == listing_rules.listing_error_text("price_vnd", "required", broker_id=uid), text


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ERR1-CLEAN2: feat_clients._client_field_error_message passes no broker, the bot says bạn")
@pytest.mark.parametrize("pronoun,uid", CASES, ids=["chi", "anh"])
def test_bot_client_field_error_uses_the_broker_pronoun(fresh, pronoun, uid):
    from broker_clients import feat_clients
    _broker(uid, pronoun)
    msg = _message()
    addc = {"name": "", "requirements_raw": "", "step": "urg"}
    asyncio.run(feat_clients._finish_add_client(msg, SimpleNamespace(user_data={"adding_client": addc}),
                                                uid, addc, "normal", pronoun))
    text = _sent(msg)
    # the mini app answers the same error with client_error_text(..., broker_id) (webapp/api_clients_deals.py _client_errors)
    errors = client_rules.validate_client_fields({"name": "", "requirements_raw": ""}, creating=True)
    assert errors, errors
    assert text == client_rules.client_error_text(errors[0].field, errors[0].reason, uid), text
