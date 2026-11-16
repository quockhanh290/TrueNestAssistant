"""GET /api/posts: the "Bài đăng sẵn" read route, through the real server.

Own listings only, in the shared POST_TARGET_STATUSES, newest confirmed first,
one query for any number of listings, and no writes.
"""
from contextlib import closing
import sqlite3
import unittest
from unittest.mock import patch

import db
import db.listing_rules as listing_rules
from test_backend_hardening import HTTPCase, A, B, snapshot

PUBLIC = "https://cdn.example.com/p/{}.jpg"


def _listing(uid, status="submitted", price=10_000_000, posts=None, photos=(),
             confirmed_at=None):
    lid = db.create_listing(uid, raw_text="2PN", status=status, parsed={
        "price_vnd": price, "bedrooms": 2, "district": "Sơn Trà"})
    for lang, text in (posts or {}).items():
        db.save_post(lid, text, lang)
    for url in photos:
        db.add_photo_url(lid, url)
    if confirmed_at is not None:
        from core import config
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?",
                         (confirmed_at, lid))
    return lid


class TestApiPosts(HTTPCase):
    def setUp(self):
        super().setUp()
        for uid in (A, B):
            db.get_or_create_broker(uid, f"u{uid}", f"Broker {uid}")

    def test_only_own_live_listings_in_post_target_statuses(self):
        mine = [_listing(A, status=s) for s in listing_rules.POST_TARGET_STATUSES]
        deleted = _listing(A, status="deleted")
        rented = _listing(A, status="rented")
        foreign = _listing(B, posts={"vi": "Tin của B"})
        status, data = self.req("GET", "/api/posts")
        self.assertEqual(status, 200, data)
        ids = [i["listing_id"] for i in data["items"]]
        self.assertEqual(sorted(ids), sorted(mine))
        self.assertEqual(len(mine), 4)
        self.assertEqual(data["total"], 4)
        for hidden in (deleted, rented, foreign):
            self.assertNotIn(hidden, ids)

    def test_langs_and_vietnamese_text_are_correct_and_private(self):
        both = _listing(A, posts={"en": "English post", "vi": "Bài tiếng Việt"})
        english_only = _listing(A, posts={"en": "Only English"})
        none = _listing(A)
        _listing(B, posts={"vi": "Bí mật của B", "ko": "비밀"})
        status, data = self.req("GET", "/api/posts")
        self.assertEqual(status, 200, data)
        by_id = {i["listing_id"]: i for i in data["items"]}
        self.assertEqual(by_id[both]["langs"], ["vi", "en"])
        self.assertEqual(by_id[both]["vi_text"], "Bài tiếng Việt")
        self.assertEqual(by_id[english_only]["langs"], ["en"])
        self.assertIsNone(by_id[english_only]["vi_text"])
        self.assertEqual((by_id[none]["langs"], by_id[none]["vi_text"]), ([], None))
        for lid, item in by_id.items():
            self.assertEqual(item["langs"], db.get_saved_post_langs(lid))
        self.assertNotIn("Bí mật của B", str(data))
        # B sees only B's languages, never A's.
        status, other = self.req("GET", "/api/posts", broker=B)
        self.assertEqual([i["langs"] for i in other["items"]], [["vi", "ko"]])
        self.assertNotIn("Bài tiếng Việt", str(other))

    def test_item_shape_cover_and_newest_confirmed_first(self):
        old = _listing(A, confirmed_at=1_000, photos=["telegram:abc", PUBLIC.format("old")])
        new = _listing(A, confirmed_at=9_000, price=12_000_000, photos=["telegram:zzz"])
        mid = _listing(A, confirmed_at=5_000)
        status, data = self.req("GET", "/api/posts")
        self.assertEqual(status, 200, data)
        self.assertEqual([i["listing_id"] for i in data["items"]], [new, mid, old])
        by_id = {i["listing_id"]: i for i in data["items"]}
        self.assertEqual(by_id[old]["cover"], PUBLIC.format("old"))
        self.assertIsNone(by_id[new]["cover"], "a telegram: key is never an image url")
        self.assertIsNone(by_id[mid]["cover"])
        item = by_id[new]
        self.assertEqual(set(item), {
            "listing_id", "title", "price", "price_vnd", "district", "cover",
            "status", "langs", "vi_text", "confirmed_at"})
        self.assertEqual((item["price_vnd"], item["district"], item["status"]),
                         (12_000_000, "Sơn Trà", "submitted"))
        self.assertTrue(item["title"] and item["price"])

    def test_empty_state_and_missing_auth(self):
        status, data = self.req("GET", "/api/posts")
        self.assertEqual((status, data), (200, {"items": [], "total": 0}))
        status, data = self.req("GET", "/api/posts", auth=False)
        self.assertEqual((status, data["error"]), (401, "unauthorized"))

    def test_read_writes_nothing(self):
        _listing(A, posts={"vi": "x"}, photos=[PUBLIC.format("a")])
        _listing(B, posts={"vi": "y"})
        before = snapshot(self.path)
        status, _ = self.req("GET", "/api/posts")
        self.assertEqual(status, 200)
        self.assertEqual(snapshot(self.path), before)

    def test_query_count_does_not_grow_with_listings(self):
        import api_posts

        def selects(n_listings):
            statements = []
            real = sqlite3.connect

            def traced(*a, **k):
                conn = real(*a, **k)
                conn.set_trace_callback(statements.append)
                return conn

            with patch.object(sqlite3, "connect", traced):
                out, code = api_posts.list_posts_api(A)
            self.assertEqual((code, out["total"]), (200, n_listings))
            return [s for s in statements if s.lstrip().upper().startswith("SELECT")]

        for _ in range(3):
            _listing(A, posts={"vi": "v", "en": "e"})
        few = selects(3)
        for _ in range(27):
            _listing(A, posts={"vi": "v", "en": "e"})
        many = selects(30)
        self.assertEqual(len(few), len(many))
        self.assertLessEqual(len(many), 1, many)


if __name__ == "__main__":
    unittest.main()
