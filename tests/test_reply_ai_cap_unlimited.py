"""Owner popup 07/11: the two unlimited test accounts skip the per-broker
reply_ai daily cap; the global cap still applies to them; ordinary brokers keep
the cap.

Run: PYTHONUTF8=1 python -m pytest tests/test_reply_ai_cap_unlimited.py -q -p no:cacheprovider
"""
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("BOT_DB_PATH", os.path.join(
    tempfile.mkdtemp(prefix="replycap_"), "scratch.db"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import config  # noqa: E402
import db  # noqa: E402
from db import listing_supplements, reply_ai_budget  # noqa: E402

OWNER = 9119079238
BROKER = 5550001


class ReplyAiCapUnlimited(unittest.TestCase):
    def setUp(self):
        db.init_db()
        self._env = patch.dict(os.environ, {
            "REPLY_AI": "1", "ANTHROPIC_API_KEY": "k",
            "REPLY_AI_DAILY_CAP": "2", "REPLY_AI_GLOBAL_DAILY_CAP": "100"})
        self._env.start()
        self._ids = patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({OWNER}))
        self._ids.start()

    def tearDown(self):
        self._ids.stop()
        self._env.stop()

    def _calls(self, uid, n):
        for _ in range(n):
            reply_ai_budget.record_call(uid, ok=True, cost_usd=0.0)

    def test_ordinary_broker_hits_the_cap(self):
        self._calls(BROKER, 2)
        self.assertEqual(listing_supplements.reply_ai_fallback_reason(BROKER), "cap")

    def test_owner_account_skips_the_broker_cap(self):
        self._calls(OWNER, 5)
        self.assertIsNone(listing_supplements.reply_ai_fallback_reason(OWNER))

    def test_owner_account_still_meets_the_global_cap(self):
        with patch.dict(os.environ, {"REPLY_AI_GLOBAL_DAILY_CAP": "3"}):
            self._calls(OWNER, 3)
            self.assertEqual(
                listing_supplements.reply_ai_fallback_reason(OWNER), "global_cap")

    def test_off_and_no_key_unchanged(self):
        with patch.dict(os.environ, {"REPLY_AI": "0"}):
            self.assertEqual(listing_supplements.reply_ai_fallback_reason(OWNER), "off")
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            self.assertEqual(listing_supplements.reply_ai_fallback_reason(OWNER), "no_key")


if __name__ == "__main__":
    unittest.main()
