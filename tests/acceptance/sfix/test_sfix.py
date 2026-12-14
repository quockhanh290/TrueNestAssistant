"""SFIX acceptance (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_sfix.md. Clean-up of the public tenant page /s/ after SLANG2, seven items Q1-Q7.
What a tenant sees is read in a real Chromium at 390px (sfix_harness.measure): computed font size and
family, box geometry, scrollWidth vs clientWidth. Words are read from the served HTML.
Red tests: xfail(strict=True, reason="SFIX ...") - they must turn green with the fix and then the
marker is removed by the gate, not by Codex. Controls (vi unchanged, durations, fonts elsewhere)
are green now and must stay green.
"""
import re
from html.parser import HTMLParser

import pytest

import sfix_harness as S
from sfix_harness import Harness, set_vn_clock, setup_broker

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)          # Tue 10/11/2026 08:00 Vietnam
    setup_broker(h)
    return h


@pytest.fixture
def world(h):
    return S.build_world(h)


# ---------------------------------------------------------------- Q1 detail price: big number, small dong
GLUED = {"en": r"^12\.5M$", "ko": r"^1,250만$", "zh": r"^1250万$"}
# SREDESIGN 07/12 (fbe29e86, mau D): the price block is flat, `.s2-pr .price` inside `.s2-row[data-q=main]`: the currency
# is a small «VND» (Space Grotesk 13px, `i.cur`) in front of the big number (32px), the unit small behind it.
PRICE = '.detail [data-q="main"] .price'


@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_q1_detail_price_big_number_small_dong(world, browser, lang):
    """Owner 09/11: "12.5M" (number + M/만/万 glued, one node) at the big price size; "₫ / month" small,
    as small as vi writes its unit. The number node must not carry '₫'."""
    vi = S.measure(browser, world["tokens"]["single"], "vi", S.JS_TEXT_NODES, arg=PRICE)
    nodes = S.measure(browser, world["tokens"]["single"], lang, S.JS_TEXT_NODES, arg=PRICE)
    assert vi and nodes, f"no price block: vi={vi} {lang}={nodes}"
    big_vi = max(n["fs"] for n in vi)
    unit_vi = sorted({n["fs"] for n in vi})[-2]               # vi "triệu" (the unit after the number)
    big = [n for n in nodes if re.match(GLUED[lang], n["t"])]
    assert big, f"{lang}: no text node that is exactly the glued number+unit: {nodes}"
    assert big[0]["fs"] == big_vi, f"{lang}: number {big[0]['fs']}px, vi number {big_vi}px"
    dong = [n for n in nodes if n["t"] == "VND"]       # SREDESIGN 07/12: «VND» replaced the «₫» sign
    assert dong, f"{lang}: 'VND' missing from the price block: {nodes}"
    assert all(d["fs"] <= unit_vi and d["fs"] < big_vi for d in dong), (
        f"{lang}: 'VND' at {[d['fs'] for d in dong]}px, must be <= vi unit {unit_vi}px: {nodes}")


def test_q1_vi_price_block_unchanged(world, browser):
    """Control: vi detail price = VND (13px) · 12,5 (32px Space Grotesk) · triệu / tháng (13px) (SREDESIGN 07/12)."""
    nodes = S.measure(browser, world["tokens"]["single"], "vi", S.JS_TEXT_NODES, arg=PRICE)
    got = [(n["t"], n["fs"]) for n in nodes]
    assert got == [("VND", 13.0), ("12,5", 32.0), ("triệu / tháng", 13.0)], got
    assert S.first_family(nodes[1]["ff"]) == "Space Grotesk", nodes[1]["ff"]


@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_q1_price_number_keeps_number_font(world, browser, lang):
    """Guard: the big rent number stays in Space Grotesk (price/number font)."""
    nodes = S.measure(browser, world["tokens"]["single"], lang, S.JS_TEXT_NODES, arg=PRICE)
    big = max(nodes, key=lambda n: n["fs"])
    assert S.first_family(big["ff"]) == "Space Grotesk", big


# ---------------------------------------------------------------- Q2 ru count after "На основе"
# "На основе" governs the genitive: 1/21/101 объявления (gen. sg.), every other count объявлений
# (gen. pl.: "на основе двадцати двух объявлений"). See _spec_sfix.md Q2 (the nominative
# объявление/объявления asked in the brief would be ungrammatical after this preposition).
def _gen(n):
    return "объявления" if n % 10 == 1 and n % 100 != 11 else "объявлений"


RU_COUNTS = (1, 2, 5, 11, 12, 21, 22, 25, 101, 111)


@pytest.mark.parametrize("n", RU_COUNTS)
def test_q2_ru_market_line_count_form(h, n):
    import share
    html = share._insight_badge({"label": "Выгодно", "count": n, "vs_median_pct": -10.0}, "ru")
    want = f"Медиана {n} {_gen(n)} того же района, числа спален и типа"
    assert want in html, f"want {want!r} in {html!r}"


def test_q2_ru_market_line_on_page_agrees(world):
    """Whatever count the page shows, its noun agrees (green now: 8-10 comparables -> объявлений)."""
    html = S.page_html(world, "single", "ru")
    found = re.findall(r"Медиана (\d+) (объявлени\w+)", html)
    assert found, "ru market line not on the page (harness: comparables changed?)"
    for n, noun in found:
        assert noun == _gen(int(n)), (n, noun)


# ---------------------------------------------------------------- Q3 ko per-month fee
def _visible(html):
    return S.T.text(html)


def test_q3_ko_per_month_is_wol(world):
    page = _visible(S.page_html(world, "multi", "ko"))
    compact = re.sub(r"\s+", "", page)
    assert "/개월" not in compact, f"ko '/개월' x{compact.count('/개월')}"
    vi = re.sub(r"\s+", "", _visible(S.page_html(world, "multi", "vi")))
    want = vi.count("500.000đ/tháng")
    assert want > 0, "vi lost the management fee (harness changed)"
    assert compact.count("500,000₫/월") == want, (compact.count("500,000₫/월"), want)


def test_q3_ko_durations_and_rent_unchanged(world):
    """Control: deposit / min lease stay a count of months (N개월); rent keeps '/월'."""
    page = _visible(S.page_html(world, "multi", "ko"))
    assert re.search(r"(?<![\d/])2\s?개월", page), "deposit 2개월 lost"
    assert re.search(r"(?<![\d/])6\s?개월", page), "min lease 6개월 lost"
    assert "/월" in page


# ---------------------------------------------------------------- Q4 language switch font
def test_q4_language_switch_uses_text_font(world, browser):
    m = S.measure(browser, world["tokens"]["single"], "vi", S.JS_LANG_FONT)
    # SREDESIGN 07/12: the page carries the five-chip switch twice (header and foot), so 5 chips x 2 places.
    assert len(m["items"]) in (5, 10) and {i["t"] for i in m["items"]} == {"EN", "VI", "RU", "ZH", "KO"}, m
    body = S.first_family(m["body"])
    assert body == "Be Vietnam Pro", m["body"]
    fams = {i["t"]: S.first_family(i["ff"]) for i in m["items"]}
    # MOCKB 15/11: mau B draws the language chips as small mono codes (EN VI RU ZH KO, --t-mono-sm = JetBrains Mono).
    # Intent kept: all five chips share ONE token font (no stray system font) and the body stays Be Vietnam Pro.
    assert set(fams.values()) == {"JetBrains Mono"}, fams


# ---------------------------------------------------------------- Q5 price not a card inside the card
@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_q5_price_not_boxed_inside_card(world, browser, scheme):
    """Flat page: between the big price and <body> at most ONE element paints a box (the detail card,
    or nothing). Today: .pstrip (tinted, radius 14px) inside article.card-b."""
    boxes = S.measure(browser, world["tokens"]["single"], "en", S.JS_PRICE_BOXES, scheme=scheme)
    assert boxes is not None, "no detail price"
    assert len(boxes) <= 1, f"{scheme}: price sits in {len(boxes)} boxes: {boxes}"


# ---------------------------------------------------------------- Q6 icon boxes
class _Uses(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.rows, self._row = set(), [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        cls = (a.get("class") or "").split()
        if "grow" in cls:
            self._row = {"box": False, "uses": []}
            self.rows.append(self._row)
        if self._row is not None and "grow__ic" in cls:
            self._row["box"] = True
        if self._row is not None and tag == "use":
            self._row["uses"].append((a.get("href") or a.get("xlink:href") or "").lstrip("#"))
        if self._row is not None and "grow__t" in cls:
            self._row["label_next"] = True

    def handle_data(self, data):
        if self._row is not None and self._row.pop("label_next", False):
            self._row["label"] = data.strip()


def _icon_rows(html):
    p = _Uses()
    p.feed(html)
    return p


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_q6_every_detail_row_icon_resolves(world, lang):
    """Each detail row either has no icon box, or a box whose <use> points at a symbol on the page."""
    p = _icon_rows(S.page_html(world, "single", lang))
    assert len(p.rows) >= 10, f"only {len(p.rows)} detail rows (harness changed?)"
    empty = [r.get("label") for r in p.rows
             if r["box"] and (not r["uses"] or any(u not in p.ids for u in r["uses"]))]
    assert empty == [], f"{lang}: empty icon boxes: {empty}"


def test_q6_furnishing_row_still_shown(world):
    """Control: the furnishing row itself stays (label + value), only its icon is in question."""
    html = S.page_html(world, "single", "en")
    # SREDESIGN 07/12: furnishing is a cell of the spec bar (.spec__l), no longer a .grow row.
    labels = [r.get("label") for r in _icon_rows(html).rows] + re.findall(r'class="spec__l">([^<]*)<', html)
    assert "Furnishing" in labels, labels


# ---------------------------------------------------------------- Q7 list title vs status chip
def _row_problems(rows):
    out = []
    for r in rows:
        if r["sw"] > r["cw"] + 1:
            out.append(f"title cut {r['title']!r}: {r['cw']}px shown of {r['sw']}px (chip {r['chip']!r} {r['chip_w']}px)")
        if r["chip_cut"] or r["row_over"] or r["overlap"]:
            out.append(f"chip/row overflow on {r['title']!r}: {r}")
    return out


UNSURE_CHIP = {"ru": "Не подтверждено", "vi": "Chưa xác nhận"}


@pytest.mark.parametrize("lang", ("ru", "vi"))
def test_q7_list_title_readable_next_to_chip(world, browser, lang):
    rows = S.measure(browser, world["tokens"]["multi"], lang, S.JS_ROWS)
    # SREDESIGN 07/12 (fbe29e86): the many-homes page is a plain list again, all three homes are list rows.
    assert len(rows) == 3 and any(r["chip"] == UNSURE_CHIP[lang] for r in rows), rows
    assert _row_problems(rows) == []


@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_q7_other_languages_rows_whole(world, browser, lang):
    """Control (green now): shorter chips leave the titles whole; must stay so after the fix."""
    rows = S.measure(browser, world["tokens"]["multi"], lang, S.JS_ROWS)
    assert len(rows) == 3, rows   # SREDESIGN 07/12: all three homes are list rows
    assert _row_problems(rows) == []
