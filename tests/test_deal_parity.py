"""RD: deal rules are exercised through bot handlers and real web HTTP."""
import asyncio
import datetime as dt
import os
import time

import pytest

from core import config
import db
import db.deals as deal_rules
from broker_clients import feat_deals
from listings import write_core
from db import vntime
from parity_helpers import bot_call, snapshot, web_call


A, B = 76101, 76102

def _reset_db_file():
    """Delete the test DB; never a DB outside the temp dir (07/11: the live
    broker_bot.db was nearly removed by a test run outside pytest)."""
    import tempfile
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    path = os.path.normcase(os.path.realpath(config.DB_PATH))
    if not path.startswith(tmp_root + os.sep):
        raise RuntimeError(f"refusing to reset a DB outside the temp dir: {config.DB_PATH}")
    os.remove(config.DB_PATH)


@pytest.fixture(autouse=True)
def fresh_db():
    if os.path.exists(config.DB_PATH):
        _reset_db_file()
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
        db.update_broker(broker, tier="pro")


def client(broker=A, name="Lan"):
    return db.create_client(broker, name=name)


def listing(broker=A, status="submitted"):
    return db.create_listing(broker, status=status,
                             parsed={"bedrooms": 2, "district": "Sơn Trà"})


def test_month_summary_is_bot_web_headline_and_fees():
    month = vntime.now().strftime("%Y-%m")
    start = vntime.to_ts(dt.datetime(vntime.now().year, vntime.now().month, 1))
    ids = [db.create_deal(A, client_name=f"K{i}", commission_vnd=amount,
                          closed_at=start + i)
           for i, amount in enumerate((10_000_000, 20_000_000, 30_000_000, 12_000_000))]
    db.mark_deal_paid(ids[0]); db.mark_deal_paid(ids[2])
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._send_commission(update.message, A, month.replace("-", ""), False), A))
    status, body = web_call("GET", "/api/deals?month=" + month, None, A)
    summary = deal_rules.month_summary(A, month)
    assert status == 200
    assert body["month_total"] == summary["total_commission_vnd"] == 72_000_000
    assert (body["fee_paid_vnd"], body["fee_owed_vnd"]) == (summary["fee_paid_vnd"], summary["fee_owed_vnd"])
    assert "72.000.000đ" in outbox[-1]["text"]
    assert "Phí giới thiệu đã trả:" in outbox[-1]["text"]


def test_month_end_vietnam_boundary_is_shared():
    last_day = dt.datetime(vntime.now().year, vntime.now().month, 1) - dt.timedelta(days=1)
    month = last_day.strftime("%Y-%m")
    closed = vntime.to_ts(last_day.replace(hour=23, minute=30))
    db.create_deal(A, client_name="Cuối tháng", commission_vnd=15_000_000, closed_at=closed)
    assert deal_rules.month_summary(A, month)["count"] == 1
    assert web_call("GET", "/api/deals?month=" + month, None, A)[1]["month_total"] == 15_000_000


def test_typed_small_amount_asks_millions_without_writing():
    cid = client()
    db.create_deal(A, client_name="Mốc snapshot", commission_vnd=1_000_000)
    before = snapshot(["deals"])
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_id": cid, "client_name": "Lan", "listing_id": None}, "15"), A, text="15"))
    assert "Ý bạn là 15 triệu?" in outbox[-1]["text"]
    status, body = web_call("POST", "/api/deals", {"client_id": cid, "commission_amount": 15}, A)
    assert (status, body["field"], body["suggested_value"]) == (400, "commission_amount", 15_000_000)
    assert snapshot(["deals"]) == before


def test_future_closed_date_is_refused_in_shared_writer(monkeypatch):
    cid = client()
    with pytest.raises(db.FieldError):
        write_core.record_deal(A, client_id=cid, commission_vnd=15_000_000, closed_at=time.time() + 3 * 86400)
    # Mutation proof: removing the db guard would make the same assertion red.
    actual_today = vntime.today
    monkeypatch.setattr(deal_rules.vntime, "today", lambda: actual_today() + dt.timedelta(days=4))
    assert write_core.record_deal(A, client_id=cid, commission_vnd=15_000_000,
                                  closed_at=time.time() + 3 * 86400)["ok"]


def test_foreign_client_and_deleted_listing_are_not_found():
    foreign = client(B)
    dead = listing(); db.set_listing_status(dead, "deleted")
    assert write_core.record_deal(A, client_id=foreign, commission_vnd=15_000_000)["kind"] == "not_found"
    cid = client()
    assert write_core.record_deal(A, client_id=cid, listing_id=dead,
                                  commission_vnd=15_000_000)["kind"] == "not_found"
    assert web_call("POST", "/api/deals", {"client_id": foreign, "commission_amount": "15tr"}, A)[0] == 404


def test_typed_name_suggests_profile_on_bot_and_web_without_a_deal():
    cid = client(name="Tên Trùng")
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_name": "Tên Trùng", "listing_id": None}, "15tr"), A, text="15tr"))
    status, body = web_call("POST", "/api/deals", {"client_name": "Tên Trùng", "commission_amount": "15tr"}, A)
    assert "tìm thấy hồ sơ" in outbox[-1]["text"]
    assert (status, body["error"], body["candidates"][0]["id"]) == (409, "client_match", cid)
    assert db.list_deals(A) == []


def test_typed_unknown_name_suggests_create_on_bot_and_web_without_a_deal():
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_name": "Chưa Có", "listing_id": None}, "15tr"), A, text="15tr"))
    status, body = web_call("POST", "/api/deals", {"client_name": "Chưa Có", "commission_amount": "15tr"}, A)
    assert "tạo hồ sơ trước" in outbox[-1]["text"]
    assert (status, body["error"], body["candidates"]) == (409, "client_profile_required", [])
    assert db.list_deals(A) == []


def test_commission_gate_blocks_bot_month_navigation_and_web_list():
    db.update_broker(A, tier="free")
    assert web_call("GET", "/api/deals", None, A)[0] == 200
    outbox = asyncio.run(bot_call(feat_deals.cms_nav, A, callback="cms:cur"))
    assert "Hoa hồng" in outbox[-1]["text"]


def test_bad_amount_is_refused_before_the_name_rule_on_bot_and_web():
    """Order: typed fields first, then the name rule (same on both sides)."""
    client(name="Tên Trùng")
    db.create_deal(A, client_name="Mốc snapshot", commission_vnd=1_000_000)
    before = snapshot(["deals"])
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_name": "Tên Trùng", "listing_id": None}, "8"), A, text="8"))
    status, body = web_call("POST", "/api/deals", {"client_name": "Tên Trùng", "commission_amount": 8}, A)
    assert "Ý bạn là 8 triệu?" in outbox[-1]["text"]
    assert "tìm thấy hồ sơ" not in outbox[-1]["text"]
    assert (status, body.get("field"), body.get("suggested_value")) == (400, "commission_amount", 8_000_000)
    # A future date is also a field refusal ahead of the name rule.
    status, body = web_call("POST", "/api/deals", {"client_name": "Tên Trùng", "commission_amount": "15tr",
                                                   "closed_at": time.time() + 3 * 86400}, A)
    assert (status, body.get("field")) == (400, "closed_at")
    with pytest.raises(db.FieldError):
        write_core.record_deal(A, client_name="Tên Trùng", commission_vnd="15tr",
                               closed_at=time.time() + 3 * 86400)
    assert snapshot(["deals"]) == before


def test_deleted_listing_is_the_same_refusal_on_bot_and_web():
    cid = client()
    dead = listing(); db.set_listing_status(dead, "deleted")
    outbox = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_id": cid, "client_name": "Lan", "listing_id": dead}, "15tr"), A, text="15tr"))
    status, body = web_call("POST", "/api/deals", {"client_id": cid, "listing_id": dead,
                                                   "commission_amount": "15tr"}, A)
    assert "Thông tin giao dịch không còn hợp lệ." in outbox[-1]["text"]
    assert "đã được lưu trước đó" not in outbox[-1]["text"]
    assert (status, body.get("error")) == (404, "not_found")
    assert db.list_deals(A) == []
    assert db.get_client(cid)["status"] != "rented"
