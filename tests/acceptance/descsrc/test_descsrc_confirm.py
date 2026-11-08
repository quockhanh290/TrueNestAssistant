"""DESCSRC "Cho khách thấy" button (spec L9; Khanh 08/11 D4, different from the old default).

The broker confirms the description that is already saved, without editing a character.  One shared function
(db.descsrc.confirm_description) does it for the bot and the web.  Optimistic check: the server flags only the
text the screen loaded (descsrc.text_hash); a different text means nothing is written (web 409).

Texts are checked by idea (a few words), never as a whole sentence.  pages-forms.js is being edited by LOCFORM
at the same time: the UI tests pin data- attributes and behaviour only."""
import pathlib

import pytest

from descsrc_harness import (BROKER, LEGACY, OTHER, TYPED, app, bot_confirm, bot_prompt, buttons,  # noqa: F401
                             confirmed, descsrc, get, legacy, set_desc_raw, site, source_of, world)

NEWER = "Chữ mới DESCSRC do máy khác vừa lưu, chưa ai xác nhận"


def _h(text):
    return descsrc().text_hash(text)


def _confirm_cbs(markup, lid):
    return [d for _, d in buttons(markup) if (d or "").startswith(f"descok:{lid}:")]


def _post(w, lid):
    from db.post_build import build_post_for_listing
    return build_post_for_listing(get(w, lid), "vi", use_translation=False) or ""


def _page(w, lid, lang):
    from db import share as share_db
    from webapp import share
    token = share_db.create_share_page(BROKER, [lid], title="DESCSRC", lang=lang)
    html, status = share.render_share_page(token, lang)
    assert status == 200, status
    return html


# --- shared function -------------------------------------------------------------------------------------------
def test_text_hash_ignores_line_endings_and_outer_spaces():
    assert _h("  a\r\nb  ") == _h("a\nb")
    assert _h("a\nb") != _h("a\nc")


def test_confirm_flags_the_saved_text_without_changing_it(world):
    lid = legacy(world)
    res = descsrc().confirm_description(BROKER, lid, _h(LEGACY), source="webapp")
    assert res.get("ok") is True, res
    assert source_of(world, lid) == "broker"
    assert world.desc(lid) == LEGACY, "confirming never edits the text"
    assert world.ai.calls == []
    assert LEGACY in descsrc().public_description(get(world, lid))


def test_confirm_with_a_stale_text_is_a_conflict_and_writes_nothing(world):
    lid = legacy(world)
    old = _h(LEGACY)
    set_desc_raw(world, lid, NEWER)
    res = descsrc().confirm_description(BROKER, lid, old, source="webapp")
    assert res.get("ok") is False and res.get("kind") == "conflict", res
    assert source_of(world, lid) in (None, "")
    assert world.desc(lid) == NEWER


def test_confirm_on_another_brokers_listing_is_not_found(world):
    lid = legacy(world)
    res = descsrc().confirm_description(OTHER, lid, _h(LEGACY), source="webapp")
    assert res.get("ok") is False and res.get("kind") == "not_found", res
    assert source_of(world, lid) in (None, "")


def test_confirm_an_empty_box_confirms_nothing(world):
    lid = world.listing(description="")
    res = descsrc().confirm_description(BROKER, lid, _h(""), source="webapp")
    assert res.get("ok") is False, res
    assert descsrc().is_confirmed(get(world, lid)) is False


def test_confirm_twice_is_harmless(world):
    lid = confirmed(world)
    res = descsrc().confirm_description(BROKER, lid, _h(TYPED), source="bot")
    assert res.get("ok") is True, res
    assert source_of(world, lid) == "broker" and world.desc(lid) == TYPED


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_after_confirm_the_customer_sees_it_on_post_and_page(world, lang):
    lid = legacy(world)
    assert LEGACY not in _page(world, lid, lang)
    assert descsrc().confirm_description(BROKER, lid, _h(LEGACY), source="webapp")["ok"]
    assert LEGACY in _post(world, lid)
    assert LEGACY in _page(world, lid, lang)


# --- web API -----------------------------------------------------------------------------------------------------
def _url(lid):
    return f"/api/listing/{lid}/description/confirm"


def test_api_confirm_flags_and_returns_the_view(app):
    lid = legacy(app)
    status, res = app.call("POST", _url(lid), body={"text": LEGACY})
    assert status == 200, (status, res)
    assert (res.get("description_view") or {}).get("confirmed") is True, res
    assert source_of(app, lid) == "broker" and app.desc(lid) == LEGACY
    assert app.ai.calls == []
    assert LEGACY in _post(app, lid)
    assert LEGACY in _page(app, lid, "vi")


def test_api_confirm_on_another_brokers_listing_is_404(app):
    lid = legacy(app)
    status, _ = app.call("POST", _url(lid), uid=OTHER, body={"text": LEGACY})
    assert status == 404
    assert source_of(app, lid) in (None, "")
    status, _ = app.call("POST", _url(lid), body={"text": LEGACY})
    assert status == 200, "the 404 above was about ownership, not a missing route"


def test_api_confirm_with_a_changed_text_is_409(app):
    lid = legacy(app)
    set_desc_raw(app, lid, NEWER)
    status, res = app.call("POST", _url(lid), body={"text": LEGACY})
    assert status == 409, (status, res)
    assert source_of(app, lid) in (None, "") and app.desc(lid) == NEWER


# --- bot (bot = web) ----------------------------------------------------------------------------------------------
def test_bot_prompt_offers_the_button_for_unconfirmed_text(world):
    lid = legacy(world)
    assert _confirm_cbs(bot_prompt(lid).reply_markup, lid) == [f"descok:{lid}:{_h(LEGACY)}"]


@pytest.mark.parametrize("kind", ["confirmed", "empty"])
def test_bot_prompt_has_no_button_when_nothing_to_confirm(world, kind):
    lid = confirmed(world) if kind == "confirmed" else world.listing(description="")
    assert _confirm_cbs(bot_prompt(lid).reply_markup, lid) == []


def test_bot_press_confirms_without_changing_text(world):
    lid = legacy(world)
    [cb] = _confirm_cbs(bot_prompt(lid).reply_markup, lid)
    q = bot_confirm(cb)
    assert source_of(world, lid) == "broker" and world.desc(lid) == LEGACY
    assert world.ai.calls == []
    assert q.text, "the bot answers on screen"


def test_bot_press_by_another_broker_writes_nothing(world):
    lid = legacy(world)
    bot_confirm(f"descok:{lid}:{_h(LEGACY)}", uid=OTHER)
    assert source_of(world, lid) in (None, "")


def test_bot_press_after_text_changed_writes_nothing_and_says_so(world):
    lid = legacy(world)
    [cb] = _confirm_cbs(bot_prompt(lid).reply_markup, lid)
    set_desc_raw(world, lid, NEWER)
    q = bot_confirm(cb)
    assert source_of(world, lid) in (None, "") and world.desc(lid) == NEWER
    assert "đổi" in (q.text or "").lower(), q.text


def test_bot_routes_the_button():
    src = (pathlib.Path(__file__).resolve().parents[3] / "bot.py").read_text(encoding="utf-8")
    assert '"descok:"' in src and "on_description_confirm" in src


# --- mini app at 390 px (real JS) -----------------------------------------------------------------------------------
pw = pytest.importorskip("playwright.sync_api")
VISIBLE_BTN = "[data-desc-confirm]:visible"
NONE_VISIBLE = "sel => !Array.from(document.querySelectorAll(sel)).some(e => e.offsetParent)"


def _open_form(p, w, lid):
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.goto(f"{w.base}/v2/listings/{lid}/edit?demo=1&broker_id={BROKER}", wait_until="networkidle")
    page.locator('textarea[name="description"]').wait_for()
    return b, page


def _confirm_posts(page):
    seen = []
    page.on("request", lambda r: seen.append(r.method) if "/description/confirm" in r.url else None)
    return seen


def test_form_button_confirms_and_the_unconfirmed_line_goes(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        puts = []
        page.on("request", lambda r: puts.append(r.url) if r.method == "PUT" else None)
        posts = _confirm_posts(page)
        btn = page.locator(VISIBLE_BTN)
        btn.wait_for(timeout=10000)
        label = btn.inner_text().lower()
        assert "khách" in label and "thấy" in label, label
        assert page.locator("[data-desc-unconfirmed]:visible").count() >= 1
        page.evaluate("""() => { window.__busy = false; const el = document.querySelector('[data-desc-confirm]');
            new MutationObserver(() => { if (el.disabled || el.getAttribute('aria-busy') === 'true') window.__busy = true; })
            .observe(el, {attributes: true}); }""")
        btn.dblclick()
        page.wait_for_function(NONE_VISIBLE, arg="[data-desc-unconfirmed]", timeout=10000)
        assert page.locator(VISIBLE_BTN).count() == 0
        assert page.evaluate("window.__busy") is True, "sending state: button locked while the request runs"
        assert posts.count("POST") == 1, posts
        assert puts == [], "confirming is not a form save"
        b.close()
    assert source_of(site, lid) == "broker" and site.desc(lid) == LEGACY


@pytest.mark.parametrize("kind", ["confirmed", "empty"])
def test_form_has_no_button_when_nothing_to_confirm(site, kind):
    lid = confirmed(site) if kind == "confirmed" else site.listing(description="")
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        page.wait_for_timeout(500)
        assert page.locator(VISIBLE_BTN).count() == 0
        b.close()


def test_form_editing_the_box_hides_the_button_and_undo_brings_it_back(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        page.locator(VISIBLE_BTN).wait_for(timeout=10000)
        box = page.locator('textarea[name="description"]')
        box.fill(LEGACY + " x")
        page.wait_for_function(NONE_VISIBLE, arg="[data-desc-confirm]", timeout=5000)
        box.fill(LEGACY)
        page.locator(VISIBLE_BTN).wait_for(timeout=5000)
        b.close()
    assert source_of(site, lid) in (None, "")


def test_form_conflict_says_so_and_loads_the_server_text(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        page.locator(VISIBLE_BTN).wait_for(timeout=10000)
        set_desc_raw(site, lid, NEWER)
        page.locator(VISIBLE_BTN).click()
        page.locator("[data-desc-conflict]:visible").wait_for(timeout=10000)
        page.wait_for_function("t => document.querySelector('textarea[name=\"description\"]').value.trim() === t",
                               arg=NEWER, timeout=5000)
        b.close()
    assert source_of(site, lid) in (None, "") and site.desc(lid) == NEWER


def test_form_network_error_keeps_text_and_lets_retry(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        page.route("**/description/confirm*", lambda r: r.abort())
        btn = page.locator(VISIBLE_BTN)
        btn.wait_for(timeout=10000)
        btn.click()
        page.wait_for_function("() => { const e = document.querySelector('[data-desc-confirm]');"
                               " return e && !e.disabled && e.getAttribute('aria-busy') !== 'true'; }", timeout=10000)
        assert page.locator(VISIBLE_BTN).count() == 1
        assert page.locator('textarea[name="description"]').input_value().strip() == LEGACY
        b.close()
    assert source_of(site, lid) in (None, "")


def test_form_401_shows_session_expired(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _open_form(p, site, lid)
        page.route("**/description/confirm*", lambda r: r.fulfill(
            status=401, content_type="application/json", body='{"error":"unauthorized"}'))
        page.locator(VISIBLE_BTN).wait_for(timeout=10000)
        page.locator(VISIBLE_BTN).click()
        page.wait_for_function("() => document.body.innerText.toLowerCase().includes('phiên')", timeout=10000)
        b.close()
    assert source_of(site, lid) in (None, "")


def test_detail_screen_has_no_confirm_button(site):
    """One main action per screen: the button lives in the edit form, the detail only says customers do not see it."""
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.goto(f"{site.base}/v2/listings/{lid}?demo=1&broker_id={BROKER}", wait_until="networkidle")
        page.locator('[data-desc-kind="description"]').wait_for(timeout=10000)
        assert page.locator("[data-desc-confirm]").count() == 0
        b.close()
