from __future__ import annotations

import contextlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
BASE = "https://pub-test.r2.dev"
os.environ["R2_PUBLIC_BASE"] = BASE


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "t.db")
        os.environ["BOT_DB_PATH"] = self.db
        import db.core as core
        conn = sqlite3.connect(self.db)
        conn.executescript(core.SCHEMA)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
        if "notify_match" not in cols:
            conn.execute("ALTER TABLE brokers ADD COLUMN notify_match INTEGER")
        cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
        if "photo_urls" not in cols:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN photo_urls TEXT NOT NULL DEFAULT '[]'")
        now = time.time()
        self.since = now - 100
        for uid in (1, 2):
            conn.execute("INSERT INTO brokers(user_id,created_at,updated_at,listings_count,notify_match)"
                         " VALUES (?,?,?,5,1)", (uid, now, now))

        def add(lid, broker, created, name, status="draft"):
            ph = json.dumps([{"id": "a", "telegram_file_id": "x",
                              "web_url": f"{BASE}/broker/{name}.jpg"}])
            conn.execute("INSERT INTO tg_listings(id,broker_id,photos,photo_urls,status,created_at,updated_at)"
                         " VALUES (?,?,?,?,?,?,?)",
                         (lid, broker, ph, json.dumps([f"{BASE}/broker/{name}.jpg"]),
                          status, created, created))
            conn.execute("INSERT INTO tg_events(listing_id,new_status,created_at) VALUES (?,?,?)",
                         (lid, status, created))
        add("new1", 1, now, "n1", "submitted")
        add("new2", 1, now, "n2")
        add("old1", 1, now - 1000, "o1")
        add("oth1", 2, now, "x1")
        add("sharenew", 1, now, "shared")
        add("shareold", 1, now - 1000, "shared")
        conn.execute("INSERT INTO paste_drafts(id,broker_id,chat_id,created_at,expires_at) VALUES"
                     " ('pd1',1,1,?,?),('pd_old',1,1,?,?),('pd_b2',2,1,?,?)",
                     (now, now + 9, now - 1000, now + 9, now, now + 9))
        conn.commit()
        conn.close()
        import cleanup_trial
        self.ct = cleanup_trial
        self.deleted = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_ct(self, *extra, since=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.ct.main(["--since", str(since or self.since), "--broker", "1",
                               "--backup-dir", str(Path(self.tmp.name) / "bk"), *extra],
                              r2_delete_fn=lambda k: self.deleted.append(k) or True)
        return rc, buf.getvalue()

    def q(self, sql):
        c = sqlite3.connect(self.db)
        try:
            return c.execute(sql).fetchall()
        finally:
            c.close()

    def test_dry_run_changes_nothing(self):
        before = (self.q("select * from tg_listings"), self.q("select * from paste_drafts"))
        rc, out = self.run_ct("--notify-match", "off")
        self.assertEqual(rc, 0)
        self.assertIn("căn: 3", out)
        self.assertEqual(before, (self.q("select * from tg_listings"),
                                  self.q("select * from paste_drafts")))
        self.assertEqual(self.deleted, [])
        self.assertEqual(self.q("select notify_match from brokers where user_id=1"), [(1,)])
        self.assertFalse((Path(self.tmp.name) / "bk").exists())

    def test_apply_removes_only_broker_after_since(self):
        rc, out = self.run_ct("--apply", "--notify-match", "off")
        self.assertEqual(rc, 0, out)
        ids = sorted(r[0] for r in self.q("select id from tg_listings"))
        self.assertEqual(ids, ["old1", "oth1", "shareold"])
        self.assertEqual(sorted(r[0] for r in self.q("select id from paste_drafts")),
                         ["pd_b2", "pd_old"])
        self.assertEqual(sorted({r[0] for r in self.q("select listing_id from tg_events")}),
                         ["old1", "oth1", "shareold"])
        self.assertEqual(self.q("select notify_match from brokers where user_id=1"), [(0,)])
        self.assertEqual(self.q("select notify_match from brokers where user_id=2"), [(1,)])
        self.assertEqual(self.q("select listings_count from brokers where user_id=1"), [(2,)])
        # the photo shared with the kept listing "shareold" is not deleted
        self.assertEqual(sorted(self.deleted),
                         ["broker/n1.jpg", "broker/n1.jpg.thumb.jpg",
                          "broker/n2.jpg", "broker/n2.jpg.thumb.jpg"])
        backups = list((Path(self.tmp.name) / "bk").glob("tgtrial-*.db"))
        self.assertEqual(len(backups), 1)
        b = sqlite3.connect(str(backups[0]))
        self.assertEqual(b.execute("select count(*) from tg_listings").fetchone()[0], 6)
        b.close()

    def test_apply_removes_trial_duplicate_holds(self):
        # 6/11: 21 open duplicate questions survived cleanup.
        now = time.time()
        c = sqlite3.connect(self.db)
        c.executemany(
            "INSERT INTO listing_duplicate_holds(token,broker_id,draft_id,held_kind,created_at,updated_at)"
            " VALUES (?,?,?,?,?,?)",
            [("h_new", 1, "new2", "listing", now, now),
             ("h_old", 1, "old1", "listing", now - 1000, now - 1000),
             ("h_b2", 2, "oth1", "listing", now, now)])
        c.commit()
        c.close()
        rc, out = self.run_ct("--apply")
        self.assertEqual(rc, 0, out)
        self.assertIn("giữ tin trùng: 1", out)
        self.assertEqual(sorted(r[0] for r in self.q("select token from listing_duplicate_holds")),
                         ["h_b2", "h_old"])

    def test_since_in_future_finds_nothing(self):
        rc, _ = self.run_ct("--apply", since=time.time() + 500)
        self.assertEqual(rc, 0)
        self.assertEqual(len(self.q("select id from tg_listings")), 6)
        self.assertEqual(self.deleted, [])


if __name__ == "__main__":
    unittest.main()
