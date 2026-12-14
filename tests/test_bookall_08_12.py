"""BOOKALL (Khanh 08/12): one /s/ booking of several homes = ONE viewing; per-home answers; 2-awake-hour reminder;
confirmation clock for the admin. Real db/share + db/viewing_listings + listings/write_core on a temp database;
the only fakes are the clock and the send function of the queue."""
import datetime as dt
import os
import shutil
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import test_flows  # noqa: E402,F401  (config reads the DB path at import time; same order as the other share suites)

from core import config  # noqa: E402
import db  # noqa: E402
from db import share as share_db, viewing_listings as vl, vntime  # noqa: E402
from listings import write_core  # noqa: E402

BROKER = 992001
PHONE = "0905123456"


def vn(day, hh, mm=0):
    return dt.datetime.combine(day, dt.time(hh, mm), tzinfo=vntime.VN_TZ).timestamp()


class BookAllBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_bookall_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        db.get_or_create_broker(BROKER, "broker", "Broker One")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", phone="0905 123 456", zalo="0905123456")
        self.n = 0
        self.day = (vntime.now() + dt.timedelta(days=2)).date()
        self.iso = self.day.isoformat()
        self.other_day = (self.day + dt.timedelta(days=1)).isoformat()

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def home(self):
        self.n += 1
        parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 60 + self.n, "district": "Sơn Trà",
                  "building_name": f"Tower{self.n}", "price_vnd": 9_000_000 + self.n * 500_000,
                  "property_type": "apartment", "floor_number": 2 + self.n}
        lid = db.create_listing(BROKER, raw_text=f"Tower{self.n}", status="submitted", parsed=parsed)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        return lid

    def page(self, ids):
        token = share_db.create_share_page(BROKER, ids)
        return token, db.get_share_page(token, bump_view=False)

    def book(self, token, page, ids=None, one=None, band="morning", date=None, phone=PHONE, name="Emma Wilson"):
        kw = {"listing_ids": ids} if ids is not None else {"listing_id": one}
        return share_db.create_share_booking_with_pending(
            page, token, name, phone, preferred_date=date or self.iso, preferred_band=band,
            contact_channel="zalo", **kw)


class MergeRules(BookAllBase):
    def test_three_homes_make_one_viewing_and_three_bookings(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["bookings"]), 3)
        v = db.get_viewing(res["viewing_id"])
        self.assertEqual(v["listing_ids"], [a, b, c])
        self.assertEqual(v["status"], "pending")
        self.assertEqual(vl.states_map(res["viewing_id"]), {a: "pending", b: "pending", c: "pending"})
        with closing(share_db.connect()) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM viewings WHERE broker_id=?", (BROKER,)).fetchone()[0], 1)
            ids = {r[0] for r in conn.execute("SELECT viewing_id FROM share_bookings")}
        self.assertEqual(ids, {res["viewing_id"]})

    def test_old_single_home_call_keeps_its_shape(self):
        a = self.home()
        token, page = self.page([a])
        res = self.book(token, page, one=a)
        self.assertTrue(res["ok"])
        self.assertTrue(res["booking_id"].startswith("sb:") and res["booking_code"])
        self.assertFalse(res.get("merged"))
        st = share_db.booking_status(token, res["booking_code"])
        self.assertEqual(st["state"], "pending")
        self.assertFalse(st["late"])

    def test_later_booking_same_day_and_band_joins_the_pending_viewing(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        first = self.book(token, page, one=a)
        second = self.book(token, page, one=b)
        self.assertTrue(second["merged"])
        self.assertEqual(second["viewing_id"], first["viewing_id"])
        self.assertEqual(db.get_viewing(first["viewing_id"])["listing_ids"], [a, b])
        self.assertNotEqual(second["booking_code"], first["booking_code"])

    def test_later_booking_joins_a_fixed_viewing_as_pending_home_only(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        first = self.book(token, page, one=a)
        write_core.confirm_viewing(BROKER, first["viewing_id"], source="web", hour="10:00")
        second = self.book(token, page, one=b)
        self.assertTrue(second["merged"])
        v = db.get_viewing(first["viewing_id"])
        self.assertEqual(v["status"], "scheduled")               # the visit is NOT asked again
        self.assertEqual(vl.states_map(v["id"]), {a: "ok", b: "pending"})
        self.assertEqual(share_db.booking_status(token, first["booking_code"])["state"], "confirmed")
        self.assertEqual(share_db.booking_status(token, second["booking_code"])["state"], "pending")
        with closing(share_db.connect()) as conn:       # the new booking sees the number already open
            row = conn.execute("SELECT contact_released_at FROM share_bookings WHERE id=?",
                               (second["booking_id"],)).fetchone()
        self.assertIsNotNone(row[0])

    def test_other_day_or_other_band_is_a_separate_viewing(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        first = self.book(token, page, one=a)
        other_band = self.book(token, page, one=b, band="afternoon")
        other_day = self.book(token, page, one=c, date=self.other_day)
        self.assertEqual(len({first["viewing_id"], other_band["viewing_id"], other_day["viewing_id"]}), 3)
        self.assertFalse(other_band["merged"] or other_day["merged"])

    def test_ceiling_is_five_homes(self):
        ids = [self.home() for _ in range(6)]
        token, page = self.page(ids)
        over = self.book(token, page, ids)
        self.assertFalse(over["ok"])
        self.assertEqual(over["pending"]["kind"], "too_many_listings")
        five = self.book(token, page, ids[:5])
        self.assertTrue(five["ok"])
        self.assertEqual(len(db.get_viewing(five["viewing_id"])["listing_ids"]), 5)
        again = self.book(token, page, one=ids[5])               # a 6th home may not join the full visit
        self.assertFalse(again["ok"])
        self.assertEqual(again["pending"]["kind"], "too_many_listings")
        self.assertEqual(len(db.get_viewing(five["viewing_id"])["listing_ids"]), 5)

    def test_two_threads_booking_different_homes_end_in_one_viewing(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        results = []

        def run(lid):
            results.append(self.book(token, page, one=lid))
        threads = [threading.Thread(target=run, args=(x,)) for x in (a, b)]
        [t.start() for t in threads]
        [t.join(60) for t in threads]
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r["ok"] for r in results), results)
        self.assertEqual(len({r["viewing_id"] for r in results}), 1)
        self.assertEqual(sorted(db.get_viewing(results[0]["viewing_id"])["listing_ids"]), sorted([a, b]))


class CancelAndAnswer(BookAllBase):
    def test_guest_drops_one_home_the_viewing_stays(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        code_b = [x for x in res["bookings"] if x["listing_id"] == b][0]["booking_code"]
        out = share_db.cancel_booking_by_code(token, code_b)
        self.assertEqual(out["state"], "cancelled")
        v = db.get_viewing(res["viewing_id"])
        self.assertEqual(v["status"], "pending")
        self.assertEqual(v["listing_ids"], [a, c])
        with closing(share_db.connect()) as conn:
            rows = conn.execute("SELECT kind, payload FROM send_queue").fetchall()
        self.assertTrue(any(r[0] == "share_booking_created" and '"dropped": true' in r[1] for r in rows))

    def test_dropping_the_last_home_closes_the_viewing(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        res = self.book(token, page, [a, b])
        codes = {x["listing_id"]: x["booking_code"] for x in res["bookings"]}
        share_db.cancel_booking_by_code(token, codes[a])
        self.assertEqual(db.get_viewing(res["viewing_id"])["status"], "pending")
        share_db.cancel_booking_by_code(token, codes[b])
        self.assertEqual(db.get_viewing(res["viewing_id"])["status"], "cancelled")

    def test_single_home_cancel_still_closes_like_before(self):
        a = self.home()
        token, page = self.page([a])
        res = self.book(token, page, one=a)
        share_db.cancel_booking_by_code(token, res["booking_code"])
        self.assertEqual(db.get_viewing(res["viewing_id"])["status"], "cancelled")

    def test_confirm_sheet_unticked_home_becomes_no(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        codes = {x["listing_id"]: x["booking_code"] for x in res["bookings"]}
        out = write_core.confirm_viewing(BROKER, res["viewing_id"], source="web", hour="10:00", ok_listing_ids=[a, c])
        self.assertTrue(out["ok"])
        self.assertEqual(vl.states_map(res["viewing_id"]), {a: "ok", b: "no", c: "ok"})
        self.assertEqual(db.get_viewing(res["viewing_id"])["listing_ids"], [a, c])
        self.assertEqual(share_db.booking_status(token, codes[a])["state"], "confirmed")
        self.assertEqual(share_db.booking_status(token, codes[b])["state"], "declined")

    def test_confirm_with_no_ticked_home_is_refused(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        res = self.book(token, page, [a, b])
        out = write_core.confirm_viewing(BROKER, res["viewing_id"], source="web", hour="10:00", ok_listing_ids=[])
        self.assertFalse(out["ok"])
        self.assertEqual(db.get_viewing(res["viewing_id"])["status"], "pending")

    def test_answer_one_added_home_then_last_no_closes(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        first = self.book(token, page, one=a)
        write_core.confirm_viewing(BROKER, first["viewing_id"], source="web", hour="10:00")
        second = self.book(token, page, one=b)
        out = write_core.answer_viewing_listing(BROKER, first["viewing_id"], b, True, source="web")
        self.assertEqual(out["listing_state"], "ok")
        self.assertEqual(share_db.booking_status(token, second["booking_code"])["state"], "confirmed")
        out = write_core.answer_viewing_listing(BROKER, first["viewing_id"], a, False, source="web")
        self.assertFalse(out["viewing_closed"])                  # b is still in
        out = write_core.answer_viewing_listing(BROKER, first["viewing_id"], b, False, source="web")
        self.assertTrue(out["viewing_closed"])
        self.assertEqual(db.get_viewing(first["viewing_id"])["status"], "cancelled")


class AwakeClock(BookAllBase):
    def test_two_awake_hours_across_the_night(self):
        day = dt.date(2026, 12, 9)
        self.assertEqual(vl.awake_deadline(vn(day, 21, 30)), vn(day + dt.timedelta(days=1), 6, 30))
        self.assertEqual(vl.awake_deadline(vn(day, 10, 0)), vn(day, 12, 0))
        self.assertEqual(vl.awake_deadline(vn(day, 23, 0)), vn(day + dt.timedelta(days=1), 8, 0))   # inside the night
        self.assertEqual(vl.awake_seconds(vn(day, 21, 30), vn(day + dt.timedelta(days=1), 6, 30)), 7200)
        self.assertTrue(vl.is_late(vn(day, 21, 30), vn(day + dt.timedelta(days=1), 6, 31)))
        self.assertFalse(vl.is_late(vn(day, 21, 30), vn(day + dt.timedelta(days=1), 6, 29)))

    def test_nudge_is_one_per_viewing_after_two_awake_hours(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        with closing(share_db.connect()) as conn:
            created = conn.execute("SELECT MIN(created_at) FROM share_bookings").fetchone()[0]
        early = vl.awake_deadline(created) - 60
        self.assertEqual(share_db.queue_share_booking_nudges(early), 0)
        self.assertEqual(share_db.queue_share_booking_nudges(vl.awake_deadline(created) + 1), 1)
        self.assertEqual(share_db.queue_share_booking_nudges(vl.awake_deadline(created) + 5), 0)
        with closing(share_db.connect()) as conn:
            rows = conn.execute("SELECT payload FROM send_queue WHERE kind='share_booking_nudge'").fetchall()
            stamped = conn.execute("SELECT COUNT(*) FROM share_bookings WHERE nudged_at IS NOT NULL").fetchone()[0]
        self.assertEqual(len(rows), 1)
        self.assertEqual(stamped, 3)
        self.assertIn(res["viewing_id"], rows[0][0])

    def test_status_carries_the_late_flag(self):
        a = self.home()
        token, page = self.page([a])
        res = self.book(token, page, one=a)
        with closing(share_db.connect()) as conn:
            created = conn.execute("SELECT created_at FROM share_bookings").fetchone()[0]
        soon = share_db.booking_status(token, res["booking_code"], now=created + 60)
        later = share_db.booking_status(token, res["booking_code"], now=vl.awake_deadline(created) + 1)
        self.assertFalse(soon["late"])
        self.assertTrue(later["late"])


class QueueQuietHours(BookAllBase):
    def test_nudge_ignores_the_renter_quiet_hours(self):
        import asyncio
        from db import send_queue
        a = self.home()
        token, page = self.page([a])
        self.book(token, page, one=a)
        sent = []

        async def fake_send(chat_id, payload):
            sent.append(payload["_kind"])
        send_queue.enqueue("share_booking_nudge", "sb:probe", BROKER, {"booking_id": "sb:probe"}, now=1000.0)
        with patch("renter.renter_notify.quiet_until", return_value=10 ** 12):
            asyncio.run(send_queue.send_due(fake_send, now=2000.0))
        self.assertEqual(sent, ["share_booking_nudge"])        # the renter-bot night did not hold it back

    def test_expired_notice_waits_for_the_shared_quiet_window(self):
        import asyncio
        from db import send_queue
        sent = []

        async def fake_send(chat_id, payload):
            sent.append(payload["_kind"])
        send_queue.enqueue("share_booking_expired", "sb:probe2", BROKER, {"booking_id": "sb:probe2"}, now=1000.0)
        with patch("renter.renter_notify.quiet_until", return_value=10 ** 12), \
                patch("db.notify.broker_quiet_until", return_value=0):
            asyncio.run(send_queue.send_due(fake_send, now=2000.0))
        self.assertEqual(sent, [])      # NIGHTMSG 13/12: held in the shared 23:00-06:00 window (tests/test_nightmsg_13_12.py)

    def test_expired_notice_waits_for_the_broker_quiet_hours(self):
        import asyncio
        from db import send_queue
        sent = []

        async def fake_send(chat_id, payload):
            sent.append(payload["_kind"])
        send_queue.enqueue("share_booking_expired", "sb:probe3", BROKER, {"booking_id": "sb:probe3"}, now=1000.0)
        with patch("renter.renter_notify.quiet_until", return_value=0), \
                patch("db.notify.broker_quiet_until", return_value=10 ** 12):
            asyncio.run(send_queue.send_due(fake_send, now=2000.0))
        self.assertEqual(sent, [])


class ConfirmClock(BookAllBase):
    def test_confirmed_at_is_the_first_confirmation_only(self):
        a = self.home()
        token, page = self.page([a])
        res = self.book(token, page, one=a)
        self.assertIsNone(db.get_viewing(res["viewing_id"]).get("confirmed_at"))
        write_core.confirm_viewing(BROKER, res["viewing_id"], source="web", hour="10:00")
        first = db.get_viewing(res["viewing_id"])["confirmed_at"]
        self.assertIsNotNone(first)
        write_core.reschedule_viewing(BROKER, res["viewing_id"], vn(self.day, 11), source="web")
        self.assertEqual(db.get_viewing(res["viewing_id"])["confirmed_at"], first)

    def test_late_rate_is_split_by_source(self):
        from db import renter as renter_db
        renter_db.migrate()
        day = dt.date(2026, 12, 1)
        now = vn(day + dt.timedelta(days=5), 12)
        with closing(share_db.connect()) as conn:
            def viewing(vid, created, confirmed):
                conn.execute(
                    "INSERT INTO viewings (id,broker_id,client_name,scheduled_at,status,notes,feedback,created_at,"
                    "updated_at,confirmed_at,listing_ids) VALUES (?,?,?,?,'scheduled','','',?,?,?,'[]')",
                    (vid, BROKER, "x", now + 86400, created, created, confirmed))
            # share: one on time (1h), one late (3 awake hours); renter: one late, one late, one on time
            viewing("vw:s1", vn(day, 10), vn(day, 11))
            viewing("vw:s2", vn(day, 10), vn(day, 13))
            for vid in ("vw:s1", "vw:s2"):
                conn.execute("INSERT INTO share_bookings (id,token,broker_id,name,phone,status,created_at,viewing_id)"
                             " VALUES (?,?,?,?,?,?,?,?)", ("sb:" + vid, "tok", BROKER, "n", "p", "new", 1.0, vid))
            viewing("vw:r1", vn(day, 10), vn(day, 14))
            viewing("vw:r2", vn(day, 10), vn(day, 14))
            viewing("vw:r3", vn(day, 10), vn(day, 10, 30))
            for i, vid in enumerate(("vw:r1", "vw:r2", "vw:r3")):
                conn.execute("INSERT INTO renter_contact_intents (request_id,broker_id,status,created_at,viewing_id)"
                             " VALUES (?,?,?,?,?)", (f"req{i}", BROKER, "booked", 1.0, vid))
            conn.commit()
        counts = vl.late_counts([BROKER], now=now)[BROKER]
        self.assertEqual(counts["share"], [1, 2])
        self.assertEqual(counts["renter"], [2, 3])
        summary = vl.late_summary(counts)
        self.assertTrue(summary["share_hot"] and summary["renter_hot"])       # 50% and 67% are >= 30%

    def test_admin_detail_api_takes_a_string_id_from_the_path(self):
        from webapp import api_admin
        with closing(db.connect()) as conn:
            now = vn(self.day, 18)
            conn.execute("INSERT INTO viewings (id,broker_id,client_name,listing_id,scheduled_at,status,created_at,confirmed_at,updated_at)"
                         " VALUES (?,?,?,?,?,?,?,?,?)", ("vw:s9", BROKER, "n", "x", now, "scheduled", vn(self.day, 10), vn(self.day, 14), now))
            conn.execute("INSERT INTO share_bookings (id,token,broker_id,name,phone,status,created_at,viewing_id)"
                         " VALUES (?,?,?,?,?,?,?,?)", ("sb:s9", "tok", BROKER, "n", "p", "new", 1.0, "vw:s9"))
            conn.commit()
        with patch.object(api_admin, "_is_admin", return_value=True),                 patch("db.viewing_listings._now", return_value=now):
            out, code = api_admin.get_broker_detail_api(1, str(BROKER), True)
        self.assertEqual(code, 200)
        self.assertEqual(out["late"]["share_total"], 1)        # was always 0: str key vs int key


class BrokerMessages(BookAllBase):
    """The texts are the ones of the approved mock (ui/mock-bookall-2026-12-08/v2/broker B01, B02, B03, B07)."""

    def build(self, res, **extra):
        from reminders import feat_notify
        payload = {"booking_id": res["booking_id"], "viewing_id": res["viewing_id"], "name": "Emma Wilson",
                   "preferred_date": self.iso, "preferred_band": "morning", "contact_channel": "zalo", **extra}
        nudge = payload.pop("nudge", False)
        return feat_notify.build_booking_message(BROKER, payload, nudge=nudge)

    def test_b01_three_homes(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        text, rows = self.build(res)
        self.assertIn("Khách vừa đặt lịch xem 3 căn!", text)
        self.assertIn("Emma Wilson · Trang giới thiệu căn", text)
        self.assertIn("3 căn khách muốn xem (chờ", text)
        self.assertIn(" 1. ", text)
        self.assertIn(" 3. ", text)
        self.assertIn("Bấm «Chốt giờ và căn» để chọn giờ và căn chủ nhà đồng ý.", text)

    def test_b03_nudge_two_hours(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        res = self.book(token, page, [a, b])
        text, _ = self.build(res, nudge=True)
        self.assertIn("Khách đặt lịch xem 2 giờ trước", text)
        self.assertIn("có thể nhắn", text)

    def test_b02_added_home_buttons_and_text(self):
        a, b = self.home(), self.home()
        token, page = self.page([a, b])
        first = self.book(token, page, one=a)
        write_core.confirm_viewing(BROKER, first["viewing_id"], source="web", hour="10:00")
        second = self.book(token, page, one=b)
        text, rows = self.build(second)
        self.assertIn("Khách thêm 1 căn vào buổi đã hẹn", text)
        self.assertIn("Căn mới (<b>Chờ xác nhận</b>)", text)
        self.assertIn(" 2. ", text)                              # numbering continues after the home already in
        data = [btn.callback_data for row in rows for btn in row if btn.callback_data]
        self.assertIn(f"vw:lok:{first['viewing_id']}:{b}", data)
        self.assertIn(f"vw:lno:{first['viewing_id']}:{b}", data)
        self.assertNotIn(f"vw:cf:{first['viewing_id']}", data)   # no whole-visit confirm again

    def test_b07_dropped_home(self):
        a, b, c = self.home(), self.home(), self.home()
        token, page = self.page([a, b, c])
        res = self.book(token, page, [a, b, c])
        code_c = [x for x in res["bookings"] if x["listing_id"] == c][0]
        share_db.cancel_booking_by_code(token, code_c["booking_code"])
        from reminders import feat_notify
        text, rows = feat_notify.build_booking_message(BROKER, {
            "booking_id": code_c["booking_id"], "viewing_id": res["viewing_id"], "listing_id": c, "dropped": True})
        self.assertIn("Khách bỏ 1 căn khỏi buổi xem", text)
        self.assertIn("🗑 Đã bỏ: ", text)
        self.assertIn("còn 2 căn:", text)


class Migration(BookAllBase):
    def test_old_viewings_get_one_row_per_home_by_status(self):
        with closing(share_db.connect()) as conn:
            for vid, status, ids in (("vw:old1", "pending", '["tg:a","tg:b"]'), ("vw:old2", "scheduled", '["tg:c"]'),
                                     ("vw:old3", "cancelled", '["tg:d"]')):
                conn.execute("INSERT INTO viewings (id,broker_id,client_name,scheduled_at,status,notes,feedback,"
                             "created_at,updated_at,listing_ids) VALUES (?,?,?,?,?,'','',1,1,?)",
                             (vid, BROKER, "x", 5.0, status, ids))
            conn.commit()
        db.init_db()
        db.init_db()                                                         # idempotent
        self.assertEqual(vl.states_map("vw:old1"), {"tg:a": "pending", "tg:b": "pending"})
        self.assertEqual(vl.states_map("vw:old2"), {"tg:c": "ok"})
        self.assertEqual(vl.states_map("vw:old3"), {"tg:d": "no"})


if __name__ == "__main__":
    unittest.main()
