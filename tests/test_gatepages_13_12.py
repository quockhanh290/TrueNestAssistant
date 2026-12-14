"""GATEPAGES 13/12: /groupgate va /accountblocked chi con MOT h1 (tieu de co nghia, khong 'TrueNest'), khong the xam tn-card,
noi dung full-width, chu vi/en khong doi, nut con. Chromium 390x844, API gia. Anh: GATEPAGES_SHOT_DIR (+ GATEPAGES_SHOT_TAG, mac dinh 'sau').
Chay voi WEBAPP_MIN=0."""
import _layout  # noqa: F401
import json
import os
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from test_banned_screen_06_12 import BLOCKED, BROKER, world  # noqa: E402,F401
from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "webapp" / "static" / "v3" / "pages-terms.js").read_text(encoding="utf-8")
GATE = {"error": "group_required", "title_vi": "Cần vào nhóm thử nghiệm", "title_en": "Join the test group first",
        "error_vi": "Anh/chị chưa ở trong nhóm thử nghiệm TrueNest.", "error_en": "You are not in the TrueNest test group yet.",
        "button_vi": "Vào nhóm thử nghiệm", "button_en": "Join the test group", "invite_link": "https://t.me/+abc"}


def _open(world, kind, lang, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.add_init_script("try{localStorage.setItem('tn3.lang','%s')}catch(e){}" % lang)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                              body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))

    def api(route):
        path = route.request.url.split("?", 1)[0]
        if kind == "groupgate":
            return route.fulfill(status=403, content_type="application/json", body=json.dumps(GATE, ensure_ascii=False))
        if path.endswith("/api/profile"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps({"name": "Kevin", "address": ""}))
        return route.fulfill(status=403, content_type="application/json", body=json.dumps(BLOCKED, ensure_ascii=False))

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    page.goto("%s/v3/%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, kind, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_selector("[data-groupgate] p, [data-accountblocked] p", timeout=15000)
    page.wait_for_timeout(600)
    return ctx, page


def test_source_no_card():
    for key in ("data-groupgate", "data-accountblocked"):
        i = JS.index("'<div class=\"tn-page v3-page\"><div %s>" % key)
        j = JS.index("});", i + 600)
        assert "U3.page('TrueNest'" not in JS[i - 10:i + 60]
    seg = JS[JS.index("App.route('/groupgate'"):]
    assert "tn-card v3-card v3-cg__card" not in seg


@pytest.mark.timeout(120)
@pytest.mark.parametrize("kind", ("groupgate", "accountblocked"))
@pytest.mark.parametrize("lang", ("vi", "en"))
@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_one_h1_no_card(world, kind, lang, scheme):
    ctx, page = _open(world, kind, lang, scheme)
    try:
        if os.environ.get("GATEPAGES_SHOT_DIR"):
            out = Path(os.environ["GATEPAGES_SHOT_DIR"]); out.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out / ("%s-%s-%s-%s.png" % (os.environ.get("GATEPAGES_SHOT_TAG", "sau"), kind, lang, scheme))))
        assert page.locator("h1").count() == 1
        if kind == "groupgate":
            assert page.locator(".actionbar__btn", has_text=GATE["button_" + lang]).count() == 1
        h1 = page.inner_text("h1").strip()
        assert h1 and h1 != "TrueNest"
        assert page.locator("[data-%s] .tn-card" % kind).count() == 0
        assert page.locator(".v3-gate .tn-card, .v3-gate.tn-card").count() == 0
        text = re.sub(r"\s+", " ", page.inner_text(".v3-gate")).strip()
        if kind == "groupgate":
            assert h1 == GATE["title_" + lang] and GATE["error_" + lang] in text
        else:
            if lang == "vi":
                assert h1 == "Tài khoản của bạn đang bị tạm khoá."
                assert "Nếu bạn cho rằng đây là nhầm lẫn, bấm Gửi yêu cầu hỗ trợ để TrueNest xem lại." in text
                assert page.locator(".v3-gate a.tn-btn", has_text="Gửi yêu cầu hỗ trợ").count() == 1
            else:
                assert page.locator(".v3-gate a.tn-btn").count() == 1
    finally:
        ctx.close()
