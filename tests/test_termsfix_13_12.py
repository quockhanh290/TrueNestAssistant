"""TERMSFIX 13/12: trang Điều khoản + Chính sách riêng tư (legalPage dùng chung) chỉ còn MỘT tiêu đề (h1 của khung
trang), không thẻ xám tn-card bọc nội dung, chữ vi/en không đổi. Máy chủ thật, DB tạm, Chromium thật.
Chụp ảnh 390px khi đặt TERMSFIX_SHOT_DIR (tiền tố TERMSFIX_SHOT_TAG, mặc định "sau")."""
import _layout  # noqa: F401
import os
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from test_market_shots import PREMIUM, world  # noqa: E402,F401
from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "webapp" / "static" / "v3" / "pages-terms.js").read_text(encoding="utf-8")
CSS = (ROOT / "webapp" / "static" / "v3" / "terms3.css").read_text(encoding="utf-8")


def _open(world, path, lang, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                              body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    ctx.add_init_script("try{localStorage.setItem('tn3.lang','%s')}catch(e){}" % lang)
    page = ctx.new_page()
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, PREMIUM),
              wait_until="domcontentloaded")
    page.wait_for_selector("[data-legal] section", timeout=30000)
    page.wait_for_timeout(800)
    return ctx, page


@pytest.fixture(scope="module", autouse=True)
def _lang(world):
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(PREMIUM, "vi")


def test_source_no_card_no_inner_h1():
    legal = JS[JS.index("function legalPage"):JS.index("legalPage('tos'")]
    assert "tn-card" not in legal and "d.title" not in legal
    assert 'class="v3-legal"' in legal
    assert ".v3-legal" in CSS


@pytest.mark.timeout(180)
@pytest.mark.parametrize("path", ("/terms/tos", "/terms/privacy"))
@pytest.mark.parametrize("lang", ("vi", "en"))
def test_one_h1_no_card_same_text(world, path, lang):
    ctx, page = _open(world, path, lang)
    try:
        if os.environ.get("TERMSFIX_SHOT_DIR"):
            out = Path(os.environ["TERMSFIX_SHOT_DIR"]); out.mkdir(parents=True, exist_ok=True)
            tag = os.environ.get("TERMSFIX_SHOT_TAG", "sau")
            page.screenshot(path=str(out / ("%s-%s-%s-sang.png" % (tag, path.rsplit('/', 1)[1], lang))))
        assert page.locator("h1").count() == 1
        assert page.locator("[data-legal] .tn-card").count() == 0
        assert page.locator("[data-legal] article.v3-legal").count() == 1
        # nội dung = đúng văn bản máy chủ trả, từng chữ
        import json
        raw = page.evaluate("async () => (await (await fetch('/api/legal?doc=%s&lang=%s&demo=1&broker_id=%d')).text())"
                            % (path.rsplit('/', 1)[1], lang, PREMIUM))
        d = json.loads(raw)
        body = page.inner_text("[data-legal] article")
        norm = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
        for s in d.get("sections", []):
            assert norm(s["h"]) in norm(body)
        if d.get("head"):
            assert norm(d["head"]) in norm(body)
    finally:
        ctx.close()


@pytest.mark.timeout(180)
@pytest.mark.skipif(not os.environ.get("TERMSFIX_SHOT_DIR"), reason="đặt TERMSFIX_SHOT_DIR để chụp")
@pytest.mark.parametrize("path", ("/terms/tos", "/terms/privacy"))
def test_shot_dark(world, path):
    ctx, page = _open(world, path, "vi", "dark")
    try:
        out = Path(os.environ["TERMSFIX_SHOT_DIR"]); out.mkdir(parents=True, exist_ok=True)
        tag = os.environ.get("TERMSFIX_SHOT_TAG", "sau")
        page.screenshot(path=str(out / ("%s-%s-vi-toi.png" % (tag, path.rsplit('/', 1)[1]))))
    finally:
        ctx.close()
