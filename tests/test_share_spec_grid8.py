"""05/12 owner rule: the /s/ spec grid is always ONE row of 4 cells, a missing fact shows "-".

Cells: bedrooms, bathrooms, area, furnishing (labels already in share_text). Facts shown in the grid are not repeated
in the "Location" / "Rent terms" blocks; floor stays in "Location".
"""
import re

from webapp import share, share_text

FULL = {"bedrooms": "2", "bathrooms": "2", "area": "68", "furnishing": "Đầy đủ"}
EMPTY = {"bedrooms": "", "bathrooms": "", "area": "", "furnishing": ""}
LABELS_VI = ["Phòng ngủ", "Phòng tắm", "Diện tích", "Nội thất"]


def _cells(facts, lang="vi"):
    html = share._spec_tiles(dict(facts), nested=True, lang=lang)
    return re.findall(r'<div class="spec">(.*?)</div>', html), html


def _vl(cell):
    return (re.search(r'spec__v">(.*?)</span>', cell).group(1),
            re.search(r'spec__l">(.*?)</span>', cell).group(1))


def test_full_listing_has_four_cells_in_order():
    cells, _ = _cells(FULL)
    assert [_vl(c)[1] for c in cells] == LABELS_VI
    assert [_vl(c)[0] for c in cells] == ["2", "2", "68 m²", "Đầy đủ"]
    assert all("<svg" in c for c in cells), "each cell keeps its icon"


def test_empty_listing_still_has_four_cells_all_dash():
    cells, html = _cells(EMPTY)
    assert "data-specs" in html
    assert [_vl(c)[0] for c in cells] == ["-"] * 4
    assert [_vl(c)[1] for c in cells] == LABELS_VI


def test_only_missing_facts_get_a_dash():
    cells, _ = _cells(dict(FULL, furnishing=""))
    assert [_vl(c)[0] for c in cells] == ["2", "2", "68 m²", "-"]


def test_other_languages_keep_four_cells_with_existing_labels():
    for lang in ("en", "ko", "zh", "ru"):
        cells, _ = _cells(EMPTY, lang)
        assert len(cells) == 4, lang
        assert _vl(cells[3])[1] == share_text.text(lang, "furnishing")


def test_no_new_spec_label_keys():
    assert not any(k.startswith("spec_") for k in share_text.TEXT["vi"])


def test_booking_card_has_no_left_bar_and_keeps_a_gap_below():
    css = share.PAGE_CSS
    assert "border-left:3px" not in css
    assert not re.search(r'\.bk-card\[data-bk-card[^{]*\{[^}]*border-left', css)
    assert re.search(r'\.bk-card\{margin-bottom:var\(--s-3\)\}', css)
