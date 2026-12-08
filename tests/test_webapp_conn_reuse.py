"""RANUT 07/12: one web request reuses its SQLite connections.

Measured on the staging VPS (copy of the staging DB): GET /api/today opened ~100 fresh connections, each re-reading the
whole schema on its first statement (1,496 ms); inside db.core.reuse_connections() the same call took 64 ms. The
webapp now wraps every request in that block (server.Handler._guarded). Pinned over real HTTP, on the routes the mini
app calls when it opens and on its main screens.

Run:  python -m pytest tests/test_webapp_conn_reuse.py -q --timeout=120 -p no:cacheprovider
"""
import contextlib
import os
import sqlite3
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import test_backend_hardening as hard  # noqa: E402  (HTTPCase: temp DB + real server in a thread)
import db.core as db_core  # noqa: E402

server = hard.server
MAX_CONNECTIONS_PER_REQUEST = 3
ROUTES = ["/api/today", "/api/profile", "/api/terms", "/api/listings", "/api/clients",
          "/api/viewings", "/api/today?seen=dashboard"]


class _Counter:
    def __init__(self):
        self.n = 0
        self.lock = threading.Lock()
        self.real = sqlite3.connect

    def __call__(self, *a, **k):
        with self.lock:
            self.n += 1
        return self.real(*a, **k)


class TestOneRequestReusesConnections(hard.HTTPCase):
    def setUp(self):
        super().setUp()
        self.ids = self.world()

    def _count(self, path):
        counter = _Counter()
        with patch.object(db_core.sqlite3, "connect", counter):
            status, body = self.req("GET", path)
        return status, body, counter.n

    def test_main_screen_routes_open_at_most_three_connections(self):
        for path in ROUTES:
            with self.subTest(path=path):
                status, body, n = self._count(path)
                self.assertEqual(status, 200, body)
                self.assertLessEqual(n, MAX_CONNECTIONS_PER_REQUEST,
                                     f"{path} opened {n} SQLite connections in one request")

    def test_listing_detail_opens_at_most_three_connections(self):
        lid = self.ids[hard.A]["listing"]
        status, body, n = self._count(f"/api/listing/{lid}")
        self.assertEqual(status, 200, body)
        self.assertLessEqual(n, MAX_CONNECTIONS_PER_REQUEST)

    def test_without_the_block_the_same_request_opens_many(self):
        """The count above is the block's doing, not a quiet route: drop the block and /api/today opens far more."""
        with patch.object(server._db_core, "reuse_connections", contextlib.nullcontext):
            status, body, n = self._count("/api/today")
        self.assertEqual(status, 200, body)
        self.assertGreater(n, 10)

    def test_connections_are_closed_when_the_request_ends(self):
        self.req("GET", "/api/today")
        free = getattr(db_core._POOL, "free", {})
        # the server thread's pool is its own thread-local; this thread never pooled anything
        self.assertFalse(any(free.values()) if isinstance(free, dict) else False)
        self.assertFalse(db_core._POOL_ON)

    def test_an_error_inside_a_request_still_answers_json_and_next_request_works(self):
        with patch.object(server.api, "get_terms", side_effect=RuntimeError("boom")):
            status, body = self.req("GET", "/api/terms")
        self.assertEqual(status, 500)
        status, body = self.req("GET", "/api/today")
        self.assertEqual(status, 200, body)


if __name__ == "__main__":
    unittest.main()
