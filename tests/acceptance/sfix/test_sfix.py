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


def red(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"SFIX {why}")


# ---------------------------------------------------------------- Q1 detail price: big number, small dong
GLUED = {"en": r"^12\.5M$", "ko": r"^1,250만$", "zh": r"^1250万$"}
PRICE = ".detail .pstrip .price"


@red("Q1: en/ko/zh detail price puts '₫' inside the big number node")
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
    dong = [n for n in nodes if "₫" in n["t"]]
    assert dong, f"{lang}: '₫' missing from the price block: {nodes}"
    assert all(d["fs"] <= unit_vi and d["fs"] < big_vi for d in dong), (
        f"{lang}: '₫' at {[d['fs'] for d in dong]}px, must be <= vi unit {unit_vi}px: {nodes}")


def test_q1_vi_price_block_unchanged(world, browser):
    """Control: vi detail price = 12,5 (34px Space Grotesk) · triệu (18px) · / tháng (13px), as on main."""
    nodes = S.measure(browser, world["tokens"]["single"], "vi", S.JS_TEXT_NODES, arg=PRICE)
    got = [(n["t"], n["fs"]) for n in nodes]
    assert got == [("12,5", 34.0), ("triệu", 18.0), ("/ tháng", 13.0)], got
    assert S.first_family(nodes[0]["ff"]) == "Space Grotesk", nodes[0]["ff"]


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


RU_COUNTS = [pytest.param(n, marks=red("Q2: ru 'На основе N объявлений' ignores N"))
             if _gen(n) == "объявления" else n
             for n in (1, 2, 5, 11, 12, 21, 22, 25, 101, 111)]


@pytest.mark.parametrize("n", RU_COUNTS)
def test_q2_ru_market_line_count_form(h, n):
    import share
    html = share._insight_badge({"label": "Выгодно", "count": n, "vs_median_pct": -10.0}, "ru")
    want = f"На основе {n} {_gen(n)} поблизости"
    assert want in html, f"want {want!r} in {html!r}"


def test_q2_ru_market_line_on_page_agrees(world):
    """Whatever count the page shows, its noun agrees (green now: 8-10 comparables -> объявлений)."""
    html = S.page_html(world, "single", "ru")
    found = re.findall(r"На основе (\d+) (объявлени\w+)", html)
    assert found, "ru market line not on the page (harness: comparables changed?)"
    for n, noun in found:
        assert noun == _gen(int(n)), (n, noun)


# ---------------------------------------------------------------- Q3 ko per-month fee
def _visible(html):
    return S.T.text(html)


@red("Q3: ko management fee written '₫/개월' (a count of months) instead of '₫/월' (per month)")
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
@red("Q4: language switch is set in JetBrains Mono (--t-mono-sm)")
def test_q4_language_switch_uses_text_font(world, browser):
    m = S.measure(browser, world["tokens"]["single"], "vi", S.JS_LANG_FONT)
    assert len(m["items"]) == 5, m
    body = S.first_family(m["body"])
    assert body == "Be Vietnam Pro", m["body"]
    fams = {i["t"]: S.first_family(i["ff"]) for i in m["items"]}
    assert set(fams.values()) == {"Be Vietnam Pro"}, fams


# ---------------------------------------------------------------- Q5 price not a card inside the card
@red("Q5: the price strip is a tinted rounded box inside the detail card")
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


@red("Q6: furnishing row points its icon box at #i-a-sofa, a symbol the page does not define")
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
    labels = [r.get("label") for r in _icon_rows(html).rows]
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


@red("Q7: list row cuts the building name next to the wide uncertain chip (ru 102/123px, vi 117/123px)")
@pytest.mark.parametrize("lang", ("ru", "vi"))
def test_q7_list_title_readable_next_to_chip(world, browser, lang):
    rows = S.measure(browser, world["tokens"]["multi"], lang, S.JS_ROWS)
    assert len(rows) == 3 and any(r["chip"] == UNSURE_CHIP[lang] for r in rows), rows
    assert _row_problems(rows) == []


@pytest.mark.parametrize("lang", ("en", "ko", "zh"))
def test_q7_other_languages_rows_whole(world, browser, lang):
    """Control (green now): shorter chips leave the titles whole; must stay so after the fix."""
    rows = S.measure(browser, world["tokens"]["multi"], lang, S.JS_ROWS)
    assert len(rows) == 3, rows
    assert _row_problems(rows) == []
