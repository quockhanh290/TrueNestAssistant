"""C1 (review 19/11): /s/ shows the whole posted range ('10~12tr'), like bot and mini app (IN-21)."""
import pytest

from webapp import share


@pytest.fixture(autouse=True)
def _no_db(monkeypatch):
    monkeypatch.setattr(share.market, "get_market_insight", lambda *a, **k: None)
    monkeypatch.setattr(share.map_service, "public_map_payload", lambda *a, **k: None)


def _lst(price=10_000_000, rng=None):
    parsed = {"property_type": "apartment", "bedrooms": 2, "district": "Sơn Trà",
              "price_vnd": price}
    if rng:
        parsed["price_range"] = rng
    return {"id": 1, "status": "available", "parsed": parsed}


EXPECT = {
    "vi": ("10–12", "triệu"),
    "en": ("10–12", "M"),
    "ko": ("1,000–1,200", "만"),
    "zh": ("1000–1200", ""),
    "ru": ("10–12", ""),
}


@pytest.mark.parametrize("lang", sorted(EXPECT))
def test_range_in_every_language(lang):
    f = share._facts(_lst(rng=[10_000_000, 12_000_000]), 1, lang)
    head, tail = EXPECT[lang]
    assert f["price_num"] == head, f["price_num"]
    assert tail in f["price_unit"]
    assert head in f["price_text"] and tail in f["price_text"]


@pytest.mark.parametrize("lang", sorted(EXPECT))
def test_no_range_unchanged(lang):
    f = share._facts(_lst(), 1, lang)
    assert "–" not in f["price_num"]
    assert "–" not in f["price_text"]


def test_stale_range_dropped():
    f = share._facts(_lst(price=11_000_000, rng=[10_000_000, 12_000_000]), 1, "en")
    assert "–" not in f["price_num"]


def test_en_page_text_range():
    f = share._facts(_lst(rng=[10_000_000, 12_000_000]), 1, "en")
    assert f["price_text"].startswith("10–12M")
