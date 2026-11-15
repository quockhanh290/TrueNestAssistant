"""BF2 acceptance, round 0. Spec: spec.md next to this file; open owner questions: questions.md.

Run from the tree root (INTAKE2 must already be in that tree, the frame lives in tests/acceptance/intake2):
    LISTING_AI=0 python -m pytest <path>/test_bf2.py -q -p no:cacheprovider
Tree root = $BF_ROOT or the current directory. Every DB here is a temp file made by the frame.

Rules G10-G12: meaning, not sentences. test_guard_ stays green before and after the work.
Owner answers of 2/11 VN are in spec.md. Q1 to Q5 have tests here; Q6 keeps its guard only.

The frame reads .coord/fwdfix/sim/corpus.json from the tree root at import. A tree built without .coord
gets a copy from next to this file, so the import does not fail on a missing fixture.
"""
import _layout  # reorg: topic dirs on sys.path
import hashlib
import inspect
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(os.path.abspath(os.environ.get("BF_ROOT") or os.getcwd()))
_TMP = tempfile.mkdtemp(prefix="bf2_")
os.environ["BOT_DB_PATH"] = os.path.join(_TMP, "scratch.db")
os.environ.setdefault("LISTING_AI", "0")
for extra in (ROOT, ROOT / "tests", ROOT / "tests" / "acceptance" / "intake2"):
    sys.path.insert(0, str(extra))
_CORPUS = ROOT / ".coord" / "fwdfix" / "sim" / "corpus.json"
if not _CORPUS.exists():
    _CORPUS.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(Path(__file__).resolve().parents[2] / "fwdfix" / "sim" / "corpus.json", _CORPUS)

import pytest  # noqa: E402

from test_intake2_r3 import R3, config, db, feat_intake  # noqa: E402
from db import listing_rules, paste_drafts  # noqa: E402
from ai import listing_ai  # noqa: E402
from intake import parser as listing_parser  # noqa: E402
from core import schema  # noqa: E402
from webapp import api as web  # noqa: E402

PHOTO = ["https://example.com/a.jpg"]
WEB_BASE = {"district": "Sơn Trà", "building_name": "BF2TOA", "bedrooms": 2.0, "bathrooms": 1.0,
            "property_type": "apartment", "furnishing": "full", "available_from": "2026-11-01",
            "min_lease_months": 6, "deposit_months": 1, "pet_policy": "not_allowed",
            "primary_phone": "0905123456", "price_vnd": 9_400_000.0}
# Keys the bot writes that are not in MASTER_SCHEMA. Measured 1/11: parser.py:1386, 1410, 1490,
# db/listings.py:177 (set_listing_map); telegram_username and photo_count are on rows of broker_bot.db.
BOT_ONLY_KEYS = {"telegram_username": "linh_broker", "availability_note": "from 15/12", "photo_count": 2,
                 "map": {"lat": 16.06, "lng": 108.24}}
STRANGE = ("foo_bar", "zzz_unknown", "qqq")
SAME_DAY = "15/12"
PHRASES_DAY = ("đang thuê đến 15/12", "hết hợp đồng 15/12", "Đang thuê đến 15/12", "HẾT HỢP ĐỒNG 15/12",
               "dang thue den 15/12", "het hop dong 15/12")
PHRASE_MONTH = "khách đang thuê tới tháng 12"
NAMED = ("đang thuê đến 15/12", "hết hợp đồng 15/12", PHRASE_MONTH)
POST = "Cho thuê căn 2PN An Thượng 12tr/tháng, {} nhé, liên hệ 0905123456"
# sha of every _SALE_* pattern plus the source of _looks_like_sale, measured on the INTAKE2 tree 1/11 (v8).
FROZEN_SALE_RULE = "2f0534119952"


# Long texts the rule calls not_rental. Lengths and verdicts: test_guard_q45_texts_are_what_they_claim.
JUNK_PHONE = "Thu mua laptop cũ giá cao, gọi ngay 0905123460 để được báo giá tốt nhất nhé"
JUNK_PRICE = "Thu mua laptop cũ giá cao 5tr một chiếc, các bác nhắn em ngay hôm nay nhé"
JUNK_AT_40 = "Sửa máy tính tận nhà, liên hệ 0905123460"
JUNK_AT_39 = "Sửa máy tính tận nhà, gọi số 0905123460"
JUNK_NO_NUMBER = "Thu mua laptop cũ giá cao, thu mua điện thoại cũ, sửa máy tính tận nhà"
JUNK_120 = ("Vay tiền nhanh lãi thấp không cần thế chấp, giải ngân trong ngày, gọi ngay 0905123461 để được "
            "tư vấn miễn phí nhé các bá")
PHONE_FIX = "đổi sđt 0905999888"
NEW_POST_BUTTON = "menu:new"
PHONE_SHORT_JUNK = "Vay tiền nhanh lãi thấp 0905123461"


def in_december(iso):
    return isinstance(iso, str) and len(iso) == 10 and iso[4] == "-" and iso[5:7] == "12"


def strange_refused(call):
    try:
        call()
    except db.FieldError as exc:
        assert exc.reason == "unknown_field", vars(exc)
        return
    raise AssertionError("the DB layer accepted a field name it does not know")


class Frame(R3):
    async def waiting(self, uid=None):
        uid = uid or self.broker(phone="0905000001")
        return uid, await self.summary_waiting(uid)

    def web_new(self, uid, **over):
        return web.create_listing(uid, {"fields": {**WEB_BASE, "photo_add_urls": PHOTO, **over},
                                        "duplicate_action": "new"})

    def web_new_ok(self, uid, **over):
        try:
            return self.web_new(uid, **over)
        except db.FieldError as exc:
            raise AssertionError(f"web refused {over}: {exc}")

    def web_edit_ok(self, uid, lid, fields):
        try:
            return web.update_listing(uid, lid, fields)
        except db.FieldError as exc:
            raise AssertionError(f"web refused {fields}: {exc}")

    def web_row(self, uid):
        rows = [r for r in self.rows(uid) if r["parsed"].get("building_name") == "BF2TOA"]
        self.assertEqual(len(rows), 1, self.shape(uid))
        return rows[0]

    def snap(self, lid):
        row = db.get_listing(lid)
        return row["parsed"], row["raw_text"], row["status"]

    def strikes(self, uid):
        return db.count_recent_spam_events(uid, "spam_content", hours=1)

    def said_since(self, mark):
        return [(m.get("text") or "") for m in self.outbox[mark:]]

    def ask_date(self, uid, lid, *, summary):
        ud = self.ud(uid)
        if not summary:
            ud.pop("confirming")
        ud["awaiting"] = {"listing_id": lid, "field": "available_from", "remaining": [],
                          "optional_followup": True}


# ======================================================================================
# Task 1. The DB layer refuses a field name it does not know
# ======================================================================================
class TestT1_UnknownFields(Frame):

    def test_t1_create_strict_refuses_a_strange_key(self):
        uid = self.broker()
        before = len(self.rows(uid))
        for key in STRANGE:
            strange_refused(lambda: db.create_listing(uid, parsed={"price_vnd": 9_000_000, key: 1}))
        self.assertEqual(len(self.rows(uid)), before)

    def test_t1_update_strict_refuses_a_strange_key(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"price_vnd": 9_000_000})
        for key in STRANGE:
            strange_refused(lambda: db.update_listing(lid, parsed={"price_vnd": 8_000_000, key: 1}))
        self.assertEqual(db.get_listing(lid)["parsed"], {"price_vnd": 9_000_000})

    def test_t1_update_field_refuses_a_strange_key_and_stores_nothing(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"price_vnd": 9_000_000})
        for key in STRANGE:
            strange_refused(lambda: db.update_listing_field(lid, key, "x"))
        self.assertEqual(db.get_listing(lid)["parsed"], {"price_vnd": 9_000_000})

    def test_t1_lenient_create_leaves_a_strange_key_out_and_keeps_the_rest(self):
        uid = self.broker()
        lid, _ = db.create_listing(uid, parsed={"price_vnd": 9_000_000, "foo_bar": 1}, lenient=True)
        row = db.get_listing(lid)
        self.assertEqual(row["parsed"], {"price_vnd": 9_000_000})
        self.assertNotIn("foo_bar", row["missing_fields"], "a broker must never be asked for foo_bar")

    def test_t1_lenient_update_leaves_a_strange_key_out_and_keeps_the_rest(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"price_vnd": 9_000_000})
        db.update_listing(lid, parsed={"price_vnd": 8_000_000, "foo_bar": 1}, lenient=True)
        row = db.get_listing(lid)
        self.assertEqual(row["parsed"], {"price_vnd": 8_000_000})
        self.assertNotIn("foo_bar", row["missing_fields"])

    def test_t1_bot_single_field_gets_a_message_not_a_crash(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"price_vnd": 9_000_000})
        message = feat_intake._try_bot_field_update(lid, "foo_bar", "x")
        self.assertTrue(message, "the bot must say something back")
        self.assertNotIn("foo_bar", db.get_listing(lid)["parsed"])

    def test_t1_bot_equals_web_on_a_strange_key(self):
        """Web refuses today; the bot's DB path must give the same reason for the same key."""
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"price_vnd": 9_000_000})
        for key in STRANGE:
            with pytest.raises(db.FieldError) as on_web:
                self.web_new(uid, **{key: "x"})
            self.assertEqual(on_web.value.reason, "unknown_field")
            strange_refused(lambda: db.update_listing_field(lid, key, "x"))

    def test_guard_t1_every_form_field_stays_accepted_by_the_db(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={})
        names = set(schema.MASTER_SCHEMA) | set(schema.FIELD_ALIASES) | set(listing_rules.EDITABLE_LISTING_FIELDS)
        self.assertGreater(len(names), 35)
        for name in sorted(names):
            try:
                db.update_listing_field(lid, name, None)
            except db.FieldError as exc:
                self.assertNotEqual(exc.reason, "unknown_field", name)

    def test_guard_t1_keys_only_the_bot_writes_stay_accepted(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed=dict(BOT_ONLY_KEYS))
        self.assertEqual({k: db.get_listing(lid)["parsed"].get(k) for k in BOT_ONLY_KEYS}, BOT_ONLY_KEYS)
        for key, value in BOT_ONLY_KEYS.items():
            db.update_listing_field(lid, key, value)
        db.update_listing(lid, parsed=dict(BOT_ONLY_KEYS))

    def test_guard_t1_parser_output_never_loses_a_key_on_the_bot_path(self):
        text = ("Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, trống từ 15/12, cọc 1 tháng, hợp đồng dài hạn, "
                "nuôi thú cưng được, điện 3k5/số, nước 100k/người, nhận khách nước ngoài, tele @linh_broker, 0905123456")
        uid = self.broker()
        fields = listing_parser.parse_listing(text, photo_count=2)["fields"]
        self.assertIn("telegram_username", fields)
        self.assertIn("availability_note", fields)
        self.assertIn("photo_count", fields)
        lid, dropped = db.create_listing(uid, parsed=fields, lenient=True)
        self.assertEqual(dropped, [])
        self.assertEqual(set(db.get_listing(lid)["parsed"]) >= set(fields), True)

    def test_guard_t1_web_edit_of_a_bot_row_with_a_map_keeps_working(self):
        """The web's area edit saves the whole stored dict back: a new check must not trip on bot keys."""
        uid = self.broker(phone="0905000001")
        lid = db.create_listing(uid, status="submitted", parsed={**WEB_BASE, **BOT_ONLY_KEYS,
                                                                 "guessed_fields": ["ward"]},
                                photo_file_ids=["p1"])
        # LOCFORM: a ward must belong to the row's district (Sơn Trà); Mỹ An is Ngũ Hành Sơn.
        web.update_listing(uid, lid, {"ward": "Mân Thái"})
        parsed = db.get_listing(lid)["parsed"]
        self.assertEqual({k: parsed.get(k) for k in BOT_ONLY_KEYS}, BOT_ONLY_KEYS)

    def test_guard_t1_special_fields_of_update_field_stay(self):
        uid = self.broker()
        lid = db.create_listing(uid, parsed={"district": "Hải Châu"})
        db.update_listing_field(lid, "location", {"district": "Sơn Trà"})
        db.update_listing_field(lid, "description", "mô tả")
        db.update_listing_field(lid, "private_note", "ghi chú")
        row = db.get_listing(lid)
        self.assertEqual((row["parsed"]["district"], row["parsed"]["description"], row["private_note"]),
                         ("Sơn Trà", "mô tả", "ghi chú"))


# ======================================================================================
# Task 2. "occupied until" phrases become the free-from date, same on bot and web
# ======================================================================================
class TestT2_OccupiedUntil(Frame):

    def expected(self):
        return listing_rules.normalize_available_from(SAME_DAY)

    def test_t2_full_post_gives_the_date(self):
        for phrase in PHRASES_DAY:
            got = listing_parser.parse_listing(POST.format(phrase))["fields"].get("available_from")
            self.assertEqual(got, self.expected(), phrase)

    def test_t2_full_post_with_a_month_gives_that_month(self):
        got = listing_parser.parse_listing(POST.format(PHRASE_MONTH))["fields"].get("available_from")
        self.assertTrue(in_december(got), got)

    def test_t2_date_answer_function_reads_the_phrases(self):
        for phrase in PHRASES_DAY:
            self.assertEqual(listing_rules.normalize_available_from(phrase), self.expected(), phrase)
        self.assertTrue(in_december(listing_rules.normalize_available_from(PHRASE_MONTH)))

    def test_t2_year_follows_the_same_rule_as_a_bare_date(self):
        import datetime as dt
        for today in (dt.date(2026, 11, 1), dt.date(2026, 12, 20), dt.date(2027, 1, 5), dt.date(2027, 8, 1)):
            bare = listing_rules.normalize_available_from(SAME_DAY, today=today)
            for phrase in PHRASES_DAY:
                self.assertEqual(listing_rules.normalize_available_from(phrase, today=today), bare,
                                 (phrase, today))

    async def test_t2_answer_to_the_date_question_is_a_date_not_a_client(self):
        for summary in (False, True):
            for phrase in NAMED:
                uid, lid = await self.waiting()
                self.ask_date(uid, lid, summary=summary)
                mark = len(self.outbox)
                await self.hand_text(uid, phrase)
                got = db.get_listing(lid)["parsed"].get("available_from")
                self.assertTrue(in_december(got), (phrase, summary, got))
                self.assertFalse([d for d in self.data_since(mark)
                                  if d.startswith(("clients:frompost", "paste:fix"))], (phrase, summary))

    async def test_t2_sent_while_the_summary_waits_it_corrects_the_listing(self):
        for phrase in NAMED:
            uid, lid = await self.waiting()
            mark = len(self.outbox)
            await self.hand_text(uid, phrase)
            got = db.get_listing(lid)["parsed"].get("available_from")
            self.assertTrue(in_december(got), (phrase, got))
            self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
            self.assertFalse([d for d in self.data_since(mark) if d.startswith("clients:frompost")], phrase)

    async def test_t2_edit_field_on_the_bot_reads_them(self):
        for phrase in NAMED:
            uid, lid = await self.waiting()
            self.ud(uid).pop("confirming")
            self.ud(uid)["editing"] = {"listing_id": lid, "field": "available_from", "page": 0, "filt": "all"}
            await self.hand_text(uid, phrase)
            got = db.get_listing(lid)["parsed"].get("available_from")
            self.assertTrue(in_december(got), (phrase, got))

    def test_t2_web_create_equals_the_bot(self):
        for phrase in NAMED:
            uid = self.broker(phone="0905000001")
            self.web_new_ok(uid, available_from=phrase)
            bot = listing_parser.parse_listing(POST.format(phrase))["fields"].get("available_from")
            self.assertEqual(self.web_row(uid)["parsed"].get("available_from"), bot, phrase)
            self.assertTrue(in_december(bot), phrase)

    def test_t2_web_edit_equals_the_bot(self):
        for phrase in NAMED:
            uid = self.broker(phone="0905000001")
            self.web_new(uid)
            lid = self.web_row(uid)["id"]
            self.web_edit_ok(uid, lid, {"available_from": phrase})
            self.assertEqual(db.get_listing(lid)["parsed"].get("available_from"),
                             listing_rules.normalize_available_from(phrase), phrase)
            self.assertTrue(in_december(db.get_listing(lid)["parsed"].get("available_from")), phrase)

    def test_q1_month_phrase_means_the_first_of_that_month(self):
        import datetime as dt
        for today in (dt.date(2026, 11, 1), dt.date(2026, 12, 20), dt.date(2027, 1, 5)):
            first = listing_rules.normalize_available_from("1/12", today=today)
            for phrase in (PHRASE_MONTH, "khach dang thue toi thang 12", "trống từ tháng 12", "trong tu thang 12"):
                self.assertEqual(listing_rules.normalize_available_from(phrase, today=today), first, (phrase, today))

    def test_q1_month_phrase_in_a_full_post_is_the_same_day(self):
        first = listing_rules.normalize_available_from("1/12")
        for phrase in (PHRASE_MONTH, "trống từ tháng 12"):
            got = listing_parser.parse_listing(POST.format(phrase))["fields"].get("available_from")
            self.assertEqual(got, first, phrase)

    def test_q1_date_said_before_the_phrase_is_read_the_same(self):
        for phrase, bare in (("Ngày 15/12 hết hợp đồng cũ", "15/12"), ("15/12 hết hợp đồng", "15/12"),
                             ("ngay 15/12 het hop dong", "15/12"), ("Ngày 19/10 hết hợp đồng cũ", "19/10")):
            want = listing_rules.normalize_available_from(bare)
            self.assertEqual(listing_rules.normalize_available_from(phrase), want, phrase)
            got = listing_parser.parse_listing(POST.format(phrase))["fields"].get("available_from")
            self.assertEqual(got, want, phrase)

    def test_q1_web_reads_the_month_and_the_date_first_shape_like_the_bot(self):
        for phrase in ("trống từ tháng 12", "Ngày 15/12 hết hợp đồng cũ"):
            uid = self.broker(phone="0905000001")
            self.web_new_ok(uid, available_from=phrase)
            self.assertEqual(self.web_row(uid)["parsed"].get("available_from"),
                             listing_parser.parse_listing(POST.format(phrase))["fields"].get("available_from"), phrase)

    def test_guard_t2_words_without_a_date_give_no_date(self):
        for text in ("Cho thuê căn 2PN An Thượng 12tr/tháng, hiện đang thuê, liên hệ 0905123456",
                     "Cho thuê căn 2PN An Thượng 12tr/tháng, hợp đồng 12 tháng, liên hệ 0905123456"):
            self.assertIsNone(listing_parser.parse_listing(text)["fields"].get("available_from"), text)

    def test_guard_t2_old_answers_read_as_before(self):
        today = self.expected
        self.assertEqual(listing_parser.parse_listing(POST.format("trống từ 15/12"))["fields"].get("available_from"),
                         today())
        self.assertEqual(listing_rules.normalize_available_from("not a date"), "not a date")

    def test_guard_t2_verdicts_do_not_move(self):
        sale = "Bán nhà 3 tầng Hải Châu 5 tỷ, đang thuê đến 15/12, sổ hồng. LH 0905111222"
        renter = "Em đang thuê trọ, cần tìm căn 2PN Sơn Trà 10tr, dọn vào đầu tháng 12 ạ. LH 0905111223"
        self.assertEqual(listing_parser.intake_verdict(sale)[0], "not_rental")
        self.assertEqual(listing_parser.intake_verdict(renter)[0], "renter_request")


# ======================================================================================
# Task 3. Full listing and the "current listing" button. Only the honest reply; the rest waits for Q2
# ======================================================================================
class TestT3_NoRoomForPhotos(Frame):

    async def tap_current(self, uid, lid, have, held):
        db.update_listing(lid, photo_file_ids=[f"f{i}" for i in range(have)])
        hold = db.hold_photos_for_choice(uid, [f"x{i}" for i in range(held)])
        mark = len(self.outbox)
        await self.cb(uid, f"paste:cur:{lid}:{hold}")
        self.hold, self.tap_mark = hold, mark
        return " ".join((m.get("text") or "") for m in self.outbox[mark:]).lower()

    def held_elsewhere(self, uid, lid):
        """Held photos now on any row other than the waiting listing."""
        rows = [*self.kept(uid), *[r for r in self.rows(uid) if r["id"] != lid]]
        return sorted(p for r in rows for p in (r.get("photo_file_ids") or []) if str(p).startswith("x"))

    async def test_q2_full_listing_keeps_the_photos_and_asks_again_without_the_current_button(self):
        for held in (1, 3):
            uid, lid = await self.waiting()
            await self.tap_current(uid, lid, 20, held)
            datas = self.data_since(self.tap_mark)
            self.assertFalse([d for d in datas if d.startswith("paste:cur")], datas)
            new = [d for d in datas if d.startswith("paste:new")]
            self.assertTrue(new, datas)
            await self.cb(uid, new[-1])
            self.assertEqual(self.held_elsewhere(uid, lid), [f"x{i}" for i in range(held)], self.shape(uid))

    async def test_q2_the_question_still_offers_a_kept_post(self):
        uid, lid = await self.waiting()
        self.clock.advance(1)
        await self.hand_text(uid, "Cho thuê căn 3PN Hải Châu 15tr/tháng, full nội thất, liên hệ 0905123499")
        self.clock.advance(1)
        self.assertTrue(self.kept(uid), self.shape(uid))
        await self.tap_current(uid, lid, 20, 2)
        datas = self.data_since(self.tap_mark)
        picks = [d for d in datas if d.startswith("paste:pick")]
        self.assertTrue(picks, datas)
        self.assertFalse([d for d in datas if d.startswith("paste:cur")], datas)
        await self.cb(uid, picks[-1])
        self.assertEqual(self.held_elsewhere(uid, lid), ["x0", "x1"], self.shape(uid))
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), 20)

    async def test_q2_room_for_some_adds_those_and_the_rest_can_still_go_elsewhere(self):
        uid, lid = await self.waiting()
        await self.tap_current(uid, lid, 18, 5)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"][18:], ["x0", "x1"])
        datas = self.data_since(self.tap_mark)
        self.assertFalse([d for d in datas if d.startswith("paste:cur")], datas)
        new = [d for d in datas if d.startswith("paste:new")]
        self.assertTrue(new, datas)
        await self.cb(uid, new[-1])
        self.assertEqual(self.held_elsewhere(uid, lid), ["x2", "x3", "x4"], self.shape(uid))

    async def test_q2_a_second_tap_of_the_old_button_loses_nothing(self):
        uid, lid = await self.waiting()
        await self.tap_current(uid, lid, 20, 2)
        mark = len(self.outbox)
        await self.cb(uid, f"paste:cur:{lid}:{self.hold}")
        self.assertTrue(self.outbox[mark:], "the broker heard nothing")
        new = [d for d in self.data_since(self.tap_mark) if d.startswith("paste:new")]
        await self.cb(uid, new[-1])
        self.assertEqual(self.held_elsewhere(uid, lid), ["x0", "x1"], self.shape(uid))

    async def test_guard_q2_room_for_all_leaves_nothing_held(self):
        uid, lid = await self.waiting()
        await self.tap_current(uid, lid, 3, 2)
        self.assertIsNone(paste_drafts.take_held_photos(uid, self.hold))
        self.assertFalse([d for d in self.data_since(self.tap_mark) if d.startswith("paste:new")])

    async def test_t3_no_room_never_reports_a_success(self):
        for held in (1, 3):
            uid, lid = await self.waiting()
            said = await self.tap_current(uid, lid, 20, held)
            self.assertIn("20", said, "the broker must learn the listing is full")
            self.assertNotIn("đã thêm 0", said)
            self.assertNotIn("✓", said)
            self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), 20)

    async def test_guard_t3_room_for_some_adds_those_and_says_so(self):
        uid, lid = await self.waiting()
        said = await self.tap_current(uid, lid, 18, 5)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), 20)
        self.assertIn("đã thêm 2", said)
        self.assertIn("20", said)

    async def test_guard_t3_room_for_all_adds_all(self):
        uid, lid = await self.waiting()
        said = await self.tap_current(uid, lid, 3, 2)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), 5)
        self.assertIn("đã thêm 2", said)


# ======================================================================================
# Task 4. Config table only; the 300 listing gate waits for Q3
# ======================================================================================
class TestT4_Tiers(Frame):

    def test_t4_hourly_table_has_only_the_two_plans(self):
        self.assertEqual(set(config.RATE_LIMITS_PER_HOUR), {"free", "premium"})

    def over_cap(self, uid, n):
        """Clones one stored row. Only ever on the temp DB of this frame."""
        path = str(config.DB_PATH)
        self.assertTrue(_TMP in path or "tmp" in path.lower() or "temp" in path.lower(), path)
        lid = db.create_listing(uid, status="submitted", parsed=dict(WEB_BASE), photo_file_ids=["p1"])
        with closing(sqlite3.connect(path)) as conn:
            conn.row_factory = sqlite3.Row
            base = dict(conn.execute("SELECT * FROM tg_listings WHERE id = ?", (lid,)).fetchone())
            cols = list(base)
            sql = f"INSERT INTO tg_listings ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})"
            conn.executemany(sql, [[{**base, "id": f"{lid}-{k}"}[c] for c in cols] for k in range(n - 1)])
            conn.commit()
        self.assertEqual(db.active_listing_count(uid), n)

    def test_q3_tier_table_has_only_the_two_plans(self):
        self.assertEqual(set(db.brokers.TIER_ORDER), {"free", "premium"})

    def test_q3_cap_stays_at_300_for_free_and_premium(self):
        for tier in ("free", "premium"):
            uid = self.broker()
            db.set_tier(uid, tier)
            self.over_cap(uid, 300)
            self.assertIsNone(listing_rules.listing_cap_refusal(uid))
            db.create_listing(uid, status="submitted", parsed=dict(WEB_BASE), photo_file_ids=["p2"])
            refusal = listing_rules.listing_cap_refusal(uid)
            self.assertTrue(refusal, tier)
            text = refusal["text_vi"].lower()
            self.assertIn("admin", text)
            self.assertNotIn("nâng cấp", text)
            self.assertNotIn("premium", text)

    async def test_q3_bot_save_over_the_cap_names_admin_and_offers_no_plans(self):
        uid, lid = await self.waiting()
        row = db.get_listing(lid)
        db.update_listing(lid, parsed={**row["parsed"], **WEB_BASE})
        self.over_cap(uid, 301)
        mark = len(self.outbox)
        await self.hand_text(uid, "đúng rồi")
        said = " ".join(self.said_since(mark)).lower()
        self.assertIn("admin", said)
        self.assertNotEqual(db.get_listing(lid)["status"], "submitted")
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("premium:")], said)

    async def test_q3_bot_new_post_button_over_the_cap_names_admin_and_offers_no_plans(self):
        uid = self.broker(phone="0905000001")
        self.over_cap(uid, 301)
        mark = len(self.outbox)
        await self.cb(uid, NEW_POST_BUTTON)
        said = " ".join(self.said_since(mark)).lower()
        self.assertIn("admin", said)
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("premium:")], said)

    def test_q3_web_refuses_with_the_same_words_as_the_bot_rule(self):
        uid = self.broker(phone="0905000001")
        self.over_cap(uid, 301)
        before = db.active_listing_count(uid)
        body, status = self.web_new(uid)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], listing_rules.listing_cap_refusal(uid)["kind"])
        self.assertEqual(body["error_vi"], listing_rules.listing_cap_refusal(uid)["text_vi"])
        self.assertEqual(db.active_listing_count(uid), before)

    def test_q3_the_word_enterprise_is_gone_from_product_code_and_living_docs(self):
        files = [p for p in _layout.root_py(ROOT, "*.py") if not p.name.startswith(("test_", "_"))]
        for folder in ("db", "webapp"):
            files += list((ROOT / folder).rglob("*.py"))
        files += [p for p in (ROOT / "webapp" / "static" / "v2").rglob("*.js") if "vendor" not in p.parts]
        files += [ROOT / "docs" / "flows" / "flows-2026-10-18.md", ROOT / "docs" / "design" / "api-writes-2026-10-17.md"]
        self.assertGreater(len(files), 30)
        hits = [str(p.relative_to(ROOT)) for p in files
                if re.search("enterprise|doanh nghiệp", p.read_text(encoding="utf-8"), re.I)]
        self.assertEqual(hits, [])

    def test_guard_t4_the_two_plans_keep_their_numbers(self):
        self.assertEqual((config.RATE_LIMITS_PER_HOUR["free"], config.RATE_LIMITS_PER_HOUR["premium"]), (10, 30))


# ======================================================================================
# Task 5. Owner answer Q4: replaces the 1/11 rule for this one cell
# ======================================================================================
class TestT5_Highlights(Frame):

    async def hl(self, text):
        uid, lid = await self.waiting()
        self.ud(uid)["confirming"]["awaiting_highlights"] = True
        self.before = self.snap(lid)
        self.hl_mark = len(self.outbox)
        await self.hand_text(uid, text)
        return uid, lid, self.data_since(self.hl_mark)

    def phone_of(self, lid):
        return db.get_listing(lid)["parsed"].get("primary_phone")

    async def test_q4_long_junk_with_a_phone_or_price_waits_behind_the_button(self):
        for text in (JUNK_PHONE, JUNK_PRICE, JUNK_AT_40):
            uid, lid, datas = await self.hl(text)
            self.assertEqual(self.snap(lid), self.before, text)
            self.assertTrue([d for d in datas if d.startswith("paste:fix")], (text, datas))
            self.assertEqual(self.strikes(uid), 0, text)
            self.assertEqual(len(self.rows(uid)), 1, text)
            self.assertTrue(self.ud(uid)["confirming"].get("awaiting_highlights"), text)

    async def test_q4_button_applies_it_and_names_both_numbers(self):
        uid, lid, datas = await self.hl(JUNK_PHONE)
        old = self.before[0]["primary_phone"]
        mark = len(self.outbox)
        await self.cb(uid, [d for d in datas if d.startswith("paste:fix")][-1])
        self.assertEqual(self.phone_of(lid), "0905123460")
        self.assertTrue([m for m in self.said_since(mark) if old in m and "0905123460" in m], self.said_since(mark))

    async def test_q4_every_phone_change_at_this_step_names_both_numbers(self):
        for text, new in ((PHONE_FIX, "0905999888"), (PHONE_SHORT_JUNK, "0905123461")):
            uid, lid, _ = await self.hl(text)
            old = self.before[0]["primary_phone"]
            self.assertNotEqual(old, new)
            self.assertEqual(self.phone_of(lid), new, text)
            self.assertTrue([m for m in self.said_since(self.hl_mark) if old in m and new in m],
                            (text, self.said_since(self.hl_mark)))

    async def test_q4_a_phone_changed_by_a_caption_at_this_step_names_both_numbers(self):
        uid, lid = await self.waiting()
        self.ud(uid)["confirming"]["awaiting_highlights"] = True
        old = self.phone_of(lid)
        mark = len(self.outbox)
        await self.photo(uid, "cap1", caption=PHONE_FIX)
        await self.drain()
        self.assertEqual(self.phone_of(lid), "0905999888")
        self.assertTrue([m for m in self.said_since(mark) if old in m and "0905999888" in m], self.said_since(mark))

    async def test_q4_same_phone_again_claims_no_change(self):
        uid, lid = await self.waiting()
        self.ud(uid)["confirming"]["awaiting_highlights"] = True
        old = self.phone_of(lid)
        mark = len(self.outbox)
        await self.hand_text(uid, "gần biển")
        plain = " ".join(self.said_since(mark)).count(old)
        mark = len(self.outbox)
        await self.hand_text(uid, f"sđt {old}")
        self.assertLessEqual(" ".join(self.said_since(mark)).count(old), plain)

    def test_guard_q45_texts_are_what_they_claim(self):
        self.assertEqual((len(JUNK_AT_40), len(JUNK_AT_39), len(JUNK_120)), (40, 39, 120))
        for text in (JUNK_PHONE, JUNK_PRICE, JUNK_AT_40, JUNK_AT_39, JUNK_NO_NUMBER, JUNK_120):
            self.assertEqual(listing_parser.intake_verdict(text)[0], "not_rental", text)
        fields = listing_parser.parse_listing(JUNK_NO_NUMBER)["fields"]
        self.assertFalse(fields.get("primary_phone") or fields.get("price_vnd"))

    async def test_guard_q4_under_40_stays_a_correction(self):
        uid, lid, datas = await self.hl(JUNK_AT_39)
        self.assertEqual(self.phone_of(lid), "0905123460")
        self.assertFalse([d for d in datas if d.startswith("paste:fix")])

    async def test_guard_q4_long_text_with_no_phone_or_price_gets_no_button(self):
        _, _, datas = await self.hl(JUNK_NO_NUMBER)
        self.assertFalse([d for d in datas if d.startswith("paste:fix")])

    async def test_guard_t5_real_selling_points_stay_selling_points(self):
        for text, want in (("Căn góc thoáng mát, gần chợ và trường học, nội thất mới tinh", "trường học"),
                           ("gần biển, có hồ bơi", "hồ bơi")):
            uid, lid, datas = await self.hl(text)
            parsed = db.get_listing(lid)["parsed"]
            got = parsed.get("highlights") or []
            # 15/11 (PARSEB): a pool is an amenity (code pool), not a selling-point label.
            if want == "hồ bơi":
                self.assertIn("pool", parsed.get("amenities") or [], parsed)
            else:
                self.assertTrue(any(want in h for h in got), got)
            self.assertFalse([d for d in datas if d.startswith("paste:fix")], text)
            self.assertEqual(len(self.rows(uid)), 1)

    async def test_guard_t5_a_short_phone_correction_still_corrects(self):
        _, lid, _ = await self.hl("đổi sđt 0905999888")
        self.assertEqual(db.get_listing(lid)["parsed"].get("primary_phone"), "0905999888")

    async def test_guard_t5_done_word_still_closes_the_stage(self):
        uid, _, _ = await self.hl("ok")
        self.assertFalse(self.ud(uid)["confirming"].get("awaiting_highlights"))


# ======================================================================================
# Task 6. Owner answer Q5: both limits stay; a long text that is not a rental waits behind the
# button while a listing waits. Q6 keeps v8, guard only
# ======================================================================================
class TestT6_Frozen(Frame):

    async def long_junk(self, stage):
        uid, lid = await self.waiting()
        if stage == "area":
            self.ud(uid)["confirming"]["awaiting_area"] = True
        elif stage == "highlights":
            self.ud(uid)["confirming"]["awaiting_highlights"] = True
        elif stage == "field":
            self.ask_date(uid, lid, summary=True)
        before = self.snap(lid)
        mark = len(self.outbox)
        await self.hand_text(uid, JUNK_120)
        self.assertEqual(self.snap(lid), before, stage)
        return uid, self.data_since(mark)

    async def test_q5_long_not_rental_waits_behind_the_button_with_no_strike(self):
        for stage in ("summary", "area", "highlights", "field"):
            uid, datas = await self.long_junk(stage)
            self.assertTrue([d for d in datas if d.startswith("paste:fix")], (stage, datas))
            self.assertEqual(self.strikes(uid), 0, stage)
            self.assertEqual(len(self.rows(uid)), 1, stage)

    async def test_q5_the_button_answers(self):
        uid, datas = await self.long_junk("summary")
        mark = len(self.outbox)
        await self.cb(uid, [d for d in datas if d.startswith("paste:fix")][-1])
        self.assertTrue(self.outbox[mark:])
        self.assertEqual(self.strikes(uid), 0)

    async def test_guard_q5_nothing_waiting_still_refuses_with_a_strike(self):
        uid = self.broker(phone="0905000001")
        mark = len(self.outbox)
        await self.hand_text(uid, JUNK_120)
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("paste:fix")])
        self.assertEqual(self.strikes(uid), 1)

    async def test_guard_q5_a_question_with_no_summary_still_refuses_with_a_strike(self):
        uid, lid = await self.waiting()
        self.ask_date(uid, lid, summary=False)
        await self.hand_text(uid, JUNK_120)
        self.assertEqual(self.strikes(uid), 1)

    def test_guard_t6_frozen_sale_rule_is_unchanged(self):
        names = sorted(n for n in dir(listing_parser)
                       if n.startswith("_SALE_") and hasattr(getattr(listing_parser, n), "pattern"))
        self.assertGreaterEqual(len(names), 15)
        body = "\n".join(f"{n}={getattr(listing_parser, n).pattern}" for n in names)
        body += inspect.getsource(listing_parser._looks_like_sale)
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest()[:12], FROZEN_SALE_RULE)

    def test_guard_t6_length_limits_are_unchanged(self):
        post = "Cho thuê 2PN 12tr An Thượng, 0905123456"
        self.assertEqual(len(post), 39)
        self.assertFalse(listing_rules.post_is_full_post(post))
        self.assertTrue(listing_rules.post_is_full_post(post[:-10] + " " + post[-10:]))
        self.assertFalse(listing_rules.post_is_full_post("x" * 119))
        self.assertTrue(listing_rules.post_is_full_post("x" * 120))


# ======================================================================================
# Corpus post 5: a bold mark inside the number lost the first digit. Rule bug, not AI
# ======================================================================================
class TestPriceBold(Frame):

    def corpus_5(self):
        import json
        return next(p for p in json.loads(_CORPUS.read_text(encoding="utf-8")) if p["n"] == 5)["text"]

    def test_price_corpus_post_5_reads_15_million_on_both_doors(self):
        text = self.corpus_5()
        self.assertEqual(listing_parser.parse_listing(text)["fields"].get("price_vnd"), 15_000_000)
        self.assertEqual(listing_ai.read_listing(text)["fields"].get("price_vnd"), 15_000_000)

    def test_price_bold_mark_inside_a_number_keeps_every_digit(self):
        for text, want in (("1**5,000,000 VND/month**", 15_000_000), ("1**5.000.000đ", 15_000_000),
                           ("1**2tr", 12_000_000), ("12**tr", 12_000_000), ("💰 1**5 triệu**", 15_000_000),
                           ("giá 1**2**tr5", 12_500_000), ("8**,500,000 VND/month", 8_500_000),
                           ("8,**500,000 VND/month", 8_500_000)):
            self.assertEqual(listing_parser.parse_price(text)[0], want, text)

    def test_guard_price_prices_with_no_mark_inside_do_not_move(self):
        # The $ line is a real post shape: dropping every mark made it read 7.852.000 instead of 8M.
        for text, want in (("**15,000,000 VND/month**", 15_000_000), ("5,000,000 VND", 5_000_000),
                           ("Cho thuê nhà 5*20m giá 12tr", 12_000_000),
                           ("💸 **Price:** **$302** | **23,200 ₽** *(8M VND)*", 8_000_000)):
            self.assertEqual(listing_parser.parse_price(text)[0], want, text)

    def test_guard_price_verdict_of_post_5_is_unchanged(self):
        self.assertEqual(listing_parser.intake_verdict(self.corpus_5())[0], "listing")


def test_guard_no_real_db_in_use():
    assert str(config.DB_PATH).startswith(_TMP) or "linh_flowtest" in str(config.DB_PATH) \
        or "tmp" in str(config.DB_PATH).lower() or "temp" in str(config.DB_PATH).lower(), config.DB_PATH
