"""MARKETCELL words (owner decision 18/11/2026): the number on /s/ and in the bot is the MEDIAN of homes in the same
district, bedrooms and property type, counted per home. The line must say so, in all five languages (vi en ko zh ru).
Never "average", never "nearby", never "khu vực" (area): those promise a wider comparison than the one computed."""
import pytest

from kho_public_harness import db  # noqa: F401  (fixture module path)

import webapp.server  # noqa: E402,F401  (puts webapp/ on sys.path)
import share_text  # noqa: E402
from geo import market  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")
MEDIAN = {"vi": "trung vị", "en": "median", "ko": "중앙값", "zh": "中位", "ru": "медиан"}
OLD = {"vi": ("trung bình", "khu vực"), "en": ("average", "nearby"), "ko": ("평균", "인근"),
       "zh": ("平均", "附近"), "ru": ("средн", "поблизости", "по району")}
# what a cell is made of, in each language: district, bedrooms, type
CELL = {"vi": ("quận", "pn", "loại"), "en": ("district", "bedroom", "type"), "ko": ("구", "침실", "유형"),
        "zh": ("区", "卧室", "类型"), "ru": ("район", "спал", "тип")}


def lines(lang, pct=12.0, n=17):
    low = market.insight_badge_text({"vs_median_pct": -pct}, lang)
    high = market.insight_badge_text({"vs_median_pct": pct}, lang)
    equal = market.insight_badge_text({"vs_median_pct": 0.0}, lang)
    based = share_text.market_based_on(lang, n)
    return low, high, equal, based


@pytest.mark.parametrize("lang", LANGS)
def test_every_market_line_says_median_and_the_cell_not_average_or_nearby(lang):
    low, high, equal, based = lines(lang)
    for text in (low, high, equal, based):
        assert MEDIAN[lang] in text.lower(), (lang, text)
        for old in OLD[lang]:
            assert old not in text.lower(), (lang, old, text)
    for part in CELL[lang]:
        assert part in based.lower(), (lang, part, based)


@pytest.mark.parametrize("lang", LANGS)
def test_the_percent_and_the_count_are_still_there(lang):
    low, high, equal, based = lines(lang, pct=12.0, n=17)
    assert "12" in low and "12" in high and "17" in based


@pytest.mark.parametrize("n", [1, 2, 5, 11, 21, 22])
def test_the_russian_count_noun_still_agrees(n):
    assert str(n) in share_text.market_based_on("ru", n)


def test_the_share_page_badge_uses_the_new_words():
    from webapp import share
    badge = share._insight_badge({"label": "Good", "vs_median_pct": -12.0, "count": 17, "median": 1, "p25": 1,
                                  "p75": 1}, "en")
    assert "median" in badge.lower() and "average" not in badge.lower() and "nearby" not in badge.lower()
