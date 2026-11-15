"""REQSPECS-CLEAN acceptance: the saved-listing refusal uses the broker's own pronoun.

Written by the gate (round 0). Codex must not edit this file (R21).

Owner decision 21/10 (memory project-voice-decisions-21-10): the bot speaks
to the broker as anh or chị as they chose, through one shared function
(utils.py:295 get_pronoun). Owner answer Q4 (23/10), changed by the owner the same day: a broker who
never chose is addressed "bạn" (bot and mini app), and get_pronoun must return that. feat_listings.py:1270 hard-codes
"anh" for a stale intake button on a saved listing.

Real path (R7): feat_listings.edit_value_cb with an intake callback that
ends in ":i" (built as in feat_intake.py:1376), for a listing already saved.
"""
import asyncio
from types import SimpleNamespace

import pytest

from core import config
import db

UID_CHI, UID_ANH, UID_UNSET = 4823011, 4823012, 4823013
FIELDS = {"price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
          "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
          "available_from": "2026-11-01", "min_lease_months": 1, "deposit_months": 1,
          "pet_policy": "ask"}


class _Query:
    def __init__(self, data, uid):
        self.data = data
        self.from_user = SimpleNamespace(id=uid)
        self.answers = []

    async def answer(self, text=None, *args, **kwargs):
        self.answers.append(text)

    async def edit_message_text(self, *args, **kwargs):
        raise AssertionError("stale intake tap opened the listing card")


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "rc_pron.db"))
    db.init_db()


def _tap_saved(uid, pronoun=None):
    from listings import feat_listings
    db.get_or_create_broker(uid, "rc", "RC")
    if pronoun:
        db.update_broker(uid, pronoun=pronoun)
    lid = db.create_listing(uid, parsed=dict(FIELDS), photo_file_ids=["p"], status="submitted")
    query = _Query(f"editval:{lid}:deposit_months:3:0:s:a:i", uid)
    update = SimpleNamespace(callback_query=query, effective_user=SimpleNamespace(id=uid))
    asyncio.run(feat_listings.edit_value_cb(update, SimpleNamespace(user_data={})))
    # The stale tap must not write (tests/test_required_listing_specs.py:586).
    assert db.get_listing(lid)["parsed"]["deposit_months"] == 1
    return query.answers


def test_rc_saved_listing_refusal_follows_broker_pronoun():
    # feat_listings.py:1270 text, with the pronoun from utils.get_pronoun.
    assert _tap_saved(UID_CHI, "chị") == ["Tin này đã lưu rồi ạ; chị sửa từ thẻ tin nhé."]  # PINNED: red on 4c61fa0
    assert _tap_saved(UID_ANH, "anh") == ["Tin này đã lưu rồi ạ; anh sửa từ thẻ tin nhé."]
    # Owner Q4 (rule of 23/10): never chosen gives bạn.
    assert _tap_saved(UID_UNSET) == ["Tin này đã lưu rồi ạ; bạn sửa từ thẻ tin nhé."]


def test_rc_shared_pronoun_default_is_ban():
    from core import utils
    db.get_or_create_broker(UID_UNSET, "rc", "RC")
    db.get_or_create_broker(UID_CHI, "rc", "RC")
    db.update_broker(UID_CHI, pronoun="chị")
    assert utils.get_pronoun(UID_CHI) == "chị"
    assert utils.get_pronoun(UID_UNSET) == "bạn"  # PINNED: red on 4c61fa0
    assert utils.get_pronoun(None, broker={}) == "bạn"