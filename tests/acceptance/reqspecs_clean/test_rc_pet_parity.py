"""REQSPECS-CLEAN acceptance: bot and mini app read the same pet policy.

Written by the gate (round 0). Codex must not edit this file (R21).
Real paths only (R7): the bot intake buffer handler, the bot edit validator
and the HTTP parse route through a loopback test server on a free port.
Synthetic phrases only.
"""
import asyncio

import pytest

from core import config
import db
from parity_helpers import bot_call, web_call

UID = 4823001
TEMPLATE = "Cho thuê căn hộ 2PN Sơn Trà, giá 10tr, 0905123456. {phrase}"
CASES = [
    ("no pets", "not_allowed"),
    ("pets not allowed", "not_allowed"),
    ("cấm nuôi thú cưng", "not_allowed"),
    ("không được nuôi chó", "not_allowed"),
]
GUARDS = [
    ("no smoking, pets allowed", "allowed"),
    ("không hút thuốc, cho nuôi thú cưng", "allowed"),
]


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "rc_pet.db"))
    db.init_db()
    db.get_or_create_broker(UID, "rcpet", "RC Pet")


def _bot_intake(text, monkeypatch):
    from intake import feat_intake
    real_sleep = asyncio.sleep
    monkeypatch.setattr(feat_intake.asyncio, "sleep", lambda *_: real_sleep(0))

    async def intake(update, ctx):
        # feat_intake.py:355 parses the buffered text with parser.parse_listing.
        await feat_intake._process_buffer(UID, {"chat_id": UID, "texts": [text],
                                                "photos": ["photo"]}, ctx)

    asyncio.run(bot_call(intake, UID, text="go"))
    rows = db.list_broker_listings(UID, limit=10)
    assert len(rows) == 1, rows
    return rows[0]["parsed"].get("pet_policy")


def _web_parse(text):
    # webapp/server.py:286-287 routes POST /api/listings/parse to
    # webapp/api_clients_deals.py:23 parse_text_api, which returns fields.
    status, body = web_call("POST", "/api/listings/parse", {"text": text}, UID)
    assert status == 200, body
    return body["fields"].get("pet_policy")


def _bot_edit(text):
    # feat_listings.py:1080-1084: the bot edit field pet_friendly reads parse_pet.
    from listings import feat_listings
    value, _error = feat_listings._validate_edit("pet_friendly", text)
    return value


@pytest.mark.parametrize("phrase, expected", CASES, ids=[c[0] for c in CASES])
def test_rc_bot_and_web_store_not_allowed_for_negation(phrase, expected, monkeypatch):
    text = TEMPLATE.format(phrase=phrase)
    web = _web_parse(text)
    bot = _bot_intake(text, monkeypatch)
    edit = _bot_edit(phrase)
    assert (bot, web, edit) == (expected, expected, expected)  # PINNED: red on 4c61fa0


def test_rc_bot_and_web_keep_allowed_when_negation_is_about_something_else(monkeypatch):
    # R17 guard through the real paths. The first line is a must-read
    # negation (red on 4c61fa0); the guards must stay allowed after the fix.
    assert _web_parse(TEMPLATE.format(phrase="no pets")) == "not_allowed"  # PINNED: red on 4c61fa0
    for phrase, expected in GUARDS:
        assert _web_parse(TEMPLATE.format(phrase=phrase)) == expected, phrase
        assert _bot_edit(phrase) == expected, phrase
