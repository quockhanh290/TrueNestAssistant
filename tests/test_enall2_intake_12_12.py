"""ENALL2 12/12 (Khanh duyệt trước): ca thật luồng nhập căn cho môi giới chọn English.

Môi giới dán một tin cho thuê qua đường thật (bot.on_text → bộ gom tin → _process_buffer), rồi bot hỏi các trường còn
thiếu (_ask_missing). Mọi tin bot gửi và mọi nhãn nút đi qua lớp dây thật (tgkit.lang_request.rewrite): với ui_lang=en
không còn chữ có dấu nào ngoài địa danh của chính tin; với vi thì tin đi ra đúng nguyên văn tiếng Việt.
"""
import asyncio
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "e2efix3"))

from e3_harness import LONG_POST, OWNER, Harness  # noqa: E402

import db  # noqa: E402
from core import broker_lang, utils  # noqa: E402
from intake import feat_intake  # noqa: E402

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
# địa danh / chữ của chính tin môi giới dán (không phải câu bot)
PLACES = ("Hải Châu", "Sơn Trà", "Cầu Rồng", "cầu Rồng", "Đà Nẵng")


def _set_lang(uid, lang):
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(uid, lang)
    broker_lang.forget()


def _wire(entries, uid):
    """Each message as it leaves the bot: through the real wire rewrite (text + button labels)."""
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter
    from tgkit import lang_request
    out = []
    for e in entries:
        markup = e.get("markup")
        if markup is not None and hasattr(markup, "to_dict"):
            markup = markup.to_dict()
        params = [RequestParameter("chat_id", uid, None), RequestParameter("text", e.get("text") or "", None)]
        if markup:
            params.append(RequestParameter("reply_markup", json.dumps(markup, ensure_ascii=False), None))
        new = lang_request.rewrite("sendMessage", RequestData(params)) or RequestData(params)
        got = {p.name: p.value for p in new._parameters}
        labels = []
        rm = got.get("reply_markup")
        if rm:
            rm = json.loads(rm) if isinstance(rm, str) else rm
            labels = [b.get("text", "") for row in rm.get("inline_keyboard", []) + rm.get("keyboard", []) for b in row
                      if isinstance(b, dict)]
        out.append((got["text"], labels))
    return out


def _left(rendered):
    bad = []
    for text, labels in rendered:
        for s in [text] + labels:
            clean = s
            for p in PLACES:
                clean = clean.replace(p, "")
            if VI.search(clean):
                bad.append(s)
    return bad


def _run_intake(h):
    out = h.text(OWNER, LONG_POST)
    buf = utils._buffers.get(OWNER)
    if buf is not None:
        async def go():
            await feat_intake._detach_and_flush_buffer(OWNER, buf, h.ctx(OWNER))
            await h._drain()
        cursor = len(h.outbox)
        asyncio.run(go())
        out = out + h.outbox[cursor:]
    parsed = {"district": "Sơn Trà", "bedrooms": 2, "property_type": "apartment"}
    lid = db.create_listing(OWNER, status="pending_info", parsed=parsed, raw_text="Cho thuê căn hộ " + "x" * 60,
                            photo_file_ids=["p1", "p2", "p3"], missing_fields=["price_vnd"])
    for field in ("price_vnd", "primary_phone", "bathrooms", "furnishing", "deposit_months", "min_lease_months",
                  "available_from", "pet_policy", "property_type", "district", "bedrooms", "photos"):
        ctx = h.ctx(OWNER)
        ctx.user_data.pop("awaiting", None)
        cursor = len(h.outbox)
        asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, field, ctx, []))
        out = out + h.outbox[cursor:]
    return [e for e in out if e.get("chat_id") in (OWNER, None)]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.timeout(120)
def test_english_broker_gets_no_vietnamese_from_the_intake(h):
    _set_lang(OWNER, "en")
    entries = _run_intake(h)
    assert len(entries) >= 5, "ca thử hỏng: bot gần như không trả lời (%d tin)" % len(entries)
    left = _left(_wire(entries, OWNER))
    assert not left, "còn chữ Việt:\n" + "\n---\n".join(left)


@pytest.mark.timeout(120)
def test_vietnamese_broker_gets_the_same_text(h):
    _set_lang(OWNER, "vi")
    entries = _run_intake(h)
    rendered = _wire(entries, OWNER)
    assert [t for t, _ in rendered] == [e.get("text") or "" for e in entries]
    assert any(VI.search(t) for t, _ in rendered)
