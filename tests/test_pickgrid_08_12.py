"""RANUT 08/12 — Quản lý căn › Chọn để gửi ở kiểu danh sách lưới (luoi) và thẻ ảnh (anh).

Khanh trên iPhone thật: không thấy ô chọn, chạm vào không biết căn nào đã chọn. Đo 08/12 (ảnh pickgrid-08-12/truoc):
tại tâm ô chọn phần tử trên cùng là khung ảnh .v3-lr__ph0 — ô chọn position:absolute nhưng z-index auto, ảnh vẽ sau
che mất; thẻ đã chọn chỉ đổi nền rất nhạt. Ô chọn phải luôn thấy (trên ảnh, không đè chấm trạng thái góc trái) và
thẻ đã chọn nhận ra ngay (viền primary vẽ trên ảnh), sáng và tối.

Run: python -m pytest tests/test_pickgrid_08_12.py -q --timeout=120 -p no:cacheprovider
Ảnh 390px: đặt PICKGRID_SHOTS=<thư mục> để lưu.
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import os

import pytest

from test_wide_shell_07_12 import _open, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)
from test_select_send_wide_08_12 import sendable  # noqa: F401

pytestmark = pytest.mark.timeout(120)
SHOTS = os.environ.get("PICKGRID_SHOTS")

PROBE = """(id) => {
  const r = document.querySelector('[data-pick="' + id + '"]'), c = r.querySelector('.v3-ck');
  r.scrollIntoView({block: 'center'});
  const b = c.getBoundingClientRect(), top = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
  const dot = r.querySelector('.v3-lr__ph .v3-dot'), d = dot && dot.getBoundingClientRect();
  const probe = document.createElement('i'); probe.style.color = 'var(--b-primary)'; document.body.appendChild(probe);
  const primary = getComputedStyle(probe).color; probe.remove();
  const rs = getComputedStyle(r, '::after');
  return {onTop: !!top && (top === c || c.contains(top)), w: b.width, h: b.height,
          overlapsDot: !!d && !(b.right <= d.left || b.left >= d.right || b.bottom <= d.top || b.top >= d.bottom),
          ring: rs.content !== 'none' && rs.borderTopStyle === 'solid' ? rs.borderTopWidth : '0px', ringColor: rs.borderTopColor,
          ringZ: rs.zIndex, primary: primary};
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("mode", ["luoi", "anh"])
def test_pick_box_is_visible_and_picked_card_stands_out(browser, world, sendable, mode, scheme):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    try:
        page.evaluate("([m, s]) => { const h = document.documentElement; h.setAttribute('data-list', m); h.setAttribute('data-scheme', s); }",
                      [mode, scheme])
        page.click("[data-select-start]")
        page.wait_for_selector(".v3-selhead")
        page.wait_for_timeout(300)
        rid = sendable[0]
        before = page.evaluate(PROBE, rid)
        assert before["onTop"], ("pick box hidden under the photo", before)
        assert before["w"] >= 20 and not before["overlapsDot"], before
        assert before["ring"] == "0px", before
        if SHOTS:
            page.screenshot(path=os.path.join(SHOTS, "%s-%s-chua-chon.png" % (mode, scheme)))
        page.locator('[data-pick="%s"]' % rid).click()
        page.wait_for_timeout(200)
        after = page.evaluate(PROBE, rid)
        assert after["onTop"], after
        assert after["ring"] == "2px" and after["ringColor"] == after["primary"] and after["ringZ"] == "3", after
        if SHOTS:
            page.screenshot(path=os.path.join(SHOTS, "%s-%s-da-chon.png" % (mode, scheme)))
        assert not errs, errs
    finally:
        page.context.close()


def test_chat_list_pick_box_unchanged(browser, world, sendable):  # noqa: F811
    page, errs = _open(browser, world, "/listings", 390)
    try:
        page.evaluate("() => document.documentElement.setAttribute('data-list', 'chat')")
        page.click("[data-select-start]")
        page.wait_for_selector(".v3-selhead")
        info = page.evaluate(PROBE, sendable[0])
        assert info["onTop"] and info["ring"] == "0px", info
    finally:
        page.context.close()
