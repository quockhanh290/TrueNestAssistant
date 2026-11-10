"""SLANG2FIX acceptance (Opus, 09/11/2026, after the final gate said NOT PASSED). Rule R21: Codex
must not edit this file.

Spec: _spec_slang2.md, decision 2.1 + table in section 4, Q1. What the gate found and this file pins:
  1 en/ko/zh rent: number and unit are ONE cluster with no space between them - "12.5M ₫",
    "1,250만 ₫", "1250万 ₫" - on the list row, the compare cell and the detail price, and in the
    python price string the page builds (share._price_text). ru keeps its space ("12,5 млн ₫").
    vi stays as main writes it (control, green).
  2 only place names (district / ward / building) are folded; every other word of a title - the
    translated home-type label or "home for rent" - keeps its NFC form (ko "임대 아파트" must not
    become loose jamo; ru й/ё must not lose their marks).
  3 ru fees group with a no-break space (NBSP or narrow NBSP, Q1 "NBSP được"): never a plain
    U+0020 between two digits, so "3 500" cannot wrap between "3" and "500".

Unlike test_slang2.py, nothing here removes whitespace: the page is read as a browser lays out
inline text (text nodes concatenated in order, only ASCII whitespace runs collapsed, NBSP kept).
Markup/layout is never pinned: whole-page counts, compared with the vi page's own count of places.
Red tests: xfail(strict, raises=AssertionError, reason="SLANG2FIX").
"""
import re
import unicodedata
from html.parser import HTMLParser

import pytest

import slang2_harness as T
from slang2_harness import Harness, set_vn_clock, setup_broker

FIX = pytest.mark.xfail(strict=True, raises=AssertionError, reason="SLANG2FIX")
SP = "[ \\u00a0\\u202f]"          # regex: a space, NBSP or narrow NBSP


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


class _Flow(HTMLParser):
    """Visible text as laid out inline: text nodes joined with nothing added between them."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def flow(html):
    p = _Flow()
    p.feed(html)
    return re.sub(r"[ \t\r\n]+", " ", "".join(p.parts))   # NBSP / U+202F deliberately kept


def nodes(html):
    """Same, but every text-node boundary marked with NUL: a number and unit in two elements can be
    pushed apart by CSS (renter.css gives the detail unit a 4px margin), one text node cannot."""
    p = _Flow()
    p.feed(html)
    return "\x00".join(re.sub(r"[ \t\r\n]+", " ", s) for s in p.parts if s.strip())


# ---------------------------------------------------------------- 1. rent = one cluster
GAP = r"(?:[\s\u00a0\u202f\u2009]|\x00)"   # any space, or an element boundary
VI_A = r"(?<![\d.,])12,5(?: |\x00)triệu"  # places the vi page shows listing a's rent (list, detail, compare)
# vi on main (share.py list row / compare cell "num unit", detail <num><u> spans; SLANG2 left vi as is):
VI_A_FORMS = (2, 1)               # (written "12,5 triệu" in one node, number and unit in two nodes)
GLUED = {"en": r"(?<![\d.,])12\.5M", "ko": r"(?<![\d.,])1,250만", "zh": r"(?<![\d.,])1250万"}
UNIT = {"en": "M", "ko": "만", "zh": "万"}


@FIX
@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_rent_number_and_unit_glued(world, lang):
    """List row, compare cell and detail: the number and its unit sit in ONE text node with nothing
    between them, so neither a space nor CSS can separate "12.5" from "M"."""
    want = len(re.findall(VI_A, nodes(T.page(world, "multi", "vi"))))
    assert want >= 3, f"vi shows listing a's rent {want}x - harness changed (list, detail, compare)"
    page = nodes(T.page(world, "multi", lang))
    split = re.findall(rf"\d{GAP}+{UNIT[lang]}(?={GAP}?₫)", page)
    assert split == [], f"{lang}: number and unit apart: {[s.replace(chr(0), '|') for s in split[:6]]}"
    got = len(re.findall(GLUED[lang], page))
    assert got == want, f"{lang}: glued rent of listing a shown {got}x, vi shows its rent {want}x"


@FIX
@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_python_price_string_glued(h, lang):
    """The price string share.py builds for a listing (facts["price_text"])."""
    import share
    s = share._price_text(12_500_000, lang)
    assert re.search(GLUED[lang], s), f"{lang}: price_text {s!r} has no glued number+unit"
    assert not re.search(rf"\d{GAP}+{UNIT[lang]}", s), f"{lang}: {s!r}"


def test_ru_rent_keeps_space_before_mln(world):
    """Guard (green now): ru is the one foreign language with a space before its unit."""
    want = len(re.findall(VI_A, nodes(T.page(world, "multi", "vi"))))
    page = nodes(T.page(world, "multi", "ru"))
    got = len(re.findall(rf"(?<![\d.,])12,5(?:{SP}|\x00)млн", page))
    assert got == want, f"ru '12,5 млн' x{got}, vi x{want}"
    assert not re.search(r"\dмлн", page), "ru unit glued to the number"


def test_vi_rent_spacing_unchanged(world):
    """Control (green now and after the fix): vi writes the rent exactly as main does."""
    page = nodes(T.page(world, "multi", "vi"))
    spaced = len(re.findall(r"(?<![\d.,])12,5 triệu", page))
    split = len(re.findall(r"(?<![\d.,])12,5\x00triệu", page))
    assert (spaced, split) == VI_A_FORMS, f"vi rent forms (one node, two nodes) = {(spaced, split)}"
    assert not re.search(r"\dtriệu", page), "vi rent glued"
    for foreign in ("M ₫", "M₫", "만", "万", "млн"):
        assert foreign not in page, foreign


# ---------------------------------------------------------------- 2. titles keep NFC
HOME_FOR_RENT = {"en": "Apartment for rent", "ko": "임대 아파트", "zh": "公寓出租", "ru": "Квартира в аренду"}
VILLA = {"en": "Villa", "ko": "단독 빌라", "zh": "别墅", "ru": "вилла"}


@pytest.fixture
def title_page(h):
    """No building, no district -> "home for rent" title; a villa with no building in Hải Châu ->
    "<villa label> Hai Chau"."""
    bare = T.listing("", price=10_000_000, **dict(T.FULL, district="", ward=""))
    villa = T.listing("", price=30_000_000, property_type="villa",
                      **dict(T.FULL, district="Hải Châu"))
    return T.R.share_page([bare, villa])


def _title_checks(title_page, lang):
    status, html = T.get(title_page, lang)
    assert status == 200, status
    page = T.tenant_read(html)
    assert "Hai Chau" in page and "Hải Châu" not in page, "district must still be folded"
    assert HOME_FOR_RENT[lang] in page, f"{lang}: {HOME_FOR_RENT[lang]!r} not shown verbatim (NFC)"
    assert f"{VILLA[lang]} Hai Chau" in page, f"{lang}: '{VILLA[lang]} Hai Chau' not shown verbatim"
    assert unicodedata.is_normalized("NFC", page), (
        f"{lang}: page text not NFC: "
        f"{[c for c in page if unicodedata.normalize('NFC', c) != c or unicodedata.combining(c)][:8]}")


@FIX
def test_ko_title_label_keeps_nfc(title_page):
    _title_checks(title_page, "ko")


@pytest.mark.parametrize("lang", ("en", "zh", "ru"))
def test_title_label_keeps_nfc_guard(title_page, lang):
    """Guard: no ru property-type label carries й/ё today (data/listing_codes.json), so ru can only
    be pinned by the general rule - the translated label verbatim and the page text NFC."""
    _title_checks(title_page, lang)


# ---------------------------------------------------------------- 3. ru fees: no plain space
@FIX
def test_ru_fee_groups_never_plain_space(world):
    page = flow(T.page(world, "multi", "ru"))
    vi = flow(T.page(world, "multi", "vi"))
    plain = re.findall(r"\d \d{3}(?!\d)", page)
    assert plain == [], f"ru: plain U+0020 between digits (can wrap): {plain[:6]}"
    for vi_piece, ru_piece in (("3.500đ", r"3[\u00a0\u202f]500"), ("15.000đ", r"15[\u00a0\u202f]000"),
                               ("500.000đ", r"500[\u00a0\u202f]000")):
        want = len(re.findall(re.escape(vi_piece).replace("đ", r"\s?đ"), vi))
        assert want > 0, f"vi lost {vi_piece}"
        got = len(re.findall(rf"(?<![\d\u00a0\u202f ]){ru_piece}(?!\d)", page))
        assert got == want, f"ru fee {ru_piece} x{got}, vi {vi_piece} x{want}"
