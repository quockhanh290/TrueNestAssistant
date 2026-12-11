"""Bản tin thị trường: API /api/market và /api/market/lookup (đặc tả mục 5).

Premium đủ ba tab; Free chỉ việc số 1, cắt ở máy chủ; 401; chưa có số -> «chua_ve»; computed_at; nhật ký thẻ.
Đỏ tới khi có webapp/api_market.py + route trong webapp/server.py + cổng "market" trong db/gate.py (lô L3).
"""
import datetime as dt
import importlib
import json
import os
import sqlite3
import sys
from unittest.mock import patch

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_backend_hardening import HTTPCase, A, B  # noqa: E402  (đặt sys.path cho webapp/, DB tạm mỗi test)
import market_bulletin_fixture as F  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import vntime  # noqa: E402
import server  # noqa: E402

NOW = dt.datetime(2026, 11, 29, 8, 5, tzinfo=vntime.VN_TZ)   # Chủ nhật; data_day mẫu = 28/11 = hôm qua


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"thiếu module {name} (đặc tả mục 11): {e}")


class MarketCase(HTTPCase):
    def setUp(self):
        super().setUp()
        self.market_path = os.path.join(self.tmp, "market", "market.db")
        self._p_env = patch.dict(os.environ, {"MARKET_DB_PATH": self.market_path})
        self._p_env.start()
        self._p_unl = patch.object(config, "UNLIMITED_TELEGRAM_IDS", set(), create=True)
        self._p_unl.start()
        for uid in (A, B):
            db.get_or_create_broker(uid, f"u{uid}", f"Broker {uid}")
            db.create_listing(uid, raw_text="2PN Võ Nguyên Giáp", status="submitted",
                              parsed={"price_vnd": 22_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                              photo_file_ids=["p1"])
            db.create_listing(uid, raw_text="Sông Hàn Residence 1PN", status="submitted",
                              parsed={"price_vnd": 10_000_000, "bedrooms": 1, "district": "Hải Châu"},
                              photo_file_ids=["p2"])
        db.set_tier(A, "premium")          # A Premium, B Miễn phí

    def tearDown(self):
        self._p_unl.stop()
        self._p_env.stop()
        super().tearDown()

    def build(self, **kw):
        return F.build_market_db(self.market_path, **kw)

    def get(self, broker, now=NOW):
        body, code = _mod("api_market").get_market_api(broker, now=now)
        self.assertEqual(code, 200, body)
        json.dumps(body)   # thân phải ra JSON được
        return body


class TestMarketApi(MarketCase):
    def test_market_is_a_premium_gate_feature_with_vietnamese_name(self):
        from db import gate
        self.assertEqual(gate.FEATURE_TIER.get("market"), "premium")
        self.assertEqual(gate.FEATURE_NAME_VI.get("market"), "Bản tin thị trường")

    def test_premium_gets_all_three_tabs_and_computed_at(self):
        self.build()
        body = self.get(A)
        self.assertEqual((body["status"], body["tier"]), ("ok", "premium"))
        self.assertTrue(body["computed_at"].startswith("2026-11-29T08:05"), body["computed_at"])
        self.assertEqual(body["data_day"], F.DATA_DAY)
        self.assertEqual(int(body["budget_window_days"]), 90)
        cards = body["todo"]["cards"]
        kinds = [c["kind"] for c in cards]
        self.assertIn("price", kinds)
        self.assertIn("post", kinds)
        self.assertEqual(kinds[0], "price")
        self.assertEqual(body["todo"]["locked_count"], 0)
        self.assertIsNone(body["locked"])
        self.assertIsNotNone(body["market"])
        self.assertIsNotNone(body["stats"])
        for c in cards:
            self.assertTrue(c["title"] and c["why"] and c["button"] and c["sure"] and c["target"].startswith("/"))

    def test_free_sees_only_card_one_and_the_rest_is_cut_on_the_server(self):
        self.build()
        full = self.get(A)["todo"]["cards"]
        self.assertGreaterEqual(len(full), 2)
        # cùng căn, cùng thị trường cho B để so: B có đúng các căn như A
        free = self.get(B)
        self.assertEqual(free["tier"], "free")
        self.assertEqual(len(free["todo"]["cards"]), 1)
        self.assertEqual(free["todo"]["locked_count"], len(full) - 1)
        self.assertIsNone(free["market"])
        self.assertIsNone(free["stats"])
        self.assertEqual(free["locked"]["error"], "tier_required")
        self.assertEqual(free["locked"]["feature"], "market")
        raw = json.dumps(free, ensure_ascii=False)
        for c in full[1:]:
            self.assertNotIn(c["why"], raw)
            self.assertNotIn(c["title"], raw)

    def test_no_market_file_means_numbers_not_in_yet(self):
        body = self.get(A)
        self.assertEqual(body["status"], "chua_ve")
        self.assertIsNone(body["todo"])
        self.assertIsNone(body["market"])
        self.assertIsNone(body["stats"])
        self.assertTrue(body["computed_at"].startswith("2026-11-29T08:05"))

    def test_stale_data_day_hides_todo_but_keeps_weekly_tabs_for_premium(self):
        self.build(data_day="2026-11-26")
        body = self.get(A)
        self.assertEqual(body["status"], "chua_ve")
        self.assertIsNone(body["todo"])
        self.assertIsNotNone(body["market"])
        self.assertEqual(body["data_day"], "2026-11-26")

    def test_market_tab_links_findings_to_cards_without_repeating_advice(self):
        self.build()
        body = self.get(A)
        num = {c["kind"]: c["n"] for c in body["todo"]["cards"]}
        links = {i["kind"]: i["link_card"] for i in body["market"]["items"]}
        self.assertEqual(links["gap"], num.get("price"))
        self.assertEqual(links["trend"], num.get("post"))
        self.assertIsNone(links["lease"])
        self.assertIsNone(links["area"])

    def test_weekly_price_table_has_no_arrow_for_noise(self):
        self.build()
        apt = self.get(A)["stats"]["weekly"]["apt"]
        self.assertEqual((apt["2"]["this"], apt["2"]["prev"]), (20.0, 19.0))
        self.assertIsNone(apt["2"]["arrow"])

    def test_shown_cards_are_logged_once_per_day(self):
        self.build()
        n = len(self.get(A)["todo"]["cards"])
        self.get(A)
        with sqlite3.connect(config.DB_PATH) as con:
            rows = con.execute("SELECT kind, channel, data_day FROM market_card_log WHERE broker_id = ?",
                               (A,)).fetchall()
        self.assertEqual(len(rows), n)
        self.assertEqual({r[1] for r in rows}, {"app"})
        self.assertEqual({r[2] for r in rows}, {F.DATA_DAY})


class TestMarketLookup(MarketCase):
    def lookup(self, broker, district, bed):
        return _mod("api_market").get_market_lookup_api(broker, district, bed, now=NOW)

    def test_lookup_numbers_for_son_tra_two_bedrooms(self):
        self.build()
        body, code = self.lookup(A, "Sơn Trà", "2")
        self.assertEqual(code, 200, body)
        self.assertEqual((body["supply_median"], body["supply_p25"], body["supply_p75"]), (20.0, 15.0, 25.0))
        self.assertEqual((body["demand_budget_n"], body["demand_median"]), (52, 16.0))
        self.assertEqual([l["price"] for l in body["levels"]], [14, 16, 18, 20, 22, 25])
        self.assertEqual([l["pct"] for l in body["levels"]], [71.2, 71.2, 40.4, 40.4, 28.8, 28.8])
        cmp = {r["district"]: r for r in body["compare"]}
        self.assertIsNone(cmp["Thanh Khê"]["demand_median"])     # 29 khách < 30: «ít khách»
        self.assertEqual(cmp["Cẩm Lệ"]["demand_median"], 12.0)

    def test_lookup_is_premium_only_and_validates_input(self):
        self.build()
        body, code = self.lookup(B, "Sơn Trà", "2")
        self.assertEqual(code, 403, body)
        self.assertEqual(body["feature"], "market")
        self.assertEqual(self.lookup(A, "Hội An", "2")[1], 400)
        self.assertEqual(self.lookup(A, "Sơn Trà", "9")[1], 400)


class TestMarketHttp(MarketCase):
    def test_routes_are_registered(self):
        for path in ("/api/market", "/api/market/lookup"):
            self.assertTrue(any(r.match("GET", path) is not None and not r.public for r in server.ROUTES), path)

    def test_unauthenticated_gets_json_401(self):
        status, data = self.req("GET", "/api/market", auth=False)
        self.assertEqual((status, data["error"]), (401, "unauthorized"))

    def test_authenticated_http_answers_200_with_computed_at(self):
        yday = (vntime.today() - dt.timedelta(days=1)).isoformat()
        self.build(data_day=yday)
        status, data = self.req("GET", "/api/market", broker=A)
        self.assertEqual(status, 200, data)
        self.assertEqual(data["status"], "ok")
        self.assertIn("computed_at", data)
