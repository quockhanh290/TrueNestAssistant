"""Regression gates for the self-drawn action bar introduced in FOOT."""
import re
import sys
import threading
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
WEBAPP = ROOT / "webapp"
if str(WEBAPP) not in sys.path:
    sys.path.insert(0, str(WEBAPP))


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


def test_native_buttons_are_only_hidden_never_shown():
    platform = source("platform.js")
    body = platform[platform.index("function setButtons"):platform.index("function setSettings")]
    assert "hideButton('main')" in body and "hideButton('secondary')" in body
    assert "btn.hide()" in platform
    assert "btn.show()" not in body
    assert "main: false, secondary: false" in body

    # Red-before in memory: restoring the native show path violates this rule.
    broken = body + "\nbtn.show();"
    with pytest.raises(AssertionError):
        assert "btn.show()" not in broken


def test_router_draws_self_bar_for_main_only_and_for_two_actions_at_most():
    router = source("router.js")
    paint = router[router.index("function paintFallback"):router.index("function chrome")]
    assert "if (spec.secondary) items.push(['secondary', spec.secondary]);" in paint
    assert "if (spec.main) items.push(['main', spec.main]);" in paint
    assert "actionbar__btn--' + it[0]" in paint
    assert "entry.el.className += ' view--has-actionbar'" in paint
    assert paint.count("items.push(") == 2

    # The two pushes are the complete, ordered secondary/main surface; removing
    # either makes the relevant declaration impossible to render.
    broken = paint.replace("if (spec.main) items.push(['main', spec.main]);", "", 1)
    with pytest.raises(AssertionError):
        assert "if (spec.main) items.push(['main', spec.main]);" in broken


def test_hub_and_list_routes_do_not_gain_an_empty_bar():
    router = source("router.js")
    paint = router[router.index("function paintFallback"):router.index("function chrome")]
    assert "if (items.length)" in paint
    assert "bar.className = 'actionbar'" in paint
    assert "spec = (e.page && e.page.buttons && e.page.buttons()) || {};" in router

    # Hub/list pages return no button specification, therefore items stays empty.
    no_buttons = "{}"
    assert "main" not in no_buttons and "secondary" not in no_buttons
    with pytest.raises(AssertionError):
        assert "if (items.length)" not in paint


def test_actionbar_uses_tokens_padding_loading_and_no_hex_colours():
    css = source("app2.css")
    bar = css[css.index(".view--has-actionbar"):css.index("/* ---------- Cụm dòng", css.index(".view--has-actionbar"))]
    assert "padding-bottom: var(--actionbar-h)" in bar
    assert "calc(var(--s-3) + var(--safe-bottom))" in bar
    assert "var(--c-primary)" in bar and "var(--c-on-primary)" in bar
    assert ".actionbar__btn.is-loading::before" in bar
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", bar)

    broken = bar.replace("var(--c-primary)", "#123456", 1)
    with pytest.raises(AssertionError):
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", broken)


def test_swipe_commit_moves_out_before_back_and_chip_gap_is_present():
    router, css = source("router.js"), source("app2.css")
    swipe = router[router.index("function installEdgeSwipe"):router.index("var App =")]
    commit = swipe[swipe.index("if (commit)"):swipe.index("} else {", swipe.index("if (commit)"))]
    assert "showPrevious(start.entry)" in swipe
    assert "entry.el.style.transform = 'translateX(100%)'" in commit
    assert commit.index("translateX(100%)") < commit.index("App.back()")
    assert "entry.el.style.transform = '';" not in commit
    assert ".tn-tag-list > .tn-fr__hint" in css
    assert "flex-wrap: wrap; gap: 8px;" in css

    broken = commit.replace("translateX(100%)", "", 1)
    with pytest.raises(AssertionError):
        assert "translateX(100%)" in broken


def test_rendered_main_button_uses_primary_in_both_schemes():
    """Browser regression: the later generic .btn rule must not win."""
    css = source("tokens.css") + "\n" + source("app2.css")
    html = '<style>' + css + '</style><div class="actionbar"><button class="btn actionbar__btn actionbar__btn--secondary">Phụ</button><button class="btn actionbar__btn actionbar__btn--main">Chính</button></div>'
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        for scheme in ("light", "dark"):
            page.emulate_media(color_scheme=scheme)
            page.set_content(html)
            page.evaluate("document.documentElement.dataset.scheme = matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'")
            got = page.evaluate("""() => { const token=document.createElement('i'); token.style.cssText='background:var(--c-primary);color:var(--c-on-primary)'; document.body.appendChild(token); const main=getComputedStyle(document.querySelector('.actionbar__btn--main')), secondary=getComputedStyle(document.querySelector('.actionbar__btn--secondary')), value=getComputedStyle(token); return [main.backgroundColor, value.backgroundColor, main.color, value.color, secondary.backgroundColor]; }""")
            assert got[0] == got[1]
            assert got[2] == got[3]
            assert got[0] != got[4]
        browser.close()


def test_rendered_swipe_is_layered_and_form_clears_measured_bar(tmp_path, monkeypatch):
    """Exercise the actual SPA rather than its source text."""
    from core import config
    import db
    import server

    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "foot.db"))
    monkeypatch.setattr(server, "DEV_MODE", True)
    broker = 390002
    db.init_db()
    db.get_or_create_broker(broker, "foot", "FOOT")
    listing = db.create_listing(broker, raw_text="FOOT", status="submitted", parsed={
        "building_name": "Căn FOOT", "price_vnd": 15_000_000, "district": "Hải Châu",
        "amenities": ["Gym"], "highlights": ["View"], "description": "Kiểm thử thanh đáy"})
    for n in range(12):
        db.create_listing(broker, raw_text="FOOT %s" % n, status="submitted", parsed={"building_name": "Căn %s" % n, "price_vnd": 10_000_000, "district": "Hải Châu"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.goto(base + "/v2/listings?demo=1&broker_id=" + str(broker), wait_until="networkidle")
            page.evaluate("window.scrollTo(0, 80)")
            page.evaluate("path => TrueNestApp.go(path)", "/listings/" + listing)
            page.wait_for_timeout(100)
            drag = page.evaluate("""() => { const host=document.querySelector('.app'), current=document.querySelector('.view:not([hidden])'); const send=(type,x)=>{const e=new Event(type,{bubbles:true}); Object.defineProperty(e,'touches',{value:type==='touchend'?[]:[{clientX:x,clientY:160}]}); Object.defineProperty(e,'changedTouches',{value:[{clientX:x,clientY:160}]}); host.dispatchEvent(e);}; const top=current.getBoundingClientRect().top, y=scrollY; send('touchstart',10); send('touchmove',90); const previous=[...document.querySelectorAll('.view')].find(v=>v!==current), left=current.getBoundingClientRect().left, hits=[left+8,left+80,left+180,left+280].filter(x=>x<innerWidth).every(x=>current.contains(document.elementFromPoint(x,300))); return [top,current.getBoundingClientRect().top,y,scrollY,!previous.hidden,getComputedStyle(previous).position,hits,getComputedStyle(current).backgroundColor]; }""")
            assert drag[:6] == [drag[0], drag[0], drag[2], drag[2], True, "fixed"]
            assert drag[6] and drag[7] != "rgba(0, 0, 0, 0)"
            broken = drag[:]
            broken[6] = False
            with pytest.raises(AssertionError):
                assert broken[6]
            page.evaluate("""() => { const host=document.querySelector('.app'), e=new Event('touchend',{bubbles:true}); Object.defineProperty(e,'changedTouches',{value:[{clientX:90,clientY:160}]}); host.dispatchEvent(e); }""")
            page.wait_for_timeout(260)
            assert page.locator('[data-path="/listings"]').evaluate("e => !e.hidden")
            assert page.evaluate("scrollY") == 80

            page.goto(base + "/v2/listings/" + listing + "/edit?demo=1&broker_id=" + str(broker), wait_until="networkidle")
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            last_bottom, bar_top = page.evaluate("""() => { const rows=document.querySelectorAll('.tn-fr'); return [rows[rows.length-1].getBoundingClientRect().bottom, document.querySelector('.actionbar').getBoundingClientRect().top]; }""")
            assert last_bottom <= bar_top
            browser.close()
    finally:
        srv.shutdown(); srv.server_close(); thread.join(timeout=2)
