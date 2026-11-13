"""CONCUR2 07/11: the bot parses one post ~3 times on its way in; a short
cache (bot only) answers the repeats."""
from intake import parser as listing_parser

POST = "Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, giá 12tr/tháng, trống từ 15/11"


def test_cache_is_off_unless_turned_on():
    assert listing_parser._PARSE_CACHE_ON is False


def test_cached_answer_equals_a_fresh_parse_and_is_not_shared(monkeypatch):
    fresh = listing_parser.parse_listing(POST, 2)
    listing_parser.enable_parse_cache(True)
    try:
        first = listing_parser.parse_listing(POST, 2)
        assert first == fresh
        first["fields"]["price_vnd"] = 1           # a caller edits its copy
        calls = []
        real = listing_parser._parse_listing_uncached
        monkeypatch.setattr(listing_parser, "_parse_listing_uncached",
                            lambda *a: calls.append(a) or real(*a))
        again = listing_parser.parse_listing(POST, 2)
        assert again == fresh and calls == []       # from cache, unedited
        listing_parser.parse_listing(POST, 3)       # other photo count: parsed
        assert len(calls) == 1
    finally:
        listing_parser.enable_parse_cache(False)


def test_answers_expire(monkeypatch):
    listing_parser.enable_parse_cache(True)
    try:
        listing_parser.parse_listing(POST)
        monkeypatch.setattr(listing_parser, "_PARSE_CACHE_TTL_S", -1.0)
        calls = []
        real = listing_parser._parse_listing_uncached
        monkeypatch.setattr(listing_parser, "_parse_listing_uncached",
                            lambda *a: calls.append(a) or real(*a))
        listing_parser.parse_listing(POST)
        assert len(calls) == 1
    finally:
        listing_parser.enable_parse_cache(False)
