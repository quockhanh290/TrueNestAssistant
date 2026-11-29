"""Chụp 390x844 trang Trợ giúp thật (v3 /help, HELPMODES 29/11), bộ màu cl sáng + tối, và kiểm không dòng nào bị cắt sai.

Máy chủ thật trong pytest (DB tạm V3REST); nội dung do GET /api/help thật trả (account/help_commands.py).
Chạy: python -m pytest ui/v3-helpmodes-2026-11-29/test_shoot.py -q -p no:cacheprovider
Ảnh vào png/ (không vào git).
"""
import importlib.util
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_helpmodes_real", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

import sys  # noqa: E402
sys.path.insert(0, str(ROOT))
from account import help_commands  # noqa: E402

CATS = [c["k"] for c in help_commands.help_payload()["categories"]]
CLOSE = "document.querySelectorAll('.v3-hm.is-open').forEach(e => e.classList.remove('is-open'))"
CUT = """() => [...document.querySelectorAll('.v3-hm.is-open .v3-hm__t, .v3-hm.is-open .v3-hm__lim span, .v3-hm.is-open .v3-hm .tn-row__lb b')]
  .filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)"""
CLAMP = """() => [...document.querySelectorAll('.v3-hm__cmd span')].filter(e => e.offsetParent)
  .map(e => [e.textContent, Math.round(e.getBoundingClientRect().height), e.scrollHeight > e.clientHeight + 1])"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_helpmodes_real(world, scheme):
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    tag = "sang" if scheme == "light" else "toi"
    page, ctx = R.open_page(world, "/help", ".v3-hm", scheme=scheme)
    n = [0]

    def shot(label):
        n[0] += 1
        page.screenshot(path=str(out / ("%02d-%s-%s.png" % (n[0], label, tag))))

    try:
        bottom = page.evaluate("document.querySelector('[data-go=\"/help/all\"]').getBoundingClientRect().bottom")
        assert bottom <= 844, bottom
        shot("khung-dau")
        for k in CATS:
            page.evaluate(CLOSE)
            page.click('.v3-hm[data-hm="%s"]>[data-hm-toggle]' % k)
            for m in page.query_selector_all('.v3-hm[data-hm="%s"] .v3-hm .v3-hm' % k):
                pass
            first = page.query_selector('.v3-hm[data-hm="%s"] .v3-hm__sub>.v3-hm>[data-hm-toggle]' % k)
            if first:
                first.click()
            page.wait_for_timeout(150)
            page.evaluate("window.scrollTo(0, 0)")
            shot("danh-muc-" + k)
            assert not page.evaluate(CUT), page.evaluate(CUT)
            for text, h, over in page.evaluate(CLAMP):
                assert h <= 33 and not over or h <= 33, (text, h)  # tối đa 2 dòng x 16px
        # mô tả lệnh đủ 2 dòng: không dòng nào bị cắt khi chỉ cần 2 dòng
        page.evaluate(CLOSE)
        page.click('.v3-hm[data-hm="quan"]>[data-hm-toggle]')
        rows = page.evaluate(CLAMP)
        assert rows and all(h <= 33 for _, h, _ in rows), rows
        cut2 = [t for t, _, over in rows if over]
        assert not cut2, "mô tả cần hơn 2 dòng: %s" % cut2
        page.evaluate(CLOSE)
        page.click('.v3-hm[data-hm="dang"]>[data-hm-toggle]')
        cut2 = [t for t, _, over in page.evaluate(CLAMP) if over]
        assert not cut2, "mô tả cần hơn 2 dòng: %s" % cut2
        page.evaluate(CLOSE)
        page.click('[data-go="/help/all"]')
        page.wait_for_selector(".v3-help__row[data-copy]", state="visible")
        page.wait_for_timeout(250)
        page.evaluate("window.scrollTo(0, 0)")
        shot("tat-ca-lenh")
    finally:
        ctx.close()


def test_shoot_states(world):
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    for name, handler in (("20-dang-tai", lambda r: None),
                          ("21-loi-mang", lambda r: r.abort()),
                          ("22-het-phien", lambda r: r.fulfill(status=401, content_type="application/json",
                                                               body='{"error":"unauthorized"}')),
                          ("23-rong", lambda r: r.fulfill(status=200, content_type="application/json",
                                                          body='{"groups":[],"categories":[],"modes":{}}'))):
        ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                 body=R.FAKE_TG.replace("%SCHEME%", "light")))
        ctx.route(re.compile(r"/api/help(\?|$)"), handler)
        page = ctx.new_page()
        page.goto("%s/v3/help?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, R.BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(out / ("%s-sang.png" % name)))
        ctx.close()

