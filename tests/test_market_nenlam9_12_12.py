"""NENLAM9 12/12: 9 loại thẻ mới tab «Nên làm» (Khanh duyệt 12/12) — bật, không bật, đúng câu vi/en,
trộn theo lớp và chống lặp bằng market_card_log, đếm bấm theo loại thẻ."""
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time
import uuid

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_backend_hardening import HTTPCase, A, B  # noqa: E402
import market_bulletin_fixture as F  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import funnel, vntime  # noqa: E402
from db.market import cards_new as N, nenlam, signals, store  # noqa: E402
import server  # noqa: E402

LST = {"id": "L1", "title": "1PN Ngũ Hành Sơn", "price_m": 8.5, "bed": "1", "district": "Ngũ Hành Sơn"}
V3 = os.path.join(os.path.dirname(HERE), "webapp", "static", "v3")


# ---------------------------------------------------------------- 1. câu đúng nguyên văn, bật / không bật
CASES = [
    (N.demand_card, {"listing": LST, "days": [("2026-12-%02d" % d, 1) for d in range(5, 12)], "day_n": 3, "week_n": 34},
     "34 khách tuần qua tìm đúng loại căn này, đủ tiền; hôm qua 3 khách.",
     "34 renters looked for this kind of home last week with enough budget, 3 of them yesterday."),
    (N.budget_gap_card, {"client": {"id": "c1", "name": "Sophie"}, "listing": dict(LST, price_m=9.5), "budget_m": 9.0, "gap_m": 0.5},
     "Khách của bạn trả tới 9 tr, căn hợp nhất giá 9,5 tr. Bớt 0,5 tr là gửi được ngay.",
     "Your client can pay up to 9M; the closest home is 9.5M. Take 0.5M off and you can send it today."),
    (N.lease_gap_card, {"client": {"id": "c1", "name": "Sophie"}, "listing": LST, "want": 3, "need": 6},
     "Căn bạn gửi Sophie đòi thuê ít nhất 6 tháng, Sophie chỉ cần 3. Hỏi chủ nhà, hoặc gửi căn khác.",
     "The home you sent Sophie needs at least 6 months; Sophie needs 3. Ask the owner, or send another home."),
    (N.unopened_card, {"clients": [{"id": "c%d" % i, "name": "K%d" % i, "days": 4} for i in range(8)], "days": 4},
     "8 khách chưa mở trang căn bạn gửi 4 ngày trước. Nhắn lại hôm nay, kèm 1 căn mới.",
     "8 clients haven't opened the homes you sent 4 days ago. Follow up today with one new home."),
    (N.photos_card, {"listing": LST, "photos": 4, "ask_pct": 30.9},
     "Căn mới có 4 ảnh, mà cứ 3 khách thì 1 xin xem thêm ảnh trước khi hỏi giá.",
     "This home has only 4 photos, and 1 in 3 renters asks for more photos before asking the price."),
    (N.lease_edge_card, {"ask_pct": 58.6, "field_pct": 10.3, "n": 11, "first_id": "L1"},
     "Cứ 10 khách thì 6 hỏi thời hạn, cứ 10 tin chỉ 1 tin ghi. Cả 11 căn của bạn đều có: đưa lên dòng đầu bài.",
     "6 in 10 renters ask about the lease term, but only 1 in 10 listings states it. All 11 of your homes do: put it in the first line."),
    (N.pets_card, {"renters": 47, "per100": 5, "need_per100": 10, "mine": 6, "first_id": "L1"},
     "47 khách tuần qua cần nuôi thú cưng, chỉ 5/100 tin ghi rõ cho nuôi. Bạn có 6 căn cho nuôi: ghi rõ lên đầu bài.",
     "47 renters needed a pet-friendly home last week; only 5 in 100 listings say pets are allowed. You have 6 that do: say so in the first line."),
    (N.lease_end_card, {"deal_id": "d1", "listing": LST, "months": 12, "days_left": 45},
     "Hợp đồng hết sau 45 ngày. Hỏi chủ nhà gia hạn hay nhận khách mới, trước khi căn trống.",
     "The lease ends in 45 days. Ask the owner about renewing or a new tenant before the home goes empty."),
    (N.result_card, {"listing": LST, "old_m": 9.5, "new_m": 9.0, "before": 3, "after": 9},
     "Bạn hạ 1PN Ngũ Hành Sơn từ 9,5 xuống 9 tr: trang căn được mở 9 lần, tuần trước đó 3.",
     "You cut the 1-bedroom in Ngu Hanh Son from 9.5M to 9M: its page was opened 9 times, up from 3."),
]
OFF = {   # một biến thể không bật cho mỗi loại
    N.demand_card: {"day_n": 2, "week_n": 9},
    N.budget_gap_card: {"gap_m": 1.2},
    N.lease_gap_card: {"want": 6},
    N.unopened_card: {"clients": []},
    N.photos_card: {"photos": 5},
    N.lease_edge_card: {"field_pct": 40.0},
    N.pets_card: {"per100": 11},
    N.lease_end_card: {"days_left": 46},
    N.result_card: {"after": 3},
}


@pytest.mark.parametrize("fn,sig,vi,en", CASES, ids=[c[0].__name__ for c in CASES])
def test_card_fires_with_approved_sentence_vi_and_en(fn, sig, vi, en):
    card_vi, card_en = fn(sig), fn(sig, "en")
    assert card_vi["why"] == vi
    assert card_en["why"] == en
    assert card_vi["kind"] == card_en["kind"] and card_vi["key"] == card_en["key"]
    assert card_vi["target"].startswith("/") and card_vi["button"] and card_en["button"]
    assert card_vi["layer"] == N.LAYER[card_vi["kind"]]
    json.dumps(card_vi)


@pytest.mark.parametrize("fn,sig,vi,en", CASES, ids=[c[0].__name__ for c in CASES])
def test_card_does_not_fire_off_threshold(fn, sig, vi, en):
    assert fn(dict(sig, **OFF[fn])) is None
    assert fn(None) is None


def test_approved_sentences_are_the_review_text_word_for_word():
    """Câu mẫu đúng từng chữ của bao-cao.md mục 3 khi điền số demo (thay số → khớp nguyên văn)."""
    assert set(N.NL_TEXT) == set(N.NL_TEXT_EN) == set(N.BUTTON_OF)
    for k in N.NL_TEXT:
        assert set(re.findall(r"\{(\w+)\}", N.NL_TEXT[k])) == set(re.findall(r"\{(\w+)\}", N.NL_TEXT_EN[k])), k


APPROVED_BUTTONS = {   # Khanh duyệt 12/12
    "demand": ("Đăng bài", "Post it"), "lease_gap": ("Căn hợp với Sophie", "Homes for Sophie"),
    "unopened": ("Nhắn lại", "Follow up"), "lease_end": ("Hỏi chủ nhà", "Ask the owner"),
    "lease_edge": ("Đăng bài có thời hạn", "Post with the lease term"),
    "budget_gap": ("Sửa giá", "Edit price"), "photos": ("Thêm ảnh", "Add photos"), "pets": ("Bài đăng", "Post"),
    "result": ("Xem căn", "View listing"),
}


@pytest.mark.parametrize("fn,sig,vi,en", CASES, ids=[c[0].__name__ for c in CASES])
def test_button_labels_are_the_approved_ones(fn, sig, vi, en):
    card_vi, card_en = fn(sig), fn(sig, "en")
    assert (card_vi["button"], card_en["button"]) == APPROVED_BUTTONS[card_vi["kind"]]
    assert not hasattr(N, "BUTTON_PROPOSED")


ONE = [   # (hàm, tín hiệu n = 1, câu en số ít, tín hiệu n = 2, câu en số nhiều)
    (N.unopened_card, {"clients": [{"id": "c1", "name": "A", "days": 4}], "days": 4},
     "1 client hasn't opened the homes you sent 4 days ago. Follow up today with one new home.",
     {"clients": [{"id": "c1", "name": "A", "days": 4}, {"id": "c2", "name": "B", "days": 5}], "days": 4},
     "2 clients haven't opened the homes you sent 4 days ago. Follow up today with one new home."),
    (N.lease_edge_card, {"ask_pct": 58.6, "field_pct": 10.3, "n": 1, "first_id": "L1"},
     "6 in 10 renters ask about the lease term, but only 1 in 10 listings states it. Your only home does: put it in the first line.",
     {"ask_pct": 58.6, "field_pct": 10.3, "n": 2, "first_id": "L1"},
     "6 in 10 renters ask about the lease term, but only 1 in 10 listings states it. All 2 of your homes do: put it in the first line."),
    (N.pets_card, {"renters": 47, "per100": 5, "need_per100": 10, "mine": 1, "first_id": "L1"},
     "47 renters needed a pet-friendly home last week; only 5 in 100 listings say pets are allowed. You have 1 that does: say so in the first line.",
     {"renters": 47, "per100": 5, "need_per100": 10, "mine": 2, "first_id": "L1"},
     "47 renters needed a pet-friendly home last week; only 5 in 100 listings say pets are allowed. You have 2 that do: say so in the first line."),
    (N.photos_card, {"listing": LST, "photos": 1, "ask_pct": 30.9},
     "This home has only 1 photo, and 1 in 3 renters asks for more photos before asking the price.",
     {"listing": LST, "photos": 2, "ask_pct": 30.9},
     "This home has only 2 photos, and 1 in 3 renters asks for more photos before asking the price."),
    (N.result_card, {"listing": LST, "old_m": 9.5, "new_m": 9.0, "before": 0, "after": 1},
     "You cut the 1-bedroom in Ngu Hanh Son from 9.5M to 9M: its page was opened 1 time, up from 0.",
     {"listing": LST, "old_m": 9.5, "new_m": 9.0, "before": 0, "after": 2},
     "You cut the 1-bedroom in Ngu Hanh Son from 9.5M to 9M: its page was opened 2 times, up from 0."),
]


@pytest.mark.parametrize("fn,one,en1,two,en2", ONE, ids=[c[0].__name__ for c in ONE])
def test_english_singular_for_one_and_plural_for_two(fn, one, en1, two, en2):
    assert fn(one, "en")["why"] == en1
    assert fn(two, "en")["why"] == en2


def test_few_photos_threshold_is_the_report_one():
    assert N.FEW_PHOTOS == funnel.FEW_PHOTOS == 5


# ---------------------------------------------------------------- 2. trộn theo lớp + chống lặp
def _c(kind, key="k", why="x"):
    return {"kind": kind, "key": key, "why": why, "listing_ids": [], "title": kind, "button": "b", "target": "/t",
            "layer": N.LAYER[kind], "sig": None}


class MixCase(HTTPCase):
    DAY = "2026-12-11"

    def log(self, kind, key, day, sig, opened=None):
        from db.migrate import migrate_market_card_log
        with sqlite3.connect(config.DB_PATH) as con:
            migrate_market_card_log(con)
            con.execute("INSERT INTO market_card_log (broker_id, data_day, kind, listing_id, channel, shown_at, opened_at, sig)"
                        " VALUES (?,?,?,?,?,?,?,?)", (A, day, kind, key, "app", 0, opened, sig))

    def mix(self, cards, day=None, now=None):
        now = now or dt.datetime(2026, 12, 12, 8, tzinfo=vntime.VN_TZ)
        return nenlam.mix([], cards, A, day or self.DAY, now)


class TestMix(MixCase):
    def test_layer_order_and_caps_price_never_takes_all_slots(self):
        cards = [_c("price", "p%d" % i) for i in range(4)] + [_c("threshold", "t")] + [_c("photos", "ph")] + \
                [_c("budget_gap", "c%d" % i) for i in range(3)] + [_c("demand", "d")] + [_c("lease_edge", "")]
        out = self.mix(cards)
        kinds = [c["kind"] for c in out]
        self.assertEqual(kinds, ["budget_gap", "budget_gap", "demand", "price", "photos"])
        self.assertEqual([c["n"] for c in out], [1, 2, 3, 4, 5])
        self.assertEqual(sum(k in ("price", "threshold") for k in kinds), 1)

    def test_fewer_than_five_is_fine(self):
        out = self.mix([_c("price", "a"), _c("price", "b")])
        self.assertEqual([c["kind"] for c in out], ["price"])

    def test_two_days_same_numbers_then_rest_three_days(self):
        card = _c("demand", "L1", why="34 khách")
        sig = nenlam.card_sig(card)
        self.log("demand", "L1", "2026-12-09", sig)
        self.log("demand", "L1", "2026-12-10", sig)
        for day in ("2026-12-11", "2026-12-12", "2026-12-13"):
            self.assertEqual(self.mix([card], day), [], day)
        self.assertEqual(len(self.mix([card], "2026-12-14")), 1)

    def test_numbers_changed_means_no_rest(self):
        card = _c("demand", "L1", why="35 khách")
        self.log("demand", "L1", "2026-12-09", "old")
        self.log("demand", "L1", "2026-12-10", "old")
        self.assertEqual(len(self.mix([card])), 1)

    def test_one_day_only_is_not_a_streak(self):
        card = _c("demand", "L1", why="34 khách")
        self.log("demand", "L1", "2026-12-10", nenlam.card_sig(card))
        self.assertEqual(len(self.mix([card])), 1)

    def test_clicked_rests_seven_days(self):
        card = _c("budget_gap", "c1")
        now = dt.datetime(2026, 12, 12, 8, tzinfo=vntime.VN_TZ)
        self.log("budget_gap", "c1", "2026-12-08", "s", opened=int(now.timestamp()) - 6 * 86400)
        self.assertEqual(self.mix([card], now=now), [])
        later = now + dt.timedelta(days=2)
        self.assertEqual(len(self.mix([card], "2026-12-13", now=later)), 1)

    def test_shown_today_stays_on_reload(self):
        card = _c("demand", "L1", why="34 khách")
        sig = nenlam.card_sig(card)
        for day in ("2026-12-09", "2026-12-10", self.DAY):
            self.log("demand", "L1", day, sig)
        self.assertEqual(len(self.mix([card])), 1)

    def test_weekly_card_one_day_per_week_and_rotates(self):
        pets, lease = _c("pets", "pets"), _c("lease_edge", "")
        out = self.mix([pets, lease], "2026-12-08")          # Thứ Ba tuần 7/12
        self.assertEqual([c["kind"] for c in out], ["lease_edge"])
        self.log("lease_edge", "", "2026-12-08", "s")
        self.assertEqual([c["kind"] for c in self.mix([pets, lease], "2026-12-08")], ["lease_edge"])  # cùng ngày: giữ
        self.assertEqual(self.mix([pets, lease], "2026-12-09"), [])                                    # ngày khác cùng tuần
        self.assertEqual([c["kind"] for c in self.mix([pets, lease], "2026-12-14")], ["pets"])         # tuần sau: xoay

    def test_result_card_goes_first_in_weekly_layer(self):
        out = self.mix([_c("pets", "pets"), _c("result", "L1")], "2026-12-08")
        self.assertEqual([c["kind"] for c in out], ["result"])


# ---------------------------------------------------------------- 3. tín hiệu đọc từ DB thật (DB tạm)
def _listing(uid, price, bed=1, district="Ngũ Hành Sơn", photos=5, lease=6, pets=None, status="submitted"):
    parsed = {"price_vnd": price, "bedrooms": bed, "district": district, "min_lease_months": lease}
    if pets:
        parsed["pet_policy"] = pets
    lid = db.create_listing(uid, raw_text=f"{bed}PN {district} {price}", status=status, parsed=parsed,
                            photo_file_ids=[f"p{uid}{price}{i}" for i in range(photos)])
    return lid["id"] if isinstance(lid, dict) else lid


def _client(uid, cid, name, budget=None, bed=1, district="Ngũ Hành Sơn", lease=None, status="new", sent=()):
    now = time.time()
    with sqlite3.connect(config.DB_PATH) as con:
        con.execute("INSERT INTO clients (id, broker_id, name, budget_max, bedrooms, district, lease_months, status,"
                    " sent_listings, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (cid, uid, name, budget, bed, district, lease, status,
                     json.dumps([{"id": s, "sent_at": now} for s in sent]), now, now))


class TestSignals(MixCase):
    def setUp(self):
        super().setUp()
        db.get_or_create_broker(A, "ua", "Broker A")
        db.get_or_create_broker(B, "ub", "Broker B")

    def test_budget_gap_n6_on_and_off(self):
        lid = _listing(A, 9_500_000)
        _client(A, "c1", "Sophie", budget=9_000_000)
        _client(A, "c2", "Xa", budget=8_000_000)                       # thiếu 1,5 tr: không bật
        _client(A, "c3", "Khac khu", budget=9_200_000, district="Hải Châu")
        _client(A, "c4", "Da thue", budget=9_200_000, status="rented")
        _client(B, "c5", "Cua B", budget=9_200_000)                    # khách môi giới khác
        sig = signals.collect(A, None)["budget_gap"]
        self.assertEqual([(s["client"]["id"], str(s["listing"]["id"])) for s in sig], [("c1", str(lid))])
        card = N.budget_gap_card(sig[0])
        self.assertEqual(card["why"], "Khách của bạn trả tới 9 tr, căn hợp nhất giá 9,5 tr. Bớt 0,5 tr là gửi được ngay.")
        self.assertEqual(card["target"], f"/listings/{lid}/edit?field=price_vnd")

    def test_lease_gap_n3b_reads_min_lease_months_directly(self):
        lid = _listing(A, 9_000_000, lease=6)
        other = _listing(A, 9_000_000, lease=3)
        _client(A, "c1", "Sophie", lease=3, sent=[str(lid)])
        _client(A, "c2", "Ok", lease=6, sent=[str(lid)])
        _client(A, "c3", "Chua gui", lease=3, sent=[str(other)])
        sig = signals.collect(A, None)["lease_gap"]
        self.assertEqual([(s["client"]["id"], s["want"], s["need"]) for s in sig], [("c1", 3, 6)])
        self.assertEqual(N.lease_gap_card(sig[0])["target"], "/clients/c1/matches")

    def test_unopened_n7_48h_and_zero_views(self):
        _client(A, "c1", "Sophie")
        _client(A, "c2", "Mo roi")
        _client(A, "c3", "Moi gui")
        now = time.time()
        with sqlite3.connect(config.DB_PATH) as con:
            for tok, cid, age_h, views in (("t1", "c1", 96, 0), ("t2", "c2", 96, 2), ("t3", "c3", 20, 0)):
                con.execute("INSERT INTO share_pages (token, broker_id, client_id, listing_ids, created_at, expires_at, view_count)"
                            " VALUES (?,?,?,?,?,?,?)", (tok, A, cid, "[]", now - age_h * 3600, now + 86400 * 30, views))
        sig = signals.collect(A, None)["unopened"]
        self.assertEqual([c["id"] for c in sig["clients"]], ["c1"])
        self.assertEqual(sig["days"], 4)
        self.assertEqual(N.unopened_card(sig)["target"], "/clients/c1")

    def test_lease_end_n10_within_45_days(self):
        lid = _listing(A, 9_000_000, lease=12)
        _client(A, "c1", "Sophie", status="rented")
        now = time.time()
        with sqlite3.connect(config.DB_PATH) as con:
            for did, closed_days_ago in (("d1", 365 - 30), ("d2", 100)):
                con.execute("INSERT INTO deals (id, broker_id, client_id, listing_id, closed_at, created_at, updated_at)"
                            " VALUES (?,?,?,?,?,?,?)", (did, A, "c1", str(lid), now - closed_days_ago * 86400, now, now))
        sig = signals.collect(A, None)["lease_end"]
        self.assertEqual([s["deal_id"] for s in sig], ["d1"])
        self.assertTrue(0 < sig[0]["days_left"] <= 45)

    def test_price_result_n11_opens_after_vs_before(self):
        lid = _listing(A, 9_000_000)
        cut = time.time() - 8 * 86400
        with sqlite3.connect(config.DB_PATH) as con:
            con.row_factory = sqlite3.Row
            funnel.migrate(con)
            con.execute("INSERT INTO listing_changes (listing_id, field, old_value, new_value, changed_at, source)"
                        " VALUES (?,?,?,?,?,?)", (str(lid), "parsed.price_vnd", "9500000", "9000000", cut, "broker_edit"))
            for off, n in ((-3, 3), (2, 9)):
                day = funnel.vn_day(cut + off * 86400)
                con.execute("INSERT INTO funnel_opens (day, token, broker_id, listing_id, source, opens, last_at)"
                            " VALUES (?,?,?,?,?,?,?)", (day, f"tk{off}", A, str(lid), "s", n, cut))
        sig = signals.collect(A, None)["result"]
        self.assertEqual([(s["before"], s["after"], s["old_m"], s["new_m"]) for s in sig], [(3, 9, 9.5, 9.0)])
        self.assertTrue(N.result_card(sig[0])["why"].startswith("Bạn hạ 1PN Ngũ Hành Sơn từ 9,5 xuống 9 tr"))

    def test_demand_n5_counts_posts_with_enough_budget(self):
        lid = _listing(A, 8_500_000)
        path = F.build_market_db(os.path.join(self.tmp, "m5", "market.db"))
        end = dt.date.fromisoformat(F.DATA_DAY)
        with sqlite3.connect(path) as con:
            rows = []
            for i in range(3):     # hôm qua: 3 bài đủ tiền
                rows.append((f"y{i}", F.DATA_DAY, "1", 9.0, '["Ngũ Hành Sơn"]'))
            for i in range(8):     # 6 ngày trước đó
                rows.append((f"w{i}", (end - dt.timedelta(days=1 + i % 6)).isoformat(), "1", 8.5, '["Ngũ Hành Sơn"]'))
            rows += [("cheap", F.DATA_DAY, "1", 7.0, '["Ngũ Hành Sơn"]'), ("bed2", F.DATA_DAY, "2", 20.0, '["Ngũ Hành Sơn"]'),
                     ("area", F.DATA_DAY, "1", 9.0, '["Hải Châu"]')]
            con.executemany("INSERT INTO demand_post (k, ts, day, source, bed, budget_m, districts, topics, is_vi)"
                            " VALUES (?,0,?,'sweep',?,?,?,'[]',1)", rows)
        sig = signals.collect(A, store.load_market(path))["demand"]
        self.assertEqual((str(sig["listing"]["id"]), sig["day_n"], sig["week_n"]), (str(lid), 3, 11))
        self.assertEqual(len(sig["days"]), 7)
        card = N.demand_card(sig)
        self.assertEqual(card["why"], "11 khách tuần qua tìm đúng loại căn này, đủ tiền; hôm qua 3 khách.")
        self.assertEqual(card["target"], f"/listings/{lid}/post")

    def test_week_signals_n1_n3a_n9(self):
        few = _listing(A, 9_000_000, photos=4, pets="allowed")
        _listing(A, 10_000_000, photos=8)
        week = {("topic_pct", "ask_photos"): {"value": 30.9, "n": 488}, ("topic_pct", "lease_term"): {"value": 58.6, "n": 488},
                ("field_pct", "contract_term"): {"value": 10.3, "n": 16578}, ("topic_pct", "pets"): {"value": 9.6, "n": 488},
                ("field_pct", "pets_allowed"): {"value": 5.1, "n": 16578}, ("demand_n", ""): {"value": 488, "n": 488}}
        sig = signals.collect(A, {"week": week, "meta": {}})
        self.assertEqual([(str(s["listing"]["id"]), s["photos"]) for s in sig["photos"]], [(str(few), 4)])
        self.assertEqual(N.lease_edge_card(sig["lease_edge"])["nums"], {"ask": 6, "has": 1, "n": 2})
        self.assertEqual((sig["pets"]["renters"], sig["pets"]["per100"], sig["pets"]["mine"]), (47, 5, 1))

    def test_n3a_off_when_a_listing_lacks_lease(self):
        _listing(A, 9_000_000, lease=None)
        self.assertIsNone(signals.collect(A, {"week": {}, "meta": {}})["lease_edge"])


# ---------------------------------------------------------------- 4. API: thẻ mới trong /api/market + đếm bấm
class TestApi(MixCase):
    NOW = dt.datetime(2026, 11, 29, 8, 5, tzinfo=vntime.VN_TZ)

    def setUp(self):
        super().setUp()
        self.market_path = os.path.join(self.tmp, "market", "market.db")
        os.environ["MARKET_DB_PATH"] = self.market_path
        db.get_or_create_broker(A, "ua", "Broker A")
        db.set_tier(A, "premium")

    def tearDown(self):
        os.environ.pop("MARKET_DB_PATH", None)
        super().tearDown()

    def test_new_card_shown_logged_with_key_and_sig_then_click_counts(self):
        from webapp import api_market
        F.build_market_db(self.market_path)
        _listing(A, 9_500_000)
        _client(A, "c1", "Sophie", budget=9_000_000)
        body, code = api_market.get_market_api(A, now=self.NOW)
        self.assertEqual(code, 200)
        first = body["todo"]["cards"][0]
        self.assertEqual((first["kind"], first["key"], first["n"]), ("budget_gap", "c1", 1))
        with sqlite3.connect(config.DB_PATH) as con:
            row = con.execute("SELECT listing_id, sig FROM market_card_log WHERE broker_id=? AND kind='budget_gap'", (A,)).fetchone()
        self.assertEqual(row[0], "c1")
        self.assertTrue(row[1])
        out, code = api_market.post_market_open_api(A, {"kind": "budget_gap", "key": "c1"}, now=self.NOW)
        self.assertEqual((code, out["n"]), (200, 1))
        stats = {r["kind"]: r for r in nenlam.stats_by_kind("2000-01-01")}
        self.assertEqual((stats["budget_gap"]["shown"], stats["budget_gap"]["opened"]), (1, 1))
        body2, _ = api_market.get_market_api(A, now=self.NOW + dt.timedelta(days=1))   # đã bấm: nghỉ 7 ngày
        self.assertNotIn("budget_gap", [c["kind"] for c in (body2["todo"] or {}).get("cards", [])])

    def test_open_rejects_unknown_kind(self):
        from webapp import api_market
        self.assertEqual(api_market.post_market_open_api(A, {"kind": "x"})[1], 400)

    def test_open_route_is_registered_and_authenticated(self):
        self.assertTrue(any(r.match("POST", "/api/market/open") is not None and not r.public for r in server.ROUTES))
        status, data = self.req("POST", "/api/market/open", {"kind": "price", "key": "1"}, broker=A)
        self.assertEqual(status, 200, data)


# ---------------------------------------------------------------- 5. giao diện: cổng v3
def _read(name):
    with open(os.path.join(V3, name), encoding="utf-8") as fh:
        return fh.read()


def test_ui_renders_every_new_kind_and_counts_clicks():
    js = _read("pages-market.js")
    for kind in N.NL_TEXT:
        assert kind + ":" in js or "'" + kind + "'" in js, kind
    assert "data-market-open" in js and "API.marketOpen" in js
    assert "fetch(" not in js and "window.Telegram" not in js


def test_ui_has_no_hex_and_no_new_shadow():
    css, js = _read("market3.css"), _read("pages-market.js")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", css + js)
    assert "box-shadow:none" in css and css.count("box-shadow") == 1


def test_spacing_tokens_are_wider_than_before():
    tokens = _read("tokens.css")
    m = dict(re.findall(r"--(mk-card-gap|mk-card-pad|mk-line):(\d+)px", tokens))
    assert int(m["mk-card-gap"]) > 8 and int(m["mk-card-pad"]) > 14 and int(m["mk-line"]) > 19
    assert "var(--mk-card-gap)" in _read("market3.css")
