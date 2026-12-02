"""INTAKE2 round 3 tests: the eight failures of the gate of 01/11 (.coord/intake2/gate/gate_opus.md),
plus its two notes. Rules G10-G12: meaning, not sentences. Every test enters through the real handlers.

Place next to test_intake2.py, whose frame it reuses:
    tests/acceptance/intake2/test_intake2_r3.py
    LISTING_AI=0 BOT_DB_PATH=<temp file> python -m pytest tests/acceptance/intake2/test_intake2_r3.py

Names say the failure number: test_e1_ is failure 1 of the gate. test_guard_ stays green before and after
the fix. test_note_ and test_guard_note_ cover the two notes. Not covered on purpose, waiting for the owner: the search step, a short
correction read as a renter post, the strike of a hand paste with a photo. Parity tests therefore compare what the
broker ends up with, never the strike count.
The owner settled those three on 01/11: test_k1_, test_k2_, test_k3_ at the end of this file.

The ordinary frame turns the window timer off (feat_intake._flush_after is a no-op), so it cannot see failure 4.
TimerDuringProcessing below runs the real timer function at the moment it can really wake: while the
one or two second pause inside _process_buffer is running. When it wakes is simulated, not measured on a phone.
"""
import _layout  # reorg: topic dirs on sys.path
import ast
import re
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import AsyncMock, patch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_intake2 as t2  # noqa: E402  (brings the FWDFIX frame, repo paths and temp DB)
from test_intake2 import IntakeCase, RENTER_POSTS, SALE_POSTS, TEXT_A, TEXT_B, TEXT_C  # noqa: E402

base = t2.base
tf = t2.tf
db = t2.db
feat_intake = t2.feat_intake
config = base.config
listing_parser = t2.listing_parser
MAX_PHOTOS = base.MAX_PHOTOS
_buffers = feat_intake._buffers
REPO = Path(feat_intake.__file__).resolve().parent.parent

SHORT_CAPTIONS = ("giá 13tr", "view biển đẹp nha")


class TimerDuringProcessing:
    """Runs the real _flush_after for one basket during the first sleep of _process_buffer on that basket.

    In production the basket's timer is a task of its own, so it can wake at any await. This calls the
    real timer function at that await, with the basket's deadline passed. A correct handler has already
    taken the basket out of _buffers, so the timer finds nothing and returns.
    """

    def __init__(self, case, uid, basket):
        self.case, self.uid, self.basket = case, uid, basket
        self.processing = 0
        self.fired = False
        self.stack = ExitStack()

    def __enter__(self):
        real_process = feat_intake._process_buffer
        real_action = tf.MockBot.send_chat_action

        async def process(uid, buf, ctx, *a, **k):
            mine = buf is self.basket
            self.processing += 1 if mine else 0
            try:
                return await real_process(uid, buf, ctx, *a, **k)
            finally:
                self.processing -= 1 if mine else 0

        async def send_chat_action(bot, *a, **k):
            # đổi theo PHOTOACK 5/11: _process_buffer no longer sleeps; its
            # first await after taking the basket is the typing action.
            if self.processing and not self.fired:
                self.fired = True
                self.basket["deadline"] = self.case.clock() - 1
                await self.case._real_flush(self.uid, self.case.ctx(self.uid), self.basket)
            return await real_action(bot, *a, **k)

        self.stack.enter_context(patch.object(feat_intake, "_process_buffer", process))
        self.stack.enter_context(patch.object(tf.MockBot, "send_chat_action", send_chat_action))
        return self

    def __exit__(self, *exc):
        return self.stack.__exit__(*exc)


class R3(IntakeCase):
    async def open_basket(self, uid):
        """Text and photo of A inside the window: the basket is open, nothing is saved yet."""
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.photo(uid, "pa")
        self.clock.advance(1)
        return _buffers[uid]

    async def asked_field(self, uid, *, summary=False):
        """The bot waits for an answer about A, with or without A's summary still waiting."""
        lid = await self.summary_waiting(uid)
        ud = self.ud(uid)
        if not summary:
            ud.pop("confirming")
        ud["awaiting"] = {"listing_id": lid, "field": "area_m2", "remaining": [],
                          "optional_followup": True}
        return lid

    def records_with(self, uid, phrase):
        return [r for r in self.all_records(uid) if phrase in r[0]]

    def others(self, uid, lid):
        """Everything the broker owns other than listing A."""
        return ([(r.get("raw_text") or "", r.get("photo_file_ids") or [])
                 for r in self.rows(uid) if r["id"] != lid]
                + [(r.get("raw_text") or "", r.get("photo_file_ids") or []) for r in self.kept(uid)])

    def at_limit(self, uid):
        """The hourly allowance is used up by what the broker already has."""
        used = db.count_recent_listings(uid, hours=1)
        return patch.dict(config.RATE_LIMITS_PER_HOUR, {k: used for k in config.RATE_LIMITS_PER_HOUR})

    async def send(self, door, uid, text):
        if door == "text":
            await self.hand_text(uid, text)
        elif door == "text_then_photo":
            await self.text(uid, text)
            self.clock.advance(1)
            await self.photo(uid, "z1")
            await self.fire_flush(uid)
        elif door == "photo":
            await self.photo(uid, "z1", caption=text)
            await self.fire_flush(uid)
        elif door == "album":
            await self.album(uid, ["z1", "z2"], caption=text, mg_id="z")
            await self.fire_media(uid)
        else:
            self.fail(door)


# ======================================================================================
# Failure 1. Summary A waits, B opens a basket, C arrives inside its 5 seconds.
# ======================================================================================
class TestE1_ThirdPostInsideTheWindow(R3):

    async def test_e1_text_only_b_survives_c(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.text(uid, TEXT_C)
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid)
        self.assertEqual(len(self.records_with(uid, "3PN")), 1, f"B was lost: {self.shape(uid)}")
        self.assertEqual(len(self.records_with(uid, "studio")), 1, f"C was lost: {self.shape(uid)}")

    async def test_e1_b_keeps_its_photo_when_c_arrives(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.photo(uid, "pb")
        self.clock.advance(1)
        await self.text(uid, TEXT_C)
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(len(self.records_with(uid, "3PN")), 1, f"B was lost: {self.shape(uid)}")
        self.assertEqual(self.records_with(uid, "3PN")[0][1], ["pb"], self.shape(uid))
        self.assertEqual(len(self.records_with(uid, "studio")), 1, f"C was lost: {self.shape(uid)}")

    async def test_e1_c_with_its_own_photo_stays_apart_from_b(self):
        uid = self.broker()
        await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.text(uid, TEXT_C)
        self.clock.advance(1)
        await self.photo(uid, "pc")
        await self.fire_flush(uid)
        self.assertEqual(len(self.records_with(uid, "3PN")), 1, f"B was lost: {self.shape(uid)}")
        self.assertEqual(self.records_with(uid, "3PN")[0][1], [], self.shape(uid))
        self.assertEqual(self.records_with(uid, "studio")[0][1], ["pc"], self.shape(uid))
        self.assert_no_hybrid(uid)


# ======================================================================================
# Failure 2. A waits, B is in the basket, then an album with no caption.
# ======================================================================================
class TestE2_AlbumAfterB(R3):

    async def test_e2_album_goes_to_b_and_a_keeps_its_photos(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.album(uid, ["b1", "b2"], mg_id="bb")
        await self.fire_media(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2"])

    async def test_guard_e2_single_photo_control(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.photo(uid, "b1")
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(self.record_with(uid, "3PN")[1], ["b1"])


# ======================================================================================
# Failure 3. A basket with only A's text, then a caption that is a whole other post.
# ======================================================================================
class TestE3_CaptionAfterTextOnlyBasket(R3):

    async def test_e3_photo_with_full_caption_stays_apart(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.photo(uid, "pb", caption=TEXT_B)
        await self.fire_flush(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], [])
        self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])

    async def test_e3_album_with_full_caption_stays_apart(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.album(uid, ["b1", "b2"], caption=TEXT_B, mg_id="bb")
        await self.fire_media(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], [])
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2"])

    async def test_e3_a_sale_caption_does_not_take_the_text_with_it(self):
        """Same family: a text-only basket must survive a sale caption, and the sale makes nothing."""
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.photo(uid, "ps", caption=SALE_POSTS["apartment"])
        await self.fire_flush(uid)
        self.assertEqual(len(self.records_with(uid, "An Thượng")), 1, f"A was lost: {self.shape(uid)}")
        self.assertEqual(self.records_with(uid, "tỷ"), [], self.shape(uid))
        self.assertEqual(self.records_with(uid, "An Thượng")[0][1], [], self.shape(uid))

    async def test_guard_e3_short_caption_joins_the_text_as_before(self):
        for caption in SHORT_CAPTIONS:
            with self.subTest(caption=caption):
                uid = self.broker()
                await self.text(uid, TEXT_A)
                self.clock.advance(1)
                await self.photo(uid, "pa", caption=caption)
                await self.fire_flush(uid)
                self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
                raw, photos = self.all_records(uid)[0]
                self.assertIn("An Thượng", raw)
                self.assertIn(caption, raw)
                self.assertEqual(photos, ["pa"])

    async def test_guard_e3_short_album_caption_joins_the_text_as_before(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.album(uid, ["a1", "a2"], caption=SHORT_CAPTIONS[1], mg_id="aa")
        await self.fire_media(uid)
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
        raw, photos = self.all_records(uid)[0]
        self.assertIn("An Thượng", raw)
        self.assertIn(SHORT_CAPTIONS[1], raw)
        self.assertEqual(sorted(photos), ["a1", "a2"])

    async def test_guard_e3_rest_of_the_post_in_a_caption_joins(self):
        uid = self.broker()
        await self.text(uid, "Cho thuê 2PN An Thượng")
        self.clock.advance(1)
        await self.photo(uid, "pa", caption="giá 12tr/tháng, liên hệ 0905123456")
        await self.fire_flush(uid)
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))


# ======================================================================================
# Failure 4. The basket's own timer wakes while a handler is flushing that basket.
# ======================================================================================
class TestE4_NoSecondFlush(R3):

    def assert_one_a(self, uid, timer, photo="pa"):
        self.assertTrue(timer.fired, "the frame never got to wake the timer")
        hits = self.records_with(uid, "An Thượng")
        self.assertEqual(len(hits), 1, f"A was created twice: {self.shape(uid)}")
        self.assertEqual(hits[0][1], [photo])

    async def test_e4_text_path(self):
        uid = self.broker()
        basket = await self.open_basket(uid)
        with TimerDuringProcessing(self, uid, basket) as timer:
            await self.text(uid, TEXT_B)
            await self.drain()
        await self.fire_flush(uid)
        self.assert_one_a(uid, timer)
        self.assertEqual(len(self.records_with(uid, "3PN")), 1, self.shape(uid))

    async def test_e4_photo_with_caption_path(self):
        uid = self.broker()
        basket = await self.open_basket(uid)
        with TimerDuringProcessing(self, uid, basket) as timer:
            await self.photo(uid, "pb", caption=TEXT_B)
            await self.drain()
        await self.fire_flush(uid)
        self.assert_one_a(uid, timer)
        self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])

    async def test_e4_album_with_caption_path(self):
        uid = self.broker()
        basket = await self.open_basket(uid)
        with TimerDuringProcessing(self, uid, basket) as timer:
            await self.album(uid, ["b1", "b2"], caption=TEXT_B, mg_id="bb")
            await self.fire_media(uid)
        await self.fire_flush(uid)
        self.assert_one_a(uid, timer)
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2"])

    async def test_guard_e4_timer_first_gives_one_a(self):
        """The window closed before B arrived: the basket is gone and B starts clean."""
        uid = self.broker()
        await self.open_basket(uid)
        await self.fire_flush(uid)
        await self.text(uid, TEXT_B)
        await self.fire_flush(uid)
        self.assertEqual(len(self.records_with(uid, "An Thượng")), 1, self.shape(uid))


# ======================================================================================
# Failure 5. Hourly limit used up: a post sent while A waits must be stopped as without A.
# ======================================================================================
class TestE5_HourlyLimit(R3):

    async def outcome(self, door, *, state):
        """What a post sent at the limit leaves behind: (records other than A, hourly strikes, told)."""
        uid = self.broker()
        if state == "control":
            lid = await self.summary_waiting(uid)
            self.ud(uid).pop("confirming")
        elif state == "summary":
            lid = await self.summary_waiting(uid)
        else:
            lid = await self.asked_field(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        with self.at_limit(uid):
            await self.send(door, uid, TEXT_B)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"])
        return (len(self.others(uid, lid)), db.get_spam_status(uid).get("strikes", 0),
                len(self.outbox) > mark)

    async def test_guard_e5_control_without_a_is_stopped(self):
        for door in ("text", "photo", "album"):
            with self.subTest(door=door):
                made, strikes, told = await self.outcome(door, state="control")
                self.assertEqual(made, 0)
                self.assertEqual(strikes, 1)
                self.assertTrue(told)

    async def test_e5_photo_with_caption_while_a_waits(self):
        self.assertEqual(await self.outcome("photo", state="summary"), await self.outcome("photo", state="control"))

    async def test_e5_album_with_caption_while_a_waits(self):
        self.assertEqual(await self.outcome("album", state="summary"), await self.outcome("album", state="control"))

    async def test_e5_photo_with_caption_while_the_bot_asks_a_field(self):
        """The gate read this branch in the code and did not build it."""
        self.assertEqual(await self.outcome("photo", state="asked"), await self.outcome("photo", state="control"))

    async def test_e5_album_with_caption_while_the_bot_asks_a_field(self):
        self.assertEqual(await self.outcome("album", state="asked"), await self.outcome("album", state="control"))

    async def test_e5_text_then_photo_while_a_waits_makes_no_listing(self):
        """New, not in the gate: the text path opens B's basket without the hourly check it has elsewhere."""
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        with self.at_limit(uid):
            await self.send("text_then_photo", uid, TEXT_B)
        self.assertEqual([r for r in self.rows(uid) if r["id"] != lid], [], self.shape(uid))


# ======================================================================================
# Failure 6. An album with a sale or renter caption while the bot asks another field:
# the first photo is refused, the next two have no caption and must not walk through.
# ======================================================================================
class TestE6_RefusedAlbumWhileAsked(R3):

    async def refused_album(self, uid, post):
        await self.album(uid, ["s1", "s2", "s3"], caption=post, mg_id="ss")
        await self.fire_media(uid)

    async def test_e6_sale_album_leaves_nothing(self):
        uid = self.broker()
        lid = await self.asked_field(uid)
        self.clock.advance(6)
        await self.refused_album(uid, SALE_POSTS["apartment"])
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))
        self.assert_a_untouched(lid)

    async def test_e6_renter_album_leaves_nothing(self):
        uid = self.broker()
        lid = await self.asked_field(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.refused_album(uid, RENTER_POSTS["vi"])
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))
        self.assert_a_untouched(lid)
        self.assertTrue(self.offers_client(mark))

    async def test_e6_sale_album_with_a_summary_waiting(self):
        uid = self.broker()
        lid = await self.asked_field(uid, summary=True)
        self.clock.advance(6)
        await self.refused_album(uid, SALE_POSTS["apartment"])
        self.assert_a_untouched(lid)
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))

    async def test_e6_renter_album_with_a_summary_waiting(self):
        uid = self.broker()
        lid = await self.asked_field(uid, summary=True)
        self.clock.advance(6)
        await self.refused_album(uid, RENTER_POSTS["vi"])
        self.assert_a_untouched(lid)
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))

    async def test_e6_late_photo_of_the_refused_album_is_dropped_too(self):
        """A photo of the same album that lands after the window, as FWDFIX found on real albums."""
        uid = self.broker()
        lid = await self.asked_field(uid)
        self.clock.advance(6)
        await self.refused_album(uid, SALE_POSTS["apartment"])
        self.clock.advance(1)
        await self.album(uid, ["s4"], mg_id="ss")
        await self.fire_media(uid)
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))
        self.assert_a_untouched(lid)

    async def test_guard_e6_full_post_album_keeps_all_its_photos(self):
        for summary in (False, True):
            with self.subTest(summary=summary):
                uid = self.broker()
                lid = await self.asked_field(uid, summary=summary)
                self.clock.advance(6)
                await self.album(uid, ["b1", "b2", "b3"], caption=TEXT_B, mg_id="bb")
                await self.fire_media(uid)
                self.assert_a_untouched(lid)
                self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2", "b3"])

    async def test_guard_e6_summary_only_sale_album_is_refused_whole(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.refused_album(uid, SALE_POSTS["apartment"])
        self.assert_a_untouched(lid)
        self.assertEqual(self.others(uid, lid), [], self.shape(uid))


# ======================================================================================
# Failure 7. The three-way rule lives in one domain place. No test here names that place.
# ======================================================================================
def _functions(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _called_names(node):
    names = set()
    for call in ast.walk(node):
        if isinstance(call, ast.Call):
            f = call.func
            names.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
    return names


def _display_string_compares(path):
    """Lines that compare something with the sentence the verdict shows to a broker."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for part in [node.left, *node.comparators]:
                if (isinstance(part, ast.Constant) and isinstance(part.value, str)
                        and " " in part.value and "bán" in part.value):
                    out.append(f"{path.name}:{node.lineno}")
    return out


class TestE7_OneRule(R3):

    def test_e7_no_code_decides_on_a_display_sentence(self):
        files = [p for pattern in ("*.py", "db/*.py", "webapp/*.py") for p in (_layout.root_py(REPO) if pattern == "*.py" else REPO.glob(pattern))
                 if not p.name.startswith(("test_", "_"))]
        self.assertGreater(len(files), 20, "the scan found no source")
        self.assertIn("intake/feat_intake.py", {p.relative_to(REPO).as_posix() for p in files})
        found = [hit for p in files for hit in _display_string_compares(p)]
        self.assertEqual(found, [])

    def test_e7_no_handler_in_the_intake_module_rebuilds_the_rule(self):
        """A function that asks both the verdict and the length is deciding the three ways itself.
        bot.py step 4 also reads both, for the search question the owner still has to decide,
        so this scan covers feat_intake.py, where all five copies but that one live."""
        fns = _functions(REPO / "intake/feat_intake.py")
        self.assertGreater(len(fns), 50, "the scan found no functions")
        self.assertIn("_handle_confirm_correction", {f.name for f in fns})
        both = [f.name for f in fns
                if {"intake_verdict", "post_is_full_post"} <= _called_names(f)]
        self.assertEqual(both, [])

    async def enter(self, door, uid, post):
        """Each of the five doors the gate named, with A in the state that door needs."""
        if door in ("summary_text", "summary_photo", "summary_album"):
            lid = await self.summary_waiting(uid)
        else:
            lid = await self.asked_field(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        if door in ("summary_text", "asked_text"):
            await self.send("text", uid, post)
        elif door in ("summary_photo", "asked_photo"):
            await self.send("photo", uid, post)
        else:
            await self.send("album", uid, post)
        return lid, mark

    def outcome(self, uid, lid, mark):
        if self.offers_client(mark):
            return "renter"
        return "new_post" if self.others(uid, lid) else "nothing"

    async def test_guard_e7_five_doors_one_outcome(self):
        posts = {"full": (TEXT_B, "new_post"),
                 "renter": (RENTER_POSTS["vi"], "renter"),
                 "renter_short": ("Cần thuê studio Hải Châu 7tr", "renter"),
                 "sale": (SALE_POSTS["apartment"], "nothing"),
                 "sale_short": (SALE_POSTS["short"], "nothing")}
        doors = ("summary_text", "summary_photo", "summary_album", "asked_text", "asked_photo")
        for door in doors:
            for name, (post, want) in posts.items():
                with self.subTest(door=door, post=name):
                    uid = self.broker()
                    lid, mark = await self.enter(door, uid, post)
                    self.assertEqual(self.outcome(uid, lid, mark), want, self.shape(uid))
                    self.assert_a_untouched(lid)

    async def test_guard_e7_a_short_correction_stays_on_a_at_every_summary_door(self):
        for door in ("summary_text", "summary_photo", "summary_album"):
            with self.subTest(door=door):
                uid = self.broker()
                lid, mark = await self.enter(door, uid, "2PN Hải Châu")
                self.assertEqual(self.others(uid, lid), [], self.shape(uid))
                self.assertFalse(self.offers_client(mark))
                self.assertIn("Hải Châu", db.get_listing(lid)["raw_text"])
                self.assertEqual(self.confirming_id(uid), lid)


# ======================================================================================
# Failure 8. M29: the lease-back posts of d1 must depend on the guard in _SALE_EITHER.
# ======================================================================================
class TestE8_LeaseBackGuard(R3):

    def test_e8_d1_holds_a_post_that_needs_the_guard(self):
        """Without (?!\\s+lai) these two read as offered both ways, so as rentals. Test d1 sends them
        through every door; here the mutant runs in process, without touching a file."""
        posts = [p for n, p in SALE_POSTS.items() if n.startswith("lease_back_")]
        self.assertEqual(len(posts), 2, "lease_back_ posts are missing from SALE_POSTS")
        guard = r"(?!\s+lai)"
        self.assertIn(guard, listing_parser._SALE_EITHER.pattern)
        for post in posts:
            self.assertEqual(listing_parser.intake_verdict(post)[0], "not_rental", post)
        mutant = re.compile(listing_parser._SALE_EITHER.pattern.replace(guard, ""))
        with patch.object(listing_parser, "_SALE_EITHER", mutant):
            for post in posts:
                self.assertEqual(listing_parser.intake_verdict(post)[0], "listing", post)


# ======================================================================================
# Note 1. The basket branch of on_photo exists for the summary. Without one, on_photo works as on main.
# ======================================================================================
class TestNote_BasketOnlyWithSummary(R3):

    async def test_note_receipt_question_still_comes_first(self):
        # DEBTPHOTO (Khanh 30/11): this used to pin the bill question with a text waiting for its photo. Now that
        # photo joins the text (button "Đây là bill chuyển khoản" under its receipt); the question stays when
        # nothing waits for a photo (tests/acceptance/intake2/test_debtphoto.py).
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        mark = len(self.outbox)
        with patch.object(db, "unpaid_deals", return_value=[{"id": 1, "commission_vnd": 1}]):
            await self.photo(uid, "bill")
        self.assertNotIn("pay:receipt_yes", self.data_since(mark))
        self.assertEqual(_buffers[uid]["photos"], ["bill"])

    async def test_note_hourly_limit_still_stops_the_photo(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        db.create_listing(uid, raw_text="x", photos=[], parsed={}, missing_fields=[], status="draft",
                          content_hash="note", lenient=True)
        with self.at_limit(uid):
            await self.photo(uid, "over")
        self.assertEqual(_buffers[uid]["photos"], [], "a photo past the limit joined the basket")
        self.assertEqual(db.get_spam_status(uid).get("strikes", 0), 1)

    async def test_guard_note_with_a_summary_the_basket_gets_the_photo_and_no_receipt_question(self):
        uid = self.broker()
        await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        mark = len(self.outbox)
        with patch.object(db, "unpaid_deals", return_value=[{"id": 1, "commission_vnd": 1}]):
            await self.photo(uid, "pb")
        self.assertNotIn("pay:receipt_yes", self.data_since(mark))
        self.assertEqual(_buffers[uid]["photos"], ["pb"])


# ======================================================================================
# Note 2. paste:cur when A has no room: the broker is told, the photos do not vanish in silence.
# ======================================================================================
class TestNote_NoRoomOnA(R3):

    async def ask_with_a_full(self, uid, room, ids):
        lid = await self.summary_waiting(uid)
        filled = [f"f{i}" for i in range(MAX_PHOTOS - 1 - room)]
        for extra in filled:
            await self.photo(uid, extra)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), MAX_PHOTOS - room)
        # PHOTOLATEST 1b: text B within 120 s of A's photos would take them over; past it B stays a kept text draft.
        self.clock.advance(feat_intake.PHOTO_MOVE_WINDOW + 1)
        await self.hand_text(uid, TEXT_B)
        # Khanh 01/12 (docs/design/photo-latest-post-2026-12-01.md): within 10 minutes of B the photo goes to B at
        # once and there is no paste:cur to tap; the A-or-B question (and so this note) is past 10 minutes only,
        # after the FIX5b quiet hold runs out.  The new-rule twin (latest card full -> told) is test_l10.
        self.clock.now = self.kept(uid)[0]["created_at"] + 601
        mark = len(self.outbox)
        if len(ids) == 1:
            await self.photo(uid, ids[0])
            await self.fire_flush(uid)
        else:
            await self.album(uid, ids, mg_id="late")
            await self.fire_media(uid)
        held = feat_intake._quiet_photos.get(uid)
        if held is not None:
            self.clock.advance(feat_intake.QUIET_PHOTO_WINDOW + 1)
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain()
        return lid, self.button("paste:cur:", mark=mark)

    async def tap_and_read(self, uid, data):
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        return " ".join((m.get("text") or "") for m in self.outbox[mark:])

    async def test_guard_note_no_room_at_all_is_told(self):
        uid = self.broker()
        lid, data = await self.ask_with_a_full(uid, 0, ["late"])
        said = await self.tap_and_read(uid, data)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), MAX_PHOTOS)
        self.assertIn(str(MAX_PHOTOS), said, f"not told about the limit: {said!r}")
        self.assertRegex(said, r"(?<!\d)0(?!\d)", f"not told that none went in: {said!r}")

    async def test_guard_note_part_of_an_album_fits_and_is_told(self):
        uid = self.broker()
        lid, data = await self.ask_with_a_full(uid, 1, ["l1", "l2", "l3"])
        said = await self.tap_and_read(uid, data)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), MAX_PHOTOS)
        self.assertIn(str(MAX_PHOTOS), said, f"not told about the limit: {said!r}")
        self.assertRegex(said, r"(?<!\d)1(?!\d)", f"not told how many went in: {said!r}")


# ======================================================================================
# Owner 01/11, decision 1. A search under 40 characters stays a search, whatever the verdict.
# From 40 characters a listing verdict may take it to intake (test_c9).
# ======================================================================================
SEARCH_39 = "xem tin căn hộ sơn trà 2 phòng ngủ 10tr"
SEARCH_40_FULL = SEARCH_39 + "."
SEARCH_40_NOT_FULL = "xem tin studio 7tr nhé mọi người ơi giúp"
SHORT_SEARCHES_READ_AS_LISTINGS = (
    "xem tin studio 7tr", "xem tin căn hộ sơn trà 10tr", "xem tin nhà nguyên căn 3pn cẩm lệ 15tr",
    "xem tin căn 2pn 9tr", "cho xem tin 1pn mỹ khê 8tr", "lọc tin 3pn sơn trà 20tr", SEARCH_39)
SHORT_SEARCHES_OTHER_VERDICT = ("xem tin 2pn hải châu", "tìm tin studio mỹ khê", "tìm giúp căn studio 6tr")


class TestK1_SearchStep(R3):

    async def stopped_at_search(self, text, *, premium):
        """Runs bot.on_text. Returns whether step 4 took it, by the Premium gate or by the query."""
        uid = self.broker()
        with patch.object(tf.bot.feat_premium, "requires_tier", return_value=premium), \
                patch.object(tf.bot.feat_premium, "send_gate", AsyncMock()) as gate, \
                patch.object(tf.bot.feat_listings, "_handle_query", AsyncMock()) as query:
            await self.hand_text(uid, text)
        taken = (query if premium else gate).await_count
        self.assertLessEqual(taken, 1)
        return bool(taken), uid

    def test_guard_k1_the_grid_really_is_read_as_listing_and_as_a_query(self):
        for text in SHORT_SEARCHES_READ_AS_LISTINGS:
            with self.subTest(text=text):
                self.assertLess(len(text), 40)
                self.assertEqual(listing_parser.intake_verdict(text)[0], "listing")
                self.assertTrue(listing_parser.looks_like_query(text))

    async def test_k1_short_search_read_as_listing_stays_a_search(self):
        for text in SHORT_SEARCHES_READ_AS_LISTINGS:
            for premium in (False, True):
                with self.subTest(text=text, premium=premium):
                    taken, uid = await self.stopped_at_search(text, premium=premium)
                    self.assertTrue(taken, f"went to intake: {self.shape(uid)}")
                    self.nothing_made(uid)

    async def test_guard_k1_other_short_searches_stay_searches(self):
        for text in SHORT_SEARCHES_OTHER_VERDICT:
            with self.subTest(text=text):
                taken, uid = await self.stopped_at_search(text, premium=True)
                self.assertTrue(taken)
                self.nothing_made(uid)

    async def test_k1_39_characters_is_a_search(self):
        self.assertEqual(len(SEARCH_39), 39)
        taken, uid = await self.stopped_at_search(SEARCH_39, premium=False)
        self.assertTrue(taken, f"went to intake: {self.shape(uid)}")
        self.nothing_made(uid)

    async def test_guard_k1_40_characters_may_be_a_listing(self):
        from db import listing_rules
        self.assertTrue(listing_rules.post_is_full_post(SEARCH_40_FULL))
        self.assertFalse(listing_rules.post_is_full_post(SEARCH_40_NOT_FULL))
        for text in (SEARCH_40_FULL, SEARCH_40_NOT_FULL):
            with self.subTest(text=text):
                self.assertEqual(len(text), 40)
                self.assertEqual(listing_parser.intake_verdict(text)[0], "listing")
                self.assertTrue(listing_parser.looks_like_query(text))
                taken, uid = await self.stopped_at_search(text, premium=False)
                self.assertFalse(taken, "a 40 character listing stopped at the search step")
                self.assertTrue(self.produced(uid), self.shape(uid))


# ======================================================================================
# Owner 01/11, decision 2. While a summary waits, a text read as a renter post also offers
# "this is a correction for this listing". The button is found by place, not by its words.
# ======================================================================================
# BF2 task 2 (2/11): "đang thuê đến 15/12" and "khách đang thuê tới tháng 12" now go straight to the
# waiting listing as its free-from date, no button; .coord/brokerfin/bf2/test_bf2.py pins that. They left this set.
RENTER_READ_CORRECTIONS = ("cần thuê tối thiểu 6 tháng", "tìm nhà giúp khách")


class TestK2_CorrectionButton(R3):

    def keyboard_of_suggestion(self, mark):
        """Callback data of the one message since mark that offers Add client."""
        boards = []
        for m in self.outbox[mark:]:
            data = [b.callback_data for row in getattr(m.get("markup"), "inline_keyboard", []) for b in row]
            if any(d.startswith("clients:frompost") for d in data):
                boards.append(data)
        self.assertEqual(len(boards), 1, f"want one suggestion: {boards}")
        return boards[0]

    def fix_button(self, mark):
        others = [d for d in self.keyboard_of_suggestion(mark) if not d.startswith("clients:frompost")]
        self.assertEqual(len(others), 1, f"want a second button beside Add client: {others}")
        self.assertLessEqual(len(others[0].encode()), 64)
        return others[0]

    async def suggested(self, uid, sentence):
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.text(uid, sentence)
        return lid, self.fix_button(mark)

    def snapshot(self, lid):
        row = db.get_listing(lid)
        return {"parsed": row["parsed"], "raw": row["raw_text"], "photos": row["photo_file_ids"],
                "status": row["status"]}

    async def correction_flow_result(self, sentence):
        """The same sentence through the correction code, the verdict stepped aside: the reference."""
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        with patch.object(listing_parser, "intake_verdict", return_value=("listing", "ok")):
            await self.text(uid, sentence)
        return self.snapshot(lid)

    def test_guard_k2_v8_still_reads_the_four_as_renter_posts(self):
        for sentence in RENTER_READ_CORRECTIONS:
            with self.subTest(sentence=sentence):
                self.assertEqual(listing_parser.intake_verdict(sentence)[0], "renter_request")

    async def test_k2_each_sentence_offers_the_second_button(self):
        for sentence in RENTER_READ_CORRECTIONS + (RENTER_POSTS["vi"],):
            with self.subTest(sentence=sentence):
                uid = self.broker()
                lid, _ = await self.suggested(uid, sentence)
                self.assert_a_untouched(lid)

    async def test_k2_tap_runs_the_correction_flow_and_nothing_else(self):
        for sentence in RENTER_READ_CORRECTIONS:
            with self.subTest(sentence=sentence):
                want = await self.correction_flow_result(sentence)
                uid = self.broker()
                lid, data = await self.suggested(uid, sentence)
                mark = len(self.outbox)
                await self.cb(uid, data)
                await self.drain()
                self.assertEqual(self.snapshot(lid), want)
                self.assertGreater(len(self.outbox), mark, "the broker heard nothing")
                self.assertEqual(self.confirming_id(uid), lid)
                self.assertEqual(self.others(uid, lid), [], self.shape(uid))
                self.assertIsNone(self.ud(uid).get("adding_client"))

    async def test_k2_min_lease_lands_on_a_and_only_it(self):
        uid = self.broker()
        lid, data = await self.suggested(uid, "cần thuê tối thiểu 6 tháng")
        before = self.snapshot(lid)
        await self.cb(uid, data)
        await self.drain()
        after = self.snapshot(lid)
        self.assertEqual(after["parsed"].get("min_lease_months"), 6)
        self.assertEqual(after["parsed"]["price_vnd"], t2.A_PRICE)
        self.assertEqual(after["photos"], ["pa"])
        changed = {k for k in set(before["parsed"]) | set(after["parsed"])
                   if before["parsed"].get(k) != after["parsed"].get(k)}
        self.assertEqual(changed, {"min_lease_months"})

    async def test_k2_second_tap_does_nothing(self):
        uid = self.broker()
        lid, data = await self.suggested(uid, "cần thuê tối thiểu 6 tháng")
        await self.cb(uid, data)
        await self.drain()
        once = self.snapshot(lid)
        self.assertEqual(once["raw"].count("cần thuê tối thiểu 6 tháng"), 1, once["raw"])
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.snapshot(lid), once)

    async def test_k2_old_button_after_a_finished_does_nothing(self):
        uid = self.broker()
        lid, data = await self.suggested(uid, "cần thuê tối thiểu 6 tháng")
        before = self.snapshot(lid)
        self.ud(uid).pop("confirming")
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.snapshot(lid), before)

    async def test_k2_old_button_never_lands_on_the_next_summary(self):
        uid = self.broker()
        lid, data = await self.suggested(uid, "cần thuê tối thiểu 6 tháng")
        self.ud(uid).pop("confirming")
        self.clock.advance(6)
        other = await self.summary_waiting(uid, text=TEXT_B, photo="pb")
        before_a, before_b = self.snapshot(lid), self.snapshot(other)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(self.snapshot(lid), before_a)
        self.assertEqual(self.snapshot(other), before_b)

    async def test_k2_another_broker_cannot_press_it(self):
        uid, other = self.broker(), self.broker()
        lid, data = await self.suggested(uid, "cần thuê tối thiểu 6 tháng")
        theirs = await self.summary_waiting(other, photo="po")
        before_a, before_b = self.snapshot(lid), self.snapshot(theirs)
        await self.cb(other, data)
        await self.drain()
        self.assertEqual(self.snapshot(lid), before_a)
        self.assertEqual(self.snapshot(theirs), before_b)

    async def test_guard_k2_add_client_still_works_beside_it(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.text(uid, RENTER_POSTS["vi"])
        await self.cb(uid, next(d for d in self.keyboard_of_suggestion(mark) if d.startswith("clients:frompost")))
        self.assertIsNotNone(self.ud(uid).get("adding_client"))
        self.assert_a_untouched(lid)

    async def test_guard_k2_no_summary_no_second_button(self):
        for sentence in RENTER_READ_CORRECTIONS + (RENTER_POSTS["vi"],):
            with self.subTest(sentence=sentence):
                uid = self.broker()
                mark = len(self.outbox)
                await self.hand_text(uid, sentence)
                kb = self.keyboard_of_suggestion(mark)
                self.assertEqual(len(kb), 1)
                self.assertTrue(kb[0].startswith("clients:frompost:"), kb)


# ======================================================================================
# Owner 01/11, decision 3. A refused hand post with a photo strikes, with or without a summary.
# A forward never strikes, a renter post never strikes.
# ======================================================================================
REFUSED_WITH_PHOTO = {"sale": SALE_POSTS["apartment"],
                      "rubbish": "Thanh lý tủ lạnh 3 triệu nha, ai cần ib"}


class TestK3_StrikeWithPhoto(R3):

    async def strikes(self, door, post):
        uid = self.broker()
        with patch.object(db, "maybe_strike_for_repeated_event", return_value=None) as strike:
            if door == "photo_then_text":
                await self.photo(uid, "pz")
                self.clock.advance(1)
                await self.hand_text(uid, post)
            else:
                await self.door(door, uid, post)
        return strike, uid

    async def test_k3_hand_post_with_photo_strikes_once_without_a_summary(self):
        for door in ("hand_caption", "hand_album", "photo_then_text"):
            for name, post in REFUSED_WITH_PHOTO.items():
                with self.subTest(door=door, post=name):
                    strike, uid = await self.strikes(door, post)
                    strike.assert_called_once_with(uid, "spam_content")
                    self.nothing_made(uid)

    async def test_guard_k3_same_post_forwarded_never_strikes(self):
        for door in ("forward_caption", "forward_album"):
            for name, post in REFUSED_WITH_PHOTO.items():
                with self.subTest(door=door, post=name):
                    strike, uid = await self.strikes(door, post)
                    self.assertEqual(strike.call_count, 0)
                    self.nothing_made(uid)

    async def test_guard_k3_a_renter_post_with_a_photo_never_strikes(self):
        for door in ("hand_caption", "hand_album", "photo_then_text", "forward_caption", "forward_album"):
            with self.subTest(door=door):
                mark = len(self.outbox)
                strike, uid = await self.strikes(door, RENTER_POSTS["vi"])
                self.assertEqual(strike.call_count, 0)
                self.nothing_made(uid)
                self.assertTrue(self.offers_client(mark))
