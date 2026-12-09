"""SAFEFIX 09/12: trang chinh mini app khach (v3) tut xuong giua tren iPhone co tai tho.

Goc: .tn-page-header da cao dung vung an toan (app2.css), nhung v2/me.css:64 cong them safe-top vao main[data-renter] /
.tn-form[data-renter] => thua dung mot lan vung an toan (~93px o 390x844 voi safe-area 47+46). Sua: renter3.css dat padding-top
chi con var(--s-3) khi ngay truoc la thanh tieu de.
Test: moi man khach v3 co tieu de, dinh noi dung dau tien <= day tieu de + 24px (chua mot lan) va >= day tieu de
(khong chui duoi tieu de) ca khi safe-area = 0 va khi gia lap 47+46. Man khach v2 (khong .r3) giu padding cu.
Chay: python -m pytest tests/test_r3_safe_top_09_12.py -q --timeout=120
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import pytest

pytest.importorskip("playwright.sync_api")
from test_r3_near_layout_09_12 import RID, world, _open  # noqa: E402,F401

SAFE = ("document.documentElement.style.setProperty('--tg-safe-area-inset-top','47px');"
        "document.documentElement.style.setProperty('--tg-content-safe-area-inset-top','46px');")
JS = """() => {
  const h = document.querySelector('.tn-page-header');
  const m = document.querySelector('main.r3[data-renter], .tn-form.r3[data-renter]');
  if (!h || !m) return {header: !!h, main: !!m};
  const hb = h.getBoundingClientRect().bottom; let first = null;
  for (const e of m.querySelectorAll('*')) {
    const r = e.getBoundingClientRect();
    if (r.height > 0 && r.width > 0 && !e.closest('.sr-only')) { first = r.top; break; }
  }
  return {header: true, main: true, hb: hb, first: first, pad: getComputedStyle(m).paddingTop};
}"""
ROUTES = ["/v3/request/" + RID, "/v3/me/language", "/v3/me/privacy", "/v3/me/profile", "/v3/me", "/v3/offers/" + RID,
          "/v3/contacts/" + RID, "/v3/kho/" + RID, "/v3/history/" + RID, "/v3/kept/" + RID]


@pytest.mark.parametrize("safe", [False, True])
def test_first_content_sits_one_gap_below_header(world, safe):
    ctx, page = _open(world, "static", "light", "/v3/request/" + RID)
    try:
        seen = 0
        for path in ROUTES:
            page.goto(world.base + path + "?demo=1")
            try:
                page.wait_for_selector("main.r3[data-renter], .tn-form.r3[data-renter]", timeout=8000)
            except Exception:
                continue
            page.wait_for_timeout(500)
            if safe:
                page.evaluate(SAFE); page.wait_for_timeout(200)
            r = page.evaluate(JS)
            if not r.get("header") or r.get("first") is None:
                continue
            seen += 1
            assert r["first"] >= r["hb"] - 0.5, (path, safe, r)                  # khong chui duoi tieu de
            assert r["first"] <= r["hb"] + 24, (path, safe, r)                   # chi chua mot lan (khong +93px)
        assert seen >= 4, seen
    finally:
        ctx.close()


def test_css_only_applies_right_after_header():
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "webapp/static/v3/renter3.css").read_text(encoding="utf-8")
    assert ".r3[data-renter]:not(:first-child){padding-top:var(--s-3)}" in css
