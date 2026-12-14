"""NIGHTMSG 13/12: the /s/ booking-expired notice to the broker (send_queue kind share_booking_expired) is held in the
shared quiet window 23:00-06:00 Vietnam time and goes out at 06:00; outside it, at once; never twice.
Reuses the queue's own hold (next_try_at) with the renter quiet-hours helper; real db.send_queue on a temp database,
only the clock and the send function are fake."""
import asyncio
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import test_flows  # noqa: E402,F401

from core import config  # noqa: E402
import db  # noqa: E402
from db import send_queue, vntime  # noqa: E402
from db.core import connect  # noqa: E402

BROKER = 992077


def vn(day, hh, mm=0):
    return dt.datetime.combine(day, dt.time(hh, mm), tzinfo=vntime.VN_TZ).timestamp()


D = dt.date(2026, 12, 13)


class NightMsg(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_nightmsg_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        db.get_or_create_broker(BROKER, "broker", "Broker Night")
        self.sent = []

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_at(self, now):
        async def fake_send(chat_id, payload):
            self.sent.append((now, payload["_kind"], payload.get("booking_id")))
        asyncio.run(send_queue.send_due(fake_send, now=now))

    def kinds(self):
        return [k for _, k, _ in self.sent]

    def test_2330_is_held_and_sent_at_0600(self):
        send_queue.enqueue("share_booking_expired", "sb:n1", BROKER, {"booking_id": "sb:n1"}, now=vn(D, 23, 30))
        self.run_at(vn(D, 23, 30))
        self.run_at(vn(D, 23, 59))
        self.run_at(vn(D + dt.timedelta(days=1), 5, 59))
        self.assertEqual(self.sent, [], "the expiry notice went out inside 23:00-06:00")
        self.run_at(vn(D + dt.timedelta(days=1), 6, 0))
        self.assertEqual(self.kinds(), ["share_booking_expired"])

    def test_1400_is_sent_at_once(self):
        send_queue.enqueue("share_booking_expired", "sb:n2", BROKER, {"booking_id": "sb:n2"}, now=vn(D, 14, 0))
        self.run_at(vn(D, 14, 0))
        self.assertEqual(self.kinds(), ["share_booking_expired"])

    def test_no_duplicate_when_the_process_runs_again(self):
        send_queue.enqueue("share_booking_expired", "sb:n3", BROKER, {"booking_id": "sb:n3"}, now=vn(D, 23, 30))
        for hh, mm in ((23, 30), (23, 45)):
            self.run_at(vn(D, hh, mm))
        nxt = D + dt.timedelta(days=1)
        for hh, mm in ((6, 0), (6, 1), (6, 30), (9, 0)):       # a restarted process keeps ticking
            self.run_at(vn(nxt, hh, mm))
        self.assertEqual(self.kinds(), ["share_booking_expired"], self.sent)
        with closing(connect(config.DB_PATH)) as conn:
            rows = conn.execute("SELECT status FROM send_queue WHERE kind='share_booking_expired'").fetchall()
        self.assertEqual([r[0] for r in rows], ["sent"])

    def test_other_broker_notices_are_not_held(self):
        send_queue.enqueue("share_booking_created", "sb:n4", BROKER, {"booking_id": "sb:n4"}, now=vn(D, 23, 30))
        self.run_at(vn(D, 23, 30))
        self.assertEqual(self.kinds(), ["share_booking_created"])


if __name__ == "__main__":
    unittest.main()
