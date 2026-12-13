"""FIXEDIT 13/12/2026 (Khanh duyệt bằng popup).

B. Thẻ tóm tắt đang CHỜ LƯU: môi giới gõ câu sửa khác giá trị trên thẻ thì bot đổi ngay nháp,
   trả «Em cập nhật rồi nhé ✓» + thẻ mới, không hỏi «… Đổi hay Giữ ạ?». Câu Đổi/Giữ chỉ còn cho căn
   ĐÃ LƯU từ trước. Áp cả khi đi nhánh AI (reply_ai.call_model).
C. «sai», «không phải», «chưa đúng» là lời sửa giống «sửa»/«nhầm».
D. «địa chỉ 12 Lê Duẩn» giữ số nhà 12 trên thẻ; số phòng hiện «3», không phải «3.0».

Đường thật: dán LONG_POST + ảnh giả, gõ câu qua bot.on_text (cùng cách thăm dò probe_fix).
"""
import asyncio
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "e2efix3"))
from e3_harness import (LONG_POST, OWNER, FakeChat, FakeMessage, FakeUpdate,  # noqa: E402
                        FakeUser, Harness)

import db  # noqa: E402
from core import confirm_channel as _cc  # noqa: E402
from core import utils  # noqa: E402
from intake import feat_intake  # noqa: E402

ASK = "Đổi hay Giữ"
DONE = "Em cập nhật rồi nhé ✓"


@pytest.fixture
def h(monkeypatch, tmp_path):
    x = Harness(monkeypatch, tmp_path)
    yield x
    x.close()


def _card(h):
    """Dán bài + một ảnh giả, chờ thẻ tóm tắt chờ lưu; trả listing_id."""
    h.text(OWNER, LONG_POST)
    buf = utils._buffers.get(OWNER)
    if buf is not None:
        buf["photos"] = ["AgACphotoP1"]

        async def go():
            await feat_intake._detach_and_flush_buffer(OWNER, buf, h.ctx(OWNER))
            await h._drain()
        asyncio.run(go())
    conf = h.ctx(OWNER).user_data.get(_cc.CK()) or {}
    lid = conf.get("listing_id")
    assert lid, "setup: thẻ chờ lưu chưa mở"
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 15_000_000
    return lid


def _texts(out):
    return [e.get("text") or "" for e in out]


def _changed_now(out):
    texts = _texts(out)
    assert not any(ASK in t for t in texts), texts
    assert any(t.startswith(DONE) for t in texts), texts
    return next(t for t in texts if t.startswith(DONE))


@pytest.mark.timeout(120)
def test_price_on_pending_card_changes_now(h):
    lid = _card(h)
    out = h.text(OWNER, "giá 13tr")
    _changed_now(out)
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 13_000_000


@pytest.mark.timeout(120)
def test_bedrooms_on_pending_card_changes_now_and_card_says_3(h):
    lid = _card(h)
    out = h.text(OWNER, "3 phòng ngủ")
    card = _changed_now(out)
    assert db.get_listing(lid)["parsed"]["bedrooms"] == 3
    assert "3.0" not in card and "2.0" not in card, card
    assert "3PN" in card or "3 phòng" in card or "3 PN" in card, card


@pytest.mark.timeout(120)
def test_sai_word_is_a_correction(h):
    lid = _card(h)
    out = h.text(OWNER, "sai giá, 13 triệu")
    texts = _texts(out)
    assert not any(ASK in t for t in texts), texts
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 13_000_000, texts


def test_explicit_correction_words():
    from db import listing_supplements as sup
    for t in ("sai giá, 13 triệu", "không phải 2 phòng, 3 phòng", "chưa đúng giá", "sửa giá", "nhầm"):
        assert sup.explicit_correction(t), t
    assert not sup.explicit_correction("giá 13tr")


@pytest.mark.timeout(120)
def test_address_keeps_house_number(h):
    lid = _card(h)
    out = h.text(OWNER, "địa chỉ 12 Lê Duẩn")
    texts = _texts(out)
    assert not any(ASK in t for t in texts), texts
    card = next((t for t in texts if "Lê Duẩn" in t), "")
    assert "12 Lê Duẩn" in card, texts


@pytest.mark.timeout(120)
def test_saved_listing_still_asks_change_or_keep(h):
    lid = h.listing(status="submitted")   # giá 12tr, đã lưu
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="giá 13tr")
    cursor = len(h.outbox)

    async def go():
        await feat_intake.handle_summary_card_supplement(
            FakeUpdate(message=msg), h.ctx(OWNER), lid, "giá 13tr")
        await h._drain()
    asyncio.run(go())
    texts = _texts(h.outbox[cursor:])
    assert any(ASK in t for t in texts), texts
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 12_000_000


@pytest.mark.timeout(120)
def test_saved_listing_bedroom_question_says_whole_numbers(h):
    lid = h.listing(status="submitted")   # 2 phòng ngủ, đã lưu
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="3 phòng ngủ")
    cursor = len(h.outbox)

    async def go():
        await feat_intake.handle_summary_card_supplement(
            FakeUpdate(message=msg), h.ctx(OWNER), lid, "3 phòng ngủ")
        await h._drain()
    asyncio.run(go())
    texts = _texts(h.outbox[cursor:])
    ask = next((t for t in texts if ASK in t), "")
    assert "(2 → 3)" in ask and ".0" not in ask, texts


@pytest.mark.timeout(120)
def test_ai_branch_on_pending_card_changes_now(h, monkeypatch):
    from ai import reply_ai
    from db import listing_supplements as sup
    lid = _card(h)
    calls = []

    def fake_model(context, text, timeout=None):
        calls.append(text)
        return {"intent": "correct", "fields": {"price_vnd": 14_000_000}}
    monkeypatch.setattr(reply_ai, "call_model", fake_model)
    monkeypatch.setattr(sup, "reply_ai_fallback_reason", lambda *a, **k: None)
    # «chắc 14 củ» không có trường đọc bằng luật → không chắc → đi nhánh AI
    out = h.text(OWNER, "chắc 14 củ thôi")
    assert calls, ("không đi nhánh AI", _texts(out))
    _changed_now(out)
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 14_000_000
