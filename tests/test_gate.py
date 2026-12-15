import asyncio
import os
import shutil
import tempfile
from unittest.mock import patch

import pytest

from core import config
import db
import db.gate as gate
from account import feat_premium
from parity_helpers import bot_call, snapshot, web_call


# Deliberately independent from db.gate: this is the public product contract
# which makes a wrong tier mapping fail rather than merely test itself.
EXPECTED_FEATURE_TIER = {
    "natural_query": "premium", "auto_match": "free", "match_notice": "free",
    "fb_multilang": "premium", "viewings": "free", "templates": "premium",
    "commission": "free", "refresh": "free", "send2client": "free",
    "followup": "free", "broadcast": "premium", "s_stock": "premium",
    "bridge": "free",   # BRIDGEFREE: Khanh chốt 05/12/2026, cầu Zalo/WA thuộc gói Miễn phí (thay Q3 04/12)
    "dashboard": "premium",   # TIERSPLIT: Khanh 06/12/2026, thống kê Dashboard chỉ Premium
    "market": "premium",      # Bản tin thị trường: chỉ MG Premium (spec market-bulletin 11/12)
    "namebar_nobrand": "premium",   # NAMEBAR: Khanh 11/12/2026, chỉ Premium tắt logo TrueNest trên ảnh
    "listing_report": "premium",   # LISTINGREPORT L3: Khanh 11/12/2026, báo cáo hiệu quả căn và trang chỉ Premium
    "secretary": "premium",   # SECEMBER 14/12: Khanh, "Gói miễn phí ko có thư ký" (tính năng mới thêm vào gate; test cũ chưa liệt kê)
}


@pytest.fixture
def db_path():
    directory = tempfile.mkdtemp(prefix="tn_gate_")
    path = os.path.join(directory, "gate.db")
    with patch.object(config, "DB_PATH", path):
        db.init_db()
        yield path
    shutil.rmtree(directory, ignore_errors=True)


def _assert_feature_refusal_for_every_feature_and_tier(uid):
    # BF2 Task 4 drops enterprise_volume; tolerate it so this holds before and after.
    live_tier = {k: v for k, v in gate.FEATURE_TIER.items() if k != "enterprise_volume"}
    assert live_tier == EXPECTED_FEATURE_TIER
    live_names = set(gate.FEATURE_NAME_VI) - {"enterprise_volume"}
    assert live_names == set(EXPECTED_FEATURE_TIER) - {"followup"}
    for broker_tier in ("free", "premium"):
        db.set_tier(uid, broker_tier)
        for feature, required_tier in EXPECTED_FEATURE_TIER.items():
            refusal = gate.feature_refusal(uid, feature)
            allowed = db.tier_allows(uid, required_tier)
            assert (refusal is None) is allowed, (broker_tier, feature, refusal)
            if refusal:
                assert refusal == {
                    "kind": "tier_required", "feature": feature,
                    "required_tier": required_tier,
                    "text_vi": f"{gate.FEATURE_NAME_VI.get(feature, 'Tính năng này')} cần gói {required_tier.title()}.",
                }


def test_feature_refusal_for_every_feature_and_tier(db_path):
    uid = 7001
    db.get_or_create_broker(uid, "gate", "Gate")
    _assert_feature_refusal_for_every_feature_and_tier(uid)


def _assert_usable_listing_refuses_deleted_and_other_broker_listing(a, mine,
                                                                      deleted,
                                                                      other):
    assert gate.usable_listing(a, mine)["id"] == mine
    assert gate.usable_listing(a, deleted) is None
    assert gate.usable_listing(a, other) is None
    assert gate.split_usable_listings(a, [mine, deleted, other]) == (
        [mine], [deleted, other])


def test_usable_listing_refuses_deleted_and_other_broker_listing(db_path):
    a, b = 7001, 7002
    db.get_or_create_broker(a, "a", "A")
    db.get_or_create_broker(b, "b", "B")
    mine = db.create_listing(a, status="submitted")
    deleted = db.create_listing(a, status="deleted")
    other = db.create_listing(b, status="submitted")
    _assert_usable_listing_refuses_deleted_and_other_broker_listing(
        a, mine, deleted, other)


def test_owned_client_refuses_other_broker(db_path):
    a, b = 7001, 7002
    db.get_or_create_broker(a, "a", "A")
    db.get_or_create_broker(b, "b", "B")
    mine, other = db.create_client(a, name="A"), db.create_client(b, name="B")
    assert gate.owned_client(a, mine)["id"] == mine
    assert gate.owned_client(a, other) is None


def test_send2client_gate_text_uses_shared_vietnamese_name():
    assert "Gửi tin cho khách" in feat_premium.premium_gate_text("send2client")


def test_mutation_proof_deleted_listing_condition_turns_named_test_red(db_path, monkeypatch):
    uid, other_uid = 7001, 7002
    db.get_or_create_broker(uid, "a", "A")
    db.get_or_create_broker(other_uid, "b", "B")
    mine = db.create_listing(uid, status="submitted")
    deleted = db.create_listing(uid, status="deleted")
    other = db.create_listing(other_uid, status="submitted")
    # owner_of normally hides deleted listings too; expose ownership here so
    # the mutation specifically removes usable_listing's status guard.
    monkeypatch.setattr(gate, "owner_of", lambda _kind, _lid: uid)
    monkeypatch.setattr(
        gate, "usable_listing",
        lambda broker_id, listing_id: (
            gate.get_listing(listing_id)
            if gate.owner_of("listing", listing_id) == broker_id else None),
    )
    with pytest.raises(AssertionError):
        _assert_usable_listing_refuses_deleted_and_other_broker_listing(
            uid, mine, deleted, other)


def test_mutation_proof_tier_gate_turns_red(db_path, monkeypatch):
    uid = 7001
    db.get_or_create_broker(uid, "a", "A")
    tiers = dict(gate.FEATURE_TIER)
    tiers["commission"] = "premium"
    monkeypatch.setattr(gate, "FEATURE_TIER", tiers)
    with pytest.raises(AssertionError):
        _assert_feature_refusal_for_every_feature_and_tier(uid)


def test_mutation_proof_bot_call_without_write_turns_snapshot_assertion_red(db_path):
    uid = 7001
    db.get_or_create_broker(uid, "a", "A")
    db.create_client(uid, name="Khách")
    before = snapshot(("clients",))

    async def broken_handler(_update, _context):
        return None

    asyncio.run(bot_call(broken_handler, uid, text="x"))
    with pytest.raises(AssertionError):
        assert snapshot(("clients",)) != before


def test_mutation_proof_web_call_without_write_turns_snapshot_assertion_red(db_path):
    uid = 7001
    db.get_or_create_broker(uid, "a", "A")
    db.create_client(uid, name="Khách")
    before = snapshot(("clients",))
    status, _body = web_call("GET", "/api/today", None, uid)
    assert status == 200
    with pytest.raises(AssertionError):
        assert snapshot(("clients",)) != before
