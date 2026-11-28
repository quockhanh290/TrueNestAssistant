"""BRIDGELANE (b) 27/11 — dòng "📥 Tin chuyển từ…" đi chung tin đăng lại (chú thích album / tin chữ)
khi vừa giới hạn của Telegram, bớt một lời gọi API mỗi bài cầu. Update giả đưa vào luồng forward
vẫn chỉ mang văn bản gốc, không kèm dòng tiêu đề."""
import asyncio
from types import SimpleNamespace

import pytest

from intake import feat_bridge

HEAD = "📥 Tin chuyển từ Zalo — em đọc như tin chuyển tiếp nhé:"


class FakeBot:
    def __init__(self):
        self.calls = []
        self.mid = 100

    def _msg(self, photo):
        self.mid += 1
        return SimpleNamespace(message_id=self.mid, media_group_id="g1" if photo else None,
                               photo=[SimpleNamespace(to_dict=lambda: {"file_id": "f"})] if photo else None)

    async def send_message(self, chat_id, text):
        self.calls.append(("text", text))
        return self._msg(False)

    async def send_photo(self, chat_id, photo, caption=None):
        self.calls.append(("photo", caption))
        return self._msg(True)

    async def send_media_group(self, chat_id, media):
        self.calls.append(("album", media[0].caption))
        return [self._msg(True) for _ in media]


@pytest.fixture
def photos(tmp_path):
    out = []
    for i in range(3):
        p = tmp_path / f"p{i}.jpg"
        p.write_bytes(b"\xff\xd8\xff" + bytes([i]))
        out.append(str(p))
    return out


def _post(text, photos):
    bot = FakeBot()
    updates = asyncio.run(feat_bridge._post_original(SimpleNamespace(bot=bot), 7, text, photos, "Zalo"))
    return bot.calls, [u["message"] for u in updates]


def test_album_with_short_text_is_one_call_header_in_caption(photos):
    calls, msgs = _post("Cho thuê căn 2PN 12 triệu", photos)
    assert calls == [("album", HEAD + "\n\nCho thuê căn 2PN 12 triệu")]
    assert msgs[0]["caption"] == "Cho thuê căn 2PN 12 triệu"          # intake reads only the original
    assert all("caption" not in m for m in msgs[1:])


def test_single_photo_with_text(photos):
    calls, msgs = _post("Studio 6 triệu", photos[:1])
    assert calls == [("photo", HEAD + "\n\nStudio 6 triệu")]
    assert msgs[0]["caption"] == "Studio 6 triệu"


def test_photos_only_header_is_the_caption_but_not_in_intake(photos):
    calls, msgs = _post("", photos)
    assert calls == [("album", HEAD)]
    assert all("caption" not in m for m in msgs)


def test_text_only_is_one_message(photos):
    calls, msgs = _post("Cần cho thuê nhà nguyên căn", [])
    assert calls == [("text", HEAD + "\n\nCần cho thuê nhà nguyên căn")]
    assert msgs[0]["text"] == "Cần cho thuê nhà nguyên căn"


def test_text_too_long_for_caption_header_joins_the_text_message(photos):
    text = "x" * (feat_bridge.CAPTION_MAX + 5)
    calls, msgs = _post(text, photos)
    assert calls == [("text", HEAD + "\n\n" + text), ("album", None)]
    assert msgs[0]["text"] == text


def test_text_fits_caption_only_without_header_keeps_header_separate(photos):
    text = "y" * (feat_bridge.CAPTION_MAX - 3)       # fits alone, not with the header
    calls, msgs = _post(text, photos)
    assert calls == [("text", HEAD), ("album", text)]
    assert msgs[0]["caption"] == text
