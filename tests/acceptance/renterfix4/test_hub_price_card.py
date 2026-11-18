"""RENTERFIX4 (3): the hub price card keeps range, unit, count and chevron apart at 390px in every language, even for the
longest range (10.5 million - 12.5 million). Measured with getBoundingClientRect, no overlap."""
import json
import pathlib
import sys

_P = str(pathlib.Path(__file__).resolve().parent.parent / "renterui5")
if _P not in sys.path:
    sys.path.insert(0, _P)

import pytest  # noqa: E402

from rui5_harness import app, booked, phone, prod, rw  # noqa: E402,F401

PARTS = ["[data-offers-range]", "[data-offers-unit]", "[data-offers-count]", ".me-offers-card__go b"]
JS = """(parts) => {
  const band = document.querySelector('.me-offers-card__band').getBoundingClientRect();
  const r = parts.map(s => { const e = document.querySelector(s); const b = e.getBoundingClientRect();
    return {s, l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height}; });
  const hits = [];
  for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) {
    const a = r[i], c = r[j];
    if (a.l < c.r - 0.5 && c.l < a.r - 0.5 && a.t < c.b - 0.5 && c.t < a.b - 0.5) hits.push([a.s, c.s]);
  }
  const outside = r.filter(x => x.l < band.left - 0.5 || x.r > band.right + 0.5).map(x => x.s);
  return {hits, outside, doc: document.documentElement.scrollWidth, vw: document.documentElement.clientWidth,
          band: [band.left, band.right], parts: r.map(x => [x.s, Math.round(x.l), Math.round(x.r), Math.round(x.t)])};
}"""


@pytest.mark.parametrize("lang", ["en", "vi", "ko", "zh", "ru"])
def test_price_card_parts_never_overlap(app, rw, phone, lang):
    booked(app, rw, lang=lang)
    money = prod("renter.renter_text").money
    long_range = money(10.5, lang, short=True) + " - " + money(12.5, lang, short=True)

    def patch(route):
        resp = route.fetch()
        body = resp.json()
        assert body.get("offers_card"), body.keys()
        body["offers_card"]["price_text"] = long_range
        body["offers_card"]["count"] = 15
        route.fulfill(response=resp, body=json.dumps(body))
    p = phone(lang=lang)
    p.page.route("**/api/renter/me*", patch)
    p.go("/v2/me", "[data-offers-card]")
    p.page.wait_for_timeout(500)
    got = p.page.evaluate(JS, PARTS)
    assert not got["hits"], got
    assert not got["outside"], got
    assert got["doc"] <= got["vw"], got
