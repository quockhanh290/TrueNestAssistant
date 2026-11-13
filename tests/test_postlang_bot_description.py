import asyncio
import hashlib
import sys
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "acceptance" / "regen"))

import db  # noqa: E402
from listings import feat_listings  # noqa: E402
from regen_harness import (FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness)  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.translator = lambda text, lang: "".join(
        char for char in unicodedata.normalize("NFD", text)
        if not unicodedata.combining(char)) + f" ({lang})"
    yield harness
    harness.close()


def _run_description_edit(h, uid):
    lid = h.listing(uid, description="Căn góc thoáng")
    h.generated(uid, lid, "vi")
    h.generated(uid, lid, "en")
    assert h.web_save(uid, lid, "en", "My own English wording")[0] == 200
    cursor = len(h.outbox)

    async def go():
        message = FakeMessage(h, FakeChat(uid), FakeUser(uid), text="Mô tả mới")
        await feat_listings._finish_edit(
            FakeUpdate(message=message), h.ctx(uid), lid, "description",
            "Mô tả mới", 0, "s:a", False)

    asyncio.run(go())
    entries = h.outbox[cursor:]
    # feat_listings.py:1290-1305 appends the shared post notice to this exact confirmation.
    assert len(entries) == 1
    assert entries[0]["chat_id"] == uid
    assert entries[0]["text"] == (
        "Em cập nhật mô tả rồi nhé ✓\n"
        "Bài đã sửa tay được giữ nguyên. Chọn Tạo lại nếu muốn thay bằng bản mới.")
    assert db.get_saved_post(lid, "en") == "My own English wording"


def test_bot_description_edit_shows_shared_notice_on_real_handler(h):
    _run_description_edit(h, h.broker(62011, tier="pro"))


def test_mutation_masking_hand_edit_turns_bot_description_notice_red(h, monkeypatch):
    uid = h.broker(62012, tier="pro")
    original = db.get_saved_post_meta

    def bad_meta(listing_id, lang=None, path=None):
        metas = original(listing_id, path=path) or {}
        if lang:
            meta = dict(metas.get(lang) or {})
            text = db.get_saved_post(listing_id, lang, path=path) or ""
            meta["built_text_hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
            return meta
        return metas

    monkeypatch.setattr(db, "get_saved_post_meta", bad_meta)
    with pytest.raises(AssertionError):
        _run_description_edit(h, uid)
