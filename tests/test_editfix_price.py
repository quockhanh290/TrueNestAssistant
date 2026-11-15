"""EDITFIX: after Sửa -> Giá thuê the next typed text answers the edit prompt,
even when a missing-field question (awaiting) or an unsaved summary (confirming)
is still pending from before."""
import os
import tempfile
import unittest

import bot
from core import config
import db
from test_deal_edit_bot import Ctx, Update


class EditPriceOverPendingStateTests(unittest.IsolatedAsyncioTestCase):
    UID = 92001

    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "bot.sqlite")
        self.old_path = config.DB_PATH
        config.DB_PATH = self.path
        db.init_db(self.path)
        db.get_or_create_broker(self.UID, "u", "U", path=self.path)
        self.out = []
        self.ctx = Ctx(self.out)
        self.lid = db.create_listing(
            self.UID, status="draft", photo_file_ids=["p"],
            parsed={"price_vnd": 22_000_000, "primary_phone": "0905123456",
                    "district": "Hải Châu", "property_type": "apartment"})

    async def asyncTearDown(self):
        config.DB_PATH = self.old_path

    def price(self):
        return (db.get_listing(self.lid).get("parsed") or {}).get("price_vnd")

    async def type_price(self):
        self.ctx.user_data["editing"] = {"listing_id": self.lid, "field": "price_vnd",
                                         "page": 0, "filt": "a"}
        await bot.on_text(Update(self.UID, self.out, text="13tr"), self.ctx)

    async def test_pending_missing_field_question(self):
        self.ctx.user_data["awaiting"] = {"listing_id": self.lid, "field": "bedrooms",
                                          "remaining": []}
        await self.type_price()
        self.assertEqual(self.price(), 13_000_000, [o[2] for o in self.out])
        self.assertIn("awaiting", self.ctx.user_data)  # form progress kept

    async def test_pending_unsaved_summary(self):
        self.ctx.user_data["confirming"] = {"listing_id": self.lid,
                                            "several_prices_notice": None}
        await self.type_price()
        self.assertEqual(self.price(), 13_000_000, [o[2] for o in self.out])
        self.assertIn("confirming", self.ctx.user_data)


if __name__ == "__main__":
    unittest.main()
