from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import mask_phones as mp  # noqa: E402
from normalize import normalize_phone  # noqa: E402


class MaskTests(unittest.TestCase):
    FORMS = ["0905 123 456", "0905.123.456", "0905-123-456", "0905123456",
             "+84 905 123 456", "84905123456", "+84905123456",
             "0905 123.456", "0905-123 456", "+84 905.123-456", "090 5123 456"]

    def test_all_forms_replaced_and_valid(self):
        for form in self.FORMS:
            with self.subTest(form=form):
                text = f"Liên hệ: {form} (Zalo)"
                out, pairs = mp.mask_text(text, 7)
                self.assertEqual(len(pairs), 1)
                self.assertNotIn(re.sub(r"\D", "", form)[-6:], re.sub(r"\D", "", out))
                new = pairs[0][1]
                # same layout: every non-digit stays where it was
                self.assertEqual(re.sub(r"\d", "#", new), re.sub(r"\d", "#", form))
                self.assertEqual(new[:3] == "+84", form[:3] == "+84")
                self.assertEqual(len(normalize_phone(new)), 1)
                self.assertTrue(out.startswith("Liên hệ: ") and out.endswith(" (Zalo)"))

    def test_prices_areas_dates_untouched(self):
        text = ("Giá 15 - 16 triệu/tháng, 22tr, 5.900.000đ, 1.200 USD, 5.084.000.000, "
                "45m2, 84 m2, 12/10/2026, 2026, số 123/45 kiệt 56, tầng 8 & 9, 0.5 tỷ")
        out, pairs = mp.mask_text(text, 1)
        self.assertEqual(out, text)
        self.assertEqual(pairs, [])

    def test_numbers_differ_by_case_and_position(self):
        a, _ = mp.mask_text("0905123456 / 0905123457", 1)
        b, _ = mp.mask_text("0905123456 / 0905123457", 2)
        first, second = a.split(" / ")
        self.assertNotEqual(first, second)
        self.assertNotEqual(a, b)

    def test_mask_for_report_hides_middle(self):
        self.assertNotIn("123", mp.mask_for_report("0905 123 456"))

    def test_leftovers_detects_real_but_not_fake(self):
        self.assertEqual(mp.leftovers("gọi 0905123456"), ["0905123456", "0905123456"])
        out, _ = mp.mask_text("gọi 0905123456", 3)
        self.assertEqual(mp.leftovers(out), [])


if __name__ == "__main__":
    unittest.main()
