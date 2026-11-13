"""REQSPECS-CLEAN acceptance: the bot's typed answer to the pet question uses the
shared pet reader (owner Q5, 23/10), with the same result as the mini app.

Written by the gate (round 0). Codex must not edit this file (R21).
Real paths (R7): feat_intake._handle_answer with an awaiting pet_policy question
(the path at feat_intake.py:1972-1990), and POST /api/listings/parse through a
loopback test server on a free port. Synthetic phrases only.

On 4c61fa0 the handler has its own word table: anything that is not a code or one
of seven short words is refused and nothing is stored.
"""
import asyncio
from types import SimpleNamespace

import pytest

from core import config
import db
from intake import feat_intake
from parity_helpers import web_call

UID = 4823021
BASE = {"price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "min_lease_months": 1, "deposit_months": 1}

FREE_TEXT = [
    ("không pet", "not_allowed"),
    ("no pets", "not_allowed"),
    ("pets not allowed", "not_allowed"),
    ("cấm nuôi thú cưng", "not_allowed"),
    ("cho nuôi mèo", "allowed"),
    ("pets welcome", "allowed"),
    ("small dog ok", "small_only"),
    ("pets negotiable", "ask"),
]
# Short answers accepted on 4c61fa0 and pinned by
# tests/test_required_listing_specs.py:445-454; they must keep working.
SHORT = [("không", "not_allowed"), ("có", "allowed"), ("chưa rõ", "ask"),
         ("not_allowed", "not_allowed")]
# Must stay unanswered: no pet policy in the text (R17, empty beats false).
REFUSED = ["giá 10tr", "thú cưng", "không hút thuốc"]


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
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "rc_typed.db"))
    db.init_db()
    db.get_or_create_broker(UID, "rctyped", "RC Typed")


def _answer(text):
    lid = db.create_listing(UID, parsed=dict(BASE), photo_file_ids=["p"], status="pending_info")
    replies = []
    update = SimpleNamespace(effective_user=SimpleNamespace(id=UID),
                             effective_chat=SimpleNamespace(id=UID), message=_Message(replies))
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    awaiting = {"listing_id": lid, "field": "pet_policy", "remaining": []}
    asyncio.run(feat_intake._handle_answer(update, ctx, awaiting, text))
    return db.get_listing(lid)["parsed"].get("pet_policy"), replies


def _web(text):
    status, body = web_call("POST", "/api/listings/parse", {"text": text}, UID)
    assert status == 200, body
    return body["fields"].get("pet_policy")


@pytest.mark.parametrize("text, expected", FREE_TEXT, ids=[t for t, _ in FREE_TEXT])
def test_rc_typed_pet_answer_is_read_like_the_web(text, expected):
    stored, replies = _answer(text)
    assert stored == expected, replies  # PINNED: red on 4c61fa0
    # Parity: the mini app parse route reads the same free text the same way.
    assert _web(text) == expected


def test_rc_typed_pet_answer_keeps_short_answers_and_refuses_non_answers():
    # First line is a must-read free-text answer (red on 4c61fa0); the rest are
    # guards that hold today and must still hold after the fix.
    assert _answer("không pet")[0] == "not_allowed"  # PINNED: red on 4c61fa0
    for text, expected in SHORT:
        assert _answer(text)[0] == expected, text
    for text in REFUSED:
        stored, replies = _answer(text)
        assert stored is None, text
        # feat_intake.py:1986 asks again ("... chọn chính sách thú cưng giúp em nhé?");
        # the form of address is left to the voice work, so only the question is checked.
        assert len(replies) == 1 and "chính sách thú cưng" in replies[0], (text, replies)
