"""POL2 acceptance: three clean-ups on /s/ after SFIX (spec _spec_pol2.md).
P1 list title: at most 2 lines with an ellipsis, not cut beside the chip.
P2 detail price: left edge equals the left edge of the title below it.
P3 highlights: stored translation shown (control); no stored translation = stopped item (see spec)."""
import sys, pathlib
import pytest

_SFIX = pathlib.Path(__file__).resolve().parent.parent / "sfix"
if str(_SFIX) not in sys.path:
    sys.path.insert(0, str(_SFIX))

import sfix_harness as S  # noqa: E402
import rui_harness as R  # noqa: E402
import slang_harness as SL  # noqa: E402  (on sys.path through the SLANG2 harness)
from sfix_harness import Harness, set_vn_clock, setup_broker, listing, FULL  # noqa: E402

pw = pytest.importorskip("playwright.sync_api")
LONG = "Han River Premium Riverside Residence Tower Phase Two Danang"


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def world(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    setup_broker(h)
    a = listing(LONG, price=9_500_000, status="uncertain", **FULL)
    b = listing("Monarchy Sky", price=14_000_000, **FULL)
    for i in range(8):
        R.listing(f"Comp{i}", price=11_000_000 + i * 600_000)
    return {"multi": R.share_page([a, b]), "single": R.share_page([b])}


JS_TITLE = """() => [...document.querySelectorAll('a.lrow')].filter(r => r.offsetParent !== null).map(r => {
  const t = r.querySelector('.lrow__l1'), s = getComputedStyle(t), chip = r.querySelector('.chip');
  const tb = t.getBoundingClientRect(), cb = chip ? chip.getBoundingClientRect() : null;
  return {clamp: s.webkitLineClamp, ov: s.overflow, h: tb.height, lh: parseFloat(s.lineHeight),
          cut: t.scrollWidth > t.clientWidth + 1,
          overlap: cb ? (tb.right > cb.left + 1 && tb.bottom > cb.top + 1 && tb.top < cb.bottom - 1) : false};
})"""

JS_EDGE = """() => ({p: document.querySelector('.detail .pstrip .price').getBoundingClientRect().left,
  t: document.querySelector('.detail h1.title').getBoundingClientRect().left})"""


@pytest.mark.parametrize("lang", ("vi", "en", "ru"))
def test_p1_list_title_two_lines_clamped(world, browser, lang):
    rows = S.measure(browser, world["multi"], lang, JS_TITLE)
    assert len(rows) == 2, rows
    for r in rows:
        assert r["clamp"] == "2" and r["ov"] == "hidden", r
        assert r["h"] <= 2 * r["lh"] + 2, r
        assert not r["cut"] and not r["overlap"], r


@pytest.mark.parametrize("lang", ("vi", "en", "ko"))
@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_p2_price_aligned_with_title(world, browser, lang, scheme):
    e = S.measure(browser, world["single"], lang, JS_EDGE, scheme=scheme)
    assert abs(e["p"] - e["t"]) <= 1, e


def test_p3_highlights_fixed_label_is_translated(world):
    """RUIFIX12 S1 (Khanh popup 11/11): no stored ko translation of the highlights -> the whole block is hidden,
    its fixed title "주요 특징" included, and no Vietnamese chip shows."""
    status, html = S.get(world["single"], "ko")
    assert status == 200 and "주요 특징" not in html
    assert not [x for x in SL.HL_A if x in html], "Vietnamese highlights on the ko page"


def test_p3_translated_highlights_keep_the_translated_label(monkeypatch, tmp_path):
    """Control: once the highlights are translated, the fixed label is the Korean one and the chips are translated."""
    from ai import translate
    h = Harness(monkeypatch, tmp_path)
    fake = SL.FakeAI()
    SL.no_network(monkeypatch, fake)
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    setup_broker(h)
    lid = listing("Monarchy Sky", price=14_000_000, **FULL)
    translate.translate_listing(lid, "ko", include_extras=True)
    status, html = S.get(R.share_page([lid]), "ko")
    assert status == 200 and "주요 특징" in html
    assert fake.expect(SL.HL_A[0], "ko") in html, "the stored ko highlights are shown"
    assert not [x for x in SL.HL_A if x in html]
