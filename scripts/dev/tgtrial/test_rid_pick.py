from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("rid_pick.py")
sys.path.insert(0, str(MODULE_PATH.parent))
SPEC = importlib.util.spec_from_file_location("rid_pick", MODULE_PATH)
rid_pick = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = rid_pick
SPEC.loader.exec_module(rid_pick)


class RidPickTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="rid-pick-test-")
        self.root = Path(self.temp.name)
        self.db = self.root / "fake.db"
        self.wards = self.root / "wards.json"
        self.wards.write_text(json.dumps([{
            "new_unit": "Hải Châu", "old_units": [{"name": "Hòa Cường Bắc", "kind": "phường"}],
        }]), encoding="utf-8")
        connection = sqlite3.connect(self.db)
        connection.executescript("""
            CREATE TABLE listings (
                id TEXT PRIMARY KEY, source_post_id TEXT, post_url TEXT, full_text TEXT,
                excerpt TEXT, title TEXT, images TEXT, image_urls TEXT
            );
            CREATE TABLE image_phashes (post_id TEXT, img_index INTEGER, phash TEXT);
        """)
        special = {
            0: "Cho thuê studio 5 triệu, 6 triệu, 300 USD/ngày phường Hòa Cường Bắc 0905123456",
            1: "Bán căn hộ 2 tỷ phường Hòa Cường Bắc 0905123456",
            2: "Cần thuê căn hộ ngân sách 500 USD/đêm 0905123456",
            3: "Cho thuê studio giá 7 triệu, cọc 7 triệu phường Hòa Cường Bắc",
            4: "Cho thuê studio 250 USD/ngày phường Hòa Cường Bắc",
            5: "Cho thuê studio giá 8 triệu và 9 triệu",
            6: "Tìm thuê nhà giá 10 triệu",
            7: "Bán nhà 3 tỷ",
            8: "Cho thuê căn hộ phường Hòa Cường Bắc giá 10 triệu, cọc 11 triệu",
            9: "Cho thuê căn hộ 700 nghìn/ngày, cuối tuần 900 nghìn",
            10: "Cho thuê studio giá 11 triệu, cọc 12 triệu",
            11: "Cho thuê căn hộ giá 12 triệu, cọc 13 triệu",
            12: "Cho thuê căn hộ giá 13 triệu, cọc 14 triệu",
            13: "Cho thuê căn hộ giá 450 USD mỗi tháng",
            14: "Cho thuê căn hộ giá 800 nghìn/ngày",
        }
        for index in range(70):
            text = special.get(index, f"Cho thuê căn hộ số {index} giá {index + 4} triệu nội thất đẹp")
            url = f"https://facebook.invalid/posts/{index}"
            images = json.dumps([f"https://pub-test.r2.dev/{index}.jpg"])
            connection.execute(
                "INSERT INTO listings VALUES (?, ?, ?, ?, NULL, NULL, ?, NULL)",
                (f"row-{index}", f"post-{index}", url, text, images),
            )
        for pair in range(4):
            for offset in (0, 1):
                post = pair * 2 + offset
                connection.execute("INSERT INTO image_phashes VALUES (?, 0, ?)",
                                   (f"post-{post}", f"same-{pair}"))
        connection.commit()
        connection.close()

    def tearDown(self):
        self.temp.cleanup()

    def args(self, name, seed=7):
        return rid_pick._parse_args([
            "--db", str(self.db), "--wards", str(self.wards), "--output", str(self.root / name),
            "--seed", str(seed), "--dry-run",
        ])

    def test_quota_and_read_only_dry_run(self):
        summary = rid_pick.build(self.args("cases.jsonl"))
        self.assertEqual(50, summary["cases"])
        self.assertGreaterEqual(summary["mode_counts"]["album_then_text"], 8)
        self.assertGreaterEqual(summary["mode_counts"]["text_then_album"], 6)
        self.assertGreaterEqual(summary["mode_counts"]["text_only"], 4)
        self.assertGreaterEqual(summary["label_counts"]["duplicate"], 8)
        for label, quota in rid_pick.QUOTAS.items():
            self.assertGreaterEqual(summary["label_counts"][label], quota, label)
            self.assertEqual(0, summary["missing"][label], label)
        self.assertEqual(0, summary["downloaded"])
        records = [json.loads(line) for line in (self.root / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(all(set(row) == {"id", "text", "photos", "send_mode", "labels"} for row in records))
        self.assertTrue(all(row["id"].startswith("RID-") and not row["photos"] for row in records))

    def test_seed_is_deterministic(self):
        rid_pick.build(self.args("a.jsonl", seed=11))
        rid_pick.build(self.args("b.jsonl", seed=11))
        rid_pick.build(self.args("c.jsonl", seed=12))
        self.assertEqual((self.root / "a.jsonl").read_bytes(), (self.root / "b.jsonl").read_bytes())
        self.assertNotEqual((self.root / "a.jsonl").read_bytes(), (self.root / "c.jsonl").read_bytes())

    def test_stdout_never_prints_phone(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = rid_pick.main([
                "--db", str(self.db), "--wards", str(self.wards),
                "--output", str(self.root / "safe.jsonl"), "--dry-run",
            ])
        self.assertEqual(0, code)
        self.assertNotRegex(output.getvalue(), rid_pick.PHONE_RE)
        self.assertNotIn("facebook", output.getvalue().casefold())


if __name__ == "__main__":
    unittest.main()
