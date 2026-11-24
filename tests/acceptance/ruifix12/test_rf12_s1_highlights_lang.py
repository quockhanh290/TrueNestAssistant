"""RUIFIX12 item 8 (backlog S1, Khanh popup 11/11) - the /s/ "Highlights" chips never show Vietnamese on a foreign page.
Today (main eb8c9ee) webapp/share.py:585 draws f["highlights"]; translate.listing_for_public_render keeps the
broker's Vietnamese highlights when lang != vi and no usable stored translation exists, so en/ko/zh/ru pages show
"Gần biển", "Nội thất mới" under a translated title.
Rule (owner popup 11/11): lang != vi and no translation of the highlights -> the whole highlights block is hidden
(title too); a stored translation -> the translated highlights; vi -> as today.
Meaning only (G10): visible page text, the SLANG harness (real /s/ server, AI replaced by a local fake) and its
Vietnamese-leak reader; the description fallback with its 'no automatic translation' label stays allowed (group D,
SLANG)."""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for _sub in ("slang2", "slang"):
    _p = str(_HERE.parent / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import slang_harness as S  # noqa: E402
from slang_harness import FOREIGN, HL_A, Harness, set_vn_clock, setup_broker  # noqa: E402
import rui_harness as R  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    setup_broker(h)
    return h


def _title(lang):
    from webapp import share_text
    return share_text.text(lang, "highlights")


def _page(lid, lang):
    status, html = S.get(R.share_page([lid]), lang)
    assert status == 200, status
    return html, S.dom(html).text()


@pytest.mark.parametrize("lang", FOREIGN)
def test_s1_untranslated_highlights_are_hidden(h, lang):
    lid = S.listing("Azura Gold", price=12_500_000, **S.FULL)
    _html, text = _page(lid, lang)
    shown = [x for x in HL_A if x in text]
    assert not shown, (lang, "Vietnamese highlights on a foreign page", shown)
    assert _title(lang) not in text, (lang, "the highlights title shows with nothing translated under it")


@pytest.mark.parametrize("lang", FOREIGN)
def test_s1_no_vietnamese_leak_besides_the_description_fallback(h, lang):
    """Q1-B commit 29ca36ea: Telegram/WhatsApp are proper names, not cross-language leaks."""
    from db.translations import FALLBACK_LABELS
    lid = S.listing("Azura Gold", price=12_500_000, **dict(S.FULL, amenities=["pool", "elevator"]))
    html, _text = _page(lid, lang)
    allowed = (S.DESC_A, FALLBACK_LABELS.get(lang, ""), "Telegram", "WhatsApp")
    leaks = sorted({(k, s, r) for k, s in S.tenant_strings(html) if (r := S.leak_reason(lang, s, allowed))})
    assert leaks == [], (lang, leaks[:5])


@pytest.mark.parametrize("lang", FOREIGN)
def test_s1_guard_translated_highlights_show_translated(h, monkeypatch, lang):
    from ai import translate
    fake = S.FakeAI()
    S.no_network(monkeypatch, fake)
    lid = S.listing("Azura Gold", price=12_500_000, **S.FULL)
    translate.translate_listing(lid, lang, include_extras=True)
    _html, text = _page(lid, lang)
    assert fake.expect(HL_A[0], lang) in text, (lang, "the stored translation of the highlights is shown")
    assert _title(lang) in text, lang
    assert not [x for x in HL_A if x in text], lang


def test_s1_guard_vietnamese_page_keeps_highlights(h):
    lid = S.listing("Azura Gold", price=12_500_000, **S.FULL)
    _html, text = _page(lid, "vi")
    assert all(x in text for x in HL_A) and _title("vi") in text, text[:300]
