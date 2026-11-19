"""DUPUPDATE acceptance tests (Opus, round 0, 5/11/2026; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/dupupdate/spec.md. Owner decision 4/11 (memory project-dupupdate-decision-04-11):
a broker forwards the post of a home he already has when it is free again, when the price
changes, or when he has new photos. The duplicate question gets "Cập nhật căn cũ" (dup:update)
in place of "Gộp vào tin cũ" (dup:skip). Updating adds only photos the old home does not
already have (by photo hash), puts a rented/hidden home back to available, fills empty fields
at once, and asks Đổi/Giữ (paste:conflict-change/keep, the TRIALFIX conflict rule) for a field
whose value changes. The finder sees rented homes and matches by photo or by the same text
before rooms + price ±10% + district. With no answer the post is HELD (never made a new home)
and the broker is reminded once. Bot and mini app share one function.

Every bot test enters through the real handlers (bot.on_text, feat_intake.on_photo,
bot.on_callback) with the FWDFIX/INTAKE2 harness and its fake clock. Photo hashes come from a
fake photos.upload_photo (no network): "the same picture forwarded again" is a new Telegram
file id with the same hash, which is what Telegram gives a bot for a re-forwarded photo.
The PHOTOINV round hashes photos when they arrive; these tests do not care when, only that the
hash exists by the time the broker answers. Where a test needs the OLD home's hashes it seeds
them with db.add_photo_hash under the storage key photos uses (telegram:<file_id>).

Tests named test_control_* are green on main 0750939 and must stay green.
Every other test is red on main for the reason in its docstring.

    LISTING_AI=0 BOT_DB_PATH=C:/tmp/dupupdate.sqlite python -m pytest tests/acceptance/dupupdate -q
"""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
_INTAKE2 = _HERE.parent / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))

import test_intake2 as t2  # noqa: E402  (FWDFIX frame, repo paths, temp DB)
from test_intake2 import IntakeCase  # noqa: E402
from test_intake_matrix_taps import LoopTimers  # noqa: E402

tf = t2.tf
db = t2.db
config = t2.base.config

# The broker's real habit: the same post, forwarded again days later.
POST = tf.DUP_CAPTION                                   # 2PN 12tr Sơn Trà, full post
POST_13 = POST.replace("12tr", "13tr")                  # +8%: inside the old ±10% rule
POST_15 = POST.replace("12tr", "15tr")                  # +25%: outside it
POST_AREA = POST + " diện tích 65m2"                     # adds a field the old home lacks
POST_OTHER = ("Cho thuê căn hộ 3PN 18tr Hải Châu full nội thất 2 WC apartment available now "
              "thuê tối thiểu 6 tháng cọc 1 tháng không nuôi thú cưng")
DAYS = 2 * 86400                                        # past the 10 minute repeat window

LIVE = ["draft", "pending_info", "submitted", "negotiating", "deposited", "rented",
        "expired", "uncertain"]

# dHash per Telegram file id (16 hex = 64 bits). n1 is o1 forwarded again; n2 is o2
# recompressed (2 bits apart); n3 and x* are different pictures.
H = {
    "o1": "0f0f0f0f0f0f0f0f", "o2": "00ff00ff00ff00ff",
    "n1": "0f0f0f0f0f0f0f0f", "n2": "00ff00ff00ff00fc", "n3": "a5a5a5a5a5a5a5a5",
    "x1": "3c3c3c3c3c3c3c3c", "x2": "c3c3c3c3c3c3c3c3",
}


async def _fake_upload_photo(file_id, bot_token):
    return None, H.get(file_id), None


class DupCase(IntakeCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._p_up = patch("media.photos.upload_photo", _fake_upload_photo)
        self._p_up.start()
        self._p_tok = patch.object(config, "BOT_TOKEN", "test-token", create=True)
        self._p_tok.start()

    async def asyncTearDown(self):
        self._p_tok.stop()
        self._p_up.stop()
        await super().asyncTearDown()

    # -- the old home ---------------------------------------------------------------
    def seed_hashes(self, lid, file_ids):
        for fid in file_ids:
            if H.get(fid):
                db.add_photo_hash(lid, "telegram:" + fid, H[fid])

    async def saved_original(self, uid, photos=("o1", "o2"), text=POST, status=None):
        await self.fwd_album(uid, list(photos), caption=text, mg_id="orig")
        await self.fire_media(uid)
        lid = self.confirming_id(uid)
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain(12)
        self.assertEqual(db.get_listing(lid)["status"], "submitted", self.shape(uid))
        self.seed_hashes(lid, photos)
        if status:
            db.set_listing_status(lid, status)
            self.assertEqual(db.get_listing(lid)["status"], status)
        self.clock.advance(DAYS)
        return lid

    # -- the second forward -----------------------------------------------------------
    def dup_buttons(self, mark=0):
        return [d for d in self.data_since(mark) if d.startswith("dup:")]

    async def resend(self, uid, photos=("n1", "n2"), text=POST, door="forward_album",
                     timers=None):
        """Forward the post again. A summary card on the way is confirmed, as a broker would."""
        mark = len(self.outbox)
        if door == "forward_album":
            await self.fwd_album(uid, list(photos), caption=text, mg_id="again")
            await self.fire_media(uid)
        elif door == "forward_text":
            await self.fwd_text(uid, text)
            await self.fire_flush(uid)
        else:
            self.fail(door)
        await self.drain(12)
        if not self.dup_buttons(mark):
            cfm = self.ud(uid).get("confirming")
            if cfm and f"cfm:save:{cfm['listing_id']}" in self.data_since(mark):
                await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
                await self.drain(12)
        return mark

    def assert_asked_with_update(self, mark, why):
        got = self.dup_buttons(mark)
        has = lambda p: any(d.startswith(p) for d in got)  # noqa: E731  (data may carry an id)
        self.assertTrue(has("dup:update"), f"{why}: no 'Cập nhật căn cũ' button: {got}")
        self.assertTrue(has("dup:save"), f"{why}: 'Vẫn tạo tin mới' is gone: {got}")
        self.assertTrue(has("dup:view"), f"{why}: 'Xem tin cũ' is gone: {got}")
        self.assertFalse(has("dup:skip"), f"{why}: old 'Gộp vào tin cũ' still offered")

    def update_buttons(self, mark=0, contains=""):
        return [d for d in self.data_since(mark) if d.startswith("dup:update") and contains in d]

    async def tap_update(self, uid, contains="", mark=0):
        """Tap the newest 'Cập nhật' button (its data may carry a decision or listing id)."""
        hits = self.update_buttons(mark, contains)
        self.assertTrue(hits, f"no dup:update button containing {contains!r}")
        return await self.cb(uid, hits[-1])

    def others(self, uid, old_id):
        """Every live home of the broker other than the old one, plus kept posts."""
        rows = [r for r in db.list_broker_listings(uid, limit=50, statuses=LIVE)
                if r["id"] != old_id]
        return rows

    def assert_no_new_home(self, uid, old_id, why, held_ok=False):
        """No second home. While the question is open (held_ok) the post may wait as a
        draft row or a kept post; once answered with Cập nhật it must be gone."""
        rows = self.others(uid, old_id)
        if held_ok:
            rows = [r for r in rows if r["status"] not in ("draft", "pending_info")]
        self.assertEqual(rows, [], f"{why}: a second home exists: {self.shape(uid)}")

    def photo_count(self, lid):
        return len(db.get_listing(lid).get("photo_file_ids") or [])

    async def tap_conflicts(self, uid, mark, change=True):
        prefix = "paste:conflict-change:" if change else "paste:conflict-keep:"
        tapped = 0
        for _ in range(6):  # one question per changed field, asked one after another
            todo = [d for d in self.data_since(mark) if d.startswith(prefix)]
            if not todo:
                break
            mark = len(self.outbox)
            await self.cb(uid, todo[-1])
            tapped += 1
        return tapped

    def conflict_buttons(self, mark=0):
        return [d for d in self.data_since(mark) if d.startswith("paste:conflict-")]


# ======================================================================================
# U1. Same home, price changed: Đổi/Giữ, the old home takes the new price, no new home
# ======================================================================================
class TestPriceChange(DupCase):
    async def test_u1_new_price_asks_and_change_moves_it_into_the_old_home(self):
        """Red on main: no dup:update button (dup:skip only stores duplicate_of); the 60 s
        default then makes a second home."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("n1", "n2"), text=POST_13)
        self.assert_asked_with_update(mark, "price 12 -> 13tr")
        m = len(self.outbox)
        await self.tap_update(uid)
        # DUPUPDATE2 L3 (Khanh 19/11, Q-b): "Cập nhật tất cả" takes the new price at once; the
        # per-field Đổi/Giữ chain is gone.
        self.assertEqual(self.conflict_buttons(m), [], "Đổi/Giữ must not be asked any more")
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 13_000_000)
        self.assertEqual(db.get_listing(old_id)["status"], "submitted")
        self.assert_no_new_home(uid, old_id, "after Cập nhật tất cả")

    async def test_u2_question_lists_the_price_change_before_any_tap(self):
        """DUPUPDATE2 L3: the duplicate question itself lists 'Giá: 12tr → 13tr'; nothing is
        written before the broker taps (was: Giữ keeps the old price, Đổi/Giữ removed 19/11)."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("n1", "n2"), text=POST_13)
        self.assert_asked_with_update(mark, "price 12 -> 13tr")
        texts = [x.get("text") or "" for x in self.outbox[mark:]]
        self.assertTrue(any("Giá" in t and "→" in t and "12" in t and "13" in t for t in texts),
                        f"no change line in the question: {texts}")
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 12_000_000)

    async def test_u3_price_up_25_percent_with_a_same_photo_is_still_found(self):
        """Red on main: ±10% rule misses 15tr and the finder never looks at photos before
        saving, so a second home is saved (imgdup comes after, too late)."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("n1", "n3"), text=POST_15)
        self.assert_asked_with_update(mark, "price 12 -> 15tr, photo n1 = o1")
        self.assert_no_new_home(uid, old_id, "before the answer", held_ok=True)
        m = len(self.outbox)
        await self.tap_update(uid)
        await self.tap_conflicts(uid, m, change=True)
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 15_000_000)
        self.assert_no_new_home(uid, old_id, "after Đổi")

    async def test_u4_text_only_forward_updates_without_waiting_for_a_photo(self):
        """Red on main: a text forwarded days later is kept waiting for a photo; nobody asks
        whether it is the old home."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, text=POST_13, door="forward_text")
        self.assert_asked_with_update(mark, "text only, price 13tr")
        m = len(self.outbox)
        await self.tap_update(uid)
        await self.tap_conflicts(uid, m, change=True)
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 13_000_000)
        self.assert_no_new_home(uid, old_id, "text-only update")
        self.assertFalse([r for r in self.kept(uid) if "13tr" in (r.get("raw_text") or "")],
                         f"the post is still kept waiting for a photo: {self.shape(uid)}")


# ======================================================================================
# U2. Rented / hidden home forwarded again: back to available
# ======================================================================================
class TestBackToAvailable(DupCase):
    async def test_r1_rented_home_forwarded_again_is_available_again(self):
        """Red on main: the finder skips rented homes when photos differ (content hash has
        the photo ids), so nothing is asked and a second home is saved."""
        for status in ("rented", "expired", "uncertain"):
            with self.subTest(status=status):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid, status=status)
                mark = await self.resend(uid, photos=("x1",), text=POST)
                self.assert_asked_with_update(mark, f"old home {status}, same text")
                await self.tap_update(uid)
                self.assertEqual(db.get_listing(old_id)["status"], "submitted",
                                 f"{status} home not available again")
                self.assert_no_new_home(uid, old_id, status)
                self.assertEqual(self.conflict_buttons(), [], "same text but Đổi/Giữ asked")

    async def test_r2_rented_home_found_by_rooms_price_district(self):
        """Red on main: find_potential_duplicates reads only submitted/uncertain."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid, status="rented")
        text = ("Cho thuê căn hộ 2PN đường Hồ Nghinh Sơn Trà giá 12tr5, nội thất đầy đủ, vào ở ngay. "
                "LH 0905123456")
        mark = await self.resend(uid, photos=("x2",), text=text)
        self.assert_asked_with_update(mark, "rented, other text, 2PN 12.5tr Sơn Trà")


# ======================================================================================
# U3. Photos: new ones join the old home, the same picture is not added twice
# ======================================================================================
class TestPhotos(DupCase):
    async def test_p1_only_new_pictures_are_added(self):
        """Red on main: no dup:update; dup:skip adds no photo to the old home."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid, photos=("o1", "o2"))
        self.assertEqual(self.photo_count(old_id), 2)
        mark = await self.resend(uid, photos=("n1", "n2", "n3"), text=POST)
        self.assert_asked_with_update(mark, "same text, one new picture")
        await self.tap_update(uid)
        await self.drain(12)
        ids = db.get_listing(old_id)["photo_file_ids"]
        self.assertIn("n3", ids, f"new picture not added: {ids}")
        self.assertNotIn("n1", ids, "same picture as o1 added again")
        self.assertNotIn("n2", ids, "recompressed o2 (2 bits) added again")
        self.assertEqual(len(ids), 3, ids)
        self.assert_no_new_home(uid, old_id, "photo update")

    async def test_p2_empty_field_is_filled_without_asking(self):
        """Red on main: no dup:update."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        self.assertFalse(db.get_listing(old_id)["parsed"].get("area_m2"), "fixture has an area")
        mark = await self.resend(uid, photos=("n1",), text=POST_AREA)
        self.assert_asked_with_update(mark, "same home + area")
        m = len(self.outbox)
        await self.tap_update(uid)
        self.assertEqual(float(db.get_listing(old_id)["parsed"].get("area_m2") or 0), 65.0)
        self.assertEqual(self.conflict_buttons(m), [], "empty field asked Đổi/Giữ")
        self.assert_no_new_home(uid, old_id, "fill")

    async def test_p3_update_tapped_twice_changes_once(self):
        """Red on main: no dup:update."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("n3",), text=POST)
        self.assert_asked_with_update(mark, "one new picture")
        await self.tap_update(uid)
        await self.tap_update(uid)
        ids = db.get_listing(old_id)["photo_file_ids"]
        self.assertEqual(ids.count("n3"), 1, ids)
        self.assert_no_new_home(uid, old_id, "double tap")


# ======================================================================================
# U4. No answer: the post is held, one reminder, never a new home
# ======================================================================================
class TestNoAnswer(DupCase):
    def asks(self, mark):
        """Messages after mark that carry a 'Cập nhật' button (the question or a reminder)."""
        return [m for m in self.outbox[mark:]
                if any((b.callback_data or "").startswith("dup:update")
                       for row in getattr(m.get("markup"), "inline_keyboard", [])
                       for b in row)]

    async def test_n1_no_answer_keeps_waiting_and_reminds_once_after_10_minutes(self):
        """Red on main: _dup_check_timeout makes a new home after 60 s.
        Owner Q1 (5/11): one reminder after 10 minutes, the post stays held. The reminder is a
        loop timer (call_later 600 s), so firing the 61 s timers must not remind yet."""
        for door in ("forward_album", "forward_text"):
            with self.subTest(door=door):
                uid = self.broker(phone="0905123456")
                old_id = await self.saved_original(uid)
                with LoopTimers(asyncio.get_running_loop()) as timers:
                    mark = await self.resend(uid, photos=("n1", "n2"), text=POST_13, door=door)
                    self.assert_asked_with_update(mark, door)
                    self.clock.advance(61)
                    timers.fire(61)
                    await self.drain(12)
                    self.assertEqual(len(self.asks(mark)), 1, f"{door}: reminded before 10 minutes")
                    self.assert_no_new_home(uid, old_id, f"{door}: after 61 s", held_ok=True)
                    for wait in (600, 3600, DAYS):
                        self.clock.advance(wait)
                        timers.fire(wait)
                        await self.drain(12)
                self.assert_no_new_home(uid, old_id, f"{door}: no answer", held_ok=True)
                self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 12_000_000,
                                 f"{door}: old home changed without an answer")
                self.assertEqual(len(self.asks(mark)), 2,
                                 f"{door}: want the question + one reminder, got {len(self.asks(mark))}")
                self.assertFalse(any("không chọn nên em tạo tin mới" in (m.get("text") or "")
                                     for m in self.outbox[mark:]), f"{door}: default still creates")
                m = len(self.outbox)
                await self.tap_update(uid)
                await self.tap_conflicts(uid, m, change=True)
                self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 13_000_000,
                                 f"{door}: late answer lost")
                self.assert_no_new_home(uid, old_id, f"{door}: late update")

    async def test_n2_held_question_survives_a_restart(self):
        """Red on main: no dup:update. Owner default Q5: the held decision lives in the DB, so
        after a restart (empty user_data, empty buffers) the button still updates the old home."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("n3",), text=POST_13)
        self.assert_asked_with_update(mark, "before restart")
        # restart: a fresh context and empty in-memory intake state
        self._ctxs[uid] = tf.MockContext(self.outbox)
        tf._buffers.clear()
        tf._media_groups.clear()
        m = len(self.outbox)
        await self.tap_update(uid)
        self.assertFalse(any("Hết hạn" in (x.get("text") or "") for x in self.outbox[m:]),
                         "button dead after restart")
        await self.tap_conflicts(uid, m, change=True)
        old = db.get_listing(old_id)
        self.assertEqual(old["parsed"]["price_vnd"], 13_000_000, "update lost after restart")
        self.assertIn("n3", old["photo_file_ids"])
        self.assert_no_new_home(uid, old_id, "after restart")


# ======================================================================================
# U5. Draft / incomplete old home (owner Q4): it is the old home, the new post fills it
# ======================================================================================
POST_NOTYPE = POST.replace(" apartment", "")             # no property type: saved as a draft


class TestDraftOldHome(DupCase):
    async def test_d1_forward_again_fills_the_waiting_draft(self):
        """Red on main: the finder reads submitted/uncertain only, so the second forward
        becomes a second home. Owner Q4: a draft that lacks a field is the old home."""
        uid = self.broker(phone="0905123456")
        await self.fwd_album(uid, ["o1", "o2"], caption=POST_NOTYPE, mg_id="orig")
        await self.fire_media(uid)
        old_id = self.confirming_id(uid)
        await self.cb(uid, f"cfm:save:{old_id}")
        await self.drain(12)
        old = db.get_listing(old_id)
        self.assertIn(old["status"], ("draft", "pending_info"), f"fixture not a draft: {old['status']}")
        self.assertFalse(old["parsed"].get("property_type"), "fixture already has a type")
        self.seed_hashes(old_id, ["o1", "o2"])
        self.clock.advance(DAYS)
        mark = await self.resend(uid, photos=("n1",), text=POST)
        self.assert_asked_with_update(mark, "old home is a draft, n1 = o1")
        await self.tap_update(uid)
        await self.drain(12)
        old = db.get_listing(old_id)
        self.assertEqual(old["parsed"].get("property_type"), "apartment", "draft not filled")
        self.assertEqual(old["status"], "submitted",
                         "draft now complete but not published through the normal submit")
        self.assert_no_new_home(uid, old_id, "draft fill")


# ======================================================================================
# U6. Several candidates (owner Q6): photo/text match goes straight to that home;
#     rooms+price+district only -> up to 3 homes to choose from
# ======================================================================================
B_TEXT = "Cho thuê căn hộ 2PN đường Hồ Nghinh Sơn Trà view biển, giá 12tr5, vào ở ngay. LH 0905123456"


class TestSeveralCandidates(DupCase):
    def second_home(self, uid, price, photo, text):
        from listings import write_core
        from media.listing_photos import add_entry
        parsed = dict(t2.listing_parser.parse_listing(POST)["fields"])  # complete fields
        parsed["price_vnd"] = price
        parsed["primary_phone"] = "0905123456"
        item = write_core.submit_listing(
            uid, raw_text=text, parsed=parsed,
            photos=add_entry([], telegram_file_id=photo), source="bot", duplicate_action="new")
        self.assertEqual(db.get_listing(item["listing_id"])["status"], "submitted")
        self.seed_hashes(item["listing_id"], [photo])
        return item["listing_id"]

    async def test_s1_fields_only_match_offers_each_home(self):
        """Red on main: one candidate only, no dup:update. Both 2PN Sơn Trà homes near 12tr
        must be offered, each with its own Cập nhật button; tapping B changes only B."""
        uid = self.broker(phone="0905123456")
        a_id = await self.saved_original(uid)
        b_id = self.second_home(uid, 12_500_000, "x2", B_TEXT)
        text = POST.replace("12tr", "12tr2")    # other text than A and B, complete fields
        mark = await self.resend(uid, photos=("x1",), text=text)
        self.assert_asked_with_update(mark, "two homes match by rooms+price+district")
        self.assertTrue(self.update_buttons(mark, a_id), f"home A not offered: {self.dup_buttons(mark)}")
        self.assertTrue(self.update_buttons(mark, b_id), f"home B not offered: {self.dup_buttons(mark)}")
        self.assertLessEqual(len(set(self.update_buttons(mark))), 3, "more than 3 homes offered")
        m = len(self.outbox)
        await self.tap_update(uid, contains=b_id, mark=mark)
        await self.tap_conflicts(uid, m, change=True)
        self.assertEqual(db.get_listing(b_id)["parsed"]["price_vnd"], 12_200_000, "B not updated")
        self.assertEqual(db.get_listing(a_id)["parsed"]["price_vnd"], 12_000_000, "A changed")
        self.assertNotIn("x1", db.get_listing(a_id)["photo_file_ids"], "photo went to A")
        rows = [r for r in self.others(uid, a_id) if r["id"] != b_id]
        self.assertEqual(rows, [], f"a third home exists: {self.shape(uid)}")

    async def test_s2_photo_match_goes_straight_to_that_home(self):
        """Red on main: no dup:update. n1 is o1 (home A) while B also matches by fields:
        one Cập nhật target only, home A, no choice list."""
        uid = self.broker(phone="0905123456")
        a_id = await self.saved_original(uid)
        b_id = self.second_home(uid, 12_500_000, "x2", B_TEXT)
        mark = await self.resend(uid, photos=("n1", "n3"), text=POST_13)
        self.assert_asked_with_update(mark, "photo match with A")
        self.assertFalse(self.update_buttons(mark, b_id), "B offered although the photo is A's")
        self.assertEqual(len(set(self.update_buttons(mark))), 1, self.dup_buttons(mark))
        m = len(self.outbox)
        await self.tap_update(uid, mark=mark)
        await self.tap_conflicts(uid, m, change=True)
        self.assertEqual(db.get_listing(a_id)["parsed"]["price_vnd"], 13_000_000)
        self.assertEqual(db.get_listing(b_id)["parsed"]["price_vnd"], 12_500_000)


# ======================================================================================
# U7. Photo-duplicate suggestion after a save (owner default Q3): imgdup "Gộp" -> Cập nhật
# ======================================================================================
class TestImageDupSuggestion(DupCase):
    async def test_i1_image_suggestion_updates_the_old_home(self):
        """Red on main: imgdup keyboard has 'Gộp vào tin cũ' (imgdup:merge) that only links."""
        from listings import write_core
        from media.listing_photos import add_entry
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        new = write_core.submit_listing(
            uid, raw_text=POST_OTHER,
            parsed=dict(t2.listing_parser.parse_listing(POST_OTHER)["fields"],
                        primary_phone="0905123456"),
            photos=add_entry([], telegram_file_id="n3"), source="bot", duplicate_action="new")
        new_id = new["listing_id"]
        self.assertEqual(db.get_listing(new_id)["status"], "submitted", "fixture not saved")
        mark = len(self.outbox)
        await tf.feat_intake._ask_image_dup_confirm(
            self.ctx(uid), uid, uid, "bạn", new_id, db.get_listing(old_id))
        datas = [d for d in self.data_since(mark) if d.startswith("imgdup:")]
        texts = [b.text for m in self.outbox[mark:]
                 for row in getattr(m.get("markup"), "inline_keyboard", []) for b in row]
        self.assertFalse(any("Gộp" in t for t in texts), f"'Gộp vào tin cũ' still offered: {texts}")
        hits = [d for d in datas if d.startswith("imgdup:update")]
        self.assertTrue(hits, f"no imgdup:update: {datas}")
        await self.cb(uid, hits[-1])
        await self.drain(12)
        self.assertIn("n3", db.get_listing(old_id)["photo_file_ids"], "photo not moved to old home")
        self.assertNotIn(db.get_listing(new_id)["status"], LIVE[2:], "the new home is still live")


# ======================================================================================
# U8. Bot side of the parity rule: the bot reaches the one shared function; the web
#     reports a duplicate (409) instead of saving a second home. The web update screen is
#     the later round DUPUPDATE-WEB (owner Q2): test_dupupdate_web.py in this folder.
# ======================================================================================
class WebFixture:
    def web_fields(self, **extra):
        value = {"price_vnd": 12_500_000, "district": "Sơn Trà", "street": "Đường Hồ Nghinh", "primary_phone": "0905123456",
                 "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
                 "available_from": __import__("datetime").date.today().isoformat(),
                 "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
                 "photo_add_urls": ["/media/" + "a" * 32 + ".jpg"]}
        value.update(extra)
        return value

    def web_old(self, uid, status="rented"):
        from listings import write_core
        from media.listing_photos import add_entry
        parsed = dict(self.web_fields())
        parsed.pop("photo_add_urls")
        parsed["price_vnd"] = 12_000_000
        item = write_core.submit_listing(
            uid, parsed=parsed, photos=add_entry([], web_url="/media/" + "b" * 32 + ".jpg"),
            source="webapp", duplicate_action="new")
        db.set_listing_status(item["listing_id"], status)
        return item["listing_id"]


class TestSharedAndWebAsk(WebFixture, DupCase):
    async def test_w1_web_reports_the_rented_home_instead_of_a_second_one(self):
        """Red on main: web create of 2PN 12.5tr Sơn Trà saves a second home (201) next to the
        rented 2PN 12tr Sơn Trà (finder reads submitted/uncertain only)."""
        from webapp import api
        uid = self.broker(phone="0905123456")
        old_id = self.web_old(uid)
        body, status = api.create_listing(uid, {"fields": self.web_fields()})
        self.assertEqual(status, 409, body)
        self.assertIn(old_id, [c.get("id") for c in body.get("candidates") or []])
        self.assert_no_new_home(uid, old_id, "web ask")

    async def test_w3_bot_reaches_the_shared_function(self):
        """Red on main: no db.update_listing_from_duplicate. The bot must call it with
        source='bot'; the web call is checked in the DUPUPDATE-WEB round."""
        fn = getattr(db, "update_listing_from_duplicate", None)
        self.assertTrue(callable(fn), "db.update_listing_from_duplicate missing")
        calls = []

        def spy(*a, **k):
            calls.append(k.get("source"))
            return fn(*a, **k)
        with patch.object(db, "update_listing_from_duplicate", spy):
            uid = self.broker(phone="0905123499")
            await self.saved_original(uid)
            await self.resend(uid, photos=("n3",), text=POST)
            await self.tap_update(uid)
        self.assertEqual(calls, ["bot"], calls)


# ======================================================================================
# Controls: green on main, must stay green
# ======================================================================================
class TestControls(DupCase):
    async def test_control_other_home_is_not_asked(self):
        """3PN 18tr Hải Châu, other photos, next to 2PN 12tr Sơn Trà: a new home, no question."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("x1", "x2"), text=POST_OTHER)
        self.assertEqual(self.dup_buttons(mark), [], "different home asked as duplicate")
        rows = self.others(uid, old_id)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(rows[0]["status"], "submitted")
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 12_000_000)

    async def test_control_create_new_still_makes_a_second_home(self):
        """'Vẫn tạo tin mới' keeps its meaning. On main the 60 s default may beat the tap;
        either way one second home with the new photos exists and the old one is untouched."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid)
        mark = await self.resend(uid, photos=("x1", "x2"), text=POST_13)
        # FIXPACK (c1): the button carries the question token (dup:save:<token>).
        save = [b for b in self.dup_buttons(mark) if b.startswith("dup:save")]
        self.assertTrue(save, self.dup_buttons(mark))
        await self.cb(uid, save[0])
        await self.drain(12)
        rows = [r for r in self.others(uid, old_id) if "x1" in (r.get("photo_file_ids") or [])]
        self.assertEqual(len(rows), 1, self.shape(uid))
        old = db.get_listing(old_id)
        self.assertEqual(old["parsed"]["price_vnd"], 12_000_000)
        self.assertEqual(old["photo_file_ids"], ["o1", "o2"])

    async def test_control_deleted_home_is_not_offered(self):
        """A home the broker deleted is never the old home."""
        uid = self.broker(phone="0905123456")
        old_id = await self.saved_original(uid, status="deleted")
        mark = await self.resend(uid, photos=("x1",), text=POST)
        self.assertEqual(self.dup_buttons(mark), [], "deleted home offered")
        self.assertEqual(db.get_listing(old_id)["status"], "deleted")
