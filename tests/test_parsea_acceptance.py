"""PARSEA (việc A kế hoạch parser): tiện ích tự điền từ bài dán, TÍNH ĐIỂM NGAY. Opus viết 15/11/2026.

Đặc tả: .coord/parser-amen-hl/SPEC-A.md. Người code KHÔNG sửa tệp này hay các fixture parsea_*.json.
Mọi tin là tin thật (SĐT đã che):
  tests/fixtures/parsea_holdout.json  bộ giữ riêng 275 tin en+vi có nhãn tay (cổng độ phủ/dương tính giả)
  tests/fixtures/parsea_traps.json    74 tin gây nhầm (cổng 0 lỗi)
  tests/fixtures/parsea_cases.json    13 ca theo quyết định 15/11, kho rộng ngoài hai bộ trên
  tests/fixtures/parsea_frozen.json   băm kết quả parse_listing ở main (chặn hồi quy các trường khác)
Ngưỡng đặt TRƯỚC khi có code (điều phối/Khanh chốt 15/11), đổi thì ghi lý do vào SPEC-A:
  độ phủ >= 90% cho 8 mã có >= 30 lượt thật, đo cả theo lượt và theo khuôn bài (mỗi khuôn nặng 1);
  0 lỗi trên 74 tin gây nhầm; tin có tiện ích tự điền sai <= 1% số tin có tự điền.
Chạy CHỈ bằng pytest:  python -m pytest tests/test_parsea_acceptance.py -q
"""
import collections
import hashlib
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
from core import schema  # noqa: E402
from db import listing_rules  # noqa: E402
from intake import parser as listing_parser  # noqa: E402
from listings import listing_codes  # noqa: E402

_FIX = _ROOT / "tests" / "fixtures"


def _load(name):
    return json.loads((_FIX / name).read_text(encoding="utf-8"))


HOLD = _load("parsea_holdout.json")["items"]
TRAPS = _load("parsea_traps.json")["items"]
CASES = _load("parsea_cases.json")["items"]
DEV2 = _load("parsea_dev2.json")["items"]
DEV3 = _load("parsea_dev3.json")["items"]
DEV4 = _load("parsea_dev4.json")["items"]
FROZEN = _load("parsea_frozen.json")
TEXT = {x["id"]: x["text"] for x in HOLD + TRAPS + CASES + DEV2 + DEV3 + DEV4}

BIG8 = ("balcony", "washing_machine", "elevator", "wifi", "parking", "cleaning", "pool", "kitchen")
MIN_COVERAGE = 0.90
MAX_FP_SHARE = 0.01

# Quyết định 15/11, ca trong bộ giữ riêng: "giặt riêng" -> máy giặt; "nhà xe", "sân để ô tô" -> bãi xe.
GIAT_RIENG = ("grp:28776428212010713", "grp:28679339221719613", "grp:28638709369115932",
              "grp:28654687480851454", "grp:28728086133511588", "grp:28704487472538121")
NHA_XE = ("grp:28776428212010713", "grp:28520407224279481")


def auto(text):
    fn = getattr(listing_rules, "auto_amenities", None)
    if fn is None:
        raise AssertionError("thiếu hàm chung listing_rules.auto_amenities(text) -> list mã tiện ích")
    return list(fn(text))


_AUTO_CACHE = {}


def auto_of(pid):
    if pid not in _AUTO_CACHE:
        _AUTO_CACHE[pid] = auto(TEXT[pid])
    return _AUTO_CACHE[pid]


def parsed_of(row):
    value = row.get("parsed") or {}
    return json.loads(value) if isinstance(value, str) else dict(value)


def amenity_points(fields):
    return next(r["earned"] for r in schema.quality_rows(fields, 0) if r["field"] == "amenities")


# ============================================================================================
# A1. Hàm chung: mã trong danh mục, không trùng, theo thứ tự xuất hiện
# ============================================================================================
class TestA1_Contract(unittest.TestCase):

    def test_a1_codes_are_catalog_codes_unique_and_ordered(self):
        catalog = set(listing_codes.codes("amenities"))
        for item in HOLD[:60]:
            with self.subTest(post=item["id"]):
                got = auto(item["text"])
                self.assertTrue(set(got) <= catalog, got)
                self.assertEqual(len(got), len(set(got)), got)

    def test_a1_empty_text_gives_nothing(self):
        for text in ("", None, "   "):
            self.assertEqual(auto(text), [])


# ============================================================================================
# A2. parse_listing (đường chung bot + web) điền amenities + đánh dấu nguồn tự điền
# ============================================================================================
class TestA2_ParseListingFills(unittest.TestCase):

    def test_a2_parse_listing_fills_amenities_and_marks_them_auto(self):
        filled = 0
        for item in HOLD:
            want = auto_of(item["id"])
            fields = listing_parser.parse_listing(item["text"])["fields"]
            with self.subTest(post=item["id"]):
                if want:
                    filled += 1
                    self.assertEqual(fields.get("amenities"), want)
                    self.assertEqual(fields.get("amenities_auto"), want)
                else:
                    self.assertFalse(fields.get("amenities"))
                    self.assertFalse(fields.get("amenities_auto"))
        self.assertGreater(filled, 150, "bộ giữ riêng có ~200 tin có tiện ích; điền quá ít")

    def test_a2_internal_marks_are_stored_fields(self):
        # amenities_auto / amenities_rejected phải được DB nhận (không bị bỏ như trường lạ).
        for key in ("amenities_auto", "amenities_rejected"):
            self.assertIn(key, schema.ALLOWED_PARSED_FIELDS)
            self.assertNotIn(key, listing_rules.EDITABLE_LISTING_FIELDS)


# ============================================================================================
# A3–A4. Cổng đo trên bộ giữ riêng (ngưỡng đặt trước)
# ============================================================================================
class TestA3_HoldoutGate(unittest.TestCase):

    def test_a3_coverage_at_least_90_percent_per_common_code(self):
        hits, total = collections.Counter(), collections.Counter()
        whit, wtot = collections.defaultdict(float), collections.defaultdict(float)
        size = collections.Counter((x["template"], c) for x in HOLD for c in x["labels"])
        for item in HOLD:
            got = set(auto_of(item["id"]))
            for code in item["labels"]:
                weight = 1.0 / size[(item["template"], code)]
                total[code] += 1
                wtot[code] += weight
                if code in got:
                    hits[code] += 1
                    whit[code] += weight
        report, bad = [], []
        for code in BIG8:
            self.assertGreaterEqual(total[code], 30, f"{code}: cỡ mẫu đổi, xem lại fixture")
            raw, tpl = hits[code] / total[code], whit[code] / wtot[code]
            report.append(f"{code}: {hits[code]}/{total[code]}={raw:.0%}, theo khuôn {tpl:.0%} ({wtot[code]:.0f} khuôn)")
            if raw < MIN_COVERAGE or tpl < MIN_COVERAGE:
                bad.append(code)
        self.assertEqual(bad, [], "độ phủ < 90%:\n" + "\n".join(report))

    def test_a4_false_positive_posts_at_most_1_percent_of_filled_posts(self):
        filled, wrong = 0, []
        for item in HOLD:
            got = set(auto_of(item["id"]))
            if not got:
                continue
            filled += 1
            extra = got - set(item["labels"]) - set(item["dont_care"])
            if extra:
                wrong.append((item["id"], sorted(extra)))
        self.assertGreater(filled, 150)
        self.assertLessEqual(len(wrong) / filled, MAX_FP_SHARE,
                             f"{len(wrong)}/{filled} tin tự điền sai: {wrong}")


# ============================================================================================
# A5. 74 tin gây nhầm: 0 lỗi (phủ định, gần, with or without, security deposit, "không gian")
# ============================================================================================
class TestA5_Traps(unittest.TestCase):

    def test_a5_zero_errors_on_74_trap_posts(self):
        errors = []
        for item in TRAPS:
            got = set(auto_of(item["id"]))
            for trap in item["traps"]:
                if (trap["code"] in got) != trap["expected_present"]:
                    errors.append((item["id"], trap["code"], trap["type"], trap["cue"][:60]))
        self.assertEqual(errors, [], f"{len(errors)} lỗi bẫy")


# ============================================================================================
# A6. Ca theo quyết định 15/11
# ============================================================================================
class TestA6_Decisions(unittest.TestCase):

    def test_a6_decision_cases(self):
        # pool view = có hồ bơi; gym nearby không; không có máy giặt không; nhà xe = bãi xe;
        # security deposit không phải an ninh; dọn 1 lần/tuần = dọn phòng.
        for item in CASES:
            got = set(auto_of(item["id"]))
            for code, present in item["expect"].items():
                with self.subTest(post=item["id"], code=code):
                    self.assertEqual(code in got, present, got)

    def test_a6_giat_rieng_is_washing_machine(self):
        for pid in GIAT_RIENG:
            with self.subTest(post=pid):
                self.assertIn("washing_machine", auto_of(pid))

    def test_a6_nha_xe_is_parking(self):
        for pid in NHA_XE:
            with self.subTest(post=pid):
                self.assertIn("parking", auto_of(pid))


# ============================================================================================
# A6b. Bộ phát triển 2: luật chung (sân đậu xe, an ninh khu vực, điều hoà số nhiều, ...)
# ============================================================================================
class TestA6b_Dev2(unittest.TestCase):

    def test_a6b_dev2_cases(self):
        for item in DEV2:
            got = set(auto_of(item["id"]))
            for code, present in item["expect"].items():
                with self.subTest(post=item["id"], code=code):
                    self.assertEqual(code in got, present, got)


# ============================================================================================
# A6c. Bộ phát triển 3: an ninh khu vực "close to ... security", gym là không gian dùng làm gym,
#      "utensils for cooking" không phải bếp, liệt kê phòng "phòng khách và bếp hiện đại",
#      washing & drying machine, "cleanings", "up phòng", "A/Cs"
# ============================================================================================
class TestA6c_Dev3(unittest.TestCase):

    def test_a6c_dev3_cases(self):
        for item in DEV3:
            got = set(auto_of(item["id"]))
            for code, present in item["expect"].items():
                with self.subTest(post=item["id"], code=code):
                    self.assertEqual(code in got, present, got)


# ============================================================================================
# A6d. Bộ phát triển 4: liệt kê công năng không phải bếp, chỗ đặt máy không phải sân thượng,
#      "giặt sấy" là máy giặt + máy sấy, "gara" là bãi xe
# ============================================================================================
class TestA6d_Dev4(unittest.TestCase):

    def test_a6d_dev4_cases(self):
        for item in DEV4:
            got = set(auto_of(item["id"]))
            for code, present in item["expect"].items():
                with self.subTest(post=item["id"], code=code):
                    self.assertEqual(code in got, present, got)


# ============================================================================================
# A7. Điểm: tính ngay, vẫn 0,5/mục, trần 5 điểm (10 mục); gỡ thì mất đúng 0,5, không phạt
# ============================================================================================
class TestA7_Score(unittest.TestCase):

    def setUp(self):
        import db
        db.init_db()

    def test_a7_auto_amenities_score_immediately(self):
        for item in HOLD[:80]:
            want = auto_of(item["id"])
            if not want:
                continue
            fields = listing_parser.parse_listing(item["text"])["fields"]
            with self.subTest(post=item["id"]):
                self.assertEqual(amenity_points(fields), min(0.5 * len(set(want)), 5))

    def test_a7_broker_removes_an_auto_amenity_loses_only_that_half_point(self):
        from db import listings as dbl
        from core import utils
        pid = next(x["id"] for x in HOLD if len(auto_of(x["id"])) >= 3)
        text = TEXT[pid]
        fields = listing_parser.parse_listing(text)["fields"]
        broker = 7_150_001
        lid = dbl.create_listing(broker, raw_text=text, parsed=fields, status="active")
        before = utils.broker_profile_score(broker)
        codes = list(fields["amenities"])
        removed, kept = codes[0], codes[1:]
        self.assertTrue(dbl.update_listing_field(lid, "amenities", kept + ["bathtub"]
                                                 if "bathtub" not in codes else kept))
        parsed = parsed_of(dbl.get_listing(lid))
        self.assertNotIn(removed, parsed["amenities"])
        self.assertNotIn(removed, parsed.get("amenities_auto") or [])
        self.assertIn(removed, parsed.get("amenities_rejected") or [])
        self.assertEqual(parsed.get("amenities_auto"), kept, "mục môi giới tự thêm không được đánh dấu tự điền")
        after = utils.broker_profile_score(broker)
        self.assertEqual(after.get("false_refresh_reports"), before.get("false_refresh_reports"))

    def test_a7_broker_keeps_or_adds_items_without_auto_mark(self):
        from db import listings as dbl
        pid = next(x["id"] for x in HOLD if "pool" not in auto_of(x["id"]) and auto_of(x["id"]))
        fields = listing_parser.parse_listing(TEXT[pid])["fields"]
        lid = dbl.create_listing(7_150_002, raw_text=TEXT[pid], parsed=fields, status="active")
        dbl.update_listing_field(lid, "amenities", list(fields["amenities"]) + ["pool"])
        parsed = parsed_of(dbl.get_listing(lid))
        self.assertIn("pool", parsed["amenities"])
        self.assertNotIn("pool", parsed.get("amenities_auto") or [])
        self.assertEqual(parsed.get("amenities_rejected") or [], [])

    def test_a7_merge_on_reparse_keeps_broker_choices(self):
        merge = getattr(listing_rules, "merge_auto_amenities", None)
        self.assertIsNotNone(merge, "thiếu listing_rules.merge_auto_amenities(old_parsed, new_auto)")
        old = {"amenities": ["elevator", "bathtub"], "amenities_auto": ["elevator"],
               "amenities_rejected": ["gym"]}
        out = merge(old, ["gym", "elevator", "pool"])
        self.assertNotIn("gym", out["amenities"], "mục môi giới đã gỡ không được quay lại")
        self.assertIn("bathtub", out["amenities"], "mục môi giới tự thêm phải giữ")
        self.assertIn("pool", out["amenities"])
        self.assertEqual(set(out["amenities_auto"]), {"elevator", "pool"})
        self.assertEqual(out["amenities_rejected"], ["gym"])


# ============================================================================================
# A8. Bot = web: một hàm chung, cùng câu báo môi giới thấy và gỡ được
# ============================================================================================
def _notice(fields):
    fn = getattr(listing_rules, "auto_amenities_notice", None)
    if fn is None:
        raise AssertionError("thiếu listing_rules.auto_amenities_notice(fields) -> str")
    return fn(fields)


class TestA8_NoticeIdea(unittest.TestCase):

    def test_a8_notice_names_the_items_says_auto_and_how_to_remove(self):
        pid = next(x["id"] for x in HOLD if len(auto_of(x["id"])) >= 2)
        fields = listing_parser.parse_listing(TEXT[pid])["fields"]
        text = _notice(fields)
        low = text.lower()
        for code in fields["amenities_auto"]:
            self.assertIn(listing_codes.label("amenities", code, "vi").lower(), low)
        self.assertTrue(any(w in low for w in ("tự đọc", "tự điền", "em đọc")), text)
        self.assertTrue(any(w in low for w in ("gỡ", "bỏ", "sửa")), text)

    def test_a8_no_notice_without_auto_items(self):
        self.assertEqual(_notice({}), "")
        self.assertEqual(_notice({"amenities": ["pool"]}), "", "mục môi giới tự chọn không cần câu báo")


class TestA8_BotAndWeb(IntakeCase):

    def said(self, mark, sentence):
        return any(sentence and sentence in (m.get("text") or "") for m in self.outbox[mark:])

    def _pid(self):
        return next(x["id"] for x in CASES if x["id"] == "grp:28669210812732454")

    async def test_a8_bot_hand_paste_saves_auto_amenities_and_says_so(self):
        text = TEXT[self._pid()]
        uid = self.broker()
        mark = len(self.outbox)
        await self.text(uid, text)
        self.clock.advance(1)
        await self.photo(uid, "pa")
        await self.fire_flush(uid)
        rows = self.rows(uid)
        self.assertEqual(len(rows), 1, self.shape(uid))
        parsed = parsed_of(rows[0])
        self.assertEqual(parsed.get("amenities"), auto(text))
        self.assertEqual(parsed.get("amenities_auto"), auto(text))
        self.assertTrue(self.said(mark, _notice(parsed)), self.outbox[mark:])

    async def test_a8_bot_forward_saves_auto_amenities(self):
        text = TEXT[self._pid()]
        uid = self.broker()
        await self.fwd_photo(uid, "pa", caption=text)
        await self.fire_flush(uid)
        rows = self.rows(uid)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(parsed_of(rows[0]).get("amenities_auto"), auto(text))

    def test_a8_web_parse_text_api_returns_the_same_items_and_notice(self):
        from webapp import api_clients_deals as web
        text = TEXT[self._pid()]
        out, status = web.parse_text_api("listing", text, broker_id=None)
        self.assertEqual(status, 200)
        self.assertEqual(out["fields"].get("amenities"), auto(text))
        self.assertEqual(out["fields"].get("amenities_auto"), auto(text))
        self.assertIn(_notice(out["fields"]), out.get("notice_vi") or "")


# ============================================================================================
# R. Chặn hồi quy: việc A không đổi trường nào khác của parse_listing (kể cả điểm nổi bật)
# ============================================================================================
class TestR_Regression(unittest.TestCase):

    def test_r1_other_parse_fields_unchanged_on_holdout(self):
        # LO2RED 29/11: 13 posts changed by STREETGATE (Khanh approved) are listed one by one, with the decision, in
        # tests/parse_frozen_approved.py; only their learned district may differ from the frozen hash.
        from parse_frozen_approved import frozen_view
        excluded = set(FROZEN["excluded"])
        changed = []
        for item in HOLD:
            r = listing_parser.parse_listing(item["text"])
            view = frozen_view(item["id"], r, excluded)
            blob = json.dumps(list(view), ensure_ascii=False, sort_keys=True, default=str) if view else ""
            if hashlib.sha1(blob.encode("utf8")).hexdigest() != FROZEN["sha1"][item["id"]]:
                changed.append(item["id"])
        self.assertEqual(changed, [], f"{len(changed)} tin đổi trường ngoài tiện ích")

    def test_r2_fixture_texts_have_no_phone_runs(self):
        import re
        for pid, text in TEXT.items():
            self.assertIsNone(re.search(r"\d{9,}", text), pid)

    def test_r3_score_cap_still_5_points(self):
        many = list(listing_codes.codes("amenities"))
        self.assertEqual(amenity_points({"amenities": many, "amenities_auto": many}), 5)
