"""RANUT 08/12 (Khanh duyệt) — kiểu danh sách Lưới (luoi) và Ảnh lớn (anh): chấm trạng thái sát góc ảnh (3–4px), không
chữ, Khanh không hiểu nghĩa. Ở luoi/anh bỏ chấm, thay bằng nhãn chữ (nhãn trạng thái sẵn có của căn, rowState().label)
cách góc trái trên 8px, màu theo cặp «chữ trạng thái / nhãn nhạt» đã đo ở contrast.py. Kiểu chat/dense giữ chấm.
Không đè ô chọn góc phải trên (Chọn để gửi). Ảnh 390px: side-session-notes/.../statuslabel-08-12/{truoc,sau}.

Run: python -m pytest tests/test_statuslabel_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)
from test_select_send_wide_08_12 import sendable  # noqa: F401

pytestmark = pytest.mark.timeout(120)

PROBE = """(sel) => {
  const r = document.querySelector(sel); r.scrollIntoView({block: 'center'});
  const ph = r.querySelector('.v3-lr__ph, .v3-prow__img'), dot = ph.querySelector('.v3-dot'), tag = ph.querySelector('.v3-phtag');
  const ck = r.querySelector('.v3-ck');
  const p = ph.getBoundingClientRect(), t = tag && tag.getBoundingClientRect(), c = ck && ck.getBoundingClientRect();
  const color = (v) => { const i = document.createElement('i'); i.style.color = v; document.body.appendChild(i);
                         const x = getComputedStyle(i).color; i.remove(); return x; };
  const ts = tag && getComputedStyle(tag), shown = !!ts && ts.display !== 'none';
  const top = shown && document.elementFromPoint(t.left + t.width / 2, t.top + t.height / 2);
  return {dotShown: getComputedStyle(dot).display !== 'none', tagShown: shown, text: tag ? tag.textContent : '',
          left: shown ? Math.round(t.left - p.left) : null, top: shown ? Math.round(t.top - p.top) : null,
          onTop: !!top && (top === tag || tag.contains(top)),
          hitsCheck: !!(shown && c) && !(t.right <= c.left || t.left >= c.right || t.bottom <= c.top || t.top >= c.bottom),
          fg: shown ? ts.color : null, bg: shown ? ts.backgroundColor : null, kind: tag ? tag.className : '',
          open: color('var(--b-open)'), openBg: color('var(--st-open-soft)'), soon: color('var(--b-soon)'),
          rented: color('var(--b-rented)'), attn: color('var(--b-urgent)')};
}"""
FG = {"open": "open", "soon": "soon", "rented": "rented", "attn": "attn"}


def _set(page, mode, scheme):
    page.evaluate("([m, s]) => { const h = document.documentElement; h.setAttribute('data-list', m); h.setAttribute('data-scheme', s); }",
                  [mode, scheme])


def _check_tag(info):
    assert info["tagShown"] and not info["dotShown"], info
    assert info["text"].strip(), info
    assert info["left"] == 8 and info["top"] == 8, info
    assert info["onTop"], ("label hidden under the photo", info)
    kind = info["kind"].split("v3-phtag--")[-1]
    assert info["fg"] == info[FG[kind]], info


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("mode", ["luoi", "anh"])
def test_grid_rows_show_a_text_label_not_a_dot(browser, world, sendable, mode, scheme):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    try:
        _set(page, mode, scheme)
        page.wait_for_timeout(200)
        info = page.evaluate(PROBE, '#listings-list .v3-lr[data-id="%s"]' % sendable[0])
        _check_tag(info)
        assert info["kind"].endswith("--open") and info["bg"] == info["openBg"], info
        assert not errs, errs
    finally:
        page.context.close()


@pytest.mark.parametrize("mode", ["luoi", "anh"])
def test_label_does_not_cover_the_pick_box(browser, world, sendable, mode):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    try:
        _set(page, mode, "light")
        page.click("[data-select-start]")
        page.wait_for_selector(".v3-selhead")
        page.locator('[data-pick="%s"]' % sendable[0]).click()
        info = page.evaluate(PROBE, '[data-pick="%s"]' % sendable[0])
        _check_tag(info)
        assert not info["hitsCheck"], info
    finally:
        page.context.close()


@pytest.mark.parametrize("mode", ["chat", "dense"])
def test_chat_and_dense_keep_the_dot(browser, world, sendable, mode):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    try:
        _set(page, mode, "light")
        info = page.evaluate(PROBE, '#listings-list .v3-lr[data-id="%s"]' % sendable[0])
        assert info["dotShown"] and not info["tagShown"], info
    finally:
        page.context.close()


def test_settings_preview_follows_grid_style(browser, world, sendable):  # noqa: F811
    page, errs = _open(browser, world, "/settings", 390)
    try:
        page.wait_for_selector(".v3-prow", timeout=10000)
        _set(page, "luoi", "light")
        _check_tag(page.evaluate(PROBE, ".v3-prow"))
        _set(page, "chat", "light")
        info = page.evaluate(PROBE, ".v3-prow")
        assert info["dotShown"] and not info["tagShown"], info
    finally:
        page.context.close()


LINE3 = r"""(sel) => { const l3 = document.querySelector(sel + ' .v3-lr__l3'); return l3.innerText.replace(/\s+/g, ' ').trim(); }"""


@pytest.mark.parametrize("mode,shows_status", [("luoi", False), ("anh", False), ("chat", True), ("dense", True)])
def test_line_under_title_drops_status_only_in_grid_styles(browser, world, sendable, mode, shows_status):  # noqa: F811
    """Khanh 08/12: luoi/anh «Trống ngay · Sơn Trà» -> «Sơn Trà» (nhãn trên ảnh đã nói trạng thái); chat/dense giữ."""
    page, errs = _open(browser, world, "/listings", 390)
    try:
        _set(page, mode, "light")
        sel = '#listings-list .v3-lr[data-id="%s"]' % sendable[0]
        label = page.evaluate("(s) => document.querySelector(s + ' .v3-phtag').textContent", sel)
        text = page.evaluate(LINE3, sel)
        assert label and (label in text) == shows_status, (mode, label, text)
        if not shows_status:
            assert "Sơn Trà" in text and "·" not in text, text
    finally:
        page.context.close()
