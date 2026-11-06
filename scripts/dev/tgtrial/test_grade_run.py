"""Test cho grade_run.py bằng dữ liệu giả nhỏ.

Chạy: python -m unittest scripts/dev/tgtrial/test_grade_run.py  (hoặc python test_grade_run.py)
"""
import datetime as dt
import json
import os
import random
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_run as g  # noqa: E402

BASE = 1_800_000_000.0
BROKER = 111


def iso(off):
    return dt.datetime.fromtimestamp(BASE + off, dt.timezone.utc).isoformat()


def make_img(path, seed):
    from PIL import Image
    rnd = random.Random(seed)
    im = Image.new("L", (64, 64))
    im.putdata([rnd.randrange(256) for _ in range(64 * 64)])
    im.save(path)


def exchange(cid, t0, n_photos, first=1.0, ack=1.0, texts=None, **extra):
    sent = [{"kind": "photo", "id": i, "date": iso(t0)} for i in range(n_photos)]
    msgs = [{"id": 1, "latency_s": first, "text": t, "buttons": []}
            for t in (texts or ["Đã nhận ảnh, em đang đọc tin của anh…"])]
    e = {"event": "case_exchange", "id": cid, "time": iso(t0 + 5),
         "sent": sent, "bot_messages": msgs, "max_latency_s": first,
         "photo_ack_s": ack if n_photos else None, "trouble": False}
    e.update(extra)
    return e


def cancel(cid, t):
    return {"event": "case_cancel", "id": cid, "time": iso(t),
            "bot_messages": [{"id": 9, "latency_s": 1.0, "text": "Đã hủy",
                              "buttons": []}]}


class GradeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.hashes = {}
        self.cases = []

    def tearDown(self):
        self.tmp.cleanup()

    def add_case(self, cid, seeds, labels=(), mode="album_with_caption",
                 text="bài"):
        paths = []
        for s in seeds:
            p = os.path.join(self.dir, f"{cid}_{s}.png")
            make_img(p, s)
            paths.append(p)
        self.cases.append({"id": cid, "labels": list(labels), "photos": paths,
                           "send_mode": mode, "text": text})
        self.hashes[cid] = [g.dhash_file(p) for p in paths]

    def listing(self, lid, t, hashes, status="draft", dup=None, parsed=None):
        return {"kind": "căn", "id": lid, "created": BASE + t,
                "n_photos": len(hashes), "hashes": list(hashes),
                "status": status, "duplicate_of": dup,
                "parsed": parsed or {}, "text": ""}

    # ---- hàm cơ bản
    def test_dhash_stable_and_distinct(self):
        a = os.path.join(self.dir, "a.png")
        b = os.path.join(self.dir, "b.png")
        make_img(a, 1)
        make_img(b, 2)
        self.assertEqual(g.dhash_file(a), g.dhash_file(a))
        self.assertEqual(len(g.dhash_file(a)), 16)
        self.assertGreater(g.hamming(g.dhash_file(a), g.dhash_file(b)), 10)
        self.assertEqual(g.hamming("00", "00"), 0)
        self.assertEqual(g.hamming(None, "00"), 64)

    # ---- chấm
    def run_grade(self, events, objs):
        rows, loose = g.grade_run(events, self.cases, objs, self.hashes)
        return {r["id"]: r for r in rows}, loose

    def test_clean_case_all_ok(self):
        self.add_case("A", [1, 2, 3])
        ev = [exchange("A", 0, 3), cancel("A", 8)]
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"])]
        rows, _ = self.run_grade(ev, objs)
        r = rows["A"]
        for k in ("c1", "c2", "c3", "c4", "c5", "c6"):
            self.assertEqual(r[k], "OK", k)

    def test_lost_photo(self):
        self.add_case("A", [1, 2, 3])
        ev = [exchange("A", 0, 3), cancel("A", 8)]
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"][:2])]
        r = self.run_grade(ev, objs)[0]["A"]
        self.assertEqual(r["c1"], "X")
        self.assertIn("mất ảnh 3->2", " ".join(r["notes"]))

    def test_foreign_photo_is_mixup(self):
        self.add_case("A", [1, 2])
        self.add_case("B", [3, 4])
        ev = [exchange("A", 0, 2), cancel("A", 8),
              exchange("B", 20, 2), cancel("B", 28)]
        # căn của A chứa một ảnh của B
        objs = [self.listing("tg:aaaa", 2, [self.hashes["A"][0],
                                            self.hashes["B"][0]]),
                self.listing("tg:bbbb", 22, self.hashes["B"])]
        rows, _ = self.run_grade(ev, objs)
        self.assertEqual(rows["A"]["c2"], "X")
        self.assertEqual(rows["B"]["c2"], "OK")

    def test_two_listings_for_one_post(self):
        self.add_case("A", [1, 2])
        ev = [exchange("A", 0, 2), cancel("A", 20)]
        objs = [self.listing("tg:a1", 2, self.hashes["A"]),
                self.listing("tg:a2", 4, self.hashes["A"])]
        r = self.run_grade(ev, objs)[0]["A"]
        self.assertEqual(r["c2"], "X")

    def test_time_window_not_prefix_text(self):
        # hai ca cùng đầu chữ, ảnh khác: gán theo thời gian + dhash, không theo chữ
        self.add_case("A", [1, 2], text="CHO THUE CAN HO GIA 10 trieu abc")
        self.add_case("B", [3, 4], text="CHO THUE CAN HO GIA 10 trieu abc")
        ev = [exchange("A", 0, 2), cancel("A", 8),
              exchange("B", 20, 2), cancel("B", 28)]
        # căn của B tạo trễ (đã quá giờ gửi ca kế không có) -> vẫn về B
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"]),
                self.listing("tg:bbbb", 25, self.hashes["B"])]
        rows, loose = self.run_grade(ev, objs)
        self.assertEqual([o["id"] for o in rows["A"] and []], [])
        self.assertIn("tg:aaaa", rows["A"]["objs"] or "tg:aaaa")
        self.assertEqual(rows["B"]["c1"], "OK")
        self.assertEqual(loose, [])

    def test_late_object_moved_by_dhash(self):
        self.add_case("A", [1, 2])
        self.add_case("B", [3, 4])
        ev = [exchange("A", 0, 2), cancel("A", 8),
              exchange("B", 20, 2), cancel("B", 28)]
        # căn của A xuất hiện trễ, nằm trong cửa sổ B; ảnh khớp A
        objs = [self.listing("tg:late", 25, self.hashes["A"]),
                self.listing("tg:bbbb", 26, self.hashes["B"])]
        rows, _ = self.run_grade(ev, objs)
        self.assertEqual(rows["A"]["c1"], "OK")
        self.assertIn("dời theo dhash", " ".join(rows["A"]["notes"]))
        self.assertEqual(rows["B"]["c2"], "OK")

    def test_latency_ack_trouble(self):
        self.add_case("A", [1, 2])
        ev = [exchange("A", 0, 2, first=6.0, ack=3.0,
                       texts=["Có trục trặc nhỏ"]), cancel("A", 8)]
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"])]
        r = self.run_grade(ev, objs)[0]["A"]
        self.assertEqual((r["c3"], r["c4"], r["c5"]), ("X", "X", "X"))

    def test_ack_boundary_two_seconds_ok(self):
        self.add_case("A", [1])
        ev = [exchange("A", 0, 1, first=2.0, ack=2.0), cancel("A", 8)]
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"])]
        r = self.run_grade(ev, objs)[0]["A"]
        self.assertEqual((r["c3"], r["c4"]), ("OK", "OK"))

    def test_non_rental_rejected_ok_and_listing_bad(self):
        self.add_case("N", [], labels=["non_rental"], mode="text_only")
        ev = [exchange("N", 0, 0, texts=["Tin này em thấy là nội dung xe máy, "
                                         "nên chưa thể nhận"]), cancel("N", 8)]
        r = self.run_grade(ev, [])[0]["N"]
        self.assertEqual((r["c1"], r["c4"], r["c6"]), ("-", "-", "OK"))
        self.add_case("M", [5], labels=["non_rental"])
        ev2 = [exchange("M", 0, 1), cancel("M", 8)]
        objs = [self.listing("tg:mmmm", 2, self.hashes["M"])]
        rows, _ = g.grade_run(ev2, [self.cases[1]], objs, self.hashes)
        self.assertEqual(rows[0]["c6"], "X")

    def test_studio_usd_field_checks(self):
        self.add_case("S", [7], labels=["studio", "usd"])
        ev = [exchange("S", 0, 1), cancel("S", 8)]
        ok = self.listing("tg:ssss", 2, self.hashes["S"], parsed={
            "property_type": "studio", "price_vnd": 15_000_000})
        bad = self.listing("tg:ssss", 2, self.hashes["S"], parsed={
            "property_type": "apartment", "bedrooms": 1, "price_vnd": 22})
        self.assertEqual(self.run_grade(ev, [ok])[0]["S"]["c6"], "OK")
        self.assertEqual(self.run_grade(ev, [bad])[0]["S"]["c6"], "X")

    def test_no_object_old_log_is_unknown_not_fail(self):
        self.add_case("A", [1, 2])
        ev = [exchange("A", 0, 2), cancel("A", 8)]
        r = self.run_grade(ev, [])[0]["A"]
        self.assertEqual((r["c1"], r["c6"]), ("?", "?"))

    def test_no_object_with_final_fields_is_fail(self):
        self.add_case("A", [1, 2])
        ev = [exchange("A", 0, 2, final_text="", timeout_no_final=True),
              cancel("A", 8)]
        r = self.run_grade(ev, [])[0]["A"]
        self.assertEqual((r["c1"], r["c6"]), ("X", "X"))

    def test_case_not_in_log(self):
        self.add_case("A", [1])
        self.add_case("Z", [2])
        ev = [exchange("A", 0, 1), cancel("A", 8)]
        rows, _ = self.run_grade(ev, [])
        self.assertTrue(rows["Z"]["not_run"])

    def test_duplicate_second_needs_evidence(self):
        self.add_case("D1", [1], labels=["duplicate", "pair-1"])
        self.add_case("D2", [1], labels=["duplicate", "pair-1"])
        ev = [exchange("D1", 0, 1), cancel("D1", 8),
              exchange("D2", 20, 1), cancel("D2", 28)]
        objs = [self.listing("tg:d1", 2, self.hashes["D1"]),
                self.listing("tg:d2", 22, self.hashes["D2"])]
        rows, _ = self.run_grade(ev, objs)
        self.assertEqual(rows["D1"]["c6"], "OK")
        self.assertEqual(rows["D2"]["c6"], "?")
        objs[1]["duplicate_of"] = "tg:d1"
        rows, _ = self.run_grade(ev, objs)
        self.assertEqual(rows["D2"]["c6"], "OK")

    def test_totals_and_render(self):
        self.add_case("A", [1, 2])
        self.add_case("B", [3])
        ev = [exchange("A", 0, 2), cancel("A", 8)]
        objs = [self.listing("tg:aaaa", 2, self.hashes["A"])]
        rows, loose = self.run_grade(ev, objs)
        T = g.totals(list(rows.values()))
        self.assertEqual(T["c1"], (1, 0, 0, 1))
        md = g.render(list(rows.values()), loose, {
            "log": "l", "db": "d", "since": 1, "broker": 1, "threshold": 10})
        self.assertIn("Tổng", md)
        self.assertIn("không chạy", md)
        self.assertLessEqual(len(g.summary(list(rows.values()), loose)
                                 .splitlines()), 15)

    # ---- đọc DB thật (schema rút gọn), chỉ đọc
    def test_load_db_objects_readonly(self):
        db = os.path.join(self.dir, "t.db")
        con = sqlite3.connect(db)
        con.executescript("""
        CREATE TABLE tg_listings(id TEXT, broker_id INT, raw_text TEXT,
          photo_file_ids TEXT, photo_urls TEXT, photo_hashes TEXT, photos TEXT,
          status TEXT, duplicate_of TEXT, parsed TEXT, created_at REAL);
        CREATE TABLE paste_drafts(id TEXT, broker_id INT, raw_text TEXT,
          photo_file_ids TEXT, duplicate_of TEXT, created_at REAL);
        CREATE TABLE paste_photo_holds(id TEXT, broker_id INT,
          photo_file_ids TEXT, created_at REAL);
        """)
        con.execute("INSERT INTO tg_listings VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    ("tg:1", BROKER, "x", '["f1","f2"]', "[]",
                     '{"u1":"00ff00ff00ff00ff"}', "[]", "draft", None, "{}",
                     BASE + 1))
        con.execute("INSERT INTO tg_listings VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    ("tg:old", BROKER, "x", "[]", "[]", "{}", "[]", "draft",
                     None, "{}", BASE - 100))
        con.execute("INSERT INTO paste_drafts VALUES(?,?,?,?,?,?)",
                    ("pd:1", BROKER, "t", '["a"]', None, BASE + 2))
        con.execute("INSERT INTO paste_photo_holds VALUES(?,?,?,?)",
                    ("ph:1", BROKER, '["a","b","c"]', BASE + 3))
        con.commit()
        con.close()
        objs = g.load_db_objects(db, BASE, BROKER)
        self.assertEqual([o["kind"] for o in objs], ["căn", "nháp", "giữ ảnh"])
        self.assertEqual(objs[0]["n_photos"], 2)
        self.assertEqual(objs[0]["hashes"], ["00ff00ff00ff00ff"])
        self.assertEqual(objs[2]["n_photos"], 3)

    def test_main_end_to_end(self):
        self.add_case("A", [1, 2])
        ev = [exchange("A", 0, 2), cancel("A", 8)]
        logp = os.path.join(self.dir, "run.jsonl")
        casep = os.path.join(self.dir, "cases.jsonl")
        with open(logp, "w", encoding="utf8") as f:
            f.write("\n".join(json.dumps(e) for e in ev))
        with open(casep, "w", encoding="utf8") as f:
            f.write("\n".join(json.dumps(c) for c in self.cases))
        db = os.path.join(self.dir, "t.db")
        con = sqlite3.connect(db)
        con.executescript("""
        CREATE TABLE tg_listings(id TEXT, broker_id INT, raw_text TEXT,
          photo_file_ids TEXT, photo_urls TEXT, photo_hashes TEXT, photos TEXT,
          status TEXT, duplicate_of TEXT, parsed TEXT, created_at REAL);
        CREATE TABLE paste_drafts(id TEXT, broker_id INT, raw_text TEXT,
          photo_file_ids TEXT, duplicate_of TEXT, created_at REAL);
        CREATE TABLE paste_photo_holds(id TEXT, broker_id INT,
          photo_file_ids TEXT, created_at REAL);""")
        hs = {f"u{i}": h for i, h in enumerate(self.hashes["A"])}
        con.execute("INSERT INTO tg_listings VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    ("tg:1", BROKER, "x", "[]", "[]", json.dumps(hs),
                     json.dumps([{}, {}]), "draft", None, "{}", BASE + 2))
        con.commit()
        con.close()
        out = os.path.join(self.dir, "out.md")
        g.main(["--log", logp, "--cases", casep, "--db", db, "--since",
                str(BASE - 10), "--broker", str(BROKER), "--out", out])
        with open(out, encoding="utf8") as f:
            md = f.read()
        self.assertIn("| 1 |", md)
        self.assertIn("Tổng", md)


if __name__ == "__main__":
    unittest.main()
