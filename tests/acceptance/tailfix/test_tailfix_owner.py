"""TAILFIX A3 acceptance tests (Opus, 11/11/2026; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/tailfix/spec.md mục A3. The search-result detail screen (callback qdetail:<id>:0,
feat_listings.show_query_detail) reads the home with db.get_listing and never checks the owner.
A forged qdetail with another broker's home id shows that home's name (building or street +
district), price, area, furnishing, views, photo count, post date and status, plus a
"mark rented" button carrying the id. The list detail button (detail:<id>:..., show_detail)
uses gate.usable_listing and refuses. Both detail screens must refuse the same way.
Tests compare the two paths; no sentence is pinned.

Tests named test_guard_* are green on main 3bb4d1c and must stay green; the others are red.

    LISTING_AI=0 python -m pytest tests/acceptance/tailfix/test_tailfix_owner.py -q
"""
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_INTAKE2 = _HERE.parent / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))

os.environ.setdefault("LISTING_AI", "0")

import test_intake2 as t2  # noqa: E402  (FWDFIX frame, repo paths, temp DB)
from test_intake2 import IntakeCase  # noqa: E402

db = t2.db

# Values unique to the other broker's home: none may reach the reply.
SECRET = {"building_name": "Zephyr Hidden Tower", "street": "77 Kiệt Bí Mật",
          "district": "Ngũ Hành Sơn", "area_m2": 87.5, "price_vnd": 23_400_000.0}
SECRET_BITS = ("Zephyr", "Kiệt Bí Mật", "87.5", "23.4", "23,4")


class OwnerCase(IntakeCase):
    def home(self, uid, status="submitted", **parsed):
        lid = self.listing(uid, status="submitted", **parsed)["id"]
        if status != "submitted":
            db.set_listing_status(lid, status)
        return lid

    async def tap(self, uid, data):
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain(12)
        out = self.outbox[mark:]
        datas = []
        for m in out:
            for row in getattr(m.get("markup"), "inline_keyboard", []) or []:
                datas.extend(b.callback_data or "" for b in row)
        return {"texts": [m.get("text") or "" for m in out], "data": datas}

    @staticmethod
    def list_detail(lid):
        return f"detail:{lid}:0:s:a"

    @staticmethod
    def query_detail(lid):
        return f"qdetail:{lid}:0"


class TestOtherBrokersHome(OwnerCase):
    async def test_query_detail_refuses_like_the_list_detail(self):
        """Red on main: qdetail shows the other broker's home; detail refuses."""
        me, other = self.broker(), self.broker()
        theirs = self.home(other, **SECRET)
        by_list = await self.tap(me, self.list_detail(theirs))
        by_query = await self.tap(me, self.query_detail(theirs))
        self.assertEqual(by_query["texts"], by_list["texts"],
                         "qdetail answers differently from detail on another broker's home")

    async def test_no_field_of_the_other_home_reaches_the_reply(self):
        """Red on main: name, street, area and price of the other broker's home are shown."""
        me, other = self.broker(), self.broker()
        theirs = self.home(other, **SECRET)
        got = await self.tap(me, self.query_detail(theirs))
        shown = "\n".join(got["texts"])
        leaked = [bit for bit in SECRET_BITS if bit in shown]
        self.assertEqual(leaked, [], f"other broker's home shown: {shown!r}")

    async def test_no_button_carries_the_other_home_id(self):
        """Red on main: the reply carries a 'mark rented' button with the other home's id."""
        me, other = self.broker(), self.broker()
        theirs = self.home(other, **SECRET)
        got = await self.tap(me, self.query_detail(theirs))
        self.assertEqual([d for d in got["data"] if theirs in d], [])

    async def test_other_home_stays_hidden_in_every_state(self):
        """Red on main: whatever the status, the other broker's home is refused like detail."""
        me, other = self.broker(), self.broker()
        for status in ("draft", "pending_info", "negotiating", "deposited", "rented", "expired"):
            with self.subTest(status):
                theirs = self.home(other, status=status, **SECRET)
                by_list = await self.tap(me, self.list_detail(theirs))
                by_query = await self.tap(me, self.query_detail(theirs))
                self.assertEqual(by_query["texts"], by_list["texts"])


class TestOwnHome(OwnerCase):
    async def test_deleted_own_home_is_refused_like_the_list_detail(self):
        """Red on main: qdetail still shows a home the broker deleted; detail refuses
        (gate.usable_listing treats deleted as gone)."""
        me = self.broker()
        lid = self.home(me, status="deleted", **SECRET)
        by_list = await self.tap(me, self.list_detail(lid))
        by_query = await self.tap(me, self.query_detail(lid))
        self.assertEqual(by_query["texts"], by_list["texts"])

    async def test_guard_own_home_detail_still_shows_and_offers_the_mark(self):
        """Green on main: the broker's own home opens with its name and a button carrying its id."""
        me = self.broker()
        lid = self.home(me, **SECRET)
        refused = await self.tap(me, self.query_detail("tg:" + "0" * 32))
        got = await self.tap(me, self.query_detail(lid))
        self.assertNotEqual(got["texts"], refused["texts"], "own home was refused")
        self.assertTrue(any("Zephyr" in t for t in got["texts"]), got["texts"])
        self.assertTrue([d for d in got["data"] if lid in d], "no button carries the own home id")

    async def test_guard_own_home_mark_from_query_detail_still_works(self):
        """Green on main: from the own home's query detail, the button carrying the id marks it rented."""
        me = self.broker()
        lid = self.home(me, **SECRET)
        got = await self.tap(me, self.query_detail(lid))
        carrying = [d for d in got["data"] if lid in d]
        self.assertEqual(len(carrying), 1, carrying)
        await self.tap(me, carrying[0])
        self.assertEqual(db.get_listing(lid)["status"], "rented")
