"""Bản tin thị trường, lô L5b: phần tuần của tab Số liệu + ô dẫn tab Thị trường — test chấp nhận.

Đặc tả: docs/design/market-bulletin-spec-2026-12-11.md mục 14.5 (hợp đồng API), 14.6 (bảng câu + giao diện).
Câu: ui/market-bulletin-2026-12-10/cau-duyet-11-12.md câu 48–60 (chờ Khanh duyệt cuối). Mẫu: ảnh 06, 07, 08, 16, 17.
Đỏ tới khi có lô L5b (api_market.py, copy.py, market-copy.js, pages-market.js, market3.css).
"""
import importlib
import re
import sys
import os
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_market_bulletin_api import MarketCase, A, B, F, _mod  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
CAU = ROOT / "ui" / "market-bulletin-2026-12-10" / "cau-duyet-11-12.md"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
W, P = F.WEEK_START, F.PREV_START

# mã -> câu đúng như tệp duyệt (ngoặc nhọn giữ số mẫu); so «khung câu» như test_market_bulletin_static.
NEW_LINES = {
    "mk2.mk.sent": "Bản tuần · gửi sáng Thứ Hai {30/11}",
    "mk2.mk.none": "Tuần {22–28/11}: số tuần này chưa đủ để rút ra điều đáng biết.",
    "mk2.wk.budget": "Khách chịu trả so với giá chào",
    "mk2.wk.budget.lead": "Khách tìm căn {2 phòng ngủ} chịu trả trung vị {16} triệu; căn hộ {2 phòng ngủ} đang chào {20} triệu.",
    "mk2.wk.budget.demand": "Khách",
    "mk2.wk.budget.supply": "Giá chào",
    "mk2.wk.budget.n": "{47} khách",
    "mk2.wk.budget.few": "{10} khách · ít",
    "mk2.wk.fields": "Khách hỏi, tin đăng có ghi không",
    "mk2.wk.fields.ask": "Khách nhắc",
    "mk2.wk.fields.has": "Tin đăng có ghi",
    "mk2.wk.field.lease_term": "Thời hạn thuê",
    "mk2.wk.field.utilities": "Giá điện nước",
    "mk2.wk.field.wifi": "Wifi",
    "mk2.wk.field.pets": "Cho nuôi thú cưng",
    "mk2.wk.areas": "Khu khách tìm và khu có tin",
    "mk2.wk.areas.lead": "{41}% khách có nêu khu; nhiều khách nêu hơn một khu.",
    "mk2.wk.areas.demand": "Khách nêu khu này",
    "mk2.wk.areas.supply": "Phần tin đăng",
    "mk2.wk.foot": "Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.",
    "mk2.lk.ruler.supply": "Giá chào {20} tr",
    "mk2.lk.ruler.demand": "Khách {16} tr",
    "mk2.lk.ruler.band": "Phần lớn tin chào {15–25} tr",
    "mk2.bed.studio": "studio",
    "mk2.bed.1": "1 phòng ngủ",
    "mk2.bed.2": "2 phòng ngủ",
    "mk2.bed.3+": "3 phòng trở lên",
    "mk2.topic.lease_term": "Thời hạn thuê",
    "mk2.topic.ask_photos": "Xin ảnh kèm giá",
    "mk2.topic.kitchen": "Bếp riêng",
    "mk2.topic.deposit": "Cọc",
    "mk2.topic.wifi": "Wifi",
}


def _skeleton(s):
    return re.sub(r"\{[^}]*\}", "{}", s)


def _table():
    return _mod("db.market.copy").MARKET_TEXT


def _read(path):
    if not path.exists():
        pytest.fail(f"thiếu tệp {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def M(value, n):
    return (value, n)


def weekly_week():
    """Tuần mẫu 16–17 (dạng fixture L2) có đủ chỉ số L0b."""
    w = F.default_week()
    add = {
        "topic_pct": {"lease_term": 57.0, "move_in": 36.0, "ask_photos": 28.0, "near_beach": 21.5, "kitchen": 21.0,
                      "furnished": 20.0, "light": 19.5, "washer": 18.0, "wifi": 17.0, "quiet": 15.0, "utilities": 13.0,
                      "pets": 12.0, "deposit": 10.5, "elevator": 90.0},
        "field_pct": {"contract_term": 7.9, "wifi": 5.8, "pets_allowed": 5.0},       # price_includes thiếu
        "budget_median": {"studio": 7.0, "1": 11.0, "2": 16.0, "3+": 23.7},
        "district_demand_pct": {"Sơn Trà": 63.0, "Ngũ Hành Sơn": 54.0, "Hải Châu": 22.0, "Thanh Khê": 10.0},
        "district_supply_pct": {"Sơn Trà": 29.0, "Ngũ Hành Sơn": 36.0, "Hải Châu": 16.0, "Thanh Khê": 12.0},
    }
    budget_n = {"studio": 47, "1": 94, "2": 41, "3+": 10}
    for metric, dims in add.items():
        for dim, value in dims.items():
            n = (411 if metric == "topic_pct" else 15545 if metric in ("field_pct", "district_supply_pct")
                 else 169 if metric == "district_demand_pct" else budget_n[dim])
            w[(W, metric, dim)] = M(value, n)
    for bed, value, n in (("studio", 8.0, 1855), ("1", 12.0, 2278), ("3+", 33.0, 155)):
        w[(W, "apt_median", bed)] = M(value, n)
    w[(W, "area_pct", "")] = M(41.0, 411)
    return w


# ------------------------------------------------------------------ bảng câu

def test_cau_moi_co_trong_tep_duyet():
    text = CAU.read_text(encoding="utf-8")
    missing = [k for k, v in NEW_LINES.items() if v not in text]
    assert not missing, missing


def test_bang_cau_co_cau_moi_cung_khung():
    table = _table()
    bad = {k: (table.get(k), v) for k, v in NEW_LINES.items()
           if table.get(k) is None or _skeleton(table[k]) != _skeleton(v)}
    assert not bad, bad


def test_nhan_tuan_cung_thang_va_khac_thang():
    c = _mod("db.market.copy")
    assert c.week_label("2026-11-23", "2026-11-29") == "23–29/11"
    assert c.week_label("2026-11-30", "2026-12-06") == "30/11–6/12"
    assert c.week_label("2026-12-28", "2027-01-03") == "28/12–3/1"


def test_market_copy_js_sinh_lai_tu_bang():
    c = _mod("db.market.copy")
    js = _read(V3 / "market-copy.js")
    assert js == c.render_js()
    for k in NEW_LINES:
        assert f'"{k}"' in js, k


# ------------------------------------------------------------------ API

class TestWeeklyApi(MarketCase):
    def weekly(self, **kw):
        self.build(week=weekly_week(), **kw)
        body = self.get(A)
        return body, body["stats"]["weekly"]

    def test_tieu_de_co_nhan_hai_tuan(self):
        body, wk = self.weekly()
        self.assertEqual(wk["title"], "Số liệu tuần · Tuần 23–29/11 so với 16–22/11")
        self.assertEqual((wk["week_label"], wk["prev_week_label"]), ("23–29/11", "16–22/11"))

    def test_khach_nhac_gi_8_chu_de_co_nhan_xep_giam(self):
        _, wk = self.weekly()
        rows = wk["topics"]["rows"]
        self.assertEqual([r["topic"] for r in rows],
                         ["lease_term", "move_in", "ask_photos", "near_beach", "kitchen", "furnished", "light", "washer"])
        table = _table()
        for r in rows:
            self.assertEqual(r["label"], table[f"mk2.topic.{r['topic']}"])
        self.assertEqual(rows[0]["pct"], 57.0)
        arrows = {r["topic"]: r["arrow"] for r in rows}
        self.assertEqual(arrows["lease_term"], "up")        # z 2,0
        self.assertEqual(arrows["kitchen"], "down")         # z −3,1
        self.assertIsNone(arrows["move_in"])                 # không có hàng topic_trend

    def test_khach_chiu_tra_so_voi_gia_chao(self):
        _, wk = self.weekly()
        rows = wk["budget"]["rows"]
        self.assertEqual([r["bed"] for r in rows], ["studio", "1", "2", "3+"])
        by = {r["bed"]: r for r in rows}
        self.assertEqual((by["2"]["budget_median"], by["2"]["supply_median"], by["2"]["n"], by["2"]["few"]),
                         (16.0, 20.0, 41, False))
        self.assertEqual((by["3+"]["budget_median"], by["3+"]["supply_median"], by["3+"]["n"], by["3+"]["few"]),
                         (23.7, 33.0, 10, True))
        lead = _table()["mk2.wk.budget.lead"].format(bed_label="2 phòng ngủ", budget_median="16", supply_median="20")
        self.assertEqual(wk["budget"]["lead"], lead)   # loại căn của phát hiện «gap» (2PN)

    def test_khach_hoi_tin_dang_co_ghi_khong(self):
        _, wk = self.weekly()
        rows = wk["fields"]["rows"]
        self.assertEqual([(r["topic"], r["ask_pct"], r["field_pct"]) for r in rows],
                         [("lease_term", 57.0, 7.9), ("wifi", 17.0, 5.8), ("pets", 12.0, 5.0)])   # giá điện nước thiếu số tin
        table = _table()
        for r in rows:
            self.assertEqual(r["label"], table[f"mk2.wk.field.{r['topic']}"])

    def test_khu_khach_tim_va_khu_co_tin(self):
        _, wk = self.weekly()
        self.assertEqual([(r["district"], r["demand_pct"], r["supply_pct"]) for r in wk["areas"]["rows"]],
                         [("Sơn Trà", 63.0, 29.0), ("Ngũ Hành Sơn", 54.0, 36.0), ("Hải Châu", 22.0, 16.0)])
        self.assertRegex(wk["areas"]["lead"], r"^41(,0)?% khách có nêu khu; nhiều khách nêu hơn một khu\.$")
        self.assertEqual(wk["foot"], _table()["mk2.wk.foot"])

    def test_market_db_cu_chua_co_l0b_khong_loi(self):
        self.build()                                   # tuần mẫu L2: chưa có ngân sách/khu
        wk = self.get(A)["stats"]["weekly"]
        self.assertEqual(wk["budget"]["rows"], [])
        self.assertIsNone(wk["budget"]["lead"])
        self.assertEqual(wk["areas"]["rows"], [])
        self.assertIsNone(wk["areas"]["lead"])
        self.assertEqual([r["topic"] for r in wk["topics"]["rows"]], ["lease_term", "deposit"])
        self.assertEqual([r["topic"] for r in wk["fields"]["rows"]], ["lease_term"])
        self.assertTrue(wk["title"].endswith("Tuần 23–29/11 so với 16–22/11"))

    def test_o_dan_thi_truong_co_dong_ban_tuan_va_nhan_tuan(self):
        body, _ = self.weekly()
        m = body["market"]
        self.assertEqual(m["stamp"], "Bản tuần · gửi sáng Thứ Hai 30/11")
        self.assertTrue(m["lead"].startswith("Tuần 23–29/11:"), m["lead"])

    def test_phat_hien_gia_dung_ten_loai_can_dang_cau(self):
        body, _ = self.weekly()
        gap = next(i for i in body["market"]["items"] if i["kind"] == "gap")
        self.assertEqual(gap["title"], "Căn 2 phòng ngủ: khách trả thấp hơn giá chào khoảng 4 tr")

    def test_phat_hien_xu_huong_dung_nhan_chu_de_chu_thuong(self):
        self.build(week=weekly_week(), insights=[(1, "trend", {"topic": "kitchen", "prev_pct": 9.0, "pct": 17.0}),
                                                 (2, "trend", {"topic": "elevator", "prev_pct": 1.0, "pct": 9.0})])
        items = self.get(A)["market"]["items"]
        # nhãn «Bếp riêng» hạ chữ đầu; mã không có nhãn (elevator) bị bỏ, không hiện mã thô
        self.assertEqual([i["title"] for i in items], ["Khách hỏi về bếp riêng nhiều hơn"])

    def test_tuan_khong_co_phat_hien_thi_cau_rieng(self):
        self.build(week=weekly_week(), insights=[])
        m = self.get(A)["market"]
        self.assertEqual(m["items"], [])
        self.assertEqual(m["lead"], _table()["mk2.mk.none"].format(week="23–29/11"))

    def test_free_khong_thay_so_tuan(self):
        self.build(week=weekly_week())
        body = self.get(B)
        self.assertIsNone(body["stats"])
        self.assertIsNone(body["market"])


# ------------------------------------------------------------------ màn (kiểm tĩnh)

BLOCK_KEYS = ("mk2.wk.topics", "mk2.wk.budget", "mk2.wk.budget.lead", "mk2.wk.budget.demand", "mk2.wk.budget.supply",
              "mk2.wk.budget.n", "mk2.wk.budget.few", "mk2.wk.fields", "mk2.wk.fields.ask", "mk2.wk.fields.has",
              "mk2.wk.areas", "mk2.wk.areas.demand", "mk2.wk.areas.supply",
              "mk2.lk.ruler.supply", "mk2.lk.ruler.demand", "mk2.lk.ruler.band")


def _js():
    return _read(V3 / "pages-market.js")


def test_man_ve_4_khoi_tuan():
    js = _js()
    for block in ("topics", "budget", "fields", "areas"):
        assert re.search(r"data-wk-block=\\?[\"']%s" % block, js) or f'data-wk-block="{block}"' in js, block


def test_man_lay_chu_khoi_tu_bang_cau():
    js = _js()
    missing = [k for k in BLOCK_KEYS if f"'{k}'" not in js and f'"{k}"' not in js]
    assert not missing, missing


def test_man_khong_viet_cung_chu_khoi_moi():
    js = _js()
    table = _table()
    for k in ("mk2.wk.budget", "mk2.wk.fields", "mk2.wk.areas", "mk2.wk.fields.ask", "mk2.wk.fields.has",
              "mk2.wk.areas.demand", "mk2.wk.areas.supply", "mk2.wk.foot"):
        assert table[k] not in js, f"chữ của {k} phải lấy từ market-copy.js, không viết cứng"
    for word in ("Khách chịu trả", "Tin đăng có ghi", "Khách nêu khu", "Phần tin đăng", "Phần lớn tin chào"):
        assert word not in js, word


def test_man_co_thuoc_gia_kieu_mau_08():
    js = _js()
    assert "mk3-ruler" in js and "<svg" in js


def test_net_bieu_do_dung_token_mark_khong_hex():
    css = _read(V3 / "market3.css")
    js = _js()
    for name, text in (("market3.css", css), ("pages-market.js", js)):
        assert not HEX.search(text), (name, HEX.search(text).group(0))
    assert "mk3-bar" in js
    decl = " ".join(body for sel, body in re.findall(r"([^{}]*)\{([^{}]*)\}", css) if "mk3-bar" in sel)
    assert "var(--acc-blue-mark)" in decl, "chuỗi khách: --acc-blue-mark"
    assert "var(--acc-orange-mark)" in decl, "chuỗi tin đăng: --acc-orange-mark"
    ruler = " ".join(body for sel, body in re.findall(r"([^{}]*)\{([^{}]*)\}", css) if "mk3-ruler" in sel)
    assert "--acc-blue-mark" in ruler and "--acc-orange-mark" in ruler
    for body in re.findall(r"\{([^{}]*)\}", css):
        for m in re.finditer(r"var\((--[a-z0-9-]+)", body):
            assert not m.group(1).startswith("--tg-theme"), m.group(1)   # không dùng màu theme người dùng
