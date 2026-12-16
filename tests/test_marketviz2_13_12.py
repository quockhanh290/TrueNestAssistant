"""MARKETVIZ2 13/12: tab Thị trường + Số liệu vẽ lại kiểu A (Khanh duyệt 13/12) — test chấp nhận.

Nguồn: market-viz2-13-12/README.md mục 4 (39 câu «Duyệt nguyên văn bảng») + popup 13/12 đổi khối Khu sang thước
«khách trên 100 tin» (thay câu 11, «Tin ở đây» của câu 20, câu 37, câu 38, nhãn demand/supply, mk2.ins.area.why).
"""
import os
import re
import sys
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_market_bulletin_api import MarketCase, A, F, _mod  # noqa: E402
from test_market_bulletin_weekly import weekly_week, M, W  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
HEX = re.compile(r"#[0-9a-fA-F]{3,6}\b")

# Nguyên văn duyệt: số dòng README -> (khoá, vi, en). Dòng 11, 37 là câu mới của popup; dòng 20 bỏ «Tin ở đây»,
# dòng 38 thay bằng nhãn «Khách / 100 tin» (mk3.area.bar).
APPROVED = {
    1: ("mk3.week.label", "Tuần {week} so với tuần trước", "Week {week} vs the week before"),
    2: ("mk3.week.lead", "Khách tìm nhà {tăng/giảm} {d_pct}, tin cho thuê mới {tăng/giảm} {s_pct}.",
        "Renters searching {rose/fell} {d_pct}; new rental listings {rose/fell} {s_pct}."),
    3: ("mk3.week.prev", "tuần trước {n}", "last week {n}"),
    4: ("mk3.week.days", "{label} · 7 ngày", "{label} · 7 days"),
    5: ("mk3.ins.lease.lead", "Cứ 10 khách thì {ask10} người hỏi thời hạn thuê, nhưng {field10} trong 10 tin có ghi.",
        "Of every 10 renters, {ask10} ask about the lease term, but {field10} in 10 listings mention it."),
    6: ("mk3.x10.under1", "chưa tới 1", "fewer than 1"),
    7: ("mk3.ins.lease.src", "Khách nhắc {ask_pct} · tin ghi khoảng {field_pct} · {n} bài khách tuần này",
        "Renters mention {ask_pct} · listings about {field_pct} · {n} renter posts this week"),
    8: ("mk3.ins.gap.label", "Căn {bed_label}", "{bed_label} homes"),
    9: ("mk3.ins.gap.lead", "Khách trả khoảng {budget_median} tr, tin chào {supply_median} tr: lệch {gap} tr.",
        "Renters pay about {budget_median}M, listings ask {supply_median}M: a {gap}M gap."),
    10: ("mk3.ins.gap.src", "Trung vị · chỉ {share_ge} khách đủ {supply_median} tr · {n} khách ghi ngân sách",
         "Medians · only {share_ge} of renters can pay {supply_median}M · {n} renters gave a budget"),
    11: ("mk3.ins.area.lead", "Cứ 100 tin ở {district} có {k} khách đang tìm — cao nhất thành phố.",
         "Every 100 listings in {district} have {k} clients looking — the highest in the city."),
    12: ("mk3.ins.area.src", "Một khách có thể nêu nhiều khu", "One renter can name several areas"),
    13: ("mk3.ins.foreign.label", "Khách nước ngoài", "Foreign renters"),
    14: ("mk3.ins.foreign.lead", "Cứ 10 khách nước ngoài thì {wifi10} người hỏi wifi, nhưng {field10} trong 10 tin ghi wifi.",
         "Of every 10 foreign renters, {wifi10} ask about wifi, but {field10} in 10 listings mention it."),
    15: ("mk3.ins.foreign.src", "{foreign_pct} bài khách viết tiếng nước ngoài",
         "{foreign_pct} of renter posts are in a foreign language"),
    16: ("mk3.ins.foreign.rows", "Hỏi wifi / Hỏi yên tĩnh / Hỏi chỗ làm việc / Tin ghi wifi",
         "Ask about wifi / Ask about quiet / Ask about a workspace / Listings mention wifi"),
    17: ("mk3.ins.trend.lead", "Khách nhắc tới {topic} tăng từ {prev_pct} lên {pct} trong một tuần.",
         "Renters mentioning {topic} rose from {prev_pct} to {pct} in one week."),
    18: ("mk3.ins.trend.src", "Mức tăng vượt ngưỡng ngẫu nhiên", "More than random variation"),
    19: ("mk3.ins.link", "Việc số {n}", "Task {n}"),
    20: ("mk3.bars.ask", "Khách hỏi", "Renters ask"),
    "20b": ("mk3.bars.has", "Tin có ghi", "Listings mention"),
    "20/38": ("mk3.area.bar", "Khách / 100 tin", "Clients / 100 listings"),
    21: ("mk3.lk.label", "{bed_label} · {district}", "{bed_label} · {district}"),
    22: ("mk3.lk.lead", "Tin chào {supply_median} tr, khách trả {demand_median} tr: lệch {gap} tr.",
         "Listings ask {supply_median}M, renters pay {demand_median}M: a {gap}M gap."),
    23: ("mk3.lk.src", "Giá chào: {n} tin, 30 ngày · khách: {k} người ghi ngân sách, 90 ngày",
         "Asking: {n} listings, 30 days · renters: {k} gave a budget, 90 days"),
    24: ("mk3.lk.levels.label", "Đặt giá này thì bao nhiêu khách đủ tiền", "At this price, how many renters can pay"),
    25: ("mk3.lk.levels.lead", "Chào {p1} tr: {x1}/10 khách đủ tiền. Chào {p2} tr: {x2}/10.",
         "At {p1}M: {x1}/10 renters can pay. At {p2}M: {x2}/10."),
    26: ("mk3.lk.cmp.lead", "Rẻ nhất ở {districts}: {price} tr.", "Cheapest in {districts}: {price}M."),
    27: ("mk3.lk.cmp.few", "{district}: chưa đủ 30 khách ghi ngân sách nên không hiện khách trả",
         "{district}: fewer than 30 renters gave a budget, so renter pay isn't shown"),
    28: ("mk3.lk.legend", "Giá chào trung vị / Phần lớn tin / Khách trả / Phần lớn tin chào {range} tr",
         "Median asking / Most listings / Renters pay / Most listings ask {range}M"),
    29: ("mk3.wk.price.lead", "Giá {bed_label} {tăng/giảm} {pct}: {prev} tr lên {this} tr. {bed2} {tăng/giảm} {pct2}.",
         "{bed_label} prices {rose/fell} {pct}: {prev}M to {this}M. {bed2} {rose/fell} {pct2}."),
    30: ("mk3.wk.price.src", "{n} tin căn hộ và studio tuần này", "{n} apartment and studio listings this week"),
    31: ("mk3.wk.price.legend", "Tuần trước / Tuần này / {bed_label}: tuần trước ít tin",
         "Last week / This week / {bed_label}: few listings last week"),
    32: ("mk3.wk.topics.lead", "{topic} được nhắc nhiều nhất: {pct} khách.", "{topic} comes up most: {pct} of renters."),
    33: ("mk3.wk.topics.src", "▲ ▼ tăng, giảm vượt ngưỡng ngẫu nhiên so tuần trước",
         "▲ ▼ rise or fall beyond random variation vs last week"),
    34: ("mk3.wk.budget.lead", "Khách trả thấp hơn giá chào ở mọi loại phòng; lệch nhiều nhất {bed_label}: {gap} tr.",
         "Renters pay less than asking for every home size; the biggest gap is {bed_label}: {gap}M."),
    35: ("mk3.wk.budget.few", "{bed_label}: chỉ {n} khách, chưa đủ để dựa vào",
         "{bed_label}: only {n} renters, not enough to rely on"),
    36: ("mk3.wk.fields.lead", "Khách hỏi {topics} nhiều hơn số tin ghi từ {lo} tới {hi} lần.",
         "Renters ask about {topics} {lo} to {hi} times more often than listings mention them."),
    37: ("mk3.wk.areas.lead", "Số khách đang tìm trên mỗi 100 tin, theo khu.", "Clients looking per 100 listings, by area."),
    39: ("mk3.wk.section", "Tuần {week} so với {prev_week}", "Week {week} vs {prev_week}"),
}
AREA_WHY = ("Nhiều khách tìm mà ít tin, căn ở đây dễ cho thuê hơn.", "More clients than listings here, so homes rent faster.")
AREA_TITLE = ("{district}: nhiều khách, ít tin", "{district}: many renters, few listings")


def C():
    return _mod("db.market.copy")


def _read(name):
    return (V3 / name).read_text(encoding="utf-8")


# ------------------------------------------------------------------ câu nguyên văn

def test_du_cau_duyet_vi_en_dung_nguyen_van():
    c = C()
    bad = {k: (c.MARKET_TEXT.get(k), c.MARKET_TEXT_EN.get(k)) for k, vi, en in APPROVED.values()
           if c.MARKET_TEXT.get(k) != vi or c.MARKET_TEXT_EN.get(k) != en}
    assert not bad, bad
    assert (c.MARKET_TEXT["mk2.ins.area.why"], c.MARKET_TEXT_EN["mk2.ins.area.why"]) == AREA_WHY
    assert (c.MARKET_TEXT["mk2.ins.area.title"], c.MARKET_TEXT_EN["mk2.ins.area.title"]) == AREA_TITLE


def test_khong_con_khoa_thuoc_cu_cua_khu():
    c = C()
    mk3 = {k for k in c.MARKET_TEXT if k.startswith("mk3.")}
    assert mk3 == {k for k, _, _ in APPROVED.values()}          # không thêm câu tự đặt, không sót câu duyệt
    for gone in ("mk3.bars.here", "mk3.wk.areas.src", "mk2.wk.areas.demand", "mk2.wk.areas.supply"):
        assert gone not in c.MARKET_TEXT and gone not in c.MARKET_TEXT_EN, gone


def test_market_copy_js_sinh_lai():
    assert _read("market-copy.js") == C().render_js()


# ------------------------------------------------------------------ thước khu = khách / 100 tin (tính tay)

def _week(extra=None):
    w = {(m, d): {"value": v, "n": n} for (ws, m, d), (v, n) in weekly_week().items() if ws == W}
    for (m, d), (v, n) in (extra or {}).items():
        w[(m, d)] = {"value": v, "n": n}
    return w


def test_thuoc_khu_tinh_tay():
    ins = _mod("db.market.insights")
    rows = ins.area_rows(_week())
    # Sơn Trà: 63% × 169 = 106,47 -> 106 khách; 29% × 15.545 = 4.508 tin; 106 / 4.508 × 100 = 2,35 -> 2,4
    # Ngũ Hành Sơn: 91 / 5.596 = 1,63 · Hải Châu: 37 / 2.487 = 1,49 · Thanh Khê: 17 / 1.865 = 0,91
    assert [(r["district"], r["clients"], r["listings"], r["k"]) for r in rows] == [
        ("Sơn Trà", 106, 4508, 2.4), ("Ngũ Hành Sơn", 91, 5596, 1.6), ("Hải Châu", 37, 2487, 1.5), ("Thanh Khê", 17, 1865, 0.9)]


def test_thuoc_moi_chon_khac_thuoc_cu_va_can_5_khach():
    ins = _mod("db.market.insights")
    # Liên Chiểu: 20% × 169 = 34 khách, 2% × 15.545 = 311 tin -> 10,9 khách / 100 tin (hiệu % chỉ 18 < Sơn Trà 34)
    # Cẩm Lệ: 2,4% × 169 = 4 khách / 16 tin = 25 -> bị loại vì < 5 khách
    w = _week({("district_demand_pct", "Liên Chiểu"): (20.0, 169), ("district_supply_pct", "Liên Chiểu"): (2.0, 15545),
                 ("district_demand_pct", "Cẩm Lệ"): (2.4, 169), ("district_supply_pct", "Cẩm Lệ"): (0.1, 15545)})
    rows = ins.area_rows(w)
    assert rows[0]["district"] == "Liên Chiểu" and rows[0]["k"] == 10.9
    assert "Cẩm Lệ" not in [r["district"] for r in rows]
    picked = ins.select_insights(w, {}, {})
    area = next(i for i in picked if i["kind"] == "area")
    assert area["params"]["district"] == "Liên Chiểu"
    # biên: đúng 5 khách thì được (2,96% × 169 = 5,0)
    w5 = _week({("district_demand_pct", "Cẩm Lệ"): (2.96, 169), ("district_supply_pct", "Cẩm Lệ"): (0.1, 15545)})
    assert "Cẩm Lệ" in [r["district"] for r in ins.area_rows(w5)]


def test_khong_khu_nao_du_5_khach_thi_khong_the():
    ins = _mod("db.market.insights")
    w = {k: v for k, v in _week().items() if k[0] != "district_demand_pct"}
    for d in ("Sơn Trà", "Ngũ Hành Sơn"):
        w[("district_demand_pct", d)] = {"value": 2.0, "n": 169}      # 3 khách
    assert ins.area_rows(w) == []
    assert "area" not in [i["kind"] for i in ins.select_insights(w, {}, {})]


# ------------------------------------------------------------------ API: thứ tự khối, câu, màu

class TestBlocks(MarketCase):
    def body(self, lang=None, **kw):
        self.build(week=kw.pop("week", weekly_week()), **kw)
        body, code = _mod("api_market").get_market_api(A, now=__import__("test_market_bulletin_api").NOW, lang=lang)
        self.assertEqual(code, 200)
        return body

    def test_thu_tu_khoi_tab_thi_truong(self):
        blocks = self.body()["market"]["blocks"]
        self.assertEqual([b["kind"] for b in blocks], ["week", "lease", "gap", "area", "foreign", "trend"])

    def test_thu_tu_khoi_tab_so_lieu(self):
        stats = self.body()["stats"]
        self.assertEqual([b["kind"] for b in stats["lookup"]["blocks"]], ["lk_price", "lk_levels", "lk_compare"])
        self.assertEqual([b["kind"] for b in stats["weekly"]["blocks"]],
                         ["wk_price", "wk_topics", "wk_budget", "wk_fields", "wk_areas"])
        self.assertEqual(stats["weekly"]["section"], "Tuần 23–29/11 so với 16–22/11")

    def test_cau_tab_thi_truong_vi(self):
        by = {b["kind"]: b for b in self.body()["market"]["blocks"]}
        # 411/397 = +3,5% ; 15.545/17.051 = −8,8%
        self.assertEqual(by["week"]["lead"], "Khách tìm nhà tăng 3,5%, tin cho thuê mới giảm 8,8%.")
        self.assertEqual(by["week"]["label"], "Tuần 23–29/11 so với tuần trước")
        self.assertEqual(by["lease"]["lead"], "Cứ 10 khách thì 6 người hỏi thời hạn thuê, nhưng chưa tới 1 trong 10 tin có ghi.")
        self.assertEqual(by["gap"]["lead"], "Khách trả khoảng 16 tr, tin chào 20 tr: lệch 4 tr.")
        self.assertEqual(by["area"]["label"], "Sơn Trà: nhiều khách, ít tin")
        self.assertEqual(by["area"]["lead"], "Cứ 100 tin ở Sơn Trà có 2,4 khách đang tìm — cao nhất thành phố.")
        self.assertEqual(by["area"]["why"], AREA_WHY[0])
        self.assertEqual(by["foreign"]["lead"], "Cứ 10 khách nước ngoài thì 3 người hỏi wifi, nhưng chưa tới 1 trong 10 tin ghi wifi.")
        self.assertEqual(by["trend"]["lead"], "Khách nhắc tới cọc tăng từ 6,0% lên 10,5% trong một tuần.")

    def test_cau_tab_thi_truong_en(self):
        by = {b["kind"]: b for b in self.body(lang="en")["market"]["blocks"]}
        self.assertEqual(by["week"]["lead"], "Renters searching rose 3.5%; new rental listings fell 8.8%.")
        self.assertEqual(by["area"]["lead"], "Every 100 listings in Son Tra have 2.4 clients looking — the highest in the city.")
        self.assertEqual(by["area"]["why"], AREA_WHY[1])
        self.assertEqual([r["label"] for r in by["area"]["viz"]["rows"]], ["Son Tra", "Ngu Hanh Son", "Hai Chau", "Thanh Khe"])

    def test_khoi_khu_so_lieu_cung_thuoc(self):
        wk = {b["kind"]: b for b in self.body()["stats"]["weekly"]["blocks"]}["wk_areas"]
        self.assertEqual(wk["lead"], "Số khách đang tìm trên mỗi 100 tin, theo khu.")
        self.assertEqual([(r["label"], r["text"]) for r in wk["viz"]["rows"]],
                         [("Sơn Trà", "2,4"), ("Ngũ Hành Sơn", "1,6"), ("Hải Châu", "1,5"), ("Thanh Khê", "0,9")])
        self.assertEqual(wk["viz"]["legend"], [{"tone": "o", "text": "Khách / 100 tin"}])

    def test_mau_khach_cam_tin_xanh(self):
        body = self.body()
        by = {b["kind"]: b for b in body["market"]["blocks"]}
        self.assertEqual([r["tone"] for r in by["lease"]["viz"]["rows"]], ["o", "b"])
        self.assertEqual([r["tone"] for r in by["foreign"]["viz"]["rows"]], ["o", "o", "o", "b"])
        self.assertEqual([(d["v"], d["tone"]) for d in by["gap"]["viz"]["dots"]], [(16.0, "o"), (20.0, "b")])
        self.assertEqual([r["tone"] for r in by["area"]["viz"]["rows"]], ["o", "n", "n", "n"])   # khu đầu cam, còn lại trung tính
        st = {b["kind"]: b for b in body["stats"]["lookup"]["blocks"] + body["stats"]["weekly"]["blocks"]}
        price = st["lk_price"]["viz"]["dots"]
        self.assertEqual({d["tone"] for d in price if d["label"].startswith("Khách")}, {"o"})
        self.assertEqual({d["tone"] for d in price if d["label"].startswith("Giá chào")}, {"b"})
        for row in st["wk_budget"]["viz"]["rows"]:
            self.assertEqual([d["tone"] for d in row["dots"]], ["o", "b"])
        for row in st["wk_fields"]["viz"]["rows"]:
            self.assertEqual([d["tone"] for d in row["dots"]], ["b", "o"])
            self.assertGreater(row["dots"][1]["v"], row["dots"][0]["v"])       # chấm cam là khách nhắc (lớn hơn)

    def test_khong_khu_du_5_khach_thi_bo_khoi_khu_ca_hai_tab(self):
        w = weekly_week()
        for d in ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê"):
            w[(W, "district_demand_pct", d)] = M(1.0, 169)        # 2 khách
        body = self.body(week=w)
        self.assertNotIn("area", [b["kind"] for b in body["market"]["blocks"]])
        self.assertNotIn("wk_areas", [b["kind"] for b in body["stats"]["weekly"]["blocks"]])


# ------------------------------------------------------------------ màn (kiểm tĩnh)

def test_man_khong_con_bang_cu():
    js, css = _read("pages-market.js"), _read("market3.css")
    for old in ("<table", "mk3-wk-table", "mk3-table", "data-wk-block", "mk3-ins", "mk3-ruler", "mk3-stat-grid", "mk3-stat\""):
        assert old not in js, old
    for old in ("mk3-wk-table", ".mk3-table", ".mk3-ruler", ".mk3-ins"):
        assert old not in css, old


def test_man_ve_khoi_tu_may_chu_va_giu_4_trang_thai():
    js = _read("pages-market.js")
    assert "market.blocks" in js and "lookup.blocks" in js and "weekly.blocks" in js
    for viz in ("'tiles'", "'bars'", "'track'", "'cols'", "'ruler'", "'levels'", "'rows'", "'top'"):
        assert viz in js, viz
    assert "UI.load(" in js and "chua_ve" in js and "status === 401" in js and "data-retry" in js
    assert "fetch(" not in js and "window.Telegram" not in js and "location." not in js


def test_the_khach_thieu_chut_tien_dung_luat_mau():
    js = _read("pages-market.js")
    assert "{ v: n.budget, cls: 'is-o'" in js and "{ v: n.price, cls: 'is-b'" in js


def test_mau_qua_token_khong_ma_hex():
    css, tokens = _read("market3.css"), _read("tokens.css")
    assert not HEX.search(css) and not HEX.search(_read("pages-market.js"))
    assert "--mk-client:var(--acc-orange-mark)" in tokens and "--mk-listing:var(--acc-blue-mark)" in tokens
    rules = dict((sel.strip(), body) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css))
    assert "var(--mk-client)" in rules[".mk4-bars .mk3-bar__tr i.t-o"]
    assert "var(--mk-listing)" in rules[".mk4-bars .mk3-bar__tr i.t-b"]
    assert "var(--mk-neutral)" in rules[".mk4-bars .mk3-bar__tr i.t-n"]
    assert "var(--mk-client)" in rules[".mk4-rows .d.t-o"] and "var(--mk-client)" in rules[".mk4-ruler .dot.t-o"]
