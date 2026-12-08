"""SLANG2 acceptance (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_slang2.md. Owner decisions 09/11/2026 for the public page /s/ when its language is not vi:
  1 prices written the local way: en "12.5M ₫/month", ko "1,250만 ₫", zh "1250万 ₫", ru "12,5 млн ₫";
    whole millions carry no ".0"; every place a price shows (list, detail, compare, fees);
  2 place names (district/ward) and broker-typed building names folded like the foreign post
    ("Son Tra"); vi keeps its accents;
  3 ru count words agree with the number ("1 месяц", "2 месяца", "5 месяцев").
Tests marked Q1/Q2 pin a choice the spec made itself (fees under 1 million, English "months");
see the spec's open questions.
Meaning, not sentences (G10): every check reads the whole page text with whitespace removed, so a
price split over spans still reads as one string; markup/layout is never pinned.
Red tests: xfail(strict, raises=AssertionError, reason="SLANG2").
"""
import re

import pytest

import slang2_harness as T
from slang2_harness import Harness, set_vn_clock, setup_broker

SLANG2 = pytest.mark.xfail(strict=True, raises=AssertionError, reason="SLANG2")


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    T.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)          # Tue 10/11/2026 08:00 Vietnam
    setup_broker(h)
    return h


@pytest.fixture
def world(h):
    return T.build_world(h)


def _unmarked(page):
    """Compact page text without the rent currency marks («VND» of the mau D price, «₫» of the compare table)."""
    return page.replace("VND", "").replace("₫", "")


def _vi_count(world, piece):
    n = T.compact(T.page(world, "multi", "vi")).count(piece)
    assert n > 0, f"vi page lost {piece!r} - harness or vi rendering changed"
    return n


# ---------------------------------------------------------------- 1. rent prices
# What each listing's rent must read as (whitespace removed). vi pieces are main's own strings and
# count the places a price shows (list row, detail, compare cell); each language must show its form
# exactly as often, so no place is left in the old format.
VI_RENT = {"a": "12,5triệu", "b": "14triệu", "c": "60triệu", "d": "3triệu", "e": "9,5triệu"}
RENT = {
    "en": {"a": "12.5M₫", "b": "14M₫", "c": "60M₫", "d": "3M₫", "e": "9.5M₫"},
    "ko": {"a": "1,250만₫", "b": "1,400만₫", "c": "6,000만₫", "d": "300만₫", "e": "950만₫"},
    "zh": {"a": "1250万₫", "b": "1400万₫", "c": "6000万₫", "d": "300万₫", "e": "950万₫"},
    "ru": {"a": "12,5млн₫", "b": "14млн₫", "c": "60млн₫", "d": "3млн₫", "e": "9,5млн₫"},
}
# Old forms that must be gone (main today: "12,5 million", "12,5 백만", "12,5 百万", "12,5 млн").
OLD = {
    "en": ("12,5", "9,5", "million"),       # "VND" dropped: SREDESIGN fbe29e86 draws the «VND» mark on purpose
    "ko": ("12,5", "9,5", "백만"),
    "zh": ("12,5", "9,5", "百万", "1,250万", "6,000万"),
    "ru": ("12.5", "9.5"),   # "млн/" dropped: SREDESIGN fbe29e86 writes «VND» 12,5 «млн / месяц» (mark before the number)
}


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_rent_written_the_local_way_everywhere(world, lang):
    # SREDESIGN fbe29e86 (07/12, mau D): list row and detail draw the rent as a small «VND» mark + number + unit, the
    # compare table keeps "12.5M ₫". The local number form is what SLANG2 locks, so the currency mark is taken out of
    # the count on both sides (vi detail reads "VND" between "12,5" and "triệu" in the compact text).
    page = _unmarked(T.compact(T.page(world, "multi", lang)))
    vi = _unmarked(T.compact(T.page(world, "multi", "vi")))
    for key, piece in RENT[lang].items():
        piece = piece.replace("₫", "")
        want = vi.count(VI_RENT[key])
        assert want > 0, f"vi page lost {VI_RENT[key]!r} - harness or vi rendering changed"
        assert page.count(piece) == want, (
            f"{lang} listing {key}: {piece!r} shown {page.count(piece)}x, vi shows its price {want}x")


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_old_price_format_gone(world, lang):
    page = T.compact(T.page(world, "multi", lang))
    left = [p for p in OLD[lang] if p in page]
    assert left == [], f"{lang}: old price pieces still on the page: {left}"


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_whole_millions_never_show_point_zero(world, lang):
    """Guard (green on main): 14M is '14', never '14.0' / '14,0' / '1,400.0만'."""
    page = T.compact(T.page(world, "multi", lang))
    assert not re.search(r"\d[.,]0(?:M|만|万|млн|million|백만|百万)", page), page[:400]


# ---------------------------------------------------------------- fees (Q1: under 1 million)
FEE = {   # electricity 3,500/kWh, water 15,000/m³, management 500,000/month
    "en": ("3,500₫/kWh", "15,000₫/m³", "500,000₫/"),
    "ko": ("3,500₫/kWh", "15,000₫/m³", "500,000₫/"),
    "zh": ("3,500₫/kWh", "15,000₫/m³", "500,000₫/"),
    "ru": ("3500₫/kWh", "15000₫/m³", "500000₫/"),     # ru groups with a space, removed here
}
VI_FEE = ("3.500đ/kWh", "15.000đ/m³", "500.000đ/")


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_fees_use_local_grouping_and_dong_sign(world, lang):
    page = T.compact(T.page(world, "multi", lang))
    for vi_piece, piece in zip(VI_FEE, FEE[lang]):
        want = _vi_count(world, vi_piece)
        assert page.count(piece) == want, (
            f"{lang}: fee {piece!r} shown {page.count(piece)}x, vi shows {vi_piece!r} {want}x")
    # SREDESIGN fbe29e86: «VND» is now the rent mark; fees must still never be written with it.
    assert "3.500" not in page and not re.search(r"VND/(?:kWh|m³)", page)


# ---------------------------------------------------------------- vi unchanged (control)
def test_vi_prices_and_fees_unchanged(world):
    """Green on main and must stay green: the vi page keeps main's strings."""
    page = T.compact(T.page(world, "multi", "vi"))
    for piece in list(VI_RENT.values()) + list(VI_FEE) + ["2tháng", "6tháng", "1tháng", "5tháng"]:
        assert piece in page, piece
    for foreign in ("M₫", "만", "万", "млн", "12.5"):
        assert foreign not in page, foreign


def test_vi_place_names_keep_accents(world):
    page = T.tenant_read(T.page(world, "multi", "vi"))
    for name in ("Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", T.ACCENTED_BUILDING):
        assert name in page, name
    for folded in ("Son Tra", "Hai Chau", "Ngu Hanh Son", T.FOLDED_BUILDING):
        assert folded not in page, folded


# ---------------------------------------------------------------- 2. place names folded
@pytest.mark.parametrize("lang", T.FOREIGN)
@pytest.mark.parametrize("state", ("multi", "single"))
def test_place_names_folded_on_foreign_pages(world, lang, state):
    page = T.tenant_read(T.page(world, state, lang))
    accented = [n for n in list(T.PLACES) + [T.ACCENTED_BUILDING] if n in page]
    assert accented == [], f"{lang}-{state}: accented names left: {accented}"
    assert "Son Tra" in page
    if state == "multi":
        for folded in ("Hai Chau", "Ngu Hanh Son", T.FOLDED_BUILDING):
            assert folded in page, f"{lang}: {folded!r} missing (a place was dropped, not folded)"


# ---------------------------------------------------------------- 3. count words
def _ru_after(page, n, word="месяц"):
    """Endings that follow '<n> месяц' as a counted amount (never the '/месяц' of a fee)."""
    return {m.group(1) for m in re.finditer(rf"(?<![\d,./])\b{n}\s+{word}([а-я]*)", page)}


def test_ru_months_agree_with_number(world):
    page = T.text(T.page(world, "multi", "ru"))
    assert _ru_after(page, 1) == {""}, f"1 -> {_ru_after(page, 1)}"            # 1 месяц
    assert _ru_after(page, 2) == {"а"}, f"2 -> {_ru_after(page, 2)}"           # 2 месяца
    assert _ru_after(page, 5) == {"ев"}, f"5 -> {_ru_after(page, 5)}"          # 5 месяцев
    assert _ru_after(page, 6) == {"ев"}, f"6 -> {_ru_after(page, 6)}"          # 6 месяцев


def test_ru_compare_button_counts_five_homes(world):
    page = T.text(T.page(world, "multi", "ru"))
    assert re.search(r"\b5\s+объектов\b", page), "Сравнить 5 объектов expected"
    assert not re.search(r"\b5\s+объекта\b", page), "5 объекта is the 2-4 form"


def test_en_months_plural_q2(world):
    """Q2 (spec's own choice): English '2 month' is the same bug class; 1 month / 2 months."""
    page = T.text(T.page(world, "multi", "en"))
    assert re.search(r"\b1 month\b(?!s)", page)
    for n in (2, 5, 6):
        assert re.search(rf"\b{n} months\b", page), n
        assert not re.search(rf"\b{n} month\b(?!s)", page), n


def test_ru_small_counts_still_right(h):
    """Guard (green on main): four homes keep 'Сравнить 4 объекта'."""
    ids = [T.listing(f"Four{i}", price=10_000_000, **T.FULL) for i in range(4)]
    status, html = T.get(T.R.share_page(ids), "ru")
    assert re.search(r"\b4\s+объекта\b", T.text(html))


# ---------------------------------------------------------------- Q3 / Q4 (owner 09/11)
# 12,345,000 = 1234.5 만/万 -> rounds half up to 1235. Rent under 1 million cannot be stored
# (db.validate: price_vnd 1,000,000..200,000,000), so the "90만" case has no path on /s/ (spec 6).
ODD = {"ko": "1,235만₫", "zh": "1235万₫"}
HALF_EVEN = {"ko": "1,234만", "zh": "1234万"}


@pytest.fixture
def odd_page(h):
    odd = T.listing("Odd Price", price=12_345_000, **dict(T.FULL, deposit_months=1.5))
    return T.R.share_page([odd])


@pytest.mark.parametrize("lang", ("ko", "zh"))
def test_odd_price_rounds_half_up_q3(odd_page, lang):
    vi = _unmarked(T.compact(T.get(odd_page, "vi")[1]))      # SREDESIGN fbe29e86: «VND» mark taken out (see rent test)
    want = len(re.findall(r"12,3[45]triệu", vi))
    assert want > 0, "vi lost the 12,345,000 price - harness changed"
    page = _unmarked(T.compact(T.get(odd_page, lang)[1]))
    odd = ODD[lang].replace("₫", "")
    assert page.count(odd) == want, f"{lang}: {odd!r} x{page.count(odd)}, vi x{want}"
    assert HALF_EVEN[lang] not in page, "half-even rounding"


def test_ru_fractional_deposit_q4(odd_page):
    page = T.text(T.get(odd_page, "ru")[1])
    assert re.search(r"1,5\s+месяца\b", page), "1,5 месяца expected"
    assert not re.search(r"1,5\s+месяц(?![а-я])", page)
