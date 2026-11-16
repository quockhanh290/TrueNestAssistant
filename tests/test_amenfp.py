"""AMENFP: bo doc tien ich tu dong khong duoc doc sai (dich vu khu vuc, loai khoi gia thue,
tuong lai, ten rieng, phu dinh co tu dem). Ca lay tu tin RID that (cua so 290 ky tu, da che so dien thoai).
Moi ca 'expect' False phai KHONG ra ma; ca 'expect' True phai van ra ma (khong cat phu)."""
import json
import os
import re
import unittest

os.environ.setdefault("LISTING_AI", "0")

from db import listing_rules

_FIX = os.path.join(os.path.dirname(__file__), "fixtures", "amenfp_cases.json")


def _cases():
    with open(_FIX, encoding="utf8") as f:
        return json.load(f)["items"]


class AmenFpCases(unittest.TestCase):
    def test_fixture_not_empty_and_has_both_sides(self):
        items = _cases()
        self.assertGreaterEqual(len(items), 20)
        self.assertTrue([i for i in items if i["expect"]])
        self.assertTrue([i for i in items if not i["expect"]])

    def test_fixture_has_no_phone_numbers(self):
        for it in _cases():
            self.assertIsNone(re.search(r"\d{9,}", re.sub(r"[ .\-]", "", it["text"])), it["id"])

    def test_every_case(self):
        for it in _cases():
            got = it["code"] in listing_rules.auto_amenities(it["text"])
            self.assertEqual(got, it["expect"], "%s %s expect=%s (%s)" % (it["id"], it["code"], it["expect"], it["cause"]))


if __name__ == "__main__":
    unittest.main()
