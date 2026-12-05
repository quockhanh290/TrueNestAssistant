"""05/12 owner rule: the /s/ spec grid is always 2 rows x 4 cells (8), a missing fact shows "-".

Replaces the 4-cell rule of 08/11. Labels and order are those of the v3 home detail
(webapp/static/v3/pages-listings.js): bedrooms, bathrooms, area, furnishing / view, pets, available from, deposit.
"""
import re

from webapp import share, share_text

FULL = {"bedrooms": "2", "bathrooms": "2", "area": "68", "furnishing": "Đầy đủ", "view": "Biển",
        "pet": "Cho nuôi", "available": "Còn trống", "deposit": "2 tháng"}
EMPTY = {"bedrooms": "", "bathrooms": "", "area": "", "furnishing": "", "view": "",
         "pet": "", "available": "", "deposit": ""}
LABELS_VI = ["Phòng ngủ", "Phòng tắm", "Diện tích", "Nội thất", "Tầm nhìn", "Thú cưng", "Trống từ", "Cọc"]


def _cells(facts, lang="vi"):
    html = share._spec_tiles(dict(facts), nested=True, lang=lang)
    return re.findall(r'<div class="spec">(.*?)</div>', html), html


def _vl(cell):
    return (re.search(r'spec__v">(.*?)</span>', cell).group(1),
            re.search(r'spec__l">(.*?)</span>', cell).group(1))


def test_full_listing_has_eight_cells_in_order_with_v3_labels():
    cells, _ = _cells(FULL)
    assert len(cells) == 8
    assert [_vl(c)[1] for c in cells] == LABELS_VI
    assert [_vl(c)[0] for c in cells] == ["2", "2", "68 m²", "Đầy đủ", "Biển", "Cho nuôi", "Còn trống", "2 tháng"]
    assert all("<svg" in c for c in cells), "each cell keeps its icon"


def test_empty_listing_still_has_eight_cells_all_dash():
    cells, html = _cells(EMPTY)
    assert len(cells) == 8 and "data-specs" in html
    assert [_vl(c)[0] for c in cells] == ["-"] * 8
    assert [_vl(c)[1] for c in cells] == LABELS_VI


def test_only_missing_facts_get_a_dash():
    facts = dict(FULL, view="", deposit="")
    cells, _ = _cells(facts)
    values = [_vl(c)[0] for c in cells]
    assert values[4] == "-" and values[7] == "-" and values[0] == "2" and len(cells) == 8


def test_other_languages_keep_eight_cells_without_new_copy():
    for lang in ("en", "ko", "zh", "ru"):
        cells, _ = _cells(EMPTY, lang)
        assert len(cells) == 8, lang
        assert _vl(cells[4])[1] == share_text.text(lang, "view")
        assert _vl(cells[7])[1] == share_text.text(lang, "deposit")


def test_booking_card_has_no_left_bar_and_keeps_a_gap_below():
    css = share.PAGE_CSS
    assert "border-left:3px" not in css
    assert not re.search(r'\.bk-card\[data-bk-card[^{]*\{[^}]*border-left', css)
    assert re.search(r'\.bk-card\{margin-bottom:var\(--s-3\)\}', css)
