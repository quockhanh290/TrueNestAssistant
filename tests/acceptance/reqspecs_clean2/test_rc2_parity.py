"""REQSPECS-CLEAN2 acceptance: the four entry paths read the gap shapes the same way.

Written by the gate (round 0, 23/10/2026). Codex must not edit this file (R21).
Real paths only (R7), the same four entry points as
tests/acceptance/pet_q7/test_pq7_bot_web_parity.py:
  1. bot paste: feat_intake._process_buffer (calls parser.parse_listing);
  2. mini app: POST /api/listings/parse through a loopback test server
     (webapp/server.py -> webapp/api_clients_deals.parse_text_api);
  3. bot edit field: feat_listings._validate_edit (pet_friendly: feat_listings.py:1089 calls
     parser.parse_pet; min_lease_months: feat_listings.py:1097-1106 calls
     parser.parse_deposit_lease, then a plain number);
  4. bot typed answer: feat_intake._handle_answer (pet_policy: feat_intake.py:2138-2147 calls
     parser.parse_pet_answer; min_lease_months: feat_intake.py:2125-2137 calls
     parser.parse_deposit_lease, then a plain number).
No REQSPECS-CLEAN2 rule may live in any of these handlers (R24): the shared readers only.
Synthetic phrases only.
"""
import asyncio
from types import SimpleNamespace

import pytest

from core import config
import db
from intake import feat_intake
from parity_helpers import bot_call, web_call

UID = 4823072
TEMPLATE = "Cho thuê căn hộ 2PN Sơn Trà, giá 10tr, 0905123456.\n{phrase}"
BASE = {"price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "deposit_months": 1}
NBSP = " "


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
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "rc2.db"))
    db.init_db()
    db.get_or_create_broker(UID, "rc2", "RC2 Broker")


def _bot_paste(text, field, monkeypatch):
    real_sleep = asyncio.sleep
    monkeypatch.setattr(feat_intake.asyncio, "sleep", lambda *_: real_sleep(0))

    async def intake(update, ctx):
        await feat_intake._process_buffer(UID, {"chat_id": UID, "texts": [text],
                                                "photos": ["photo"]}, ctx)

    before = {r["id"] for r in db.list_broker_listings(UID, limit=50)}
    asyncio.run(bot_call(intake, UID, text="go"))
    rows = [r for r in db.list_broker_listings(UID, limit=50) if r["id"] not in before]
    assert len(rows) == 1, rows
    return rows[0]["parsed"].get(field)


def _web_parse(text, field):
    status, body = web_call("POST", "/api/listings/parse", {"text": text}, UID)
    assert status == 200, body
    return body["fields"].get(field)


def _bot_edit(text, field):
    from listings import feat_listings
    value, _error = feat_listings._validate_edit(field, text)
    return value


def _bot_typed(text, field):
    lid = db.create_listing(UID, parsed=dict(BASE), photo_file_ids=["p"], status="pending_info")
    replies = []
    update = SimpleNamespace(effective_user=SimpleNamespace(id=UID),
                             effective_chat=SimpleNamespace(id=UID), message=_Message(replies))
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    awaiting = {"listing_id": lid, "field": field, "remaining": []}
    asyncio.run(feat_intake._handle_answer(update, ctx, awaiting, text))
    return db.get_listing(lid)["parsed"].get(field)


def _four(phrase, stored_field, edit_field, monkeypatch):
    text = TEMPLATE.format(phrase=phrase)
    return (_bot_paste(text, stored_field, monkeypatch), _web_parse(text, stored_field),
            _bot_edit(phrase, edit_field), _bot_typed(phrase, stored_field))


PET_CASES = [
    ("No pets\nFee: 300k/month", "not_allowed"),
    ("No pets deposit one month", "not_allowed"),
    ("No pets deposit:\n1 month", "not_allowed"),
]


@pytest.mark.parametrize("phrase,expected", PET_CASES, ids=[repr(c[0]) for c in PET_CASES])
def test_rc2_pet_refusal_is_read_the_same_on_all_four_paths(phrase, expected, monkeypatch):
    got = _four(phrase, "pet_policy", "pet_friendly", monkeypatch)
    # PINNED: red on dae7379 (None or allowed on every path).
    assert got == (expected,) * 4, got


def test_rc2_split_not_is_never_allowed_and_agrees_on_all_four_paths(monkeypatch):
    got = _four("not" + NBSP + "pet friend ly", "pet_policy", "pet_friendly", monkeypatch)
    # PINNED: red on dae7379 (allowed on all four). Exact value: owner Q1 / Q2.
    assert len(set(got)) == 1, got
    assert got[0] in (None, "not_allowed"), got


@pytest.mark.parametrize("phrase,months", [("HĐ1 năm", 12), ("hđ2 năm", 24)])
def test_rc2_glued_contract_term_is_read_the_same_on_all_four_paths(phrase, months, monkeypatch):
    got = _four(phrase, "min_lease_months", "min_lease_months", monkeypatch)
    # PINNED: red on dae7379 (paste and web None, edit refused, typed answer refused).
    assert got == (months,) * 4, got


def test_rc2_spaced_contract_term_already_agrees(monkeypatch):
    # Guard: the spaced form is read on all four paths today and must stay so.
    assert _four("HĐ 1 năm", "min_lease_months", "min_lease_months", monkeypatch) == (12,) * 4
