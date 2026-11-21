"""REFWD shared rule + mini app (Opus, 21/11/2026). Spec: .coord/refwd/spec.md. Harness: refwd_common.py.

Bot = web: "is this the same post as one of my homes?" is ONE function, db.find_same_post (spec section 3),
called by the bot intake and by the shared writer listings.write_core.submit_listing (which the mini app
save of a draft goes through). The web case that exists today: a draft made by the old chain (N2, same
text and pictures as N1) is completed in the mini app -> the 409 names N1 as the same post instead of
"có vẻ giống ... bấm Vẫn tạo mới".

Tests named test_control_* are green on main 35bac9ec and must stay green; the others are red on main for
the reason in their docstring.
Never import this file outside pytest.
"""
import datetime
import pathlib
import sys
from unittest.mock import patch

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from refwd_common import (FULL_FIELDS, POST_P, POST_P_PRICE, RefwdCase, db, photos)  # noqa: E402


def _rule():
    fn = getattr(db, "find_same_post", None)
    if not callable(fn):
        raise AssertionError("db.find_same_post chưa có (REFWD spec mục 3)")
    return fn


class WebCase(RefwdCase):
    def legacy_copy(self, uid, text=POST_P, tag="z", extra=()):
        """A draft the old chain left behind (made on main by a second 'Vẫn tạo mới')."""
        files = list(photos(tag)) + list(extra)
        parsed = {"price_vnd": 17_000_000.0, "bedrooms": 3.0, "area_m2": 70.0, "district": "Hải Châu",
                  "street": "Đường Phan Trọng Tuệ", "property_type": "house", "primary_phone": "0905123456"}
        lid = db.create_listing(uid, raw_text=text, photo_file_ids=files, parsed=parsed, status="draft")
        self.seed_hashes(lid, files)
        return lid

    def web_save(self, uid, lid):
        from webapp import api
        fields = dict(FULL_FIELDS, available_from=datetime.date.today().isoformat())
        return api.update_listing(uid, lid, fields)


class TestSharedRule(WebCase):
    async def test_w1_rule_finds_n1_for_the_same_post(self):
        """Red on main: db.find_same_post does not exist."""
        fn = _rule()
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        n2 = self.legacy_copy(uid)
        row = db.get_listing(n2)
        hit = fn(uid, raw_text=row["raw_text"], photo_hashes=db.listing_hash_groups(row), exclude_id=n2)
        self.assertEqual((hit or {}).get("id"), n1, f"same post not found: {hit}")

    async def test_w2_rule_says_no_where_the_owner_said_no(self):
        """Red on main: db.find_same_post does not exist. Price edited / a new picture / another broker's
        home / a deleted N1 are NOT the same post."""
        fn = _rule()
        uid = self.broker(phone="0905123456")
        x_id, n1 = await self.x_and_n1(uid)
        price = db.get_listing(self.legacy_copy(uid, text=POST_P_PRICE, tag="p"))
        self.assertIsNone(fn(uid, raw_text=price["raw_text"], photo_hashes=db.listing_hash_groups(price),
                             exclude_id=price["id"]), "price edit taken as the same post")
        more = db.get_listing(self.legacy_copy(uid, tag="q", extra=("qnew",)))
        self.assertIsNone(fn(uid, raw_text=more["raw_text"], photo_hashes=db.listing_hash_groups(more),
                             exclude_id=more["id"]), "post with a new picture taken as the same post")
        other = self.broker(phone="0905999888")
        mine = db.get_listing(n1)
        self.assertIsNone(fn(other, raw_text=mine["raw_text"], photo_hashes=db.listing_hash_groups(mine)),
                          "another broker's home returned")
        db.set_listing_status(n1, "deleted")
        same = db.get_listing(self.legacy_copy(uid, tag="r"))
        hit = fn(uid, raw_text=same["raw_text"], photo_hashes=db.listing_hash_groups(same), exclude_id=same["id"])
        self.assertNotIn((hit or {}).get("id"), (n1, x_id), f"deleted N1 / other-text X returned: {hit}")


class TestWebSave(WebCase):
    async def test_w3_web_save_of_a_chain_copy_names_n1(self):
        """Red on main: the mini app save of the chain copy N2 answers 409 'duplicate_listing'
        ('... bấm Vẫn tạo mới nếu đây là căn khác'). Expected: 409 error 'same_post' naming N1."""
        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        n2 = self.legacy_copy(uid)
        body, status = self.web_save(uid, n2)
        self.assertEqual(status, 409, body)
        self.assertEqual(body.get("error"), "same_post", body)
        self.assertEqual((body.get("same_post") or {}).get("id"), n1, body)
        self.assertNotIn("Vẫn tạo mới", body.get("error_vi") or "", body)
        self.assertIn(db.get_listing(n2)["status"], ("draft", "pending_info"), "N2 published anyway")

    async def test_w4_bot_and_web_both_ask_the_one_rule(self):
        """Red on main: db.find_same_post does not exist. The bot forward and the web save both call it
        (through the module attribute db.find_same_post) and both name the same home."""
        real = _rule()
        calls = []

        def spy(*a, **k):
            out = real(*a, **k)
            calls.append((k.get("raw_text", a[1] if len(a) > 1 else ""), (out or {}).get("id")))
            return out

        uid = self.broker(phone="0905123456")
        _x, n1 = await self.x_and_n1(uid)
        with patch.object(db, "find_same_post", spy):
            await self.forward(uid, tag="b")
            bot_hits = [hit for _t, hit in calls]
            calls.clear()
            self.web_save(uid, self.legacy_copy(uid))
            web_hits = [hit for _t, hit in calls]
        self.assertIn(n1, bot_hits, f"bot did not ask db.find_same_post: {bot_hits}")
        self.assertIn(n1, web_hits, f"web save did not ask db.find_same_post: {web_hits}")

    async def test_control_web_save_of_a_price_edit_still_asks_as_before(self):
        """A draft whose text differs (price edited) gets today's 409 'duplicate_listing'."""
        uid = self.broker(phone="0905123456")
        await self.x_and_n1(uid)
        n2 = self.legacy_copy(uid, text=POST_P_PRICE, tag="s")
        body, status = self.web_save(uid, n2)
        self.assertEqual(status, 409, body)
        self.assertEqual(body.get("error"), "duplicate_listing", body)
