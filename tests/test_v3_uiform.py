"""UIFORM-24-11 acceptance (spec docs/design/v3-uiform-spec-2026-11-24.md), written BEFORE the code.

Source: Khanh's iPhone screenshot of "Sửa căn" on staging (main ee901628). Measured defects:
 1. district quick-pick row: hint squeezed to 33px wide / 11 lines, 4 chips overflow past 390px, chips look like plain text;
 2. is-missing row shifts its control 3px left (border-left) and tints the whole field;
 3. (not a bug) "Đã gồm" appears in two different fields (electricity unit, water unit) - not tested;
 4. disabled bottom button contrast 2.0 (light) / 2.53 (dark).

Same stack as tests/test_v3_qa1.py / qa2.py (real server.py on a temp DB, Chromium 390x844). Run:
    python -m pytest tests/test_v3_uiform.py -q
The coder does not edit, rename, skip or xfail anything in this file.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import pytest

from test_v3_qa1 import BROKER, close, open_page, world  # noqa: F401  (world = shared fixture module)

PALETTES = ["cl", "clm", "clo", "clb"]

JS_UTIL = """
() => {
  const rgba = (css) => { const c = document.createElement('canvas').getContext('2d'); c.clearRect(0,0,1,1);
    c.fillStyle = '#000'; c.fillStyle = css; c.fillRect(0,0,1,1); const d = c.getImageData(0,0,1,1).data; return [d[0],d[1],d[2],d[3]/255]; };
  const bgOf = (el) => { let e = el; while (e) { const a = rgba(getComputedStyle(e).backgroundColor); if (a[3] > 0.99) return a; e = e.parentElement; } return [255,255,255,1]; };
  window.__rgba = rgba; window.__bgOf = bgOf; return true;
}
"""


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _lum(rgb):
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _mix(fg, bg, alpha):
    return [fg[i] * alpha + bg[i] * (1 - alpha) for i in range(3)]


@pytest.fixture(scope="module")
def lid_nodistrict(world):
    """A listing the server flags as missing district + price: the screenshot's state (district chips + is-missing rows)."""
    import db
    lid, _ = db.create_listing(BROKER, raw_text="2PN Sơn Trà 12tr", status="submitted",
                               parsed={"bedrooms": 2, "property_type": "apartment"}, lenient=True,
                               missing_fields=["district", "price_vnd"])
    return lid


def _edit(world, lid, scheme="light", palette=None):
    page = open_page(world, "/listings/%s/edit" % lid, scheme=scheme, palette=palette, wait='[data-row="district"]', settle=900)
    page.evaluate(JS_UTIL)
    return page


def _hint_el(page):
    return page.evaluate_handle("""() => { const ps = [...document.querySelectorAll('p,div,span')]
        .filter(e => e.children.length === 0 && /Chưa xác định được quận|có tin ở các quận/.test(e.textContent)); return ps[0] || null; }""").as_element()


# ----------------------------------------------------------------------------- 1. district quick-pick row
def test_district_hint_is_not_squeezed(world, lid_nodistrict):
    page = _edit(world, lid_nodistrict)
    try:
        el = _hint_el(page)
        assert el, "không thấy câu gợi ý quận (Chưa rõ quận… / Đường này có tin…)"
        box = el.bounding_box()
        assert box["width"] >= 200, "câu gợi ý bị ép chỉ %dpx rộng (cần >= 200)" % box["width"]
        assert box["height"] <= 60, "câu gợi ý cao %dpx: bị ép nhiều dòng" % box["height"]
    finally:
        close(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_district_chips_fit_inside_390px_and_wrap(world, lid_nodistrict, scheme):
    page = _edit(world, lid_nodistrict, scheme=scheme)
    try:
        chips = page.query_selector_all("[data-district-pick]")
        assert len(chips) >= 4, "phải có các chip quận (data-district-pick), có %d" % len(chips)
        bad = []
        for c in chips:
            b = c.bounding_box()
            if b["x"] < 0 or b["x"] + b["width"] > 390 - 8:
                bad.append((c.inner_text(), round(b["x"]), round(b["x"] + b["width"])))
        assert not bad, "chip tràn khỏi khung 390px (nên xuống dòng): %s" % bad
        over = page.evaluate("""() => { const c = document.querySelector('[data-district-pick]'); let e = c.parentElement, out = [];
            while (e && e !== document.body) { const ox = getComputedStyle(e).overflowX;
              if ((ox === 'auto' || ox === 'scroll') && e.scrollWidth > e.clientWidth + 1) out.push([e.className, e.scrollWidth, e.clientWidth]);
              e = e.parentElement; } return out; }""")
        assert not over, "hàng chip quận còn cuộn ngang: %s" % over
        rows = {round(c.bounding_box()["y"]) for c in chips}
        assert len(rows) >= 2, "7 chip phải xuống ít nhất 2 hàng ở 390px (đang 1 hàng)"
    finally:
        close(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_district_chips_look_like_chips(world, lid_nodistrict, scheme):
    """Chip phải tách khỏi nền: nền khác nền cha hoặc có viền; bo tròn; cao >= 32."""
    page = _edit(world, lid_nodistrict, scheme=scheme)
    try:
        r = page.evaluate("""() => { const c = document.querySelector('[data-district-pick]'); const cs = getComputedStyle(c);
            const own = window.__rgba(cs.backgroundColor), par = window.__bgOf(c.parentElement);
            return {own, par, border: parseFloat(cs.borderTopWidth) || 0, radius: parseFloat(cs.borderTopLeftRadius), h: c.getBoundingClientRect().height}; }""")
        differs = sum(abs(r["own"][i] - r["par"][i]) for i in range(3)) >= 12 and r["own"][3] > 0.5
        assert differs or r["border"] >= 1, "chip quận trông như chữ trơn (nền %s, nền cha %s, viền %s)" % (r["own"], r["par"], r["border"])
        assert r["radius"] >= 12 and r["h"] >= 32, "chip phải bo tròn, cao >= 32: %s" % r
    finally:
        close(page)


# ----------------------------------------------------------------------------- 2. is-missing row does not shift the control
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_missing_row_control_aligned_with_normal_rows(world, lid_nodistrict, scheme):
    page = _edit(world, lid_nodistrict, scheme=scheme)
    try:
        r = page.evaluate("""() => {
          const ctl = (row) => row && row.querySelector('select,input,.tn-fr__ctl,[role=combobox]');
          const miss = [...document.querySelectorAll('.tn-fr.is-missing')], ok = [...document.querySelectorAll('.tn-fr[data-row]:not(.is-missing)')]
            .filter(r => { const c = ctl(r); return c && c.tagName === 'SELECT'; });
          const m = miss.map(r => ctl(r)).filter(c => c && c.tagName === 'SELECT')[0], n = ok.map(r => ctl(r))[0];
          const rect = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.left * 10) / 10, Math.round(b.width * 10) / 10]; };
          const row = miss[0], cs = row && getComputedStyle(row);
          return { nMiss: miss.length, m: m && rect(m), n: n && rect(n), pl: cs && parseFloat(cs.paddingLeft), bl: cs && parseFloat(cs.borderLeftWidth) }; }""")
        assert r["nMiss"] >= 1 and r["m"] and r["n"], "cần ít nhất một hàng thiếu có ô chọn và một hàng thường có ô chọn: %s" % r
        assert r["m"] == r["n"], "ô chọn ở hàng thiếu lệch so với hàng thường (left,width): %s vs %s" % (r["m"], r["n"])
        assert r["pl"] == 0 and r["bl"] == 0, "hàng thiếu không được thêm padding/viền trái (padding %s, viền %s)" % (r["pl"], r["bl"])
    finally:
        close(page)


def test_missing_tag_still_shown(world, lid_nodistrict):
    """GUARD: sửa kiểu dáng không được làm mất chữ 'Còn thiếu' trên hàng thiếu."""
    page = _edit(world, lid_nodistrict)
    try:
        assert page.query_selector(".tn-fr.is-missing .tn-fr__miss"), "mất nhãn 'Còn thiếu'"
        assert "Còn thiếu" in page.inner_text('[data-row="district"]')
    finally:
        close(page)


# ----------------------------------------------------------------------------- 4. disabled bottom button readable
@pytest.mark.parametrize("palette", PALETTES)
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_disabled_main_button_contrast(world, palette, scheme):
    """Nút đáy bị khoá (Thêm căn khi chưa nhập gì) phải đọc được: tương phản chữ/nền >= 4.5, ở 4 bộ màu x sáng/tối."""
    page = open_page(world, "/listings/new", scheme=scheme, palette=palette, wait=".actionbar__btn--main", settle=700)
    try:
        page.evaluate(JS_UTIL)
        r = page.evaluate("""() => { const b = document.querySelector('.actionbar__btn--main'); const cs = getComputedStyle(b);
            return { disabled: b.disabled, bg: window.__rgba(cs.backgroundColor), fg: window.__rgba(cs.color), op: parseFloat(cs.opacity),
                     page: window.__bgOf(document.querySelector('.actionbar') || document.body) }; }""")
        assert r["disabled"], "nút đáy Thêm căn phải đang khoá khi form trống (điều kiện test): %s" % r
        bg = _mix(r["bg"][:3], r["page"][:3], r["bg"][3]) if r["bg"][3] < 1 else r["bg"][:3]
        fg = _mix(r["fg"][:3], bg, r["fg"][3])
        bg, fg = _mix(bg, r["page"][:3], r["op"]), _mix(fg, r["page"][:3], r["op"])
        ratio = contrast(fg, bg)
        assert ratio >= 4.5, "nút khoá %s/%s tương phản %.2f < 4.5 (nền %s, chữ %s)" % (palette, scheme, ratio, bg, fg)
    finally:
        close(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_disabled_button_still_distinct_from_enabled(world, lid_nodistrict, scheme):
    """GUARD: sửa nút khoá không được làm nút bật trông giống nút khoá: nền hai trạng thái khác nhau rõ."""
    page = open_page(world, "/listings/new", scheme=scheme, wait=".actionbar__btn--main", settle=700)
    try:
        page.evaluate(JS_UTIL)
        d = page.evaluate("""() => { const b = document.querySelector('.actionbar__btn--main'); b.disabled = true;
            const off = window.__rgba(getComputedStyle(b).backgroundColor); b.disabled = false;
            const on = window.__rgba(getComputedStyle(b).backgroundColor); return {off, on}; }""")
        diff = sum(abs(d["off"][i] - d["on"][i]) for i in range(3))
        assert diff >= 60, "nút khoá và nút bật gần giống nhau (khác %d): %s" % (diff, d)
    finally:
        close(page)


# ----------------------------------------------------------------------------- 5. group gap on Quản lý căn (Khanh, iOS tối, 24/11)
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_listings_tool_rows_have_standard_gap_above_list(world, scheme):
    """Nhóm dòng 'Căn đã gửi' + 'Bài đăng sẵn' dính sát danh sách căn bên dưới (gốc: bọc trong <div data-lnav> nên luật
    khoảng cách giữa các khối liền kề không áp). Khoảng hở tới khối kế tiếp >= khoảng cách nhóm chuẩn (--s-3 = 12px)."""
    page = open_page(world, "/listings", scheme=scheme, wait="[data-lnav]", settle=900)
    try:
        r = page.evaluate("""() => { const n = document.querySelector('[data-lnav]'); const g = n.getBoundingClientRect();
            let nx = n.nextElementSibling; while (nx && nx.getBoundingClientRect().height === 0) nx = nx.nextElementSibling;
            const std = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--s-3')) || 12;
            return { gap: nx ? Math.round((nx.getBoundingClientRect().top - g.bottom) * 10) / 10 : null, std, next: nx && nx.className }; }""")
        assert r["next"] is not None, "không thấy khối nào dưới nhóm dòng công cụ (cần danh sách căn để đo)"
        assert r["gap"] >= r["std"], "khoảng hở nhóm công cụ → danh sách căn = %spx < chuẩn %spx (khối kế: %s)" % (r["gap"], r["std"], r["next"])
    finally:
        close(page)


def test_template_new_cards_have_standard_gap(world):
    """/tools/templates/new: thẻ 'Tên mẫu/Nội dung' dính thẻ 'Chèn chỗ cần điền' (hở đo 0px, rà soát 24/11). Hở >= --s-3."""
    page = open_page(world, "/tools/templates/new", wait=".v3-ins", settle=900)
    try:
        r = page.evaluate("""() => { const b = document.querySelector('.v3-ins'); const prev = b.previousElementSibling;
            const std = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--s-3')) || 12;
            return { gap: prev ? Math.round((b.getBoundingClientRect().top - prev.getBoundingClientRect().bottom) * 10) / 10 : null, std, prev: prev && prev.className }; }""")
        assert r["gap"] is not None, "không thấy khối trước thẻ .v3-ins"
        assert r["gap"] >= r["std"], "hở giữa thẻ trước (%s) và thẻ 'Chèn chỗ cần điền' = %spx < %spx" % (r["prev"], r["gap"], r["std"])
    finally:
        close(page)
