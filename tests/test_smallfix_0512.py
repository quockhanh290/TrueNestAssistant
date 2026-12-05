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

class TestTermsFollowPronoun(unittest.TestCase):
    """Khanh 05/12: the terms and the terms-missing refusal use the broker's chosen address, content unchanged."""

    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from db import broker_terms
        self.bt = broker_terms

    def _text(self, arts):
        return " ".join(c["text"] for a in arts for c in a["clauses"])

    def test_default_articles_keep_template_address(self):
        t = self._text(self.bt.articles())
        self.assertIn("anh/chị", t)
        self.assertNotIn("<<", t)

    def test_articles_use_chosen_word(self):
        for word in ("anh", "chị", "bạn"):
            t = self._text(self.bt.articles(pronoun=word))
            self.assertNotIn("anh/chị", t.lower() if word != "anh" else t)
            self.assertNotIn("<<", t)
            self.assertIn(word[:1].upper() + word[1:] + " ghi giao dịch", t)

    def test_same_content_apart_from_the_address(self):
        base = self._text(self.bt.articles())
        self.assertEqual(self._text(self.bt.articles(pronoun="anh/chị")), base)

    def test_refusal_text_terms(self):
        self.assertIn("anh/chị xem", self.bt.refusal_text_terms())
        self.assertIn("chị xem và đồng ý", self.bt._address(self.bt._REFUSAL_TERMS_TEMPLATE, "chị"))
        self.assertNotIn("anh/chị", self.bt._address(self.bt._REFUSAL_TERMS_TEMPLATE, "chị"))

    def test_match_terms_refusal_uses_pronoun(self):
        from db import match
        self.assertNotIn("{", match._REFUSAL_TEMPLATES["terms"].format(pn="chị"))
        self.assertIn("chị xem", match._REFUSAL_TEMPLATES["terms"].format(pn="chị"))


if __name__ == "__main__":
    unittest.main()