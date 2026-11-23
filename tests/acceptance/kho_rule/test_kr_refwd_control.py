"""CONTROLS of REFWD, green before and after: the kho round does not touch the text step (answer g).

Real bot handlers and real posts, through the harness of tests/acceptance/refwd.
"""
import pathlib
import sys

_REFWD = str(pathlib.Path(__file__).resolve().parents[1] / "refwd")
if _REFWD not in sys.path:
    sys.path.append(_REFWD)

from refwd_common import DAYS, RefwdCase, db, photos  # noqa: E402


class TestRefwdAfterTheRoomsWereEdited(RefwdCase):
    async def published(self):
        uid = self.broker(phone="0900000000")
        _x, n1 = await self.x_and_n1(uid)
        self.complete(n1, uid)
        self.clock.advance(DAYS)
        return uid, n1, self.live_ids(uid)

    def edit_rooms(self, lid):
        parsed = dict(db.get_listing(lid)["parsed"])
        parsed["bedrooms"] = 3 if parsed.get("bedrooms") != 3 else 2
        db.update_listing(lid, parsed=parsed)
        self.assertEqual(db.get_listing(lid)["parsed"]["bedrooms"], parsed["bedrooms"], "fixture: edited")

    async def test_control_the_same_post_again_still_points_at_the_old_home(self):
        """CONTROL, green before and after."""
        uid, n1, before = await self.published()
        self.edit_rooms(n1)
        mark = await self.forward(uid, tag="a")
        self.assert_same_post_notice(mark, n1, "rooms edited, the same post")
        self.assertEqual(self.live_ids(uid), before, self.shape(uid))

    async def test_control_the_same_post_with_new_photos_makes_no_home_without_asking(self):
        """CONTROL, green before and after: taken as today."""
        uid, n1, before = await self.published()
        self.edit_rooms(n1)
        mark = await self.forward(uid, files=list(photos("a")) + list(photos("c")), tag="c")
        self.assertTrue(self.message_with_button_for(mark, n1), [m["text"][:120] for m in self.messages(mark)])
        self.assertEqual(self.live_ids(uid), before, self.shape(uid))

    async def test_control_an_open_question_is_not_closed_by_the_edit(self):
        """CONTROL, green before and after: the answer still works."""
        uid, n1, before = await self.published()
        question = self.assert_same_post_notice(await self.forward(uid, tag="b"), n1, "asked")
        old = db.get_listing(n1).get("confirmed_at") or 0
        self.edit_rooms(n1)
        await self.drain(12)
        self.clock.advance(60)
        await self.cb(uid, self.button_data(question, "Còn trống"))
        await self.drain(12)
        self.assertGreater(db.get_listing(n1).get("confirmed_at") or 0, old, "the question was still open")
        self.assertEqual(self.live_ids(uid), before, self.shape(uid))
