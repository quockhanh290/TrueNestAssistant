"""RENTEDMSG acceptance tests (Opus, round 0, 11/11/2026; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/rentedmsg/spec.md. Owner report 11/11 (via the SEC5 session, spec mục 2.4):
a broker typed "Căn Monarchy tầng 12 của mình cho thuê rồi nhé" and the bot answered as for a
NEW post ("Em nhận bài rồi! Đang đợi ảnh…"). The broker was telling the bot a home of his is
rented. The bot must read that as a rented notice: find the broker's OWN homes that fit the
building / floor / unit he named, offer a one-tap mark (one home) or a choice (several), say it
found none (with a way to the list) when nothing fits, and never start a new post or ask for photos.

Every test enters through the real handlers (bot.on_text, bot.on_callback) with the
FWDFIX/INTAKE2 harness and its fake clock. No test pins a sentence or a callback prefix.
Pinned shape (spec 4.3): each offered home has exactly one button whose callback data carries
its listing id; tapping it (one tap when one home fits, at most two when the broker chose
among several) leaves that home "rented" through the same path as the existing
"Đánh dấu đã cho thuê" button. A cancel button carries no listing id.

Tests named test_guard_* / test_control_* are green on main ea26d60 and must stay green.
Every other test is red on main for the reason in its docstring.

    LISTING_AI=0 python -m pytest tests/acceptance/rentedmsg -q -n 2
"""
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
_INTAKE2 = _HERE.parent / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))

import test_intake2 as t2  # noqa: E402  (FWDFIX frame, repo paths, temp DB)
from test_intake2 import IntakeCase, RENTER_POSTS  # noqa: E402

tf = t2.tf
db = t2.db

ALL = ["draft", "pending_info", "submitted", "negotiating", "deposited", "rented",
       "expired", "uncertain", "deleted"]

# The owner's sentence, word for word.
MAIN = "Căn Monarchy tầng 12 của mình cho thuê rồi nhé"
# The same notice as brokers write it: with and without accents, other verbs, English.
VARIANTS = {
    "no_accent": "Can Monarchy tang 12 cua minh cho thue roi nhe",
    "da_cho_thue": "Monarchy tầng 12 đã cho thuê",
    "co_khach": "Căn Monarchy tầng 12 có khách thuê rồi nha",
    "da_chot": "Căn Monarchy tầng 12 đã chốt khách rồi",
    "co_nguoi_thue": "Báo em: căn Monarchy tầng 12 đã có người thuê",
    "da_thue_no_accent": "monarchy tang 12 da thue roi",
    "en_rented": "My Monarchy unit on floor 12 is rented now",
    "en_rented_out": "Monarchy 12th floor has been rented out",
}
DEPOSIT = "Căn Monarchy tầng 12 khách cọc rồi nha"


class RentedCase(IntakeCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.d7 = []

        async def _record_d7(bot, uid, listing_id, result_kind="changed"):
            self.d7.append((uid, listing_id, result_kind))

        from listings import feat_rented_by
        self._p_d7 = patch.object(feat_rented_by, "ask_after_rented", _record_d7)
        self._p_d7.start()

    async def asyncTearDown(self):
        self._p_d7.stop()
        await super().asyncTearDown()

    # -- the broker's homes ---------------------------------------------------------
    def home(self, uid, building="The Monarchy", floor=12, status="submitted", **more):
        parsed = {"building_name": building, "floor_number": floor, "district": "Sơn Trà"}
        parsed.update(more)
        lid = self.listing(uid, status="submitted", **parsed)["id"]
        if status != "submitted":
            db.set_listing_status(lid, status)
        self.assertEqual(db.get_listing(lid)["status"], status)
        return lid

    def snapshot(self, uid):
        return {r["id"]: r["status"] for r in
                db.list_broker_listings(uid, limit=200, statuses=ALL)}

    # -- what the bot did -----------------------------------------------------------
    def ids_offered(self, lids, mark=0):
        data = self.data_since(mark)
        return {lid for lid in lids if any(lid in d for d in data)}

    def assert_no_new_post(self, uid, before):
        """Nothing that starts or keeps a post: no new home, no kept text, no basket, no summary."""
        after = self.snapshot(uid)
        self.assertEqual(set(after) - set(before), set(), f"a new home was made: {self.shape(uid)}")
        self.assertEqual(self.kept(uid), [], f"the notice was kept as a post: {self.shape(uid)}")
        self.assertIsNone(tf._buffers.get(uid), "a new-post basket is open (bot waits for photos)")
        self.assertFalse(self.ud(uid).get("confirming_queue"), "a post was queued")

    def offers_list(self, mark=0):
        for m in self.outbox[mark:]:
            for row in getattr(m.get("markup"), "inline_keyboard", []) or []:
                for b in row:
                    d = b.callback_data or ""
                    if d.startswith("menu:list"):
                        return True
                    wa = getattr(b, "web_app", None)
                    if wa is not None and "listing" in (getattr(wa, "url", "") or ""):
                        return True
        return False

    async def notice(self, uid, text):
        mark = len(self.outbox)
        await self.hand_text(uid, text)
        await self.drain(12)
        self.assertTrue(len(self.outbox) > mark, "the bot said nothing")
        return mark

    async def tap_home(self, uid, lid, mark, want=("rented",), max_taps=1):
        """Tap the button carrying lid; when the first tap asks once more, tap that one too."""
        for n in range(1, max_taps + 1):
            hits = [d for d in self.data_since(mark) if lid in d]
            self.assertTrue(hits, f"no button carries {lid}: {self.data_since(mark)}")
            self.assertEqual(len(hits), 1, f"more than one button carries {lid}: {hits}")
            mark = len(self.outbox)
            await self.cb(uid, hits[0])
            await self.drain(12)
            if db.get_listing(lid)["status"] in want:
                return n
        self.fail(f"{lid} is {db.get_listing(lid)['status']} after {max_taps} tap(s)")


# ======================================================================================
# 1. The owner's case and its wordings: one own home fits
# ======================================================================================
class TestOneHome(RentedCase):
    async def test_main_sentence_offers_one_tap_and_makes_no_post(self):
        """Red on main: the sentence reads as a listing (cho thuê + căn), opens a new-post basket
        and is kept as a text-only post; no button carries the home's id."""
        uid = self.broker()
        lid = self.home(uid)
        before = self.snapshot(uid)
        mark = await self.notice(uid, MAIN)
        self.assert_no_new_post(uid, before)
        self.assertEqual(db.get_listing(lid)["status"], "submitted", "marked before the broker tapped")
        self.assertEqual(self.ids_offered([lid], mark), {lid})
        self.assertEqual(await self.tap_home(uid, lid, mark), 1)
        self.assert_no_new_post(uid, before)

    async def test_variants_each_offer_the_home(self):
        """Red on main: no-accent + 'cho thuê rồi' reads as a listing; the others read as not a
        rental and get the off-topic answer. None offers the home."""
        for key, text in VARIANTS.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid)
                before = self.snapshot(uid)
                mark = await self.notice(uid, text)
                self.assert_no_new_post(uid, before)
                self.assertEqual(self.ids_offered([lid], mark), {lid}, key)
                await self.tap_home(uid, lid, mark)

    async def test_unit_code_finds_the_home(self):
        """Red on main: 'A1205' with no building reads as not a rental (off-topic answer)."""
        uid = self.broker()
        lid = self.home(uid, unit_number="A1205")
        other = self.home(uid, floor=15, unit_number="A1508")
        before = self.snapshot(uid)
        mark = await self.notice(uid, "Căn A1205 có khách thuê rồi nha")
        self.assert_no_new_post(uid, before)
        self.assertEqual(self.ids_offered([lid, other], mark), {lid})

    async def test_deposit_wording_marks_deposited(self):
        """Red on main (off-topic answer). Khanh 11/11 (Q1): 'cọc' marks the home DEPOSITED, not rented."""
        uid = self.broker()
        lid = self.home(uid)
        before = self.snapshot(uid)
        mark = await self.notice(uid, DEPOSIT)
        self.assert_no_new_post(uid, before)
        await self.tap_home(uid, lid, mark, want=("deposited",), max_taps=2)
        self.assertEqual(db.get_listing(lid)["status"], "deposited", "cọc must not mean rented")

    async def test_rented_tap_runs_the_same_follow_up_as_the_list_button(self):
        """Red on main (no button). After the mark the D7 'is it {renter}?' step runs, as after the
        existing 'Đánh dấu đã cho thuê' button (feat_listings.mark_rented)."""
        uid = self.broker()
        lid = self.home(uid)
        mark = await self.notice(uid, MAIN)
        await self.tap_home(uid, lid, mark)
        self.assertIn(lid, [x[1] for x in self.d7], "the rented follow-up did not run")

    async def test_floor_narrows_to_one_home(self):
        """Red on main. Tầng 12 picks the floor-12 home; the floor-15 home is not offered."""
        uid = self.broker()
        twelve = self.home(uid, floor=12)
        fifteen = self.home(uid, floor=15)
        mark = await self.notice(uid, MAIN)
        self.assertEqual(self.ids_offered([twelve, fifteen], mark), {twelve})
        await self.tap_home(uid, twelve, mark)
        self.assertEqual(db.get_listing(fifteen)["status"], "submitted")

    async def test_while_a_summary_waits_the_draft_is_untouched(self):
        """Red on main: with a summary card waiting, the text is taken as a correction of that
        draft. The notice must be answered and the waiting draft keep its text, price, photo."""
        uid = self.broker()
        lid = self.home(uid)
        draft = await self.summary_waiting(uid)
        mark = await self.notice(uid, MAIN)
        self.assert_a_untouched(draft)
        self.assertEqual(self.ids_offered([lid], mark), {lid})


# ======================================================================================
# 2. Several homes fit, none fits, already rented
# ======================================================================================
class TestManyOrNone(RentedCase):
    async def test_several_homes_offer_a_choice_and_only_the_chosen_one_changes(self):
        """Red on main. Two homes on floor 12 of Monarchy: both offered; the chosen one is
        rented in at most two taps; the other stays as it was."""
        uid = self.broker()
        a = self.home(uid, unit_number="1205")
        b = self.home(uid, unit_number="1208")
        before = self.snapshot(uid)
        mark = await self.notice(uid, MAIN)
        self.assert_no_new_post(uid, before)
        self.assertEqual(self.ids_offered([a, b], mark), {a, b})
        await self.tap_home(uid, b, mark, max_taps=2)
        self.assertEqual(db.get_listing(a)["status"], "submitted")

    async def test_no_floor_offers_every_home_in_the_building(self):
        """Red on main ('Căn Monarchy cho thuê rồi nhé' reads as a listing)."""
        uid = self.broker()
        twelve = self.home(uid, floor=12)
        fifteen = self.home(uid, floor=15)
        hiyori = self.home(uid, building="Hiyori Garden Tower", floor=12)
        mark = await self.notice(uid, "Căn Monarchy cho thuê rồi nhé")
        self.assertEqual(self.ids_offered([twelve, fifteen, hiyori], mark), {twelve, fifteen})

    async def test_no_home_named_offers_the_five_newest_live_homes(self):
        """Red on main ('Cho thuê rồi nhé' reads as a listing / off-topic). Khanh 11/11 (Q2): a notice
        that names no home shows at most 5 of the broker's NEWEST live homes, one button each, plus
        a way to the full list. Another broker's home never shows.
        Q3 (a draft is never offered) was reversed by Khanh 28/11: BWFIX3 05609f27 puts draft / pending_info in
        rented_notice.LIVE_STATUSES, so the newest draft (Vinpearl) is now one of the five."""
        uid, other = self.broker(), self.broker()
        names = ["Hiyori Garden Tower", "The Monarchy", "Azura", "Sơn Trà Ocean View",
                 "Muong Thanh", "F.Home", "Blooming Tower"]
        lids = []
        for i, name in enumerate(names):          # oldest first
            self.clock.advance(3600)
            lids.append(self.home(uid, building=name, floor=10 + i))
        self.clock.advance(3600)
        draft = self.home(uid, building="Vinpearl", floor=20, status="draft")
        theirs = self.home(other, building="Azura", floor=12)
        before = self.snapshot(uid)
        mark = await self.notice(uid, "Cho thuê rồi nhé")
        self.assert_no_new_post(uid, before)
        offered = self.ids_offered(lids + [draft, theirs], mark)
        newest = [r["id"] for r in db.list_broker_listings(
            uid, limit=5, statuses=["submitted", "draft"])]
        self.assertEqual(len(newest), 5)
        self.assertIn(draft, newest, "setup: the draft is the newest home")
        self.assertEqual(offered, set(newest), "want exactly the 5 newest unrented homes, the draft included")
        self.assertNotIn(theirs, offered, "another broker's home was offered")
        self.assertTrue(self.offers_list(mark), "no way to the full list")
        await self.tap_home(uid, newest[-1], mark, max_taps=2)
        self.assertEqual(self.snapshot(uid)[newest[0]], before[newest[0]], "a home the broker did not tap changed")

    async def test_no_home_fits_says_so_and_offers_the_list(self):
        """Red on main (new-post basket). The broker owns only a Hiyori home and names Monarchy: nothing
        is created, nothing changes by itself, and the answer leads to his home list.
        RENTDRAFT 23963a64 (Khanh 28/11): when the name fits no home, his newest unrented homes are offered
        as tap-to-mark buttons (said as a suggestion), so the Hiyori home is now offered - never auto-marked,
        never a single 'is it this one?' question."""
        uid = self.broker()
        hiyori = self.home(uid, building="Hiyori Garden Tower", floor=12)
        before = self.snapshot(uid)
        mark = await self.notice(uid, MAIN)
        self.assert_no_new_post(uid, before)
        self.assertEqual(self.ids_offered([hiyori], mark), {hiyori})
        said = " ".join(m.get("text") or "" for m in self.outbox[mark:])
        self.assertIn("chưa thấy căn nào khớp", said, "the offer must say the name matched nothing")
        self.assertTrue(self.offers_list(mark), "no way to the home list")
        self.assertEqual(self.snapshot(uid), before)

    async def test_broker_with_no_home_gets_no_new_post(self):
        """Red on main (new-post basket)."""
        uid = self.broker()
        mark = await self.notice(uid, MAIN)
        self.assert_no_new_post(uid, {})
        self.assertTrue(self.offers_list(mark), "no way to the home list")

    async def test_already_rented_home_is_not_offered_again_and_no_post(self):
        """Red on main (new-post basket). The only fitting home is already rented: the bot says so;
        nothing changes and nothing is created."""
        uid = self.broker()
        lid = self.home(uid, status="rented")
        before = self.snapshot(uid)
        await self.notice(uid, MAIN)
        self.assert_no_new_post(uid, before)
        self.assertEqual(self.snapshot(uid), before)


# ======================================================================================
# 3. Ownership: another broker's home is never found nor changed
# ======================================================================================
class TestOwnership(RentedCase):
    async def test_other_brokers_home_is_never_offered(self):
        """Red on main (new-post basket for A). B owns the Monarchy 12 home; A owns none."""
        a, b = self.broker(), self.broker()
        theirs = self.home(b)
        mark = await self.notice(a, MAIN)
        self.assert_no_new_post(a, {})
        self.assertEqual(self.ids_offered([theirs], mark), set())
        self.assertEqual(db.get_listing(theirs)["status"], "submitted")

    async def test_both_own_one_each_only_mine_is_offered(self):
        """Red on main."""
        a, b = self.broker(), self.broker()
        mine, theirs = self.home(a), self.home(b)
        mark = await self.notice(a, MAIN)
        self.assertEqual(self.ids_offered([mine, theirs], mark), {mine})
        await self.tap_home(a, mine, mark)
        self.assertEqual(db.get_listing(theirs)["status"], "submitted")

    async def test_control_forged_tap_on_another_brokers_home_changes_nothing(self):
        """Green on main: the existing mark path checks the owner at the server
        (listing_rules.change_listing_status -> gate.usable_listing)."""
        a, b = self.broker(), self.broker()
        theirs = self.home(b)
        await self.cb(a, f"rented:{theirs}:0:s:a")
        await self.cb(a, f"qrented:{theirs}")
        self.assertEqual(db.get_listing(theirs)["status"], "submitted")


# ======================================================================================
# 4. Guards: what is not a rented notice stays as it is today
# ======================================================================================
REAL_POSTS = {
    "full": "Cho thuê căn 2PN The Monarchy tầng 12, 12tr/tháng, full nội thất, view sông. LH 0905123456",
    "short_priced": "Cho thuê căn Monarchy tầng 12 giá 13tr",
    "area": "Cho thuê căn hộ Monarchy 70m2 2PN tầng 12",
}


class TestGuards(RentedCase):
    async def test_guard_real_posts_with_cho_thue_stay_posts(self):
        """Green on main: a post offering a home (price / area / rooms) is a new post."""
        for key, text in REAL_POSTS.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid)
                mark = len(self.outbox)
                await self.hand_text(uid, text)
                self.assertEqual(self.ids_offered([lid], mark), set(), key)
                self.assertTrue(self.kept(uid) or self.ud(uid).get("confirming"),
                                f"{key}: not taken as a post: {self.shape(uid)}")
                self.assertEqual(db.get_listing(lid)["status"], "submitted")

    async def test_guard_off_topic_question_unchanged(self):
        """Green on main: off-topic chat gets an answer, makes nothing, offers no home."""
        uid = self.broker()
        lid = self.home(uid)
        before = self.snapshot(uid)
        mark = len(self.outbox)
        await self.hand_text(uid, "Hôm nay Đà Nẵng có mưa không em?")
        self.assertTrue(len(self.outbox) > mark)
        self.assertEqual(self.ids_offered([lid], mark), set())
        self.assert_no_new_post(uid, before)

    async def test_guard_search_for_rented_homes_is_not_a_notice(self):
        """Green on main: 'tin đã cho thuê' asks to SEE rented homes (parse_query status=rented)."""
        uid = self.broker(tier="premium")
        lid = self.home(uid)
        for text in ("tin đã cho thuê", "cho xem căn đã cho thuê"):
            with self.subTest(text):
                mark = len(self.outbox)
                await self.hand_text(uid, text)
                self.assertEqual(db.get_listing(lid)["status"], "submitted")
                self.assertEqual(self.ids_offered([lid], mark), set())

    async def test_guard_renter_request_still_offers_a_client(self):
        """Green on main."""
        uid = self.broker()
        self.home(uid)
        mark = len(self.outbox)
        await self.hand_text(uid, RENTER_POSTS["plain"])
        self.assertTrue(self.offers_client(mark))

    async def test_guard_sale_with_sitting_tenant_is_refused_as_sale(self):
        """Green on main: 'đang cho thuê' inside a sale is not a rented notice."""
        uid = self.broker()
        lid = self.home(uid)
        before = self.snapshot(uid)
        mark = len(self.outbox)
        await self.hand_text(uid, "Bán căn hộ 2PN Hải Châu 2,9 tỷ, đang cho thuê 12tr/tháng, hợp đồng còn 8 tháng")
        self.assertEqual(self.ids_offered([lid], mark), set())
        self.assert_no_new_post(uid, before)

    async def test_guard_forwarded_channel_post_is_not_a_notice(self):
        """Green on main: a forwarded post keeps the forward route (spec 2.4), even with a rented
        word. On main that route may ask the DUPUPDATE question about the same home (its button
        carries the home id), so this guard checks the outcome, not the buttons: the home is not
        marked and the rented follow-up does not run."""
        uid = self.broker()
        lid = self.home(uid)
        await self.fwd_text(uid, MAIN)
        await self.fire_flush(uid)
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.assertEqual(self.d7, [])


# ======================================================================================
# 5. Gate 1 (Opus, 11/11): behaviours the in-process mutations showed were not pinned
#    (R3 negation, R4 price, R10 length cap, R9 already-rented homes are looked up).
# ======================================================================================
# "Not rented yet" said with a rented phrase inside it (spec 2.1 phrase + a negation):
# the home is still free, so it is never a rented notice.
NEGATED = {
    "chua_duoc_thue": "Căn Monarchy tầng 12 chưa được thuê",
    "chua_co_nguoi_thue": "Monarchy 1205 còn trống, chưa có người thuê",
    "khong_phai_da_cho_thue": "Căn Monarchy tầng 12 không phải đã cho thuê đâu",
    "en_not_rented": "My Monarchy unit on floor 12 is not rented yet",
}
# A rented phrase plus a price and nothing else that marks a post (no rooms, area, phone):
# spec 2.2 says a price with a unit means an offer, so it is a post as today (Q6).
PRICED = {
    "tr_thang": "The Monarchy tầng 12, 12tr/tháng, đã cho thuê rồi",
    "gia_trieu": "Căn Monarchy tầng 12 giá 13 triệu cho thuê rồi nhé",
}
# Longer than 160 characters, a rented phrase, no price / rooms / area / phone (spec 2.2):
# a long text reads as a post, not as a one-line notice.
LONG = ("Cập nhật giúp mình nha em: căn hộ The Monarchy tầng 12 hướng sông Hàn, nội thất đầy đủ, "
        "ban công rộng, view pháo hoa rất đẹp, gần cầu Rồng và chợ Hàn, chủ nhà dễ thương, "
        "đã cho thuê rồi nhé, cảm ơn em nhiều lắm.")


class TestGate1(RentedCase):
    def said_since(self, mark):
        return "\n".join(str(m.get("text") or "") for m in self.outbox[mark:])

    async def test_negated_rented_phrase_is_not_a_notice(self):
        """Spec 2.1 + 3: 'chưa/không … thuê', 'not rented' means the home is still free. No button
        carries the home's id and the home keeps its status (mutation R3 offered it)."""
        for key, text in NEGATED.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid)
                mark = len(self.outbox)
                await self.hand_text(uid, text)
                await self.drain(12)
                self.assertEqual(self.ids_offered([lid], mark), set(), key)
                self.assertEqual(db.get_listing(lid)["status"], "submitted", key)
                self.assertEqual(self.d7, [], key)

    async def test_rented_phrase_with_only_a_price_stays_a_post(self):
        """Spec 2.2 / Q6: a price with a unit marks an offer, even with 'đã cho thuê' and no rooms,
        area or phone. It is taken as a post as today; no home is offered (mutation R4).
        BWFIX B 03a5a0a0 (28/11): when the price equals one of the broker's LIVE homes, the bot asks to mark
        that home instead. The sentences here carry 12tr / 13 triệu, so the home is priced 9tr: no live home
        has the price and the old rule still holds (the matching-price case is pinned below)."""
        for key, text in PRICED.items():
            with self.subTest(key):
                uid = self.broker()
                lid = self.home(uid, price_vnd=9_000_000)
                mark = len(self.outbox)
                await self.hand_text(uid, text)
                self.assertEqual(self.ids_offered([lid], mark), set(), key)
                self.assertTrue(self.kept(uid) or self.ud(uid).get("confirming") or tf._buffers.get(uid),
                                f"{key}: not taken as a post: {self.shape(uid)}")
                await self.drain(12)
                self.assertEqual(db.get_listing(lid)["status"], "submitted", key)

    async def test_rented_phrase_with_the_price_of_a_live_home_asks_to_mark_it(self):
        """BWFIX B 03a5a0a0: same sentence, but the broker's live home is 12tr: the bot offers that home
        (a question, not an automatic mark) and makes no new post."""
        uid = self.broker()
        lid = self.home(uid, price_vnd=12_000_000)
        before = self.snapshot(uid)
        mark = await self.notice(uid, PRICED["tr_thang"])
        self.assert_no_new_post(uid, before)
        self.assertEqual(self.ids_offered([lid], mark), {lid})
        self.assertEqual(db.get_listing(lid)["status"], "submitted", "marked before the broker tapped")

    async def test_long_text_with_rented_phrase_is_not_a_notice(self):
        """Spec 2.2: over 160 characters is not a notice even with 'đã cho thuê' and no price,
        rooms, area or phone. No home is offered and nothing changes (mutation R10)."""
        self.assertGreater(len(LONG), 160)
        uid = self.broker()
        lid = self.home(uid)
        mark = len(self.outbox)
        await self.hand_text(uid, LONG)
        await self.drain(12)
        self.assertEqual(self.ids_offered([lid], mark), set())
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.assertEqual(self.d7, [])

    async def test_already_rented_home_is_named_not_reported_missing(self):
        """Spec 3.3 'Căn khớp duy nhất đã ở trạng thái thuê': the bot finds that home and says it is
        already marked; it does not say it found no home (mutation R9 never looked up rented homes).
        Meaning, not sentence (G10): the answer names the home, carries no mark button for it,
        and holds no 'found nothing' wording."""
        uid = self.broker()
        lid = self.home(uid, status="rented")
        mark = await self.notice(uid, MAIN)
        said = self.said_since(mark)
        self.assertIn("monarchy", said.lower(), f"the rented home is not named: {said!r}")
        self.assertNotRegex(said.lower(), r"(chưa|không)\s+(thấy|tìm thấy|có)\s+căn",
                            f"answered as if no home fits: {said!r}")
        self.assertEqual(self.ids_offered([lid], mark), set(), "a rented home offered to mark again")
        self.assertEqual(db.get_listing(lid)["status"], "rented")
