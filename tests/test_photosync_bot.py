"""Bot photo viewer and deletion use canonical photo entries."""
import asyncio

import db
from listings import feat_listings
from media import listing_photos
from media import photo_rules
from test_flows import LinhFlowTest, MockCallbackQuery, MockUpdate, MockUser


class _MediaBot:
    def __init__(self, outbox):
        self.outbox = outbox

    async def send_media_group(self, chat_id, media):
        self.outbox.append({"kind": "media", "chat_id": chat_id,
                            "media": [item.media for item in media]})

    async def send_message(self, chat_id, text, **kwargs):
        self.outbox.append({"kind": "send", "chat_id": chat_id, "text": text})


class TestPhotoSyncBot(LinhFlowTest):
    async def _view(self, uid, listing_id):
        ctx = self.ctx(uid)
        ctx.bot = _MediaBot(self.outbox)
        msg = self._msg(uid)
        update = MockUpdate(callback_query=MockCallbackQuery(
            self.outbox, f"photos:{listing_id}:0:s:a", MockUser(uid), msg))
        await feat_listings.view_photos_cb(update, ctx)
        return ctx

    async def _confirm_delete(self, uid, listing_id, ctx, picked):
        # entry_ids come from the displayed list saved by the viewer.
        pd = ctx.user_data.get("photo_delete") or {}
        ids = pd.get("entry_ids") or [
            e["id"] for e in listing_photos.list_entries(db.get_listing(listing_id))
            if listing_photos.telegram_media(e)]
        mask, sig = photo_rules.delete_choice_token(ids, picked)
        query = MockCallbackQuery(self.outbox, f"photos:del:{listing_id}:{mask}:{sig}",
                                  MockUser(uid), self._msg(uid))
        await feat_listings.photo_delete_confirm_cb(MockUpdate(callback_query=query), ctx)

    async def test_web_only_entry_is_viewed_and_deleted_by_its_display_number(self):
        uid = self.broker(phone="0905123456")
        listing = self.listing(uid)
        db.update_listing(listing["id"], photos=[{
            "id": "web-1", "telegram_file_id": None,
            "web_url": "https://images.example/web.jpg",
        }])

        ctx = await self._view(uid, listing["id"])

        self.assertEqual(self.outbox[-2]["media"], ["https://images.example/web.jpg"])
        self.assertIn("tổng 1 ảnh", self.outbox[-1]["text"])
        await feat_listings._handle_photo_delete_answer(
            MockUpdate(message=self._msg(uid, text="1")), ctx,
            ctx.user_data["photo_delete"], "1")
        await self._confirm_delete(uid, listing["id"], ctx, [1])
        self.assertEqual(db.get_listing(listing["id"])["photos"], [])

    async def test_mixed_entries_keep_canonical_order_and_count(self):
        uid = self.broker(phone="0905123456")
        listing = self.listing(uid)
        db.update_listing(listing["id"], photos=[
            {"id": "tg", "telegram_file_id": "tg-first", "web_url": None},
            {"id": "web", "telegram_file_id": None, "web_url": "https://images.example/second.jpg"},
            {"id": "both", "telegram_file_id": "tg-third", "web_url": "https://images.example/third.jpg"},
        ])

        await self._view(uid, listing["id"])

        self.assertEqual(self.outbox[-2]["media"], ["tg-first", "https://images.example/second.jpg", "tg-third"])
        self.assertIn("tổng 3 ảnh", self.outbox[-1]["text"])

    async def test_legacy_misaligned_row_deletes_displayed_entry_not_other_array_index(self):
        uid = self.broker(phone="0905123456")
        listing = self.listing(uid)
        db.update_listing(listing["id"], photos=[
            {"id": "first", "telegram_file_id": "f1", "web_url": "https://images.example/u1.jpg"},
            {"id": "shown", "telegram_file_id": "f2", "web_url": "https://images.example/u3.jpg", "legacy_pairing": True},
            {"id": "last", "telegram_file_id": "f3", "web_url": None},
        ])
        ctx = await self._view(uid, listing["id"])

        await feat_listings._handle_photo_delete_answer(
            MockUpdate(message=self._msg(uid, text="2")), ctx,
            ctx.user_data["photo_delete"], "2")
        await self._confirm_delete(uid, listing["id"], ctx, [2])
        remaining = db.get_listing(listing["id"])["photos"]
        self.assertEqual([entry["id"] for entry in remaining], ["first", "last"])
        self.assertEqual(remaining[0]["web_url"], "https://images.example/u1.jpg")
