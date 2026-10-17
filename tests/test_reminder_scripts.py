"""Root cron scripts: Vietnam wall-clock display and listing age.

Each script's own section/main function is driven with the db calls it makes
stubbed to return fixed rows; stdout is captured and checked.

The host time zone is pinned to America/Edmonton where the platform supports
tzset (Linux/macOS). On Windows tzset does not exist, so the host zone is
whatever the machine uses; the test still checks the printed text against
the Vietnam wall clock, which is what fails on the unchanged code.
"""
import contextlib
import io
import os
import sys
import time
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import test_flows  # noqa: E402,F401  (sets the test DB before bot imports)

import db  # noqa: E402
import followup_reminder  # noqa: E402
import midday_summary  # noqa: E402
import morning_brief  # noqa: E402
import nudge  # noqa: E402
import pending_nudges  # noqa: E402
import refresh  # noqa: E402
import viewing_reminder  # noqa: E402


# 2026-10-18 10:00 in Asia/Ho_Chi_Minh (UTC+7)
EPOCH_1018_10H = 1792292400
DAY = 86400
BROKER = {"user_id": 73101, "username": "tester", "display_name": "Tester"}


def _noop(*args, **kwargs):
    return None


def _run(fn, argv=("script.py",), **stubs):
    """Call fn with db functions stubbed; return what it printed."""
    stubs.setdefault("init_db", _noop)
    buf = io.StringIO()
    with patch.object(sys, "argv", list(argv)), \
            patch.multiple(db, **stubs), \
            contextlib.redirect_stdout(buf):
        fn()
    return buf.getvalue()


class TZCase(unittest.TestCase):
    def setUp(self):
        self._old_tz = os.environ.get("TZ")
        os.environ["TZ"] = "America/Edmonton"
        if hasattr(time, "tzset"):
            time.tzset()

    def tearDown(self):
        if self._old_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self._old_tz
        if hasattr(time, "tzset"):
            time.tzset()


class TestVietnamTimeDisplay(TZCase):
    def test_viewing_reminder_shows_vn_time_and_date(self):
        v = {"id": 1, "broker_id": BROKER["user_id"],
             "display_name": "Tester", "client_name": "Khach",
             "listing_id": None, "scheduled_at": EPOCH_1018_10H}
        out = _run(viewing_reminder.main, argv=("viewing_reminder.py",),
                   due_viewings=lambda **k: [v])
        self.assertIn("10:00", out)
        self.assertIn("ngày 18/10", out)

    def test_followup_viewing_block_shows_vn_date(self):
        v = {"id": 1, "scheduled_at": EPOCH_1018_10H,
             "listing_ids": [], "feedback": ""}
        lines = followup_reminder._viewing_block(v)
        self.assertIn("ngày 18/10", lines[0])

    def test_pending_unfeedbacked_shows_vn_date(self):
        v = {"id": 1, "client_name": "Khach", "scheduled_at": EPOCH_1018_10H}
        out = _run(pending_nudges.section_unfeedbacked,
                   list_brokers=lambda *a, **k: [BROKER],
                   unfeedbacked_viewings=lambda uid, **k: [v])
        self.assertIn("Ngày 18/10", out)

    def test_pending_idle_clients_shows_vn_date(self):
        c = {"id": 1, "name": "Khach", "created_at": EPOCH_1018_10H}
        out = _run(pending_nudges.section_idle_clients,
                   list_brokers=lambda *a, **k: [BROKER],
                   idle_new_clients=lambda uid, **k: [c])
        self.assertIn("từ ngày 18/10", out)

    def test_pending_unseen_responses_shows_vn_date(self):
        r = {"id": 1, "client_id": 5, "n_resp": 2,
             "latest_at": EPOCH_1018_10H}
        out = _run(pending_nudges.section_unseen_responses,
                   list_brokers=lambda *a, **k: [BROKER],
                   unseen_match_responses=lambda uid, **k: [r],
                   get_client=lambda cid, **k: {"name": "Khach"})
        self.assertIn("từ ngày 18/10", out)

    def test_morning_brief_shows_vn_hour(self):
        v = {"id": 1, "client_name": "Khach", "listing_ids": [],
             "scheduled_at": EPOCH_1018_10H}
        out = _run(lambda: morning_brief.brief_broker(BROKER, 0, 2 ** 40),
                   clear_old_checklist=_noop,
                   list_checklist=lambda uid: [],
                   viewings_between=lambda uid, a, b: [v],
                   stale_clients=lambda uid, **k: [],
                   stale_listings=lambda **k: [])
        self.assertIn("• 10h: Dẫn Khach", out)

    def test_midday_summary_shows_vn_hour(self):
        v = {"id": 1, "client_id": 5, "client_name": "Khach",
             "listing_ids": [], "feedback": "",
             "scheduled_at": EPOCH_1018_10H}
        out = _run(lambda: midday_summary.summarize_broker(
                       BROKER, EPOCH_1018_10H - 10 * 3600,
                       EPOCH_1018_10H + 2 * 3600, EPOCH_1018_10H + 14 * 3600),
                   count_listings_created=lambda *a: 0,
                   viewings_between=lambda uid, a, b: [v],
                   stale_clients=lambda uid, **k: [])
        self.assertIn("• 10h: dẫn Khach", out)


class TestListingAge(TZCase):
    def _listing(self):
        now = time.time()
        return {"id": 1, "broker_id": BROKER["user_id"],
                "display_name": "Tester",
                "parsed": {"bedrooms": 2.0, "district": "Hải Châu",
                           "price_vnd": 15_000_000},
                "updated_at": now - 1 * DAY,
                "confirmed_at": now - 10 * DAY}

    def test_nudge_age_uses_confirmed_at(self):
        out = _run(nudge.main, argv=("nudge.py",),
                   stale_listings=lambda **k: [self._listing()])
        self.assertIn("đã 10 ngày rồi", out)

    def test_refresh_age_uses_confirmed_at(self):
        out = _run(refresh.main, argv=("refresh.py",),
                   stale_listings=lambda **k: [self._listing()])
        self.assertIn("đã 10 ngày rồi", out)

    def test_pending_stale_listings_age_uses_confirmed_at(self):
        out = _run(pending_nudges.section_stale_listings,
                   stale_listings=lambda **k: [self._listing()],
                   get_broker=lambda uid, **k: BROKER)
        self.assertIn("10 ngày chưa update", out)


if __name__ == "__main__":
    unittest.main()
