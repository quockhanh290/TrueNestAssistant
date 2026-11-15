"""PARSEC (việc C kế hoạch parser): bài kiểm chấp nhận, Opus viết 15/11/2026.

Đặc tả: .coord/parser-amen-hl/SPEC-C.md. Người code không sửa tệp này hay fixture của nó.
Mọi tin là tin thật: RID đọc từ scripts/e2e/fixtures/rid_texts.json, tin kho rộng ở
tests/fixtures/parsec_real_posts.json (SĐT đã che, ngoài bộ giữ riêng holdout).
Kiểm ý, không kiểm nguyên câu: chỉ dò từ khoá của ý; cụm cố định duy nhất là "nhiều giá".
Chạy CHỈ bằng pytest:  python -m pytest tests/test_parsec_acceptance.py -q
"""
import json
import os
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_INTAKE2 = _ROOT / "tests" / "acceptance" / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))
os.environ["LISTING_AI"] = "0"

from test_intake2 import IntakeCase, feat_intake  # noqa: E402,F401  (harness bot thật + DB tạm)
from db import listing_rules  # noqa: E402
from intake import parser as listing_parser  # noqa: E402

_RID = {str(x["rid"]): x for x in json.loads(
    (_ROOT / "scripts" / "e2e" / "fixtures" / "rid_texts.json").read_text(encoding="utf-8"))["items"]}
_FIX = json.loads((_ROOT / "tests" / "fixtures" / "parsec_real_posts.json").read_text(encoding="utf-8"))
_POOL = _FIX["items"]


def post(pid):
    return (_RID.get(pid) or _POOL[pid])["text"]


# --- Bảng ca thật (đo 15/11, đọc tay từng tin) ----------------------------------------------
MILIONS_SEVERAL = {
    "grp:28691872540466281": (8.0, 9.0),      # "Rent: 8 Million VND - view back / 9 Milion view front"
    "DaNangRentAFlat:14321784441703885": (15.0, 18.0),  # "15 million VND/month" + "2 bedroom : 18milions"
}
MILIONS_DEPOSIT = "DaNangRentAFlat:143831"     # "11 million VND/month" + "deposit 6 milions"

KIND_CASES = {
    "nhieu_can": [
        "grp:28675172285469640",   # RID en: 4th floor 16M / Mezzanine 14M
        "grp:28662741170046085",   # RID en: P202 13M ... P602 16M
        "grp:28621209010865968",   # RID en: 4th Floor 18.5M / 5th Floor 20M
        "grp:28733016873018514",   # RID vi: Căn P301 (1PN) 12tr / Căn P501 13,5tr
        "grp:28688830530770482",   # kho vi: Căn mặt tiền 15tr / Căn phía sau 14tr
        "grp:28665004656486403",   # kho en: Unit 01 14M / Unit 02 12M
    ],
    "ky_han": [
        "grp:28625159533804249",   # RID en: 1-6 months 30M / over 6 months 28M
        "grp:28705023935817808",   # RID en: standard 14M / 6 months or longer 13.5M
        "grp:28677953461858189",   # kho en: Short-term 17M / 1-Year lease 16M
        "grp:28638764959110373",   # kho vi: Hợp đồng ngắn hạn 6,8tr / Hợp đồng 1 năm 6,5tr
        "grp:28745266488460219",   # kho vi: Hợp đồng 1 năm 35tr / Hợp đồng 6 tháng 40tr
    ],
    "quoc_tich": [
        "grp:28617606124559590",   # RID en: 20M / For expatriates 25M
        "grp:28734512422868959",   # RID en: Vietnamese/Western 70M / Chinese tenants 80M
        "grp:28627924656861070",   # RID vi: Giá 20 triệu / Nhận nước ngoài 22 triệu
        "grp:28532824369704433",   # kho vi: Giá thuê 8.000.000 / Người nước ngoài 10.000.000
    ],
    "gia_dem": [
        "grp:28664369106549958",   # RID en: 6,000,000 VND/night, weekend 6,500,000
        "grp:28617457941241075",   # kho en: Long-term 120M/month + Daily 5.5M/night
    ],
    "khong_ro": [
        "grp:28684560321197503",   # kho en: tiêu đề 30 million, dòng giá 28,000,000, không nói vì sao
    ],
}
KIND_IDEA = {  # ý phải có trong câu cảnh báo của từng loại (chữ thường)
    "nhieu_can": (("nhiều căn", "từng căn"),),
    "ky_han": (("kỳ hạn",),),
    "quoc_tich": (("quốc tịch", "nước ngoài"),),
    "gia_dem": (("đêm", "theo ngày"),),
    "khong_ro": (("kỳ hạn",), ("loại căn",), ("quốc tịch",)),
}
KIND_NOT = {"ky_han": ("quốc tịch",), "quoc_tich": ("kỳ hạn",)}

PRICE_TABLE = [
    "grp:28730009799985888", "grp:28767864496200418",   # RID: "List of available apartments ..."
    "grp:28657616580558544", "grp:28621451820841687",   # RID: "Studio <10M | 1BR 8–20M | 2BR 10–20M"
    "grp:28695184546801747", "grp:28657280117258857",   # kho: cùng hai khuôn, bản đăng khác
]
MOTORBIKE = {  # dòng "Motorbikes available for rent" rồi "Price: Only 1,000,000 – 1,500,000 VND/month"
    "grp:28704565632530305": 6_000_000.0,    # RID, "Rent: 6 million VND"
    "grp:28703973882589480": 6_500_000.0,    # kho, "Rent: 6,5 million VND"
    "grp:28717122351274633": 10_000_000.0,   # kho, khuôn "Motorbike for rent ... Price only"
}


def has_idea(text, idea):
    low = (text or "").lower()
    return all(any(word in low for word in group) for group in idea)


# ============================================================================================
# C1. rent_amounts đọc "milion/milions/millions"
# ============================================================================================
class TestC1_MillionSpellings(unittest.TestCase):

    def test_c1_milions_spellings_are_read_as_rents(self):
        for pid, want in MILIONS_SEVERAL.items():
            with self.subTest(post=pid):
                amounts = listing_rules.rent_amounts(post(pid))
                for value in want:
                    self.assertIn(value, amounts)

    def test_c1_two_rents_written_with_milions_now_warn(self):
        for pid in MILIONS_SEVERAL:
            with self.subTest(post=pid):
                self.assertTrue(listing_rules.has_several_prices(post(pid)))
                self.assertIn("nhiều giá", listing_rules.several_prices_notice(post(pid)).lower())

    def test_guard_c1_deposit_in_milions_is_not_a_rent(self):
        self.assertEqual(listing_rules.rent_amounts(post(MILIONS_DEPOSIT)), [11.0])
        self.assertEqual(listing_rules.several_prices_notice(post(MILIONS_DEPOSIT)), "")


# ============================================================================================
# C2. Cảnh báo nói rõ: nhiều căn thật / kỳ hạn / quốc tịch / giá đêm / không rõ
# ============================================================================================
class TestC2_SeveralPricesKind(unittest.TestCase):

    def test_c2_kind_is_read_from_the_post(self):
        for kind, pids in KIND_CASES.items():
            for pid in pids:
                with self.subTest(kind=kind, post=pid):
                    self.assertEqual(listing_rules.several_prices_kind(post(pid)), kind)

    def test_c2_notice_says_the_reason_of_its_kind(self):
        for kind, pids in KIND_CASES.items():
            for pid in pids:
                with self.subTest(kind=kind, post=pid):
                    notice = listing_rules.several_prices_notice(post(pid))
                    self.assertIn("nhiều giá", notice.lower())
                    self.assertTrue(has_idea(notice, KIND_IDEA[kind]), notice)
                    for word in KIND_NOT.get(kind, ()):
                        self.assertNotIn(word, notice.lower())

    def test_c2_the_five_notices_are_different(self):
        notices = {kind: listing_rules.several_prices_notice(post(pids[0]))
                   for kind, pids in KIND_CASES.items()}
        self.assertEqual(len(set(notices.values())), 5, notices)

    def test_c2_one_unit_posts_are_not_called_several_units(self):
        """RID 6/11 cảnh báo là một căn: câu không được bảo môi giới tách căn."""
        for kind in ("ky_han", "quoc_tich", "gia_dem"):
            for pid in KIND_CASES[kind]:
                with self.subTest(kind=kind, post=pid):
                    notice = listing_rules.several_prices_notice(post(pid)).lower()
                    self.assertNotIn("nhiều căn", notice)
                    self.assertNotIn("từng căn", notice)

    def test_guard_c2_kind_is_empty_without_several_prices(self):
        for pid in ("grp:28695184546801747", MILIONS_DEPOSIT):
            with self.subTest(post=pid):
                self.assertEqual(listing_rules.several_prices_kind(post(pid)), "")


# ============================================================================================
# C3. Bảng giá theo loại làm giá trống -> hỏi môi giới, không đoán
# ============================================================================================
class TestC3_PriceTableQuestion(unittest.TestCase):

    def test_c3_type_table_post_gets_a_clear_price_question(self):
        for pid in PRICE_TABLE:
            with self.subTest(post=pid):
                q = listing_rules.price_table_question(post(pid))
                low = q.lower()
                self.assertTrue(q.strip().endswith("?"), q)
                self.assertIn("giá", low)
                self.assertIn("studio", low)               # nêu các loại đọc được
                self.assertTrue("theo loại" in low or "bảng giá" in low, q)

    def test_guard_c3_price_is_never_guessed_from_the_table(self):
        for pid in PRICE_TABLE:
            with self.subTest(post=pid):
                self.assertIsNone(listing_parser.parse_price(post(pid))[0])

    def test_guard_c3_no_question_when_the_price_is_read(self):
        for pid in KIND_CASES["nhieu_can"] + KIND_CASES["ky_han"] + list(MOTORBIKE):
            with self.subTest(post=pid):
                self.assertEqual(listing_rules.price_table_question(post(pid)), "")


# ============================================================================================
# C4. Giá thuê xe máy không thắng giá căn
# ============================================================================================
class TestC4_MotorbikePrice(unittest.TestCase):

    def test_c4_motorbike_rental_price_does_not_beat_the_rent(self):
        for pid, want in MOTORBIKE.items():
            with self.subTest(post=pid):
                self.assertEqual(listing_parser.parse_price(post(pid))[0], want)


# ============================================================================================
# Bot = web: một hàm chung, vẫn một tin
# ============================================================================================
class TestD_BotAndWebSameWords(IntakeCase):

    def said(self, mark, sentence):
        return any(sentence and sentence in (m.get("text") or "") for m in self.outbox[mark:])

    def warning_has_idea(self, mark, kind):
        """Tin bot gửi có "nhiều giá" phải mang ý của đúng loại (không chỉ câu chung cũ)."""
        warned = [m.get("text") or "" for m in self.outbox[mark:] if "nhiều giá" in (m.get("text") or "").lower()]
        return bool(warned) and all(has_idea(t, KIND_IDEA[kind]) for t in warned)

    async def test_d1_bot_hand_paste_warns_with_the_kind_notice_and_keeps_one_listing(self):
        for kind, pid in (("nhieu_can", KIND_CASES["nhieu_can"][1]), ("quoc_tich", KIND_CASES["quoc_tich"][3])):
            with self.subTest(post=pid):
                text = post(pid)
                uid = self.broker()
                mark = len(self.outbox)
                await self.text(uid, text)
                self.clock.advance(1)
                await self.photo(uid, "pa")
                await self.fire_flush(uid)
                self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
                self.assertTrue(self.said(mark, listing_rules.several_prices_notice(text)))
                self.assertTrue(self.warning_has_idea(mark, kind), self.outbox[mark:])

    async def test_d2_bot_forward_warns_with_the_kind_notice(self):
        text = post(KIND_CASES["ky_han"][3])
        uid = self.broker()
        mark = len(self.outbox)
        await self.fwd_photo(uid, "pa", caption=text)
        await self.fire_flush(uid)
        self.assertTrue(self.said(mark, listing_rules.several_prices_notice(text)))
        self.assertTrue(self.warning_has_idea(mark, "ky_han"), self.outbox[mark:])

    async def test_d3_bot_asks_the_price_with_the_table_question(self):
        text = post(PRICE_TABLE[4])
        uid = self.broker()
        mark = len(self.outbox)
        await self.text(uid, text)
        self.clock.advance(1)
        await self.photo(uid, "pa")
        await self.fire_flush(uid)
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
        self.assertTrue(self.said(mark, listing_rules.price_table_question(text)))

    def test_d4_web_uses_the_same_kind_notice(self):
        from webapp import api_clients_deals as web
        for kind, pids in KIND_CASES.items():
            pid = pids[0]
            with self.subTest(kind=kind, post=pid):
                out, status = web.parse_text_api("listing", post(pid), broker_id=None)
                self.assertEqual(status, 200)
                notice = listing_rules.several_prices_notice(post(pid))
                self.assertTrue(has_idea(notice, KIND_IDEA[kind]), notice)
                self.assertIn(notice, out.get("notice_vi") or "")

    def test_d5_web_uses_the_same_table_question_and_leaves_price_empty(self):
        from webapp import api_clients_deals as web
        for pid in PRICE_TABLE[:2] + PRICE_TABLE[4:]:
            with self.subTest(post=pid):
                out, status = web.parse_text_api("listing", post(pid), broker_id=None)
                self.assertEqual(status, 200)
                q = listing_rules.price_table_question(post(pid))
                self.assertTrue(q)
                self.assertIn(q, out.get("notice_vi") or "")
                self.assertIsNone(out["fields"].get("price_vnd"))


# ============================================================================================
# Chặn hồi quy trên 300 tin RID (danh sách đóng băng 15/11 trong fixture)
# ============================================================================================
class TestGuard_Rid300(unittest.TestCase):

    def test_guard_280_correct_prices_stay_correct(self):
        ids = _FIX["rid_price_correct_ids_15_11"]
        self.assertEqual(len(ids), 280)
        wrong = [(pid, _RID[pid]["price"], listing_parser.parse_price(_RID[pid]["text"])[0])
                 for pid in ids if listing_parser.parse_price(_RID[pid]["text"])[0] != float(_RID[pid]["price"])]
        self.assertEqual(wrong, [], f"{len(wrong)}/280 tin RID giá đúng bị đổi")

    def test_guard_rid_warning_set_does_not_move(self):
        now = sorted(pid for pid, x in _RID.items() if listing_rules.has_several_prices(x["text"]))
        self.assertEqual(now, sorted(_FIX["rid_several_prices_ids_15_11"]))

    def test_guard_rid_one_price_posts_have_no_kind_and_no_notice(self):
        several = set(_FIX["rid_several_prices_ids_15_11"])
        loud = [pid for pid, x in _RID.items() if pid not in several
                and (listing_rules.several_prices_kind(x["text"])
                     or listing_rules.several_prices_notice(x["text"]))]
        self.assertEqual(loud, [])

    def test_guard_rid_table_question_only_on_unread_prices(self):
        loud = [pid for pid in _FIX["rid_price_correct_ids_15_11"]
                if listing_rules.price_table_question(_RID[pid]["text"])]
        self.assertEqual(loud, [])


if __name__ == "__main__":
    raise SystemExit("Chạy bằng pytest: python -m pytest tests/test_parsec_acceptance.py -q")
