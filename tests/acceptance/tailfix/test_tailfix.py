"""TAILFIX acceptance tests (Opus, round 0, 11/11/2026; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/tailfix/spec.md. Two last fixes before the broker flow freezes (Khanh 11/11):

A. The "Đánh dấu đã cho thuê" button on a search-result detail (qrented:<id>,
   feat_listings.mark_query_rented) marks the home rented but skips the follow-up that the
   list button (rented:<id>:..., feat_listings.mark_rented) runs: the "Ghi deal" invitation
   and the D7 "is it {renter}?" step. It also says "marked" when nothing changed (another
   broker's home). Both buttons must give ONE result. Tests compare the two paths directly;
   no sentence is pinned. Navigation buttons (callback data starting "menu:") are left out of
   the comparison because the two screens go back to different places.

B. "Căn Monarchy tầng 12 của mình cho thuê rồi nhé" reads as price 12 000 000. Cause (spec
   mục B.1): the unit reader in parser._parse_price (unit_re) takes "củ"/"cu"/"mil" at the
   start of a longer word ("của", "cua", "cuối", "miles") as the million unit. A number
   followed by such a word must not become a price; real prices next to a floor stay, and so do
   misspelt million units seen in real posts ("15 mill", "9milion", "7 mili").

Tests named test_guard_* / test_control_* are green on main 4a24dc0 and must stay green.
Every other test is red on main for the reason in its docstring.

    LISTING_AI=0 python -m pytest tests/acceptance/tailfix -q -n 2
"""
import os
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
_INTAKE2 = _HERE.parent / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))

os.environ.setdefault("LISTING_AI", "0")

import test_intake2 as t2  # noqa: E402  (FWDFIX frame, repo paths, temp DB)
from test_intake2 import IntakeCase  # noqa: E402

from intake import parser as P  # noqa: E402

db = t2.db
M = 1_000_000


# ======================================================================================
# A. qrented gives the same result as rented
# ======================================================================================
class RentedPaths(IntakeCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.d7 = []

        async def _record_d7(bot, uid, listing_id, result_kind="changed"):
            self.d7.append((uid, listing_id, result_kind))
            return False

        from listings import feat_rented_by
        self._p_d7 = patch.object(feat_rented_by, "ask_after_rented", _record_d7)
        self._p_d7.start()

    async def asyncTearDown(self):
        self._p_d7.stop()
        await super().asyncTearDown()

    def home(self, uid, status="submitted"):
        lid = self.listing(uid, status="submitted", building_name="The Monarchy",
                           floor_number=12, district="Sơn Trà")["id"]
        if status != "submitted":
            db.set_listing_status(lid, status)
        self.assertEqual(db.get_listing(lid)["status"], status)
        return lid

    async def tap(self, uid, data):
        """Tap one button; return what the broker sees after it."""
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain(12)
        out = self.outbox[mark:]
        offers = set()
        for m in out:
            for row in getattr(m.get("markup"), "inline_keyboard", []) or []:
                for b in row:
                    d = b.callback_data or ""
                    if d and not d.startswith("menu:"):
                        offers.add(d)
        return {"texts": [m.get("text") or "" for m in out], "offers": offers}

    def changed_d7(self, lid):
        return [x for x in self.d7 if x[1] == lid and x[2] == "changed"]

    @staticmethod
    def list_button(lid):
        return f"rented:{lid}:0:s:a"

    @staticmethod
    def query_button(lid):
        return f"qrented:{lid}"


class TestSameFollowUp(RentedPaths):
    async def test_qrented_runs_the_same_follow_up_as_rented(self):
        """Red on main: qrented marks the home but shows no 'Ghi deal' button, its reply differs
        from the list button's, and the D7 step never runs (feat_listings.mark_query_rented)."""
        uid = self.broker()
        by_list, by_query = self.home(uid), self.home(uid)
        a = await self.tap(uid, self.list_button(by_list))
        b = await self.tap(uid, self.query_button(by_query))
        self.assertEqual(db.get_listing(by_list)["status"], "rented")
        self.assertEqual(db.get_listing(by_query)["status"], "rented")
        self.assertTrue(a["offers"], "control: the list button offers a follow-up (Ghi deal)")
        self.assertEqual(b["offers"], a["offers"], "qrented offers a different follow-up than rented")
        self.assertEqual(b["texts"], a["texts"], "qrented says something different than rented")
        self.assertEqual(len(self.changed_d7(by_list)), 1, "control: rented runs D7 once")
        self.assertEqual(len(self.changed_d7(by_query)), 1, "qrented did not run the D7 step")

    async def test_button_on_the_search_detail_screen_runs_the_follow_up(self):
        """Red on main. Real entry: open a home from search results (qdetail), tap the one button
        that carries the home id; the home is rented, the deal follow-up is offered, D7 runs."""
        uid = self.broker()
        lid, twin = self.home(uid), self.home(uid)
        ref = await self.tap(uid, self.list_button(twin))
        mark = len(self.outbox)
        await self.cb(uid, f"qdetail:{lid}:0")
        await self.drain(12)
        carrying = [d for d in self.data_since(mark) if lid in d]
        self.assertEqual(len(carrying), 1, f"want one button carrying the home: {carrying}")
        got = await self.tap(uid, carrying[0])
        self.assertEqual(db.get_listing(lid)["status"], "rented")
        self.assertEqual(got["offers"], ref["offers"])
        self.assertEqual(len(self.changed_d7(lid)), 1)

    async def test_second_tap_does_not_repeat_the_invitation(self):
        """Red on main (the first tap offers nothing). A second tap on a home that is already
        rented changes nothing and does not invite again or ask D7 again."""
        uid = self.broker()
        lid = self.home(uid)
        first = await self.tap(uid, self.query_button(lid))
        second = await self.tap(uid, self.query_button(lid))
        self.assertTrue(first["offers"], "first tap offers no follow-up")
        self.assertEqual(second["offers"] & first["offers"], set(),
                         "the second tap invites to record the deal again")
        self.assertEqual(len(self.changed_d7(lid)), 1, "D7 asked twice")
        self.assertEqual(db.get_listing(lid)["status"], "rented")


class TestOwnership(RentedPaths):
    async def test_control_other_brokers_home_never_changes(self):
        """Green on main: change_listing_status checks the owner (gate.usable_listing)."""
        a, b = self.broker(), self.broker()
        theirs = self.home(b)
        for data in (self.list_button(theirs), self.query_button(theirs)):
            with self.subTest(data):
                got = await self.tap(a, data)
                self.assertEqual(db.get_listing(theirs)["status"], "submitted")
                self.assertEqual(got["offers"], set(), "a follow-up was offered for another broker's home")
        self.assertEqual(self.changed_d7(theirs), [])

    async def test_other_brokers_home_is_not_reported_as_marked(self):
        """Red on main: qrented on another broker's home changes nothing but still says it marked
        the home. Both buttons must answer the same way (here: the list button's refusal)."""
        a, b = self.broker(), self.broker()
        theirs = self.home(b)
        mine = self.home(a)
        success = await self.tap(a, self.list_button(mine))
        by_list = await self.tap(a, self.list_button(theirs))
        by_query = await self.tap(a, self.query_button(theirs))
        self.assertNotEqual(by_list["texts"], success["texts"], "control: the list button refuses")
        self.assertEqual(by_query["texts"], by_list["texts"],
                         "qrented answers differently from rented on another broker's home")
        self.assertEqual(db.get_listing(theirs)["status"], "submitted")

    async def test_other_brokers_home_never_gets_the_marked_reply(self):
        """Gate (mutation T3: the shared mark function ignores a failed change). For another
        broker's home, neither button may answer with what the broker sees when a mark of his
        own home succeeds: not the reply of a fresh mark, not the reply of a home that was
        already rented (a success with no deal offer), and no 'deal:' button."""
        a, b = self.broker(), self.broker()
        theirs = self.home(b)
        fresh = self.home(a)
        already = self.home(a, status="rented")
        for name, button in (("rented", self.list_button), ("qrented", self.query_button)):
            with self.subTest(name):
                ok_fresh = await self.tap(a, button(fresh))
                ok_again = await self.tap(a, button(already))
                db.set_listing_status(fresh, "submitted")
                self.assertEqual(db.get_listing(fresh)["status"], "submitted")
                forged = await self.tap(a, button(theirs))
                self.assertNotEqual(forged["texts"], ok_fresh["texts"], "told the home was marked")
                self.assertNotEqual(forged["texts"], ok_again["texts"], "told the home was marked")
                self.assertFalse(any(d.startswith("deal:") for d in forged["offers"]),
                                 f"deal invitation for another broker's home: {forged['offers']}")
                self.assertEqual(db.get_listing(theirs)["status"], "submitted")


class TestGuards(RentedPaths):
    async def test_guard_already_rented_home_gets_no_invitation(self):
        """Green on main: a home already rented is not 'changed'; neither button invites or asks D7."""
        uid = self.broker()
        lid = self.home(uid, status="rented")
        for data in (self.list_button(lid), self.query_button(lid)):
            with self.subTest(data):
                got = await self.tap(uid, data)
                self.assertFalse(any(d.startswith("deal:") for d in got["offers"]),
                                 f"deal invitation for a home already rented: {got['offers']}")
        self.assertEqual(self.changed_d7(lid), [])
        self.assertEqual(db.get_listing(lid)["status"], "rented")


# ======================================================================================
# B. A number before "của / cuối / miles" is not a price
# ======================================================================================
def price(text):
    return P.parse_listing(text)["fields"].get("price_vnd")


# (text, the number that must not become N million)
NOT_PRICE = {
    "owner_sentence": ("Căn Monarchy tầng 12 của mình cho thuê rồi nhé", 12),
    "owner_no_accent": ("Can Monarchy tang 12 cua minh cho thue roi nhe", 12),
    "lau_cua": ("Monarchy lầu 12 của em cho thuê rồi", 12),
    "toa_cua": ("Cho thuê căn hộ tòa 12 của Vinhomes", 12),
    "can_so_cua": ("Cho thuê căn số 12 của toà A", 12),
    "block_cua": ("Cho thuê căn hộ block 3 của dự án Monarchy", 3),
    "floor_cuoi": ("Cho thuê căn hộ tầng 12 cuối hành lang", 12),
    "floor_cuoi_no_accent": ("Cho thuê căn hộ tang 12 cuoi hanh lang", 12),
    "floor_en_miles": ("Cho thuê căn 2PN tầng 7, 3 miles from the beach", 3),
    "no_floor_cua": ("Cho thuê căn hộ 2PN, 12 của chủ nhà gửi", 12),
}

# Real prices that must stay (text, price).
KEEP = {
    "floor_then_tr": ("tầng 12, 12tr/tháng", 12 * M),
    "floor_then_gia_trieu": ("tầng 5 giá 8 triệu", 8 * M),
    "tr_then_floor": ("12tr tầng 3", 12 * M),
    "floor_gia_tr": ("Cho thuê căn hộ 2PN tầng 12 Monarchy giá 15tr", 15 * M),
    "cu_slang_month": ("Cho thuê căn hộ 12 củ/tháng", 12 * M),
    "cu_slang_end": ("Cho thuê căn hộ giá 12 củ", 12 * M),
    "cu_slang_dot": ("Cho thuê căn hộ 2PN giá 9 củ.", 9 * M),
    "cu_no_accent_month": ("Cho thuê căn hộ 12 cu/thang", 12 * M),
    "floor_cua_and_price": ("Cho thuê căn tầng 12 của chủ nhà, giá 14tr/tháng", 14 * M),
    "mil_price": ("Apartment for rent, 12th floor. Price: 9 mil", 9 * M),
    "million_month": ("Studio on floor 8, 7 million/month", 7 * M),
    # Real Nhà Tốt posts (8.076-post corpus, spec B.3): misspelt 'mil' units are real prices.
    "corpus_mill": ("Giá thuê,Rental price: 15 mill/month", 15 * M),
    "corpus_milion": ("new apartment for rent in Son Tra\n- Price: 9milion", 9 * M),
    "corpus_mili_two_floors": ("Cho thuê căn hộ 1_2 giường\n_ tầng 3 giá 7 mili\n_ tầng cao giá 11tr5", 7 * M),
}

# Real Nhà Tốt posts where the old reading came from the floor / area number (spec B.3).
CORPUS_FLOOR = ("📍 Căn hộ nằm tại tầng 2 của biệt thự ở Lê Văn Lương, Sơn Trà\n"
                "💰 16.000.000đ/tháng | 📌 Hợp đồng tối thiểu 3 tháng")
CORPUS_AREA = "Cho thuê nhà nguyên căn 140 m2 cuối đường Tôn Đản, Cẩm Lệ, Đà Nẵng"


def test_number_before_a_word_starting_with_a_unit_is_not_a_price():
    """Red on main: parser._parse_price unit_re matches 'củ'/'cu'/'mil' at the start of
    'của'/'cua'/'cuối'/'cuoi'/'miles' and reads the number before it as N million."""
    wrong = {}
    for key, (text, n) in NOT_PRICE.items():
        got = price(text)
        if got == n * M:
            wrong[key] = got
    assert wrong == {}, f"number read as a price: {wrong}"


def test_owner_sentence_has_no_price():
    """Red on main: the owner's sentence (RENTEDMSG 1.4) has no price at all."""
    assert price(NOT_PRICE["owner_sentence"][0]) is None


def test_real_post_floor_number_does_not_hide_the_real_price():
    """Red on main: 'tầng 2 của' reads as 2 000 000 and beats the real '16.000.000đ/tháng'."""
    assert price(CORPUS_FLOOR) == 16 * M


def test_real_post_area_before_cuoi_is_not_a_price():
    """Red on main: '140 m2 cuối đường' reads '2 cu' as 2 000 000; the post states no price."""
    assert price(CORPUS_AREA) != 2 * M


def test_guard_real_prices_next_to_a_floor_stay():
    """Green on main: floor + real price, and the 'củ' / 'mil' slang units, still read."""
    got = {key: price(text) for key, (text, _) in KEEP.items()}
    want = {key: value for key, (_, value) in KEEP.items()}
    assert got == want
