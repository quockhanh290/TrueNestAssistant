"""UX-BROKER-REST item 8b, mini app v3 side (spec .coord/ux-broker-rest/spec.md, coordinator 24/11/2026).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.

Bot = web: the bot's match screen offers "📣 Đăng tìm liên môi giới" even when listings fit, so the v3 pages must too:
- /clients/:id/matches shows the entry button ([data-xpost]) whenever the server sends xbroker, matches or not;
- /clients/:id shows it without the hard-coded sentence "Chưa có căn khớp." when the client has fitting listings.

Reuses the real server + Chromium + fake Telegram of tests/test_v3_qa1.py (390x844).
Screenshots: set UBR_SHOTS_DIR to a folder and the tests also save one 390px PNG per case there.
"""
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))

pytest.importorskip("playwright.sync_api")
from test_v3_qa1 import BROKER, close, open_page, world  # noqa: E402,F401  (world = fixture)

SHOTS = os.environ.get("UBR_SHOTS_DIR")
NO_MATCH = "Chưa có căn khớp."


def _shot(page, name):
    if SHOTS:
        pathlib.Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(pathlib.Path(SHOTS) / name), full_page=False)


def _xpost_visible(page):
    return page.evaluate("""() => { const b = document.querySelector('[data-xpost]');
      if (!b) return false; const r = b.getBoundingClientRect(), c = getComputedStyle(b);
      return r.width > 0 && r.height > 0 && c.display !== 'none' && c.visibility !== 'hidden'; }""")


def _xpost_classes(page):
    return page.evaluate("() => { const b = document.querySelector('[data-xpost]'); return b ? Array.from(b.classList) : null; }")


def _assert_outline(page):
    """Khanh 24/11: with fitting listings the entry is the light outlined button (.tn-btn--line), so "Gửi căn" stays the only bold one."""
    cls = _xpost_classes(page)
    assert cls and "tn-btn--line" in cls and "tn-btn--soft" not in cls, f"item 8b style: want outlined entry, got {cls}"
    style = page.evaluate("""() => { const b = document.querySelector('[data-xpost]'), c = getComputedStyle(b);
      return {bg: c.backgroundColor, bw: c.borderTopWidth, bs: c.borderTopStyle}; }""")
    assert style["bs"] == "solid" and style["bw"] != "0px", style
    assert style["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), style
    # the label uses the palette accent token (an undefined token silently falls back to the inherited ink)
    color, accent = page.evaluate("""() => { const b = document.querySelector('[data-xpost]');
      const t = document.createElement('span'); t.style.color = 'var(--b-primary)'; document.body.appendChild(t);
      const a = getComputedStyle(t).color; t.remove(); return [getComputedStyle(b).color, a]; }""")
    assert color == accent, f"outlined entry label {color} is not the accent {accent}"


def _assert_solid(page):
    """Khanh 24/11: without fitting listings the entry stays the solid primary button."""
    cls = _xpost_classes(page)
    assert cls and "tn-btn" in cls and not ({"tn-btn--line", "tn-btn--soft"} & set(cls)), f"no-match entry must stay solid: {cls}"


def _fitting_client(world):
    """A client with one listing that fits, built like the xbfix harness (full fields, 3 photos)."""
    import db
    from db import send_rules
    parsed = {"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 1, "district": "Hải Châu",
              "property_type": "apartment", "area_m2": 60, "furnishing": "full", "street": "Bạch Đằng",
              "primary_phone": "0905111999"}
    db.create_listing(BROKER, status="submitted", parsed=parsed, raw_text="Cho thuê căn hộ " + "x" * 60,
                      photo_file_ids=["ubr-p1", "ubr-p2", "ubr-p3"], missing_fields=[])
    cid = db.create_client(BROKER, name="Lê Thu Hà", phone="0912000222",
                           requirements={"min_price": 10_000_000, "max_price": 14_000_000,
                                         "district": "Hải Châu", "bedrooms": 2})
    opts = send_rules.send_listing_options(BROKER, cid)
    assert opts.get("ok") and opts.get("matched_count"), f"setup: no listing fits: {opts}"
    return cid


def test_v3_client_detail_with_fitting_listings_has_entry_without_no_match_sentence(world):  # RED
    cid = _fitting_client(world)
    page = open_page(world, "/clients/%s" % cid, settle=800)
    try:
        _shot(page, "3-chi-tiet-khach-co-can-khop.png")
        assert _xpost_visible(page), "item 8b: client detail hides the entry when listings fit"
        _assert_outline(page)
        assert NO_MATCH not in page.inner_text(".v3-page"),             "item 8b: client detail says 'Chưa có căn khớp.' while a listing fits"
    finally:
        close(page)


def _far_client():
    import db
    return db.create_client(BROKER, name="Trần Bảo Khoa", phone="0912000111",
                            requirements={"max_price": 3_000_000, "district": "Hải Châu", "bedrooms": 4})


def test_v3_matches_page_with_fitting_listings_shows_the_entry(world):          # RED
    cid = _fitting_client(world)
    page = open_page(world, "/clients/%s/matches" % cid, wait="[data-cards]", settle=800)
    try:
        _shot(page, "1-can-hop-co-can-khop.png")
        assert _xpost_visible(page),             "item 8b: the match page hides 'Đăng tìm liên môi giới' when listings fit (the bot shows it)"
        _assert_outline(page)
        assert page._qa.errs == [], page._qa.errs
    finally:
        close(page)


def test_v3_matches_page_without_fitting_listings_keeps_the_entry(world):      # GUARD
    page = open_page(world, "/clients/%s/matches" % _far_client(), settle=1000)
    try:
        _shot(page, "2-can-hop-khong-can-khop.png")
        assert _xpost_visible(page), "the no-match page lost its entry"
        _assert_solid(page)
    finally:
        close(page)


def test_v3_client_detail_without_fitting_listings_keeps_the_entry(world):     # GUARD
    page = open_page(world, "/clients/%s" % _far_client(), settle=800)
    try:
        _shot(page, "4-chi-tiet-khach-khong-can-khop.png")
        assert _xpost_visible(page), "the no-match client detail lost its entry"
        _assert_solid(page)
    finally:
        close(page)
