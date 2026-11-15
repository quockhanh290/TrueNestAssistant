"""PET-Q7 acceptance: the bot and the mini app read the four new shapes the same way.

Written by the gate (round 0). Codex must not edit this file (R21).
Real paths only (R7), the same four entry points as REQSPECS-CLEAN
(tests/acceptance/reqspecs_clean/test_rc_pet_parity.py and test_rc_pet_typed_answer.py):
  1. bot paste: feat_intake._process_buffer (calls parser.parse_listing);
  2. mini app: POST /api/listings/parse through a loopback test server
     (webapp/server.py routes it to webapp/api_clients_deals.parse_text_api);
  3. bot edit field pet_friendly: feat_listings._validate_edit (feat_listings.py:1080-1084);
  4. bot typed answer to the pet question: feat_intake._handle_answer, field pet_policy
     (feat_intake.py:2138-2156 on 2d7f582; after REQSPECS-CLEAN it calls
     parser.parse_pet_answer, which falls back to parser.parse_pet).
No PET-Q7 rule may live in any of these handlers (R24): one shared reader.
Synthetic phrases only.
"""
import asyncio
from types import SimpleNamespace

import pytest

from core import config
import db
from intake import feat_intake
from parity_helpers import bot_call, web_call

UID = 4823071
TEMPLATE = "Cho thuê căn hộ 2PN Sơn Trà, giá 10tr, 0905123456. {phrase}"
BASE = {"price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "min_lease_months": 1, "deposit_months": 1}
CASES = [
    ("phí thú cưng 200k/tháng", "allowed"),
    ("pets: +300k/month", "allowed"),
    ("pets considered", "ask"),
    ("pet friend ly", "allowed"),
    ("accept small, clean pets", "small_only"),
    # owner answers 23/10 (round 0b), see test_pq7_owner_answers.py
    ("pet friendl", "allowed"),
    ("n**o pets**", "not_allowed"),
    ("small, clean pets are welcome", "small_only"),
    ("no pet fee", "allowed"),
    ("cọc thú cưng 1tr", "allowed"),
    ("thú cưng sẽ được xem xét", "ask"),
]


class _Message:
    def __init__(self, sink):
        self.sink = sink

    async def reply_text(self, text, *args, **kwargs):
        self.sink.append(text)


class _Bot:
    async def send_message(self, *args, **kwargs):
        return None


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "pq7.db"))
    db.init_db()
    db.get_or_create_broker(UID, "pq7", "PQ7 Broker")


def _bot_paste(text, monkeypatch):
    real_sleep = asyncio.sleep
    monkeypatch.setattr(feat_intake.asyncio, "sleep", lambda *_: real_sleep(0))

    async def intake(update, ctx):
        await feat_intake._process_buffer(UID, {"chat_id": UID, "texts": [text],
                                                "photos": ["photo"]}, ctx)

    before = {r["id"] for r in db.list_broker_listings(UID, limit=50)}
    asyncio.run(bot_call(intake, UID, text="go"))
    rows = [r for r in db.list_broker_listings(UID, limit=50) if r["id"] not in before]
    assert len(rows) == 1, rows
    return rows[0]["parsed"].get("pet_policy")


def _web_parse(text):
    status, body = web_call("POST", "/api/listings/parse", {"text": text}, UID)
    assert status == 200, body
    return body["fields"].get("pet_policy")


def _bot_edit(text):
    from listings import feat_listings
    value, _error = feat_listings._validate_edit("pet_friendly", text)
    return value


def _bot_typed(text):
    lid = db.create_listing(UID, parsed=dict(BASE), photo_file_ids=["p"], status="pending_info")
    replies = []
    update = SimpleNamespace(effective_user=SimpleNamespace(id=UID),
                             effective_chat=SimpleNamespace(id=UID), message=_Message(replies))
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    awaiting = {"listing_id": lid, "field": "pet_policy", "remaining": []}
    asyncio.run(feat_intake._handle_answer(update, ctx, awaiting, text))
    return db.get_listing(lid)["parsed"].get("pet_policy")


@pytest.mark.parametrize("phrase, expected", CASES, ids=[c[0] for c in CASES])
def test_pq7_bot_paste_web_edit_and_typed_answer_agree(phrase, expected, monkeypatch):
    text = TEMPLATE.format(phrase=phrase)
    got = (_bot_paste(text, monkeypatch), _web_parse(text), _bot_edit(phrase), _bot_typed(phrase))
    # PINNED: red on 2d7f582 (the typed answer refuses free text) and on the
    # REQSPECS reference (all four read empty).
    assert got == (expected,) * 4, got


def test_pq7_guards_agree_on_bot_and_web(monkeypatch):
    # R17 guards through the real paths: a phone after a pet word and a negated fee
    # line must not become allowed anywhere.
    assert _bot_typed("pets considered") == "ask"  # PINNED: red on 2d7f582 and on the REQSPECS reference
    for phrase, expected in [("pets +0905123456", None), ("No pets, so no pet fee", "not_allowed")]:
        text = "Cho thuê căn hộ 2PN Sơn Trà, giá 10tr. " + phrase
        assert _web_parse(text) == expected, phrase
        assert _bot_paste(text, monkeypatch) == expected, phrase
        assert _bot_edit(phrase) == expected, phrase
