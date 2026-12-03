"""AICAP 03/12 (Khanh duyet): hai duong chay nen goi AI doc tin can ma khong ghi nguoi dung ten -> tran AI theo MG
khong ap. Bit ca hai: job cau Zalo/WA (anh) dung acting_as(MG), job het han giu trung dung owner_context(MG).
MG moi cham tran 30 luot thi nhan dung cau broker_cap 1 lan/ngay (SECFIX15c cu khong bao gio)."""
import asyncio
import pathlib
import sys
import types
import uuid

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sec3"))

import pytest  # noqa: E402

from sec3_harness import BROKER, KEVIN, OTHER, bud, sbud, sec, text, world, reply  # noqa: E402,F401

LISTING_REPLY = '{"price_vnd": 12000000, "district": null, "street": null}'


def unique():
    return f"Cho thuê căn hộ 2PN 12 triệu mã {uuid.uuid4().hex[:8]}"


def _rows(bud_, where="module='listing_ai'"):
    conn = bud_.mod._db()
    try:
        return [tuple(r) for r in conn.execute("SELECT actor_id, role FROM ai_calls WHERE " + where).fetchall()]
    finally:
        conn.close()


def _bridge_photo_job(bud_, monkeypatch, result_box):
    """Drive handle_bridge_forward for a photo-only post; the intake step below it (_route_bridge_photos) is
    replaced by a stub that does what _process_buffer does: one real read_listing."""
    from intake import feat_bridge, feat_intake
    from ai import listing_ai
    monkeypatch.setenv("LISTING_AI", "1")
    reply(bud_.w.ai, LISTING_REPLY)

    async def fake_post(ctx, broker_id, text_, photos, label):
        return [{"message": {"message_id": 5, "photo": [{"file_id": "f1"}]}}]

    async def fake_route(ctx, uid, chat_id, file_ids, label, message_id):
        result_box.append(listing_ai.read_listing(unique(), photo_count=len(file_ids)))

    monkeypatch.setattr(feat_bridge, "_post_original", fake_post)
    monkeypatch.setattr(feat_bridge.bridge_db, "open_session", lambda *a, **k: None)
    monkeypatch.setattr(feat_intake, "_route_bridge_photos", fake_route)
    app_ = types.SimpleNamespace(user_data={}, update_queue=None, bot=None)
    ctx = types.SimpleNamespace(application=app_, bot=None)
    payload = {"broker_id": BROKER, "source": next(iter(feat_bridge.SOURCE_LABELS)), "photos": ["p1"]}
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, payload))


def _expired_hold_job(bud_, monkeypatch, broker_id):
    from intake import review_queue
    monkeypatch.setenv("LISTING_AI", "1")
    reply(bud_.w.ai, LISTING_REPLY)
    monkeypatch.setattr(review_queue.paste_drafts, "get_paste_draft",
                        lambda *a, **k: {"id": 1, "raw_text": unique(), "photo_file_ids": []})
    monkeypatch.setattr(review_queue, "create_draft_listing", lambda *a, **k: {"ok": False})
    hold = {"broker_id": broker_id, "held_kind": "paste_draft", "draft_id": 1, "token": "t"}
    review_queue._park_expired_hold(hold, 0)


def test_bridge_photo_only_ai_counts_for_broker(bud, monkeypatch):
    _bridge_photo_job(bud, monkeypatch, [])
    assert _rows(bud) == [(BROKER, "broker")]


def test_bridge_photo_at_cap_parser_and_one_notice(bud, monkeypatch):
    bud.fill(BROKER, "broker", 100)
    box = []
    _bridge_photo_job(bud, monkeypatch, box)
    _bridge_photo_job(bud, monkeypatch, box)          # a second blocked read the same day
    assert bud.w.ai.calls == [], "het tran: khong goi AI"
    assert all(isinstance(r.get("fields"), dict) for r in box) and len(box) == 2, "the van ra tu bo doc luat"
    assert bud.to(BROKER) == [("broker", BROKER, text("broker_cap", "vi"))], "dung 1 cau broker_cap trong ngay"


def test_expired_hold_park_counts_for_owner(bud, monkeypatch):
    _expired_hold_job(bud, monkeypatch, OTHER)
    assert _rows(bud) == [(OTHER, "broker")]


def test_unlimited_broker_never_capped(sbud):
    for i in range(150):
        assert sbud.mod.reserve("listing_ai", actor=(KEVIN, "broker")) is not None, i


def test_no_listing_ai_row_without_actor(bud, monkeypatch):
    _bridge_photo_job(bud, monkeypatch, [])
    _expired_hold_job(bud, monkeypatch, OTHER)
    assert len(_rows(bud)) == 2
    assert _rows(bud, "module='listing_ai' AND actor_id IS NULL") == []


@pytest.mark.xfail(strict=True, reason="AICAP: can sua ai/ai_budget.py::_block_notices (nhanh 'new' bo qua thong bao); "
                                       "phien nay bi cam sua ai_budget.py. Bo xfail khi ban va vao.")
def test_new_broker_cap_notice_once_per_day(bud):
    bud.fill(OTHER, "broker", 30)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
    assert bud.to(OTHER) == [("broker", OTHER, text("broker_cap", "vi"))]
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
    assert len(bud.to(OTHER)) == 1, "lan 2 cung ngay khong nhan nua"
