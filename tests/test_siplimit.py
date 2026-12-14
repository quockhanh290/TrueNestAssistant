"""SIPLIMIT: the public-page per-IP limits survive a restart (stored in the DB), fall back to RAM on DB error."""
import os
import tempfile
import time
import unittest
from collections import defaultdict
from unittest.mock import patch

from core import config
import db
from db import rate_limit
from ai import translate
import webapp.share as share
import webapp.kho_public as kho_public


def _forget_ram():
    """Simulate a process restart: wipe the in-memory counters only (bypass any clear() that also wipes the DB)."""
    defaultdict.clear(share._rate_hits)
    defaultdict.clear(share._invalid_rate_hits)
    dict.clear(translate._visitor_hits)
    dict.clear(kho_public._rate._hits)


class SipLimitTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self._patch = patch.object(config, "DB_PATH", self.path)
        self._patch.start()
        db.init_db()
        _forget_ram()
        # _rate_hit() overwrites the module-level limit from the admin setting; other tests in the same worker leave 3 or 10 behind
        self._limit = kho_public._rate.limit
        kho_public._rate.limit = kho_public.PER_MINUTE

    def tearDown(self):
        kho_public._rate.limit = self._limit
        self._patch.stop()
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def test_share_booking_limit_survives_restart(self):
        for _ in range(3):
            self.assertFalse(share._rate_limited("booking", "tokA", "198.51.100.1"))
        _forget_ram()                                   # restart
        self.assertTrue(share._rate_limited("booking", "tokA", "198.51.100.1"))

    def test_other_ip_and_other_link_unaffected_after_restart(self):
        for _ in range(3):
            share._rate_limited("booking", "tokA", "198.51.100.1")
        _forget_ram()
        self.assertFalse(share._rate_limited("booking", "tokB", "198.51.100.2"))
        self.assertTrue(share._rate_limited("booking", "tokC", "198.51.100.1"))   # same IP, new link
        self.assertTrue(share._rate_limited("booking", "tokA", "198.51.100.9"))   # same link, new IP
        self.assertFalse(share._rate_limited("report", "tokD", "198.51.100.1"))   # other kind

    def test_invalid_submission_limit_survives_restart(self):
        for _ in range(20):
            self.assertFalse(share._invalid_rate_limited("booking", "tokA", "198.51.100.1"))
        _forget_ram()
        self.assertTrue(share._invalid_rate_limited("booking", "tokA", "198.51.100.1"))
        self.assertFalse(share._invalid_rate_limited("booking", "tokZ", "198.51.100.7"))

    def test_translation_limit_survives_restart(self):
        token = translate._VISITOR_IP.set("198.51.100.1")
        try:
            for _ in range(translate.VISITOR_TRANSLATIONS_PER_HOUR):
                self.assertTrue(translate._visitor_allows())
            _forget_ram()
            self.assertFalse(translate._visitor_allows())
            translate._VISITOR_IP.set("198.51.100.2")
            self.assertTrue(translate._visitor_allows())
        finally:
            translate._VISITOR_IP.reset(token)

    def test_kho_limit_survives_restart(self):
        for _ in range(kho_public.PER_MINUTE):
            self.assertTrue(kho_public._rate.hit("198.51.100.1", time.monotonic()))
        _forget_ram()
        self.assertFalse(kho_public._rate.hit("198.51.100.1", time.monotonic()))
        self.assertTrue(kho_public._rate.hit("198.51.100.2", time.monotonic()))

    def test_old_rows_are_swept(self):
        now = 1_000_000.0
        for _ in range(3):
            rate_limit.hit("t", ["k"], 5, 60, now=now)
        rate_limit.hit("t", ["other"], 5, 60, now=now)
        # a hit long after: this key's expired rows go, and the periodic sweep removes everyone's > 1 day old
        rate_limit.hit("t", ["k"], 5, 60, now=now + 2 * 86400)
        conn = db.connect()
        rows = conn.execute("SELECT key, COUNT(*) n FROM rate_hits GROUP BY key").fetchall()
        conn.close()
        self.assertEqual({r["key"]: r["n"] for r in rows}, {"k": 1})

    def test_window_slides(self):
        for i in range(3):
            self.assertTrue(rate_limit.hit("t", ["k"], 3, 60, now=100.0 + i))
        self.assertFalse(rate_limit.hit("t", ["k"], 3, 60, now=130.0))
        self.assertTrue(rate_limit.hit("t", ["k"], 3, 60, now=161.0))

    def test_db_error_falls_back_to_ram_and_never_blocks_early(self):
        err = rate_limit.RateStoreError("boom")
        with patch.object(rate_limit, "hit", side_effect=err):
            for _ in range(3):
                self.assertFalse(share._rate_limited("booking", "tokE", "198.51.100.5"))
            self.assertTrue(share._rate_limited("booking", "tokE", "198.51.100.5"))
            self.assertFalse(share._rate_limited("booking", "tokF", "198.51.100.6"))


if __name__ == "__main__":
    unittest.main()
