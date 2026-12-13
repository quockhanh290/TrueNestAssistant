"""UI v3 N1-fix (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n1fix-spec-2026-11-23.md (6 chỗ lệch mẫu của nhóm N1).
Mẫu: ui/mock-v3-broker-2026-11-23/ 10 (Dashboard A), 25 (Hồ sơ), 26 (Thông báo), 22 (Cài đặt),
28 (Nâng cấp), 29 (Chào mừng).

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Hai cách chạy:
  * Logic máy chủ: gọi thẳng hàm API (webapp/api.py, webapp/api_clients_deals.py) trên DB tạm
    (config.DB_PATH vá sang tệp tạm + db.init_db(), như tests/test_backend_hardening.py).
    Thời điểm gieo dữ liệu tính theo ngày Việt Nam (db.vntime), không theo giờ máy (Calgary).
  * Giao diện: node nạp api2.js, ui2.js, router.js, forms.js THẬT rồi tệp v3 (bộ chạy của
    tests/test_v3_n1.py, thêm ghi lại thân request để kiểm PUT).

Hợp đồng test này chọn (đặc tả không ghi tên trường), người code theo đúng:
  1. GET /api/today có "trends": {"today"|"7d"|"30d": {"listings"|"clients"|"viewings"|"fee":
     {"value", "delta", "series"}}}. Khoảng theo ngày VN: today = [0h hôm nay, 0h mai),
     7d = 7 ngày VN tính cả hôm nay, 30d = 30 ngày VN tính cả hôm nay; "khoảng liền trước" cùng độ dài
     ngay trước đó. series luôn 7 số.
       - listings ("Căn đang đăng") = số tồn = listed_count; clients ("Khách cần căn") = số tồn =
         open_clients_total. delta = số mới vào trong khoảng − số ra khỏi trong khoảng (theo
         created_at); series điểm cuối = value. Với 7d, series = số tồn cuối mỗi ngày trong 7 ngày.
       - viewings ("Lịch xem") = số buổi xem có scheduled_at trong khoảng; fee ("Hoa hồng đã chốt") = tổng
         commission_vnd của deal có closed_at trong khoảng; delta = value − value khoảng trước;
         tổng series = value; với 7d series là từng ngày, với today điểm cuối = value.
       - COMMREC 29/11 (Khanh): ô này cộng hoa hồng nên vẫn hiện khi chế độ dùng thử ẩn phí sàn, nhãn
         "Hoa hồng đã chốt" (thay luật cũ "gate.fee_is_shown sai -> fee None").
     Màn /dashboard v3: ba tab là phần tử có data-* mang đúng "today" / "7d" / "30d" (mặc định 7d như
     mẫu 10); mỗi ô số liệu có một sparkline mang data-spark="<series nối bằng dấu phẩy>".
  2. GET /api/profile có stats["deals_this_month"] = số deal closed_at trong tháng VN hiện tại
     (db.deals.month_summary(...)["count"]); /profile v3 hiện "Đã chốt tháng này".
  3. Cờ "Tin từ TrueNest" là pref "notify_news" (mặc định TẮT) trong danh sách prefs của
     GET /api/notify/prefs; "Giờ yên lặng": GET trả thêm "quiet": {"mode", "start", "end"}, mặc định
     mode "off"; "night" = 22:00–07:00. PUT /api/notify/prefs {"pref": "quiet", "enabled": {"mode":
     ..., "start": "HH:MM", "end": "HH:MM"}} (server.py chỉ chuyển body["enabled"] vào
     set_notify_pref_api, nên giá trị đi trong khoá "enabled"); sai -> 400 và không đổi gì.
     Màn Thông báo: ba lựa chọn giờ yên lặng là phần tử có data-* = "off" / "night" / "custom";
     Tuỳ chọn hiện hai <input type="time">.
  4. Mẫu 28 và 29 CÓ thanh nút đáy (28: một nút "Nâng cấp ...", 29: "Đăng căn đầu tiên" + "Để sau"):
     giữ nút đáy tự vẽ, tối đa 2 nút, nằm cuối trang.
  5. GET /api/profile và GET /api/today có "first_name" (tên gọi Telegram đã kiểm chữ ký, server.py
     truyền r.auth_user.get("first_name") vào get_profile_api / get_today như route khách thuê đã làm);
     thiếu thì không có trường (hoặc rỗng) và lời chào lùi về từ cuối của "name" như cũ, v2 và v3.
  6. Xem thử ở Cài đặt lấy căn thật qua API.listings (GET /api/listings); không có căn thì không có
     khối Xem thử; không còn chuỗi mẫu cố định trong pages-settings.js.

Chạy: python -m pytest tests/test_v3_n1fix.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as _dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEBAPP = ROOT / "webapp"
for _p in (str(ROOT), str(WEBAPP)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_v3_n1 as n1  # noqa: E402  (bộ chạy node + bộ đọc HTML của N1; chỉ dùng, không sửa)

from core import config  # noqa: E402
import db  # noqa: E402
import db.gate as gate_mod  # noqa: E402
from db import vntime  # noqa: E402
import api  # noqa: E402  (webapp/api.py)
import api_clients_deals as api2  # noqa: E402

V2, V3 = n1.V2, n1.V3
A = 731001
DAY = 86400
needs_node = n1.needs_node
RANGES = ("today", "7d", "30d")
TILES = ("listings", "clients", "viewings", "fee")


# ==========================================================================
# DB tạm
# ==========================================================================
class DBCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_n1fix_")
        self.path = os.path.join(self.tmp, "t.db")
        self._p_db = patch.object(config, "DB_PATH", self.path)
        self._p_db.start()
        db.init_db()

    def tearDown(self):
        self._p_db.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sql(self, query, args=()):
        c = sqlite3.connect(self.path)
        try:
            c.execute(query, args)
            c.commit()
        finally:
            c.close()


def vn_midnight():
    now = vntime.now()
    return vntime.to_ts(_dt.datetime(now.year, now.month, now.day))


# ==========================================================================
# 1. Dashboard A: trends trong GET /api/today
# ==========================================================================
class TestTodayTrends(DBCase):
    def seed(self):
        """Gieo theo ngày VN, S = 0h hôm nay:
        căn đang đăng: S+60s, S-3d, S-20d, S-40d  -> tồn 4; vào: today 1, 7d 2, 30d 3
        khách cần căn: S+60s, S-20d               -> tồn 2; vào: today 1, 7d 1, 30d 2
        lịch xem: S+10h, S-2d, S-8d, S-10d        -> today 1 (trước 0), 7d 2 (trước 2), 30d 4 (trước 0)
        deal: S+60s 5tr, S-4d 3tr, S-9d 2tr       -> today 5tr, 7d 8tr (trước 2tr), 30d 10tr (trước 0)"""
        S = self.S = vn_midnight()
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        for at in (S + 60, S - 3 * DAY + 3600, S - 20 * DAY + 3600, S - 40 * DAY + 3600):
            lid = db.create_listing(A, raw_text="2PN Sơn Trà", status="submitted",
                                    parsed={"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                                    photo_file_ids=["p"])
            self.sql("UPDATE tg_listings SET created_at = ? WHERE id = ?", (at, lid))
        for at in (S + 60, S - 20 * DAY + 3600):
            cid = db.create_client(A, name="Khách", requirements={"max_price": 12_000_000})
            self.sql("UPDATE clients SET created_at = ?, last_contact_at = ? WHERE id = ?", (at, at, cid))
        for at in (S + 10 * 3600, S - 2 * DAY + 3600, S - 8 * DAY + 3600, S - 10 * DAY + 3600):
            vid = db.create_viewing(A, client_name="Khách xem", scheduled_at=time.time() + 3600)
            self.sql("UPDATE viewings SET scheduled_at = ? WHERE id = ?", (at, vid))
        for at, fee in ((S + 60, 5_000_000), (S - 4 * DAY + 3600, 3_000_000), (S - 9 * DAY + 3600, 2_000_000)):
            did = db.create_deal(A, client_name="Khách chốt", commission_vnd=fee)
            self.sql("UPDATE deals SET closed_at = ? WHERE id = ?", (at, did))

    def today(self, fee_shown=True):
        # TIERSPLIT 06/12: Dashboard statistics are Premium; these tests check the numbers, so the broker is Premium
        # (the Free gate is covered by tests/test_tiersplit_0612.py).
        db.set_tier(A, "premium")
        with patch.object(gate_mod, "fee_is_shown", return_value=fee_shown):
            d, code = api.get_today(A)
        self.assertEqual(code, 200)
        self.assertIn("trends", d, "GET /api/today chưa có trường trends")
        return d

    def test_shape_three_ranges_four_tiles_seven_points(self):
        self.seed()
        tr = self.today()["trends"]
        self.assertEqual(set(tr), set(RANGES))
        for r in RANGES:
            self.assertEqual(set(tr[r]), set(TILES), r)
            for t in TILES:
                cell = tr[r][t]
                self.assertTrue({"value", "delta", "series"} <= set(cell), (r, t, cell))
                self.assertEqual(len(cell["series"]), 7, (r, t))
                self.assertTrue(all(isinstance(x, (int, float)) for x in cell["series"]), (r, t))

    def test_stock_tiles_value_equals_existing_counts_and_delta_is_new_in_range(self):
        self.seed()
        d = self.today()
        tr = d["trends"]
        self.assertEqual(d["listed_count"], 4)
        for r, new_listings, new_clients in (("today", 1, 1), ("7d", 2, 1), ("30d", 3, 2)):
            self.assertEqual(tr[r]["listings"]["value"], d["listed_count"], r)
            self.assertEqual(tr[r]["listings"]["delta"], new_listings, r)
            self.assertEqual(tr[r]["listings"]["series"][-1], 4, r)
            self.assertEqual(tr[r]["clients"]["value"], d["open_clients_total"], r)
            self.assertEqual(tr[r]["clients"]["value"], 2, r)
            self.assertEqual(tr[r]["clients"]["delta"], new_clients, r)
            self.assertEqual(tr[r]["clients"]["series"][-1], 2, r)

    def test_stock_series_7d_is_end_of_day_stock(self):
        self.seed()
        tr = self.today()["trends"]["7d"]
        # căn: S-40d, S-20d có sẵn; S-3d vào ở ngày thứ 4; S+60s vào hôm nay
        self.assertEqual(tr["listings"]["series"], [2, 2, 2, 3, 3, 3, 4])
        self.assertEqual(tr["clients"]["series"], [1, 1, 1, 1, 1, 1, 2])

    def test_viewings_flow_value_delta_series(self):
        self.seed()
        tr = self.today()["trends"]
        exp = {"today": (1, 1), "7d": (2, 0), "30d": (4, 4)}
        for r, (value, delta) in exp.items():
            cell = tr[r]["viewings"]
            self.assertEqual((cell["value"], cell["delta"]), (value, delta), r)
        self.assertEqual(tr["7d"]["viewings"]["series"], [0, 0, 0, 0, 1, 0, 1])
        self.assertEqual(sum(tr["30d"]["viewings"]["series"]), 4)
        self.assertEqual(tr["today"]["viewings"]["series"][-1], 1)

    def test_fee_flow_value_delta_series_when_gate_shows_fee(self):
        self.seed()
        tr = self.today(fee_shown=True)["trends"]
        exp = {"today": (5_000_000, 5_000_000), "7d": (8_000_000, 6_000_000), "30d": (10_000_000, 10_000_000)}
        for r, (value, delta) in exp.items():
            cell = tr[r]["fee"]
            self.assertIsNotNone(cell, r)
            self.assertEqual((cell["value"], cell["delta"]), (value, delta), r)
        self.assertEqual(tr["7d"]["fee"]["series"], [0, 0, 3_000_000, 0, 0, 0, 5_000_000])
        self.assertEqual(sum(tr["30d"]["fee"]["series"]), 10_000_000)
        self.assertEqual(tr["today"]["fee"]["series"][-1], 5_000_000)

    def test_commission_tile_kept_in_every_range_when_gate_hides_fee(self):
        self.seed()
        shown = self.today(fee_shown=True)["trends"]
        tr = self.today(fee_shown=False)["trends"]
        for r in RANGES:
            self.assertEqual(tr[r].get("fee"), shown[r]["fee"], r)
            self.assertGreater(tr[r]["fee"]["value"], 0, r)
            self.assertEqual(tr[r]["viewings"]["value"], {"today": 1, "7d": 2, "30d": 4}[r])

    def test_no_data_gives_zero_values_deltas_and_flat_series(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        tr = self.today(fee_shown=True)["trends"]
        for r in RANGES:
            for t in TILES:
                cell = tr[r][t]
                self.assertEqual((cell["value"], cell["delta"]), (0, 0), (r, t))
                self.assertEqual(list(cell["series"]), [0] * 7, (r, t))

    def test_unregistered_broker_still_gets_only_the_onboarding_envelope(self):
        d, code = api.get_today(A)
        self.assertEqual(code, 200)
        self.assertIs(d["registered"], False)
        self.assertNotIn("trends", d)


# ==========================================================================
# 2. Hồ sơ: số deal chốt tháng này (tháng VN)
# ==========================================================================
VN_TZ = vntime.VN_TZ


def vn_ts(*a):
    return vntime.to_ts(_dt.datetime(*a))


class TestProfileDealsThisMonth(DBCase):
    def deal_at(self, ts):
        did = db.create_deal(A, client_name="Khách chốt", commission_vnd=4_000_000)
        self.sql("UPDATE deals SET closed_at = ? WHERE id = ?", (ts, did))

    def count(self):
        d, code = api2.get_profile_api(A)
        self.assertEqual(code, 200)
        self.assertIn("deals_this_month", d.get("stats", {}), "GET /api/profile chưa có stats.deals_this_month")
        return d["stats"]["deals_this_month"]

    def test_counts_this_vn_month_only_at_month_edges(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        fake_now = _dt.datetime(2026, 11, 30, 23, 59, 0, tzinfo=VN_TZ)   # phút cuối tháng 11 giờ VN
        self.deal_at(vn_ts(2026, 11, 1, 0, 0, 0))          # giây đầu tháng: tính
        self.deal_at(vn_ts(2026, 11, 30, 23, 58, 0))       # cuối tháng: tính
        self.deal_at(vn_ts(2026, 10, 31, 23, 59, 59))      # tháng trước: không tính
        self.deal_at(vn_ts(2026, 12, 1, 0, 0, 0))          # tháng sau: không tính
        with patch.object(vntime, "now", lambda: fake_now):
            self.assertEqual(self.count(), 2)

    def test_first_minute_of_month_resets_count(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        fake_now = _dt.datetime(2026, 12, 1, 0, 0, 30, tzinfo=VN_TZ)    # 0h00 VN = 10h00 hôm trước ở Calgary
        self.deal_at(vn_ts(2026, 11, 30, 23, 59, 59))
        self.deal_at(vn_ts(2026, 11, 15, 12, 0, 0))
        with patch.object(vntime, "now", lambda: fake_now):
            self.assertEqual(self.count(), 0)

    def test_matches_month_summary_count_with_real_clock(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        now_vn = vntime.now()
        start = vn_ts(now_vn.year, now_vn.month, 1)
        self.deal_at(start)
        self.deal_at(start - 1)
        self.deal_at(max(start, time.time() - 60))
        self.assertEqual(self.count(), db.deals.month_summary(A)["count"])
        self.assertEqual(self.count(), 2)

    def test_no_deals_is_zero(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        self.assertEqual(self.count(), 0)


# ==========================================================================
# 3. Thông báo: "Tin từ TrueNest" + "Giờ yên lặng" (lưu máy chủ)
# ==========================================================================
OLD_BROKERS = """
CREATE TABLE brokers (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    display_name   TEXT,
    name           TEXT,
    pronoun        TEXT,
    phone          TEXT,
    zalo           TEXT,
    facebook       TEXT,
    status         TEXT NOT NULL DEFAULT 'new',
    listings_count INTEGER NOT NULL DEFAULT 0,
    approved_count INTEGER NOT NULL DEFAULT 0,
    match_requests_sent     INTEGER NOT NULL DEFAULT 0,
    match_responses_received INTEGER NOT NULL DEFAULT 0,
    match_contacts_unlocked INTEGER NOT NULL DEFAULT 0,
    last_match_at  REAL,
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL,
    notify_match INTEGER NOT NULL DEFAULT 1,
    notify_quality INTEGER NOT NULL DEFAULT 1,
    notify_trial INTEGER NOT NULL DEFAULT 1,
    notify_booking INTEGER NOT NULL DEFAULT 1,
    notify_viewing INTEGER NOT NULL DEFAULT 1,
    notify_digest INTEGER NOT NULL DEFAULT 1,
    notify_followup INTEGER NOT NULL DEFAULT 1
);
"""
OLD_PREFS = ("notify_match", "notify_quality", "notify_trial", "notify_booking",
             "notify_viewing", "notify_digest", "notify_followup")


def _prefs(d):
    return {p["key"]: p for p in d["prefs"]}


class TestNotifyNewsAndQuiet(DBCase):
    def get(self):
        d, code = api2.get_notify_prefs_api(A)
        self.assertEqual(code, 200)
        return d

    def put(self, pref, value):
        """Như route PUT: FieldError của tầng db thành 400 (server.py làm vậy)."""
        try:
            return api2.set_notify_pref_api(A, pref, value)
        except db.FieldError as e:
            return {"error": str(e)}, 400

    def test_defaults_news_off_quiet_off_old_prefs_on(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        d = self.get()
        p = _prefs(d)
        self.assertIn("notify_news", p, "chưa có cờ Tin từ TrueNest (notify_news)")
        self.assertIs(p["notify_news"]["enabled"], False)
        self.assertIn("TrueNest", p["notify_news"]["label"])
        for k in OLD_PREFS:
            self.assertIs(p[k]["enabled"], True, k)
        self.assertIn("quiet", d, "GET /api/notify/prefs chưa có quiet")
        self.assertEqual(d["quiet"]["mode"], "off")
        self.assertIs(db.get_notify_prefs(A).get("notify_news"), False)

    def test_news_flag_saves_and_reads_back(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        body, code = self.put("notify_news", True)
        self.assertEqual(code, 200, body)
        self.assertIs(_prefs(self.get())["notify_news"]["enabled"], True)
        body, code = self.put("notify_news", "false")
        self.assertEqual(code, 200, body)
        self.assertIs(_prefs(self.get())["notify_news"]["enabled"], False)
        self.assertIs(_prefs(self.get())["notify_match"]["enabled"], True)

    def test_quiet_night_is_23_to_06(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        body, code = self.put("quiet", {"mode": "night"})
        self.assertEqual(code, 200, body)
        q = self.get()["quiet"]
        self.assertEqual((q["mode"], q.get("start"), q.get("end")), ("night", "23:00", "06:00"))

    def test_quiet_custom_saves_both_times_and_off_returns(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        body, code = self.put("quiet", {"mode": "custom", "start": "23:30", "end": "06:15"})
        self.assertEqual(code, 200, body)
        q = self.get()["quiet"]
        self.assertEqual((q["mode"], q.get("start"), q.get("end")), ("custom", "23:30", "06:15"))
        body, code = self.put("quiet", {"mode": "off"})
        self.assertEqual(code, 200, body)
        self.assertEqual(self.get()["quiet"]["mode"], "off")

    def test_bad_quiet_values_are_400_and_change_nothing(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        self.assertEqual(self.put("quiet", {"mode": "custom", "start": "23:30", "end": "06:15"})[1], 200)
        before = self.get()
        bad = [
            {"mode": "weekend"},
            {"mode": ""},
            {"mode": "custom", "start": "25:00", "end": "06:00"},
            {"mode": "custom", "start": "23:00", "end": "06:60"},
            {"mode": "custom", "start": "7:00", "end": "06:00"},
            {"mode": "custom", "start": "23:00"},
            {"mode": "custom", "start": "ab:cd", "end": "06:00"},
            "maybe",
            None,
        ]
        for value in bad:
            body, code = self.put("quiet", value)
            self.assertEqual(code, 400, (value, body))
        self.assertEqual(self.get(), before)

    def test_existing_switch_rules_unchanged(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        self.assertEqual(self.put("notify_match", "maybe")[1], 400)
        self.assertEqual(self.put("not_a_pref", True)[1], 400)
        self.assertEqual(self.put("notify_news", "maybe")[1], 400)


class TestNotifyMigrationOnOldDb(unittest.TestCase):
    """DB cũ (bảng brokers chưa có cột mới, đã có dòng môi giới) chạy migration hai lần."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_n1fix_old_")
        self.path = os.path.join(self.tmp, "old.db")
        c = sqlite3.connect(self.path)
        c.executescript(OLD_BROKERS)
        now = time.time() - 86400
        c.execute("INSERT INTO brokers (user_id, username, display_name, name, phone, status, created_at, updated_at,"
                  " notify_match, notify_digest) VALUES (?, 'kevin', 'Kevin Do', 'Đỗ Quốc Khanh', '0905000111', 'active', ?, ?, 0, 0)",
                  (A, now, now))
        c.commit()
        c.close()
        self._p_db = patch.object(config, "DB_PATH", self.path)
        self._p_db.start()

    def tearDown(self):
        self._p_db.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def snapshot(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        try:
            cols = [r[1] for r in c.execute("PRAGMA table_info(brokers)")]
            row = dict(c.execute("SELECT * FROM brokers WHERE user_id = ?", (A,)).fetchone())
            return cols, row
        finally:
            c.close()

    def test_migration_twice_keeps_old_row_and_sets_defaults(self):
        _, old_row = self.snapshot()
        db.init_db()
        cols1, row1 = self.snapshot()
        db.init_db()                       # lần hai: không lỗi, không thêm cột
        db.get_notify_prefs(A)             # đường đọc cũng chạy migration
        cols2, row2 = self.snapshot()
        self.assertEqual(cols1, cols2)
        self.assertEqual(len(cols2), len(set(cols2)))
        for k, v in old_row.items():
            self.assertEqual(row2[k], v, "dữ liệu cũ đổi ở cột " + k)
        self.assertEqual(row1, row2)
        prefs = db.get_notify_prefs(A)
        self.assertIs(prefs.get("notify_news"), False, "cột mới phải mặc định TẮT cho dòng cũ")
        self.assertIs(prefs["notify_match"], False)
        self.assertIs(prefs["notify_digest"], False)
        self.assertIs(prefs["notify_viewing"], True)
        d, code = api2.get_notify_prefs_api(A)
        self.assertEqual(code, 200)
        self.assertEqual(d["quiet"]["mode"], "off")
        self.assertIs(_prefs(d)["notify_news"]["enabled"], False)


# ==========================================================================
# 5. first_name (máy chủ)
# ==========================================================================
class TestFirstName(DBCase):
    def test_profile_and_today_carry_first_name_from_verified_telegram_user(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        db.update_broker(A, name="Đỗ Quốc Khanh")
        p, code = api2.get_profile_api(A, first_name="Kevin")
        self.assertEqual(code, 200)
        self.assertEqual(p.get("first_name"), "Kevin")
        self.assertEqual(p["name"], "Đỗ Quốc Khanh")
        t, code = api.get_today(A, first_name="Kevin")
        self.assertEqual(code, 200)
        self.assertEqual(t.get("first_name"), "Kevin")

    def test_without_first_name_field_is_empty_and_name_unchanged(self):
        db.get_or_create_broker(A, "kevin", "Kevin Do")
        db.update_broker(A, name="Đỗ Quốc Khanh")
        p, _ = api2.get_profile_api(A, first_name=None)
        self.assertFalse(p.get("first_name"))
        self.assertEqual(p["name"], "Đỗ Quốc Khanh")
        p2, _ = api2.get_profile_api(A, first_name="   ")
        self.assertFalse((p2.get("first_name") or "").strip())


def test_server_routes_pass_verified_first_name_to_profile_and_today():
    """Tên gọi chỉ có trong initData đã kiểm chữ ký (r.auth_user); DB chưa lưu first_name.
    Hai route GET /api/profile và GET /api/today phải chuyển nó vào hàm API (như /api/renter/me)."""
    src = (WEBAPP / "server.py").read_text(encoding="utf-8")
    for pattern in ('"/api/profile"', '"/api/today"'):
        m = re.search(r'Route\("GET",\s*' + re.escape(pattern) + r'[^\n]*(?:\n[^\n]*){0,2}', src)
        assert m, pattern
        assert 'first_name=r.auth_user.get("first_name")' in m.group(0), pattern


# ==========================================================================
# Giao diện (node)
# ==========================================================================
DRIVER = (n1.DRIVER
          .replace("const out = { routes: [],", "const out = { bodies: [], routes: [],")
          .replace("out.calls.push(method + ' ' + p);",
                   "out.calls.push(method + ' ' + p); out.bodies.push([method + ' ' + p, init && init.body ? String(init.body) : null]);")
          .replace("out.afters.push({ value: v,", "out.afters.push({ calls: out.calls.slice(), bodies: out.bodies.slice(), value: v,")
          .replace("setAttribute: noop, classList:", "setAttribute: noop, removeAttribute: noop, classList:"))
assert DRIVER.count("out.bodies.push") == 1 and "calls: out.calls.slice()" in DRIVER
assert "removeAttribute: noop, classList:" in DRIVER


def run(tmp_path, scripts, path, replies=None, clicks=None, name="run", mode="data"):
    spec = {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": n1.EMPTY_REPLIES,
            "prefs": {}, "clicks": list(clicks or [])}
    arg = Path(tmp_path) / ("v3n1fix_%s.json" % re.sub(r"\W+", "_", name))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True,
                          encoding="utf-8", timeout=30)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError("node driver không in JSON: " + (done.stderr or done.stdout)[-3000:])
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def render3(tmp_path, page, replies=None, clicks=None, name=None):
    return run(tmp_path, n1._v2(*n1.V2_BASE) + n1._v3_scripts(), page, replies, clicks, name or page)


def render2(tmp_path, page, replies=None, name=None):
    return run(tmp_path, n1._v2(*n1.V2_BASE, "pages-hub.js"), page, replies, None, "v2" + (name or page))


def text(html):
    return n1.scan(html).alltext


def attrs_with(html, key, value=None):
    return [a for _, a in n1.scan(html).attrs if key in a and (value is None or a[key] == value)]


# ---------- 1. Dashboard UI ----------
def _cell(v, d, s):
    return {"value": v, "delta": d, "series": s}


TRENDS = {
    "today": {"listings": _cell(4, 1, [4, 4, 4, 4, 4, 4, 4]), "clients": _cell(2, 1, [1, 1, 1, 1, 1, 1, 2]),
              "viewings": _cell(1, 1, [0, 0, 0, 0, 0, 0, 1]),
              "fee": _cell(5_000_000, 5_000_000, [0, 0, 0, 0, 0, 0, 5_000_000])},
    "7d": {"listings": _cell(4, 2, [2, 2, 2, 3, 3, 3, 4]), "clients": _cell(2, 1, [1, 1, 1, 1, 1, 2, 2]),
           "viewings": _cell(2, 0, [0, 0, 0, 0, 1, 0, 1]),
           "fee": _cell(8_000_000, 6_000_000, [0, 0, 3_000_000, 0, 0, 0, 5_000_000])},
    "30d": {"listings": _cell(4, 3, [1, 2, 2, 3, 3, 3, 4]), "clients": _cell(2, 2, [1, 1, 1, 2, 2, 2, 2]),
            "viewings": _cell(7, 4, [0, 1, 0, 1, 0, 1, 4]),
            "fee": _cell(10_000_000, 10_000_000, [0, 2_000_000, 0, 0, 3_000_000, 0, 5_000_000])},
}


def _dash_reply(trends):
    today = dict(n1.EMPTY_REPLIES["/api/today"], counts={"listings": 4, "clients": 2, "viewings_upcoming": 1},
                 listed_count=4, open_clients_total=2, status_counts={"submitted": 4}, trends=trends)
    return {"/api/today": today}


def _sparks(html):
    return sorted(a["data-spark"] for a in attrs_with(html, "data-spark"))


def _expect_sparks(rng, trends=TRENDS):
    return sorted(",".join(str(x) for x in c["series"]) for c in trends[rng].values() if c)


@needs_node
def test_dashboard_default_tab_is_7d_with_four_sparklines(tmp_path):
    res = render3(tmp_path, "/dashboard", _dash_reply(TRENDS))
    html = res["html"]
    for label in ("Hôm nay", "7 ngày", "30 ngày"):
        assert label in text(html), label
    for rng in RANGES:
        assert attrs_with(html, "data-range", rng) or any(v == rng for k, v in n1.scan(html).data_values), rng
    assert _sparks(html) == _expect_sparks("7d")
    assert "+2" in text(html)        # căn đang đăng +2 so với tuần trước


@needs_node
def test_dashboard_tabs_switch_all_four_tiles_without_new_requests(tmp_path):
    res = render3(tmp_path, "/dashboard", _dash_reply(TRENDS), clicks=["30d", "today", "7d"])
    assert all(res["clicks"]), "không tìm thấy tab có data-* = 30d/today/7d"
    after30, after_today, after7 = res["afters"]
    assert _sparks(after30["html"]) == _expect_sparks("30d")
    assert "+3" in text(after30["html"])                            # căn đang đăng +3 trong 30 ngày
    assert _sparks(after_today["html"]) == _expect_sparks("today")
    assert _sparks(after7["html"]) == _expect_sparks("7d")
    assert "select" in after30["haptics"]
    # đổi tab không gọi mạng thêm: /api/today đúng một lần, chỉ route có sẵn
    assert after7["calls"].count("GET /api/today") == 1, after7["calls"]
    assert all(c in ("GET /api/today", "GET /api/viewings", "GET /api/profile") for c in after7["calls"]), after7["calls"]


@needs_node
def test_dashboard_hides_fee_tile_when_server_hides_fee(tmp_path):
    trends = {r: dict(TRENDS[r], fee=None) for r in RANGES}
    res = render3(tmp_path, "/dashboard", _dash_reply(trends), clicks=["30d"])
    assert "Hoa hồng đã chốt" not in text(res["html"])
    assert _sparks(res["html"]) == _expect_sparks("7d", trends)
    assert len(_sparks(res["afters"][0]["html"])) == 3


@needs_node
def test_dashboard_zero_trends_render_flat_not_error(tmp_path):
    zero = {r: {t: _cell(0, 0, [0] * 7) for t in TILES} for r in RANGES}
    res = render3(tmp_path, "/dashboard", _dash_reply(zero))
    assert _sparks(res["html"]) == ["0,0,0,0,0,0,0"] * 4
    assert "NaN" not in res["html"] and "undefined" not in res["html"]


# ---------- 2. Hồ sơ UI ----------
@needs_node
def test_profile_shows_deals_closed_this_month(tmp_path):
    """Đổi thiết kế 23/11 (docs/design/v3-tools-regroup-spec-2026-11-23.md dòng 25, Khanh duyệt "Bỏ Công cụ, chia lại"):
    Hồ sơ BỎ dòng "Đã chốt tháng này" (6a746ab9). Trước đó test này đòi dòng phải có (e799b2e8)."""
    prof = {"name": "Kevin Do", "tier": "free", "is_admin": False,
            "stats": {"active_listings": 8, "total_listings": 9, "rented_listings": 1, "deals_this_month": 2}}
    res = render3(tmp_path, "/profile", {"/api/profile": prof})
    t = text(res["html"])
    assert "Đã chốt tháng này" not in t, t


@needs_node
def test_profile_deals_zero_still_shows_label(tmp_path):
    """Đổi thiết kế 23/11 (tools-regroup-spec dòng 25): Hồ sơ không có dòng "Đã chốt tháng này", kể cả khi 0; không lỗi NaN."""
    prof = {"name": "Kevin Do", "tier": "free", "stats": {"deals_this_month": 0}}
    res = render3(tmp_path, "/profile", {"/api/profile": prof})
    assert "Đã chốt tháng này" not in text(res["html"])
    assert "NaN" not in res["html"]


# ---------- 3. Thông báo UI ----------
NOTIFY_PREFS_REPLY = [
    {"key": k, "label": lbl, "enabled": on} for k, lbl, on in (
        ("notify_match", "Khách khớp căn đang có", True), ("notify_quality", "Chất lượng tin", True),
        ("notify_trial", "Lượt thử và hạn gói", True), ("notify_booking", "Nhắc khi khách đặt lịch mà chưa phản hồi", True),
        ("notify_viewing", "Nhắc lịch xem", True), ("notify_digest", "Bản tin sáng, trưa, tối", False),
        ("notify_followup", "Nhắc việc tồn (khách, tin cũ)", True), ("notify_news", "Tin từ TrueNest", False))
]


def _notify(quiet):
    return {"/api/notify/prefs": {"prefs": NOTIFY_PREFS_REPLY, "quiet": quiet}}


def _checked(a):
    return any(a.get(k) == "true" for k in ("aria-checked", "aria-pressed", "aria-selected"))


def _time_inputs(html):
    return [a for tag, a in n1.scan(html).attrs if tag == "input" and a.get("type") == "time"]


@needs_node
def test_notifications_two_groups_news_switch_and_quiet_block(tmp_path):
    res = render3(tmp_path, "/profile/notifications", _notify({"mode": "off", "start": None, "end": None}))
    html, t = res["html"], text(res["html"])
    for s in ("Việc cần làm", "Khác", "Tin từ TrueNest", "Giờ yên lặng", "Tắt", "23:00", "Tuỳ chọn"):
        assert s in t, s
    assert t.index("Khác") < t.index("Tin từ TrueNest") < t.index("Giờ yên lặng")
    news = attrs_with(html, "data-key", "notify_news")
    assert news and news[0].get("aria-checked") == "false"
    opts = {v: a for v in ("off", "night", "custom") for _, a in n1.scan(html).attrs
            if any(k.startswith("data-") and a[k] == v for k in a)}
    assert set(opts) == {"off", "night", "custom"}, opts
    assert _checked(opts["off"]) and not _checked(opts["night"]) and not _checked(opts["custom"])
    assert not _time_inputs(html)


@needs_node
def test_quiet_night_choice_puts_quiet_mode_to_existing_route(tmp_path):
    res = render3(tmp_path, "/profile/notifications", _notify({"mode": "off"}), clicks=["night"])
    after = res["afters"][0]
    puts = [json.loads(b) for c, b in after["bodies"] if c == "PUT /api/notify/prefs" and b]
    assert puts, after["calls"]
    body = puts[-1]
    assert body.get("pref") == "quiet"
    assert isinstance(body.get("enabled"), dict) and body["enabled"].get("mode") == "night", body
    assert not [c for c in after["calls"] if c.startswith("PUT ") and c != "PUT /api/notify/prefs"]
    assert "select" in after["haptics"]


@needs_node
def test_quiet_custom_opens_two_time_fields(tmp_path):
    res = render3(tmp_path, "/profile/notifications", _notify({"mode": "off"}), clicks=["custom"])
    assert len(_time_inputs(res["afters"][0]["html"])) == 2


@needs_node
def test_saved_custom_quiet_shows_both_times(tmp_path):
    res = render3(tmp_path, "/profile/notifications", _notify({"mode": "custom", "start": "23:30", "end": "06:15"}))
    inputs = _time_inputs(res["html"])
    assert len(inputs) == 2
    assert sorted(a.get("value") for a in inputs) == ["06:15", "23:30"]


@needs_node
def test_news_switch_saves_through_existing_toggle(tmp_path):
    res = render3(tmp_path, "/profile/notifications", _notify({"mode": "off"}), clicks=["notify_news"])
    puts = [json.loads(b) for c, b in res["afters"][0]["bodies"] if c == "PUT /api/notify/prefs" and b]
    assert puts and puts[-1] == {"pref": "notify_news", "enabled": True}


# ---------- 4. Nâng cấp + Chào mừng: mẫu 28/29 có nút đáy -> giữ ----------
def _bottombar(html):
    m = re.search(r'<div class="[^"]*bottombar[^"]*">(.*?)</div>', html, re.S)
    return m


@needs_node
def test_upgrade_keeps_one_bottom_action_like_mock_28(tmp_path):
    plans = [{"tier": "free", "price_vnd": 0, "benefits_vi": ["Căn không giới hạn"]},
             {"tier": "premium", "price_vnd": 299000, "benefits_vi": ["Mọi thứ của Free"]}]
    res = render3(tmp_path, "/profile/upgrade", {"/api/premium/status": {"tier": "free", "plans": plans, "trials": {}}})
    html = res["html"]
    bar = _bottombar(html)
    assert bar, "mẫu 28 có nút đáy"
    buttons = re.findall(r"<button\b", bar.group(1))
    assert len(buttons) == 1
    assert "Nâng cấp" in text(bar.group(1)) or "nâng cấp" in text(bar.group(1))
    assert html.rstrip().endswith("</div>") and html.index("bottombar") > html.index("v3-plans")


@needs_node
def test_welcome_keeps_two_bottom_actions_like_mock_29(tmp_path):
    res = render3(tmp_path, "/welcome", {"/api/today": {"registered": False, "bot_link": "https://t.me/truenest_bot"}})
    bar = _bottombar(res["html"])
    assert bar, "mẫu 29 có nút đáy"
    t = text(bar.group(1))
    assert "Đăng căn đầu tiên" in t and "Để sau" in t
    assert len(re.findall(r"<button\b", bar.group(1))) == 2


# ---------- 5. Lời chào ----------
def _hub(profile):
    today = dict(n1.EMPTY_REPLIES["/api/today"], counts={"listings": 1}, first_name=profile.get("first_name"))
    return {"/api/profile": profile, "/api/today": today}


@needs_node
def test_greeting_uses_telegram_first_name_v3(tmp_path):
    replies = _hub({"name": "Đỗ Quốc Khanh", "first_name": "Kevin", "tier": "free", "stats": {}})
    t = text(render3(tmp_path, "/", replies, name="greet_fn")["html"])
    assert "Chào Kevin" in t, t[:300]
    assert "Chào Khanh" not in t


@needs_node
def test_greeting_falls_back_to_last_word_of_name_v3(tmp_path):
    replies = _hub({"name": "Đỗ Quốc Khanh", "tier": "free", "stats": {}})
    assert "Chào Khanh" in text(render3(tmp_path, "/", replies, name="greet_old")["html"])


@needs_node
def test_v2_hub_never_greets_with_last_word_when_first_name_known(tmp_path):
    """Đo 23/11: v2/pages-hub.js có hàm greeting() nhưng trang chính v2 không gọi (greet để trống).
    Nếu v2 có lời chào thì phải dùng first_name; không bắt v2 thêm lời chào mới."""
    replies = _hub({"name": "Đỗ Quốc Khanh", "first_name": "Kevin", "tier": "free", "stats": {}})
    t = text(render2(tmp_path, "/", replies, name="greet_fn")["html"])
    assert "Chào Khanh" not in t
    if "Chào " in t:
        assert "Chào Kevin" in t
    src = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    m = re.search(r"function greeting\(p[^)]*\)\s*\{(.*?)\n  \}", src, re.S)
    if m:   # hàm còn thì phải ưu tiên first_name
        assert "first_name" in m.group(1)


# ---------- 6. Xem thử ở Cài đặt ----------
SAMPLE_STRINGS = ("Trương Quang Được", "An Dương Vương", "Ví dụ minh hoạ", "Ví dụ minh họa")


def test_settings_source_has_no_fixed_sample_listings():
    src = (V3 / "pages-settings.js").read_text(encoding="utf-8")
    found = [s for s in SAMPLE_STRINGS if s in src]
    assert not found, found


@needs_node
def test_settings_preview_uses_brokers_first_real_listing(tmp_path):
    item = {"id": "L1", "title": "Đường Lê Duẩn", "price": "9,5tr", "price_vnd": 9_500_000, "status": "submitted",
            "district": "Hải Châu", "bedrooms": 2, "area_m2": 60, "photos": []}
    replies = {"/api/listings": {"items": [item], "listings": [item], "total": 1, "limit": 1, "offset": 0}}
    res = render3(tmp_path, "/settings", replies)
    t = text(res["html"])
    assert "Xem thử" in t
    assert "Đường Lê Duẩn" in t
    assert not [s for s in SAMPLE_STRINGS if s in t]
    assert "GET /api/listings" in res["calls"]
    assert all(c.split(" ", 1)[1] in ("/api/profile", "/api/listings") for c in res["calls"]), res["calls"]


@needs_node
def test_settings_preview_block_absent_without_listings(tmp_path):
    res = render3(tmp_path, "/settings", {"/api/listings": {"items": [], "listings": [], "total": 0}})
    t = text(res["html"])
    assert "Bộ màu" in t
    assert "Xem thử" not in t
    assert not [s for s in SAMPLE_STRINGS if s in t]


# ---------- luật v3 ----------
def test_v3_sources_still_pass_static_gate():
    files = sorted(p for p in V3.iterdir() if p.suffix in (".js", ".css") and p.name != "tokens.css")
    found = {p.name: n1._v3_gate_violations(p.name, p.read_text(encoding="utf-8")) for p in files}
    assert not {k: v for k, v in found.items() if v}, found
