"""FBLINK 12/12 (Khanh duyet truoc): tin chi co link Facebook -> bot xin dan chu, khong tai link, khong goi AI."""
import os
import sys
import tempfile

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="fblink_"), "scratch.db"))
os.environ["LISTING_AI"] = "0"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
from intake import fb_link  # noqa: E402

LINKS = [
    "https://www.facebook.com/share/p/abc123/",
    "https://m.facebook.com/groups/1/posts/2",
    "fb.me/xyz",
    "https://fb.watch/abc/",
    "http://fb.com/groups/9/permalink/8/?ref=share",
    "Xem bài này nè https://www.facebook.com/share/p/abc123/",
]
VI = "Em chưa mở được link Facebook. {Pn} mở bài, bấm sao chép chữ rồi dán vào đây giúp em, kèm ảnh nếu có nhé."
EN = ("I can't open Facebook links. Please open the post, copy its text and paste it here, "
      "with photos if you have them.")


@pytest.mark.parametrize("text", LINKS)
def test_link_only_is_detected(text):
    assert fb_link.is_link_only(text)


@pytest.mark.parametrize("text", [
    "Cho thuê căn hộ 2PN giá 12tr https://www.facebook.com/share/p/abc123/",
    "https://www.facebook.com/share/p/abc123/ 0905123456",
    "https://example.com/post",
    "https://notfacebook.com/abc",
    "https://facebook.com.evil.example/x",
    "Căn hộ Mỹ Khê view biển nội thất đầy đủ gần biển giá tốt https://fb.me/xyz",
    "",
])
def test_other_text_is_not_link_only(text):
    assert not fb_link.is_link_only(text)


class FbLinkFlow(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import broker_lang
        broker_lang.forget()          # the language cache outlives the per-test DB reset

    async def asyncTearDown(self):
        from core import broker_lang
        broker_lang.forget()
        await super().asyncTearDown()

    async def test_vi_reply_uses_broker_pronoun_and_nothing_else_is_sent(self):
        uid = self.broker()
        for link in LINKS:
            self.outbox.clear()
            await self.text(uid, link)
            from core.utils import get_pronoun
            pn = get_pronoun(uid)
            want = VI.format(Pn=pn[:1].upper() + pn[1:])
            assert self.texts() == [want], (link, self.texts())

    async def test_en_reply_for_english_broker(self):
        uid = self.broker()
        from db.core import set_broker_ui_lang
        set_broker_ui_lang(uid, "en")
        await self.text(uid, "https://m.facebook.com/groups/1/posts/2")
        assert self.texts() == [EN]

    async def test_no_ai_and_no_fetch(self):
        from unittest.mock import patch
        uid = self.broker()
        with patch("urllib.request.urlopen", side_effect=AssertionError("fetched")), \
                patch("socket.create_connection", side_effect=AssertionError("network")):
            await self.text(uid, "https://www.facebook.com/share/p/abc123/")
        assert len(self.texts()) == 1

    async def test_link_with_listing_text_goes_the_old_way(self):
        uid = self.broker()
        await self.text(uid, "Cho thuê căn hộ 2PN Sơn Trà giá 12tr, đầy đủ nội thất, liên hệ 0905123456 "
                             "https://www.facebook.com/share/p/abc123/")
        assert VI.split("{Pn}")[0] not in "".join(self.texts())
