"""Bản tin thị trường: hàm thuần sinh thẻ «Nên làm» + mũi tên giá tuần.

Đặc tả: docs/design/market-bulletin-spec-2026-12-11.md mục 4 và 7. Luật gốc: ui/market-bulletin-2026-12-10/cau.md
«Luật sinh thẻ», «Tab Số liệu». Số mẫu tính tay trong tests/market_bulletin_fixture.py.
Đỏ tới khi có db/market/store.py, cards.py, stats.py (lô L2).
"""
import copy
import importlib
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import market_bulletin_fixture as F  # noqa: E402


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"thiếu module {name} (đặc tả mục 11): {e}")


@pytest.fixture
def market(tmp_path):
    def make(**kw):
        path = F.build_market_db(str(tmp_path / "market" / "market.db"), **kw)
        m = _mod("db.market.store").load_market(path)
        assert m is not None
        return m
    return make


def _cards(listings, m, **params):
    mod = _mod("db.market.cards")
    p = dict(mod.PARAMS)
    p.update(params)
    return mod.cards(listings, m, params=p)


def _kinds(cards):
    return [c["kind"] for c in cards]


def test_params_hold_the_rule_thresholds_from_cau_md():
    p = _mod("db.market.cards").PARAMS
    assert p["MIN_BUDGET_N"] == 30 and p["STEP_BACK"] == 0.5 and p["STEP_GAIN_PTS"] == 5.0
    assert p["Z_MIN"] == 2.0 and p["LOW_N"] == 10 and p["MAX_CARDS"] == 5


def test_load_market_returns_none_when_file_missing(tmp_path):
    assert _mod("db.market.store").load_market(str(tmp_path / "nope" / "market.db")) is None


def test_load_market_parses_cells_and_meta(market):
    m = market()
    assert m["meta"]["data_day"] == F.DATA_DAY and m["meta"]["budget_window_days"] in ("90", 90)
    st2 = m["cells"][("Sơn Trà", "2")]
    assert st2["demand_budget_n"] == 52 and st2["demand_ge"][22.0] == 28.8 and st2["week_supply_le"][22.0] == 62.0
    assert m["trends"]["deposit"]["z"] == 2.3
    assert [i["kind"] for i in m["insights"]] == ["lease", "gap", "area", "foreign", "trend"]


def test_sample_broker_gets_the_five_cards_of_the_mock_in_order(market):
    cards = _cards(F.broker_listings(), market())
    assert _kinds(cards) == ["price", "threshold", "fields", "send", "post"]
    assert [c["n"] for c in cards] == [1, 2, 3, 4, 5]


def test_price_card_numbers_match_hand_counts(market):
    c = _cards(F.broker_listings(), market())[0]
    assert c["listing_ids"] == ["tg:aaaaaaaaaaa1"]
    n = c["nums"]
    assert (n["share"], n["budget_n"], n["week_le"], n["week_n"]) == (28.8, 52, 62.0, 100)
    assert (n["share_all"], n["lower_price"], n["share_all_lower"]) == (26.9, 20.0, 39.4)
    assert c["target"] == "/listings/tg:aaaaaaaaaaa1/edit?field=price_vnd"
    assert c["low_data"] is False
    assert "2PN Võ Nguyên Giáp" in c["title"] and "22 tr" in c["title"]
    assert "52" in c["sure"]


def _one(dist, bed, price, fields=None):
    return [{"id": "tg:bbbbbbbbbbb1", "title": "Căn thử", "price_m": price, "bed": bed, "district": dist,
             "fields": fields or {"wifi": True, "quiet": True, "lease_term": True, "deposit": True}}]


def test_price_card_needs_30_clients_with_budget_29_is_not_enough(market):
    m = market(trends={})
    assert "price" not in _kinds(_cards(_one("Thanh Khê", "2", 15.0), m))   # 29 khách, 0 % đủ ngân sách
    assert "price" in _kinds(_cards(_one("Cẩm Lệ", "2", 15.0), m))          # 30 khách, 0 % đủ ngân sách


def test_no_price_card_when_most_clients_can_afford(market):
    # Ngũ Hành Sơn studio 8,5 tr: 55 % khách đủ ngân sách -> không phải giá cao.
    cards = _cards(_one("Ngũ Hành Sơn", "studio", 8.5), market(trends={}))
    assert "price" not in _kinds(cards)


def test_price_off_the_half_million_grid_makes_no_price_card(market):
    # 22,3 tr không có trên lưới 0,5 tr: không nội suy, không làm tròn.
    assert "price" not in _kinds(_cards(_one("Sơn Trà", "2", 22.3), market(trends={})))


def test_threshold_card_when_half_million_step_gains_five_points(market):
    cards = _cards(F.broker_listings(), market())
    c = next(c for c in cards if c["kind"] == "threshold")
    assert c["listing_ids"] == ["tg:aaaaaaaaaaa2"]
    n = c["nums"]
    assert (n["price"], n["new_price"], n["share_old"], n["share_new"], n["base_n"]) == (8.5, 8.0, 41.1, 49.2, 197)
    assert n["week_median"] == 8.0
    assert c["target"] == "/listings/tg:aaaaaaaaaaa2/edit?field=price_vnd"


def test_threshold_gain_below_five_points_makes_no_card(market):
    m = market(trends={})
    cells = F.default_cells()
    # 2PN 22 -> 21,5: không ai có ngân sách đúng 21,5 nên tăng 0 điểm.
    assert "threshold" not in _kinds(_cards(_one("Sơn Trà", "2", 22.0), m))
    # Biên: dựng ô studio tăng đúng 4,9 điểm -> không thẻ; 5,0 điểm -> có thẻ.
    for budgets, expect in ((F.rep((51, 10), (49, 8), (900, 6)), False), (F.rep((50, 10), (50, 8), (900, 6)), True)):
        cells2 = copy.deepcopy(cells)
        cells2[("Tất cả", "studio")]["budgets"] = budgets
        gain = round(100 * (budgets.count(10) + budgets.count(8)) / len(budgets), 1) - round(100 * budgets.count(10) / len(budgets), 1)
        m2 = market(cells=cells2, trends={})
        got = "threshold" in _kinds(_cards(_one("Ngũ Hành Sơn", "studio", 8.5), m2))
        assert got is expect, (gain, budgets.count(8))


def test_one_listing_gets_at_most_one_price_family_card(market):
    # Căn studio 8,5 tr ở ô có 30+ khách mà đa số không đủ ngân sách -> cả price lẫn threshold đều thoả;
    # đặc tả mục 4: chỉ giữ threshold.
    cells = F.default_cells()
    cells[("Ngũ Hành Sơn", "studio")]["budgets"] = F.rep((10, 10), (10, 8), (20, 6))
    cards = _cards(_one("Ngũ Hành Sơn", "studio", 8.5), market(cells=cells, trends={}))
    fam = [c["kind"] for c in cards if c["kind"] in ("price", "threshold")]
    assert fam == ["threshold"]


def test_fields_card_lists_top_two_missing_topics_and_listings(market):
    c = next(c for c in _cards(F.broker_listings(), market()) if c["kind"] == "fields")
    assert c["nums"]["topics"] == ["wifi", "quiet"]          # lease_term được hỏi nhiều hơn nhưng không căn nào thiếu
    assert sorted(c["listing_ids"]) == ["tg:aaaaaaaaaaa1", "tg:aaaaaaaaaaa2"]
    assert c["nums"]["foreign_n"] == 242 and c["nums"]["ask_pct"]["wifi"] == 26.0
    assert c["target"] == "/listings?ids=tg:aaaaaaaaaaa1,tg:aaaaaaaaaaa2"


def test_fields_card_one_listing_opens_its_edit_form(market):
    lst = _one("Sơn Trà", "2", 30.0, fields={"wifi": False, "quiet": True, "lease_term": True, "deposit": True})
    c = next(c for c in _cards(lst, market(trends={})) if c["kind"] == "fields")
    # tên trường của form sửa căn cho wifi: [chưa kiểm] (đặc tả mục 3.2), chỉ ghim đường dẫn tới form của đúng căn.
    assert c["target"].startswith("/listings/tg:bbbbbbbbbbb1/edit?field=")


def test_fields_card_skipped_when_market_already_lists_the_field(market):
    week = F.default_week()
    week[(F.WEEK_START, "field_pct", "wifi")] = (10.1, 15545)       # > 10 % tin đã ghi wifi
    week[(F.WEEK_START, "foreign_topic_pct", "quiet")] = (19.9, 242)  # < 20 % khách hỏi yên tĩnh
    week[(F.WEEK_START, "foreign_topic_pct", "lease_term")] = (19.9, 242)
    lst = _one("Sơn Trà", "2", 30.0, fields={"wifi": False, "quiet": False, "lease_term": False, "deposit": True})
    assert "fields" not in _kinds(_cards(lst, market(week=week, trends={})))


def test_send_card_low_data_footer_when_under_ten_client_posts(market):
    c = next(c for c in _cards(F.broker_listings(), market()) if c["kind"] == "send")
    assert c["listing_ids"] == ["tg:aaaaaaaaaaa3"]
    assert (c["nums"]["cheaper_pct"], c["nums"]["week_demand_n"], c["nums"]["week_median"]) == (62.0, 4, 12.0)
    assert c["low_data"] is True and "ít số" in c["sure"] and "4" in c["sure"]
    assert c["target"] == "/listings/tg:aaaaaaaaaaa3/clients"


def test_send_card_not_when_clients_search_that_cell_a_lot(market):
    cells = F.default_cells()
    cells[("Hải Châu", "1")]["demand_week_n"] = 10
    assert "send" not in _kinds(_cards(_one("Hải Châu", "1", 10.0), market(cells=cells, trends={})))


def test_trend_card_needs_rising_z_at_least_two(market):
    lst = _one("Thanh Khê", "2", 30.0)
    for z, pct, prev, expect in ((2.0, 10.5, 6.0, True), (1.99, 10.5, 6.0, False), (-2.5, 6.0, 10.5, False)):
        m = market(trends={"deposit": (pct, prev, z, 411, 397)})
        cards = [c for c in _cards(lst, m) if c["kind"] == "post"]
        assert bool(cards) is expect, z
        if cards:
            assert cards[0]["target"] == "/tools/marketing"
            assert (cards[0]["nums"]["pct"], cards[0]["nums"]["prev_pct"]) == (10.5, 6.0)


def test_trend_without_an_approved_card_sentence_makes_no_card(market):
    # lease_term tăng, z = 2,0 nhưng bảng câu chỉ có thẻ bài đăng cho «cọc».
    m = market(trends={"lease_term": (57.0, 50.0, 2.0, 411, 397)})
    assert "post" not in _kinds(_cards(_one("Thanh Khê", "2", 30.0), m))


def test_zero_cards_and_missing_market_give_empty_list(market):
    m = market(trends={})
    assert _cards(_one("Liên Chiểu", "2", 15.0), m) == []      # không có ô dữ liệu nào
    assert _cards(F.broker_listings(), None) == []
    assert _cards([], m) == []


def test_cards_are_capped_at_max_cards(market):
    lst = [{"id": "tg:c%011d" % i, "title": "Căn %d" % i, "price_m": 15.0, "bed": "2", "district": "Cẩm Lệ",
            "fields": {"wifi": True, "quiet": True, "lease_term": True, "deposit": True}} for i in range(8)]
    cards = _cards(lst, market())
    assert len(cards) == 5 and [c["n"] for c in cards] == [1, 2, 3, 4, 5]


def test_cards_function_is_pure(market):
    m = market()
    lst = F.broker_listings()
    before = (copy.deepcopy(lst), repr(m))
    a = _cards(lst, m)
    b = _cards(lst, m)
    assert a == b and (lst, repr(m)) == before


# ---------------------------------------------------------------- mũi tên giá tuần (đặc tả mục 7)

def test_price_arrow_none_for_the_real_2pn_case_of_22_28_11():
    arrow = _mod("db.market.stats").price_arrow
    # cùng dữ liệu mẫu: +0,25 tr, KTC Welch [−0,35; +0,86] (tính tay 11/12)
    assert arrow(F.NOISE_THIS, F.NOISE_PREV) is None
    # cận dưới dương thì có mũi tên: +0,50 tr, KTC [+0,19; +0,80]
    assert arrow(F.rep((400, 15), (500, 20), (414, 25)), F.rep((420, 15), (480, 19), (401, 25))) == "up"


def test_price_arrow_up_and_down_when_ci_excludes_zero():
    arrow = _mod("db.market.stats").price_arrow
    rnd = random.Random(7)
    base = [rnd.gauss(20, 4) for _ in range(800)]
    up = [x + 2 for x in base]
    assert arrow(up, base) == "up"
    assert arrow(base, up) == "down"


def test_price_arrow_none_when_a_side_has_fewer_than_30_offers():
    arrow = _mod("db.market.stats").price_arrow
    assert arrow([30.0] * 29, [10.0] * 500) is None
