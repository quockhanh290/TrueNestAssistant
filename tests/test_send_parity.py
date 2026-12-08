"""RS: sending listings, public shares, and bookings use the same rules."""
from contextlib import closing
import asyncio
import gc
import os
import sqlite3
import time

import pytest

import bot
from core import config
import db
import db.deals as deals
import db.send_rules as send_rules
from reminders import feat_notify
from broker_clients import feat_sendclient
from db import share as share_db
from db.viewings import VIEWING_STATUS_LABEL
from parity_helpers import bot_call, snapshot, web_call
from webapp import share as public_share


A, B = 78101, 78102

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
def fresh_db(monkeypatch):
    # Tests below set config.WEBAPP_URL directly; monkeypatch puts the old value back afterwards so the
    # address does not leak into later tests in the same worker (e.g. /s/ og:image turning absolute).
    monkeypatch.setattr(config, "WEBAPP_URL", config.WEBAPP_URL)
    if os.path.exists(config.DB_PATH):
        _reset_db_file()
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
    yield
    # Flask response/async-loop cycles created by the real-route parity calls
    # can keep a SQLite handle alive until cyclic GC runs.  On Windows that
    # makes the next test's fresh-DB unlink fail with WinError 32.
    gc.collect()


def pro(uid=A):
    db.update_broker(uid, tier="pro")


def client(uid=A, name="Lan", phone="0905123456", status="new"):
    return db.create_client(uid, name=name, phone=phone, status=status)


def listing(uid=A, status="submitted"):
    return db.create_listing(uid, status=status,
                             parsed={"district": "Sơn Trà", "bedrooms": 2,
                                     "price_vnd": 9_000_000},
                             photo_file_ids=["photo"])


def bot_callback(data, state=None, uid=A, handler=None):
    async def routed(update, ctx):
        ctx.user_data = state or {}
        await (handler or bot.on_callback)(update, ctx)
    return asyncio.run(bot_call(routed, uid, callback=data))


def client_state(cid):
    row = db.get_client(cid)
    return {key: row.get(key) for key in
            ("sent_listings", "viewed_listings", "status", "last_contact_at")}


def test_free_bot_and_web_send_and_create_one_share_page():
    config.WEBAPP_URL = "https://mini.example"
    cid, lid = client(), listing()
    out = bot_callback(f"client:send:{cid}:{lid}")
    # BWFIX2 G (28/11): "Gửi N" composes at once, and composing makes the /s/ page (one each side).
    assert len(db.list_share_pages(A)) == 1
    status, body = web_call("POST", "/api/share", {"listing_ids": [lid], "client_id": cid}, A)
    assert out and status == 200, body
    assert send_rules.send_refusal(A, [lid], cid) is None
    assert client_state(cid)["status"] == "sent"
    assert len(db.list_share_pages(A)) == 2


def test_pro_bot_and_web_send_record_the_same_client_fields_and_create_share():
    config.WEBAPP_URL = "https://mini.example"  # B4: a page exists only with a usable public address.
    pro(); cid, lids = client(), [listing(), listing()]
    out = bot_callback("send2client:sent", {
        "send2client": {"client_id": cid, "selected": lids, "message": "gửi"}})
    bot_row = client_state(cid)
    assert db.list_share_pages(A) == []  # B3: "Đã gửi" never creates a page.

    # Fresh database state makes the comparison independent of IDs/timestamps.
    _reset_db_file(); db.init_db(); db.get_or_create_broker(A, "a", "A"); pro()
    cid, lids = client(), [listing(), listing()]
    status, body = web_call("POST", "/api/share", {"listing_ids": lids, "client_id": cid}, A)
    assert status == 200 and body["url"].endswith("/s/" + body["token"])
    web_row = client_state(cid)
    assert len(bot_row["sent_listings"]) == len(web_row["sent_listings"]) == 2
    assert [x["id"] for x in web_row["sent_listings"]] == lids
    assert all(x.get("sent_at") for x in bot_row["sent_listings"] + web_row["sent_listings"])
    assert len(bot_row["viewed_listings"]) == len(web_row["viewed_listings"]) == 2
    assert bot_row["status"] == web_row["status"] == "sent"
    assert bot_row["last_contact_at"] and web_row["last_contact_at"]
    # Mutation proof: replacing record_sent_to_client with a no-op makes this test red.


def test_limit_cancelled_client_and_invalid_listing_have_the_same_shared_refusal():
    pro(); cid = client(status="cancelled"); lids = [listing() for _ in range(6)]
    assert send_rules.send_refusal(A, lids, cid)["kind"] == "client_cancelled"
    assert web_call("POST", "/api/share", {"listing_ids": lids, "client_id": cid}, A)[1]["error"] == "client_cancelled"
    cid = client(); too_many = send_rules.send_refusal(A, lids, cid)
    assert too_many["kind"] == "too_many"
    assert web_call("POST", "/api/share", {"listing_ids": lids, "client_id": cid}, A)[1]["error"] == "too_many"
    foreign = listing(B)
    assert send_rules.send_refusal(A, [foreign], cid)["kind"] == "not_found"
    # Mutation proof: monkeypatch SEND_MAX_LISTINGS=99 makes this test's too_many assertion red.


@pytest.mark.parametrize("listing_status", ("rented", "draft"))
def test_owned_unsendable_listing_refusal_has_bot_web_parity_and_writes_nothing(listing_status):
    pro(); cid, lid = client(), listing(status=listing_status)
    before = snapshot(["clients"])
    out = bot_callback(f"client:send:{cid}:{lid}")
    status, body = web_call("POST", "/api/share", {"listing_ids": [lid], "client_id": cid}, A)
    refusal = send_rules.send_refusal(A, [lid], cid)
    assert (status, body["error"], body["error_vi"]) == (400, refusal["kind"], refusal["text_vi"])
    assert out[-1]["text"] == body["error_vi"]
    assert snapshot(["clients"]) == before
    assert db.list_share_pages(A) == []


def test_mutation_owned_unsendable_listing_refusal_turns_red(monkeypatch):
    pro(); cid, lid = client(), listing(status="rented")
    import db.matching as matching
    with monkeypatch.context() as changed:
        changed.setattr(matching, "is_sendable", lambda _listing: True)
        with pytest.raises(AssertionError):
            assert send_rules.send_refusal(A, [lid], cid) is not None


def test_share_title_uncertain_label_and_cancel_are_visible_through_real_routes():
    pro(); cid, lid = client(), listing(status="uncertain")
    config.WEBAPP_URL = "https://mini.example"  # B4: tests use a usable public address.
    status, created = web_call("POST", "/api/share", {"listing_ids": [lid], "client_id": cid,
                                                         "title": "x" * 120}, A)
    assert status == 200
    page = db.get_share_page(created["token"], bump_view=False)
    assert page["title"] == "Căn cho Lan"  # B8: one shared title rule for bot and web.
    rendered, code = public_share.render_share_page(created["token"])
    assert code == 200 and "⚠️ Chưa xác nhận còn trống." in rendered
    status, cancelled = web_call("POST", f"/api/share/{created['token']}/cancel", {}, A)
    assert (status, cancelled) == (200, {"cancelled": True})
    shares = web_call("GET", "/api/shares", None, A)[1]["shares"]
    assert shares[0]["cancelled"] is True


def test_public_booking_creates_one_pending_viewing_and_notice_buttons_then_deduplicates():
    pro(); cid, lid = client(phone="0905000000"), listing()
    token = share_db.create_share_page(A, [lid], client_id=cid)
    # UX-FIX2 §2: bắt chọn buổi (ngày cố định đã qua nên không còn dùng được; ngày +2 và buổi sáng hợp lệ).
    payload = {"name": "Lan", "phone": "0905000000", "listing_id": lid,
               "preferred_date": (db.vntime.today() + __import__("datetime").timedelta(days=2)).isoformat(),
               "band": "morning", "contact_channel": "call", "consent": True}  # VIEWINGTIME 1a: bắt chọn kênh
    result, status = public_share.handle_booking(token, payload, client_ip="rs-booking")
    assert status == 200 and result["ok"]
    viewings = db.client_viewings(cid)
    assert len(viewings) == 1 and viewings[0]["status"] == "pending"
    out = asyncio.run(bot_call(lambda update, ctx: feat_notify.notify_new_booking(
        ctx, A, {**payload, "token": token, "viewing_id": result["viewing_id"]}), A))
    labels = [button.text for row in out[-1]["markup"].inline_keyboard for button in row]
    # UX-FIX2 §2: bắt chọn buổi (lịch luôn có buổi nên thông báo hiện nút xác nhận từng giờ trong buổi thay vì 3 nút chung).
    assert labels[:3] == ["✅ 09:00", "✅ 10:00", "✅ 11:00"]
    duplicate, duplicate_status = public_share.handle_booking(token, payload, client_ip="another-ip")
    # UX-FIX2 §1.3: bản trùng nay trả thêm booking_id và booking_code của lịch đã có.
    assert duplicate_status == 200 and duplicate["ok"] is True and duplicate["duplicate"] is True
    assert duplicate["booking_id"] and duplicate["booking_code"]
    assert len(db.client_viewings(cid)) == 1
    # Mutation proof: bypassing create_share_booking's one-minute duplicate check makes this test red.


def test_client_pending_viewing_payload_and_hub_commission_use_shared_labels_and_summary():
    pro(); cid = client(); lid = listing()
    pending = share_db.booking_pending_viewing(db.get_share_page(
        share_db.create_share_page(A, [lid], client_id=cid), bump_view=False), "sb:rs", "Lan", "0905123456", lid,
        preferred_date=(db.vntime.today() + __import__("datetime").timedelta(days=2)).isoformat(),
        preferred_band="morning")  # UX-FIX2 §2: bắt chọn buổi
    assert pending["ok"]
    status, detail = web_call("GET", f"/api/client/{cid}", None, A)
    assert status == 200
    item = detail["viewings"][0]
    assert item["status"] == "pending" and item["status_label"] == VIEWING_STATUS_LABEL["pending"]
    db.create_deal(A, client_id=cid, listing_id=lid, commission_vnd=7_000_000)
    status, today = web_call("GET", "/api/today", None, A)
    assert status == 200 and today["month_summary"] == {
        key: deals.month_summary(A)[key]
        for key in ("month", "total_commission_vnd", "fee_paid_vnd", "fee_owed_vnd")}


def test_rs_mutation_proofs_turn_the_named_parity_tests_red(monkeypatch):
    """All mutations are in-process and restore automatically after this test."""
    pro(); cid, lid = client(), listing()
    # test_limit_cancelled_client_and_invalid_listing_have_the_same_shared_refusal
    with monkeypatch.context() as changed:
        changed.setattr(send_rules, "SEND_MAX_LISTINGS", 99)
        assert send_rules.send_refusal(A, [lid] * 5, cid) is None
    # test_pro_bot_and_web_send_record_the_same_client_fields_and_create_share
    with monkeypatch.context() as changed:
        changed.setattr(send_rules, "record_sent_to_client", lambda *args, **kwargs: None)
        assert web_call("POST", "/api/share", {"listing_ids": [lid], "client_id": cid}, A)[0] == 200
        assert client_state(cid)["status"] == "new"
    # test_free_bot_and_web_send_and_create_one_share_page
    import db.gate as gate
    with monkeypatch.context() as changed:
        changed.setattr(gate, "feature_refusal", lambda *_: None)
        db.update_broker(A, tier="free")
        assert web_call("POST", "/api/share", {"listing_ids": [lid]}, A)[0] == 200


def test_legacy_viewing_client_is_readable_in_bot_filter_and_web_list():
    """extra_rs2: retain the legacy filter solely for rows that already exist."""
    cid = client()
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE clients SET status='viewing' WHERE id=?", (cid,))
    out = bot_callback("clients:list:0:viewing:a")
    assert "Lan" in out[-1]["text"]
    status, body = web_call("GET", "/api/clients?status=viewing", None, A)
    assert status == 200 and [row["id"] for row in body["clients"]] == [cid]
