"""EDITREPLY (Khanh 29/11, staging Telegram): after "Anh muốn sửa gì?" the broker typed
"2PN giá 13 rt" instead of tapping a field; the bot read it as a renter request. Text typed in the
picker's window must edit THAT listing (preview old -> new, Lưu / Sửa lại); nothing read -> one
question (Sửa căn này / Đây là khách mới / Hủy), never a client on its own; past the window and
without a picker the old routing stays (a renter request still becomes a client)."""
import os
import tempfile
import unittest
from types import SimpleNamespace

import bot
from core import config
from core import confirm_channel as _cc
import db
from listings import edit_pick
from test_deal_edit_bot import Bot, Update


class Ctx:
    def __init__(self, out):
        self.user_data, self.bot = _cc.ChannelUserData(), Bot(out)


class EditReplyTests(unittest.IsolatedAsyncioTestCase):
    UID = 92901

    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "bot.sqlite")
        self.old_path = config.DB_PATH
        config.DB_PATH = self.path
        db.init_db(self.path)
        db.get_or_create_broker(self.UID, "u", "U", path=self.path)
        self.out = []
        self.ctx = Ctx(self.out)
        self.lid = db.create_listing(
            self.UID, status="submitted", photo_file_ids=["p1", "p2"],
            parsed={"price_vnd": 12_000_000, "bedrooms": 1.0, "primary_phone": "0905123456",
                    "district": "Ngũ Hành Sơn", "building_name": "My Da Dong 12",
                    "property_type": "apartment"})

    async def asyncTearDown(self):
        config.DB_PATH = self.old_path

    def parsed(self):
        return db.get_listing(self.lid).get("parsed") or {}

    def texts(self):
        return [o[2] for o in self.out]

    def buttons(self, entry=-1):
        markup = self.out[entry][3]
        return [b for row in (markup.inline_keyboard if markup else []) for b in row]

    async def tap(self, data):
        await bot.on_callback(Update(self.UID, self.out, data=data), self.ctx)

    async def type(self, text):
        update = Update(self.UID, self.out, text=text)
        update.message.chat = SimpleNamespace(id=self.UID, type="private")
        update.message.media_group_id = update.message.caption = None
        update.message.reply_to_message = None
        await bot.on_text(update, self.ctx)

    async def open_picker(self):
        await self.tap(f"editpick:{self.lid}")
        self.assertIn("muốn sửa gì", self.out[-1][2])

    def assert_no_client_card(self):
        joined = "\n".join(self.texts())
        self.assertNotIn("Em bóc được", joined)
        self.assertNotIn("nhu cầu tìm nhà", joined)

    async def test_exact_text_2pn_gia_13_rt_previews_then_saves(self):
        await self.open_picker()
        await self.type("2PN giá 13 rt")
        self.assert_no_client_card()
        card = self.out[-1][2]
        self.assertEqual(card.count("→"), 2, card)          # giá + phòng ngủ, cũ -> mới
        self.assertIn("13", card)
        labels = [b.text for b in self.buttons()]
        self.assertEqual(labels, ["✅ Lưu", "✏️ Sửa lại"], card)
        self.assertEqual(self.parsed()["price_vnd"], 12_000_000)   # preview writes nothing
        await self.tap(self.buttons()[0].callback_data)
        self.assertEqual(self.parsed()["price_vnd"], 13_000_000, self.texts())
        self.assertEqual(float(self.parsed()["bedrooms"]), 2.0, self.texts())
        self.assertIn("Đã lưu", self.out[-1][2])

    async def test_13tr_reads_price(self):
        await self.open_picker()
        await self.type("13tr")
        self.assert_no_client_card()
        self.assertIn("→", self.out[-1][2])
        await self.tap(f"edpk:save:{self.lid}")
        self.assertEqual(self.parsed()["price_vnd"], 13_000_000)

    async def test_rt_only_after_number(self):
        self.assertEqual(edit_pick.normalize_reply("giá 13 rt"), "giá 13 tr")
        self.assertEqual(edit_pick.normalize_reply("13rt"), "13tr")
        self.assertEqual(edit_pick.normalize_reply("rt ok"), "rt ok")
        listing = db.get_listing(self.lid)
        self.assertEqual([c["new"] for c in edit_pick.read_changes(listing, "13 rt")], [13_000_000])

    async def test_redo_keeps_window(self):
        await self.open_picker()
        await self.type("2PN giá 13 rt")
        await self.tap(f"edpk:redo:{self.lid}")
        self.assertEqual(self.parsed()["price_vnd"], 12_000_000)
        await self.type("giá 14tr")
        await self.tap(f"edpk:save:{self.lid}")
        self.assertEqual(self.parsed()["price_vnd"], 14_000_000)

    async def test_gibberish_asks_one_question_never_creates_client(self):
        await self.open_picker()
        before = len(db.list_clients(self.UID)) if hasattr(db, "list_clients") else 0
        await self.type("asdf qwe zz")
        self.assert_no_client_card()
        labels = [b.text for b in self.buttons()]
        self.assertEqual(labels, ["✏️ Sửa căn này", "👤 Đây là khách mới", "❌ Hủy"], self.out[-1][2])
        app = self.buttons()[0]
        self.assertTrue(app.web_app.url.endswith(f"/v3/listings/{self.lid}/edit"), app.web_app.url)
        if hasattr(db, "list_clients"):
            self.assertEqual(len(db.list_clients(self.UID)), before)
        await self.tap(f"edpk:cancel:{self.lid}")
        self.assertIsNone(edit_pick.live(self.ctx))

    async def test_window_expired_routes_as_before(self):
        await self.open_picker()
        self.ctx.user_data[edit_pick.KEY]["at"] -= edit_pick.EDIT_PICK_WINDOW_S + 1
        await self.type("2PN giá 13 rt")
        self.assertNotIn("Em đọc được thay đổi", "\n".join(self.texts()))
        self.assertIsNone(self.ctx.user_data.get(edit_pick.KEY))
        self.assertEqual(self.parsed()["price_vnd"], 12_000_000)

    async def test_long_renter_request_without_picker_still_offers_client(self):
        text = ("Khách mình cần thuê căn hộ 2PN khu An Thượng, Ngũ Hành Sơn, ngân sách 15-17tr/tháng, "
                "thuê 6 tháng, dọn vào đầu tháng 12, có nuôi mèo nhỏ. Ai có căn phù hợp inbox mình nhé, "
                "khách người Hàn đi làm, cần gấp trong tuần này.")
        await self.type(text)
        self.assertIn("nhu cầu tìm nhà", "\n".join(self.texts()))

    async def test_bridge_copies_preview_and_unclear_answers_as_numbers(self):
        from intake import bridge_relay
        _, opts = bridge_relay.relay_content(
            {"text": "x", "reply_markup": edit_pick.preview_keyboard(self.lid)})
        self.assertEqual([o["label"] for o in opts], ["✅ Lưu", "✏️ Sửa lại"])
        _, opts = bridge_relay.relay_content(
            {"text": "x", "reply_markup": edit_pick.unclear_keyboard(self.lid)})
        self.assertEqual([o["label"] for o in opts], ["👤 Đây là khách mới", "❌ Hủy"])

    async def test_zalo_text_after_zalo_picker_edits_listing(self):
        with _cc.origin_scope("zalo"):
            edit_pick.arm(self.ctx, self.lid)
            pick = edit_pick.live(self.ctx)
            update = Update(self.UID, self.out, text="2PN giá 13 rt")
            self.assertTrue(await edit_pick.handle_text(update, self.ctx, pick, "2PN giá 13 rt"))
            await edit_pick.callback(Update(self.UID, self.out, data=f"edpk:save:{self.lid}"), self.ctx)
        self.assertEqual(self.parsed()["price_vnd"], 13_000_000)

    async def test_picker_slot_is_per_channel(self):
        edit_pick.arm(self.ctx, self.lid)
        with _cc.origin_scope("zalo"):
            self.assertIsNone(edit_pick.live(self.ctx))
        self.assertIsNotNone(edit_pick.live(self.ctx))
        with _cc.origin_scope("zalo"):
            edit_pick.arm(self.ctx, self.lid)
            self.assertIsNotNone(edit_pick.live(self.ctx))


if __name__ == "__main__":
    unittest.main()
