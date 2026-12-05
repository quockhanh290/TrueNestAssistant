"""SMALLFIX 05/12: the personal broker page /m/ must not print the studio type twice ("Studio Studio")."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
import broker_page


class TestStudioTitleOnce(unittest.TestCase):
    def test_studio_type_without_beds(self):
        for lang in ("vi", "en"):
            title = broker_page._title({"ptype": "studio", "beds": None}, lang)
            self.assertEqual(title.lower().split().count("studio"), 1, (lang, title))

    def test_studio_type_with_zero_beds(self):
        for lang in ("vi", "en"):
            title = broker_page._title({"ptype": "studio", "beds": 0}, lang)
            self.assertEqual(title.lower().split().count("studio"), 1, (lang, title))

    def test_apartment_studio_keeps_both_words(self):
        title = broker_page._title({"ptype": "apartment", "beds": 0}, "en")
        self.assertIn("studio", title.lower())
        self.assertGreater(len(title.split()), 1)


if __name__ == "__main__":
    unittest.main()

