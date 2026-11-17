"""CHIPS (16/11/2026): the quick filter chips of the offers list (mock B2) replace the Area / Maximum price boxes.

Chips come from the offers data (a chip shows only when some home matches it), the "under X" price is computed from
the prices, a chip filters on the phone, and a chip that matches nothing leaves a clear way back."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_R2 = str(_HERE.parent / "renterui2")
if _R2 not in sys.path:
    sys.path.insert(0, _R2)

from rui2_harness import RENTER_TG, app, phone, rw  # noqa: E402,F401  (fixtures)

CARDS = "[data-view='list'] [data-offer-card]"
COUNT_IS = "(n) => document.querySelectorAll(\"[data-view='list'] [data-offer-card]\").length === n"


def _page(app, rid):
    status, body = app.call("GET", f"/api/renter/offers/{rid}", uid=RENTER_TG)
    assert status == 200, (status, str(body)[:200])
    return body


def _open(p, rid):
    p.open(rid)
    p.wait(CARDS)


def _chips(p):
    return p.page.eval_on_selector_all("[data-offers-fbar] [data-chip]", "els => els.map(e => e.getAttribute('data-chip'))")


def test_chips_come_from_the_homes_and_the_old_boxes_are_gone(app, rw, phone):
    rid, _, ids = rw.scene()
    p = phone()
    _open(p, rid)
    assert _chips(p) == ["all", "pets", "under"], "no home has a sea view yet, so no sea chip"
    assert p.count("[data-filter-open]") == 0 and p.count("[data-filter-sheet]") == 0, "Area / price boxes are gone"
    rw.set_parsed(ids["e"], view=["sea"])
    p.page.reload()
    p.wait(CARDS)
    assert _chips(p) == ["all", "sea", "pets", "under"]


def test_the_under_chip_price_is_computed_from_the_prices(app, rw, phone):
    rid, _, ids = rw.scene()
    assert _page(app, rid)["filters"]["price_chip"]["max_vnd"] == 12_000_000, "median 12M of 10.5/11/12/12/12.5"
    for key, price in zip("abcde", (20_000_000, 22_000_000, 24_000_000, 26_000_000, 28_000_000)):
        rw.set_parsed(ids[key], price_vnd=price)
    chip = _page(app, rid)["filters"]["price_chip"]
    assert chip["max_vnd"] == 24_000_000 and "24" in chip["text"], "not a fixed 15M"
    p = phone()
    _open(p, rid)
    assert "24" in p.text("[data-chip='under']") and "15" not in p.text("[data-chip='under']")


def test_no_under_chip_when_it_would_keep_none_or_all(app, rw, phone):
    rid, _, ids = rw.scene()
    for key in "abcde":
        rw.set_parsed(ids[key], price_vnd=12_000_000)
    assert _page(app, rid)["filters"]["price_chip"] is None


def test_a_chip_filters_on_the_phone_and_a_second_tap_clears_it(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _open(p, rid)
    assert p.count(CARDS) == 5
    p.tap("[data-chip='pets']")
    p.page.wait_for_function(COUNT_IS, arg=2)
    assert p.page.locator("[data-chip='pets']").get_attribute("aria-pressed") == "true"
    p.tap("[data-chip='under']")
    p.page.wait_for_function(COUNT_IS, arg=2)
    p.tap("[data-chip='under']")
    p.page.wait_for_function(COUNT_IS, arg=5)
    assert p.page.locator("[data-chip='all']").get_attribute("aria-pressed") == "true"


def test_a_chip_that_matches_no_home_says_so_and_offers_the_way_back(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _open(p, rid)
    p.tap("[data-chip='pets']")
    p.page.wait_for_function(COUNT_IS, arg=2)
    for _ in range(2):
        p.tap("[data-view='list'] [data-skip-home]")
        p.page.wait_for_timeout(300)
    p.wait("[data-chip-none]")
    assert p.count(CARDS) == 0
    assert p.text("[data-chip-none]").strip()
    p.tap("[data-chip-none] [data-chip='all']")
    p.page.wait_for_function(COUNT_IS, arg=3)


def test_chip_words_exist_in_every_language():
    from renter import renter_text
    for lang in ("en", "vi", "ru", "zh", "ko"):
        for kind in ("offer_chip_all", "offer_chip_sea", "offer_chip_pets", "offer_chip_under", "offer_chip_none"):
            assert renter_text.get(kind, lang, n=3, price="12M").strip(), (lang, kind)
    assert renter_text.get("offer_chip_under", "vi", price="12M") == "Dưới 12M"
