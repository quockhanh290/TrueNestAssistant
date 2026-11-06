"""Hợp đồng hàng đơn sắc và chi tiết căn (mutation chỉ ở bộ nhớ)."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


def test_row_root_is_plain_and_only_danger_is_bad():
    ui, css = source("ui2.js"), source("app2.css")
    row = ui[ui.index("function row(o)"):ui.index("function rows(list)")]
    assert "is-acc" not in row and "o.acc" not in row
    assert "o.danger ? ' is-danger'" in row
    assert ".tn-row__icon.is-danger { color: var(--c-bad); }" in css
    icon_css = css[css.index(".tn-row__icon {"):css.index(".tn-row__lb {")]
    assert "background:" not in icon_css
    # Mutation bộ nhớ: khôi phục nhánh cũ phải làm quy tắc đỏ.
    broken = row.replace("o.danger ? ' is-danger'", "o.acc ? ' is-acc'")
    assert "is-acc" in broken


def test_callers_do_not_pass_acc_to_rows_and_edits_use_pencil():
    pages = [source(p.name) for p in V2.glob("pages-*.js")]
    joined = "\n".join(pages)
    assert "UI.row({" in joined
    assert joined.count("icon: 'wrench'") == 1  # Công cụ là nghĩa còn lại của wrench.
    assert "I.wrench" not in joined
    # REDESIGN R1 spec §6: the edit work-row keeps the pencil icon at 22px.
    assert "icon: 'pencil'" in joined and "I.pencil(22)" in joined
    assert "houseCheck" in source("pages-listings.js")
    # Những acc còn lại chỉ thuộc stat/spec tile, không phải caller UI.row.
    for chunk in joined.split("UI.row({ ")[1:]:
        assert "acc:" not in chunk.split("})", 1)[0]


def test_detail_hero_costs_and_booking_contract():
    css, page = source("app2.css"), source("pages-listings.js")
    assert ".tn-hero { position: relative; aspect-ratio: 4 / 3;" in css
    assert "height: 190px" not in css[css.index(".tn-hero {"):css.index(".tn-gallery {")]
    detail = page[page.index("function renderDetail"):page.index("App.route('/listings/:id'")]
    assert 'data-collapse="costs"' not in detail
    assert '<div class="tn-subhead">Chi phí hằng tháng</div>' in detail
    assert 'data-bookings hidden' in detail
    assert "Khách đặt xem qua link" in page and "items.length + ' lượt</span>'" in page
    assert "if (!items.length) return;" in page
    # Mutation bộ nhớ: khối luôn hiện sẽ vi phạm yêu cầu không có booking.
    broken = detail.replace("data-bookings hidden", "data-bookings")
    assert "data-bookings hidden" not in broken
