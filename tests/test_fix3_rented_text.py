"""FIX3 lỗi 2 (28/11): câu «đã thuê» gõ bằng chữ.

A: đang chờ «yêu cầu thêm» của khách, gõ câu đã thuê -> đi đường đã thuê, yêu cầu khách giữ nguyên.
B: 5 bài chờ ảnh có bài Võ Nguyên Giáp 8tr, gõ «căn Võ Nguyên Giáp 8tr đã thuê» -> hỏi bỏ bài
   (không phải câu trần 5 bài); bấm Bỏ thì bài biến mất.
C: giá không khớp bài nào -> vẫn là bài mới như cũ (câu trần 5 bài).
D: câu đã thuê với căn thật (Lê Duẩn) vẫn chạy như cũ.
"""
import asyncio
import time

import bot
import db
from core import config
from core.utils import _buffers
from db import rented_notice
from intake import bridge_relay, feat_intake
from test_flows import (MockCallbackQuery, MockChat, MockContext, MockMessage,
                        MockUpdate, MockUser)

VNG = "Cho thuê căn 2PN đường Võ Nguyên Giáp giá 8tr, 60m2, liên hệ 0905123488"
DRAFT_Q = "Bài Võ Nguyên Giáp · 8tr đang chờ ảnh, chưa thành căn. Anh bỏ bài này nhé?"


def _setup(tmp_path, monkeypatch, name, uid, drafts=()):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun="anh")
    t0 = time.time() - 1000
    ids = [db.create_paste_draft(uid, uid, text, [], source="text", now=t0 + i)[0]["id"]
           for i, text in enumerate(drafts)]
    outbox = []
    return MockContext(outbox), outbox, ids


def _five_with_vng():
    return [f"Cho thuê căn 2PN An Hải Bắc giá {10 + i}tr, 60m2, liên hệ 09051234{50 + i}"
            for i in range(4)] + [VNG]


def _type(uid, text, ctx, outbox):
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        buf = _buffers.pop(uid, None)
        if buf:
            await feat_intake._process_buffer(uid, buf, ctx)

    asyncio.run(go())
    return [o.get("text") or "" for o in outbox] + [e[0] for e in getattr(ctx.bot, "edits", [])]


def _le_duan(uid, price=12_000_000):
    return db.create_listing(
        uid, status="submitted", raw_text=f"Cho thuê căn 2PN đường Lê Duẩn giá {price // 1_000_000}tr",
        parsed={"street": "Lê Duẩn", "district": "Hải Châu", "bedrooms": 2,
                "property_type": "apartment", "price_vnd": price})


def test_a_rented_notice_while_waiting_extra_requirements(tmp_path, monkeypatch):
    uid = 886201
    ctx, outbox, _ = _setup(tmp_path, monkeypatch, "f3ra", uid)
    _le_duan(uid)
    cid = db.create_client(uid, name="Lan", phone="0900000001")
    db.update_client(cid, requirements_raw="gần biển")
    before = db.get_client(cid)
    ctx.user_data["active_text_flow"] = "clients"
    ctx.user_data["client_extra_req"] = {"client_id": cid}
    texts = _type(uid, "căn Lê Duẩn cho thuê rồi", ctx, outbox)
    assert any("muốn đánh dấu căn này đã cho thuê đúng không?" in t for t in texts), texts
    assert ctx.user_data.get("client_extra_req") == {"client_id": cid}
    after = db.get_client(cid)
    assert after["requirements_raw"] == before["requirements_raw"]
    assert after.get("notes") == before.get("notes")


def test_b_notice_matching_a_waiting_post_offers_to_drop_it(tmp_path, monkeypatch):
    uid = 886202
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "f3rb", uid, _five_with_vng())
    texts = _type(uid, "căn Võ Nguyên Giáp 8tr đã thuê", ctx, outbox)
    assert not any("5 bài chờ ảnh" in t for t in texts), texts
    reply = [o for o in outbox if (o.get("text") or "") == DRAFT_Q]
    assert reply, texts
    data = [b.callback_data for r in reply[-1]["markup"].inline_keyboard for b in r]
    labels = [b.text for r in reply[-1]["markup"].inline_keyboard for b in r]
    assert labels == ["Bỏ bài này", "Giữ lại"]
    assert data == [f"paste:rentdrop:{ids[4]}", f"paste:rentkeep:{ids[4]}"]
    assert all(d.startswith(bridge_relay.BRIDGE_KEPT_PREFIXES) for d in data)
    assert len(db.list_paste_drafts(uid)) == 5  # chưa bấm thì chưa bỏ gì
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=DRAFT_Q)
    q = MockCallbackQuery(outbox, data[0], MockUser(uid), msg)
    asyncio.run(feat_intake.kept_paste_callback(MockUpdate(callback_query=q), ctx))
    live = [r["id"] for r in db.list_paste_drafts(uid)]
    assert ids[4] not in live and len(live) == 4
    assert [o for o in outbox if o.get("kind") == "edit"][-1]["text"] == \
        "Đã bỏ bài Võ Nguyên Giáp · 8tr rồi nhé."


def test_b_keep_leaves_the_post(tmp_path, monkeypatch):
    uid = 886203
    ctx, outbox, ids = _setup(tmp_path, monkeypatch, "f3rb2", uid, _five_with_vng())
    _type(uid, "căn Võ Nguyên Giáp 8tr đã thuê", ctx, outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=DRAFT_Q)
    q = MockCallbackQuery(outbox, f"paste:rentkeep:{ids[4]}", MockUser(uid), msg)
    asyncio.run(feat_intake.kept_paste_callback(MockUpdate(callback_query=q), ctx))
    assert ids[4] in [r["id"] for r in db.list_paste_drafts(uid)]


def test_c_price_matching_no_post_is_still_a_new_post(tmp_path, monkeypatch):
    uid = 886204
    ctx, outbox, _ = _setup(tmp_path, monkeypatch, "f3rc", uid, _five_with_vng())
    assert rented_notice.read_notice("căn Võ Nguyên Giáp 15tr đã thuê", broker_id=uid) is None
    texts = _type(uid, "căn Võ Nguyên Giáp 15tr đã thuê", ctx, outbox)
    assert not any("đang chờ ảnh, chưa thành căn" in t for t in texts), texts


def test_d_real_home_still_marked_as_before(tmp_path, monkeypatch):
    uid = 886205
    ctx, outbox, _ = _setup(tmp_path, monkeypatch, "f3rd", uid, _five_with_vng())
    _le_duan(uid)
    texts = _type(uid, "căn Lê Duẩn 12tr cho thuê rồi", ctx, outbox)
    assert any("muốn đánh dấu căn này đã cho thuê đúng không?" in t for t in texts), texts
    assert not any("đang chờ ảnh, chưa thành căn" in t for t in texts), texts
