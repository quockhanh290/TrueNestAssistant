"""RUIFIX15 item 1 (Khanh popup 11/11, extends RUIFIX12 S1) - on a foreign /s/ page a broker-typed amenity that has no
usable translation is HIDDEN; catalogue amenities (codes, or an old Vietnamese catalogue label) keep their built-in
translation; Vietnamese pages show everything.
Today (main 32860d4) translate.listing_for_public_render (translate.py:597-600) swaps a custom amenity only when the
stored row has a translation for it; with no row (AI off, AI failed, row stale/free provider) or a row whose
custom_amenities list misses the item, the broker's Vietnamese ("Sân vườn riêng") reaches the en/ko/zh/ru page.
Default (Opus, _spec_ruifix15.md section 2): "no usable translation" = no current AI row, or the item has no non-empty
translated value in that row. If every amenity is hidden, the amenities block (title too) is not drawn.
Meaning only (G10): visible page text through the SLANG harness (real /s/ server, AI replaced by a local fake)."""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for _sub in ("slang2", "slang"):
    _p = str(_HERE.parent / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import slang_harness as S  # noqa: E402
from slang_harness import FOREIGN, Harness, set_vn_clock, setup_broker  # noqa: E402
import rui_harness as R  # noqa: E402

CUSTOM = S.CUSTOM_AMENITY          # "Sân vườn riêng" - broker-typed, not in the catalogue (slang_harness.py:52)
CUSTOM_2 = "Có máy lọc nước"       # a second broker-typed amenity


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    setup_broker(h)
    return h


def _page_text(lid, lang):
    status, html = S.get(R.share_page([lid]), lang)
    assert status == 200, status
    return S.dom(html).text()


def _has_title(lid, lang):
    """The amenities heading as a text node of its own (the report reason "Amenities are inaccurate" is not it)."""
    _status, html = S.get(R.share_page([lid]), lang)
    return any(s.strip() == _amenities_title(lang) for _k, s in S.tenant_strings(html))


def _catalogue(code, lang):
    from listings.listing_codes import label
    return label("amenities", code, lang)          # listing_codes.py:516, data/listing_codes.json "amenities"


def _amenities_title(lang):
    from webapp import share_text
    return share_text.text(lang, "amenities")      # webapp/share.py:583


def _store_custom(lid, lang, translated_custom):
    """A current AI row (same shape as menufix/test_mf3_highlights.py:_store) with the given custom amenity list."""
    import db
    from db import translations
    src = translations.public_source_content(db.get_listing(lid))
    ok = translations.save_content_translation(
        lid, lang, src, {"description": "", "highlights": [], "custom_amenities": list(translated_custom)},
        provider="ai")
    assert ok, "fixture: save_content_translation refused the row"


# ---- red on 32860d4 -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", FOREIGN)
def test_1_untranslated_custom_amenity_is_hidden(h, lang):
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=S.FULL["amenities"] + [CUSTOM]))
    text = _page_text(lid, lang)
    assert CUSTOM not in text, (lang, "a broker-typed amenity with no translation shows in Vietnamese")


@pytest.mark.parametrize("lang", ["en", "zh"])
def test_1_only_custom_amenities_hide_the_whole_block(h, lang):
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=[CUSTOM, CUSTOM_2]))
    status, html = S.get(R.share_page([lid]), lang)
    assert status == 200, status
    text = S.dom(html).text()
    assert CUSTOM not in text and CUSTOM_2 not in text, (lang, "untranslated amenities shown")
    assert not _has_title(lid, lang), (lang, "the amenities title shows with nothing under it")


@pytest.mark.parametrize("lang", FOREIGN)
def test_1_item_missing_from_the_stored_translation_is_hidden(h, lang):
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["pool", CUSTOM, CUSTOM_2]))
    first = S.FakeAI.expect(CUSTOM, lang)
    _store_custom(lid, lang, [first])               # the row translates only the first custom amenity
    text = _page_text(lid, lang)
    assert first in text, (lang, "fixture: the stored translation of the first custom amenity is used")
    assert CUSTOM_2 not in text, (lang, "the custom amenity the translation missed shows in Vietnamese")


# ---- guards (green on 32860d4, must stay green) ---------------------------------------------------------------------

@pytest.mark.parametrize("lang", FOREIGN)
def test_1_guard_catalogue_amenities_keep_their_translation(h, lang):
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["pool", "elevator", CUSTOM]))
    text = _page_text(lid, lang)
    assert _catalogue("pool", lang) in text and _catalogue("elevator", lang) in text, lang
    assert _has_title(lid, lang), (lang, "the block stays while a catalogue amenity is in it")


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_1_guard_old_vietnamese_catalogue_label_is_translated_not_hidden(h, lang):
    """Old rows stored the Vietnamese label ("Hồ bơi") instead of the code: listing_labels.value resolves it."""
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["Hồ bơi"]))
    text = _page_text(lid, lang)
    assert _catalogue("pool", lang) in text, (lang, "an old catalogue label must still show, translated")
    assert "Hồ bơi" not in text, lang


@pytest.mark.parametrize("lang", FOREIGN)
def test_1_guard_translated_custom_amenity_shows_translated(h, monkeypatch, lang):
    from ai import translate
    fake = S.FakeAI()
    S.no_network(monkeypatch, fake)
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["pool", CUSTOM]))
    translate.translate_listing(lid, lang, include_extras=True)
    text = _page_text(lid, lang)
    assert fake.expect(CUSTOM, lang) in text, (lang, "the stored translation of the custom amenity is shown")
    assert CUSTOM not in text, lang


def test_1_guard_vietnamese_page_shows_custom_amenities(h):
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["pool", CUSTOM, CUSTOM_2]))
    text = _page_text(lid, "vi")
    assert CUSTOM in text and CUSTOM_2 in text and _has_title(lid, "vi"), text[:300]
