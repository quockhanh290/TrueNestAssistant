"""UI v3: thanh chon (segmented) va chip mo rong (details/summary) dung chung — test ghim."""
import glob
import os
import re

V3 = os.path.join(os.path.dirname(__file__), "..", "webapp", "static", "v3")


def _read(n):
    with open(os.path.join(V3, n), encoding="utf-8") as f:
        return f.read()


def _rule(css, selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def test_seg_tab_chon_la_nen_nut_khong_phai_surface():
    css = _read("v3.css")
    bar = _rule(css, ".v3-seg")
    sel = _rule(css, '.v3-seg button[aria-selected="true"]')
    assert "background:var(--b-surface-2)" in bar
    assert "background:var(--b-primary)" in sel and "color:var(--b-on-primary)" in sel
    assert "var(--b-surface)" not in sel and "var(--b-surface-2)" not in sel
    unsel = _rule(css, ".v3-seg button")
    assert "background:none" in unsel and "--b-primary" not in unsel


def test_quiet_cung_quy_uoc_voi_seg():
    sel = _rule(_read("v3.css"), '.v3-quiet button[aria-checked="true"]')
    assert "background:var(--b-primary)" in sel and "color:var(--b-on-primary)" in sel


def test_moi_details_v3_dung_lop_v3_disc_va_summary_het_kieu_mac_dinh():
    css = _read("v3.css")
    summ = _rule(css, "details.v3-disc>summary")
    assert "list-style:none" in summ
    assert "details.v3-disc>summary::-webkit-details-marker{display:none}" in css
    assert "details.v3-disc[open]>summary::after{transform:rotate" in css
    assert "padding:0 16px" in summ and "min-height:var(--tap)" in summ
    n = 0
    for p in glob.glob(os.path.join(V3, "pages-*.js")):
        for m in re.finditer(r"<details\s+class=\"([^\"]*)\"", _read(os.path.basename(p))):
            n += 1
            assert "v3-disc" in m.group(1).split(), (p, m.group(1))
    assert n >= 3


def test_khong_hex_trong_phan_moi():
    css = _read("v3.css")
    tail = css[css.index("/* Chip mo rong dung chung"):]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", tail)
