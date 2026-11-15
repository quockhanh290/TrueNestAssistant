"""DESCSRC listing detail for the broker (spec L6, Khanh 08/11 Q2) and the web form draft flow (L5).

Q2: when the Mô tả box is empty the detail shows the saved POST in the Mô tả section, marked as the post.  The
post is NEVER copied into parsed.description (post_template.py:277 puts the description into the post: a copy
would loop).  pages-forms.js is being edited by LOCFORM at the same time: UI tests pin data- attributes and
behaviour only, never a place in the file."""
import pytest

from descsrc_harness import (BROKER, GOOD, LEGACY, TYPED, app, confirmed, descsrc, get, legacy, site,  # noqa: F401
                             source_of, world)

POST_LINE = "Bài đăng riêng DESCSRC: view hồ, có chỗ để ô tô"


def _with_post(w, description=""):
    lid = w.listing(description=description)
    w.db.save_post(lid, "🏠 Căn hộ Con Dau 18\n" + POST_LINE, "vi")
    return lid


# --- shared function -----------------------------------------------------------------------------------------
def test_view_empty_box_with_post_shows_the_post(world):
    lid = _with_post(world)
    view = descsrc().description_view(get(world, lid))
    assert view["kind"] == "post" and POST_LINE in view["text"], view
    assert world.desc(lid) == "", "the post must never be copied into the description"


def test_view_empty_box_without_post_is_none(world):
    lid = world.listing(description="")
    assert descsrc().description_view(get(world, lid))["kind"] == "none"


def test_view_typed_description_wins_over_post(world):
    lid = confirmed(world)
    world.db.save_post(lid, POST_LINE, "vi")
    view = descsrc().description_view(get(world, lid))
    assert view["kind"] == "description" and TYPED in view["text"] and view["confirmed"] is True, view


def test_view_marks_unconfirmed_text(world):
    lid = legacy(world)
    view = descsrc().description_view(get(world, lid))
    assert view["kind"] == "description" and view["confirmed"] is False, view


# --- API (same function, web side) ------------------------------------------------------------------------------
def test_api_detail_carries_the_view_and_copies_nothing(app):
    lid = _with_post(app)
    status, d = app.call("GET", f"/api/listing/{lid}")
    assert status == 200
    view = d.get("description_view") or {}
    assert view.get("kind") == "post" and POST_LINE in view.get("text", ""), d.get("description_view")
    assert app.desc(lid) == "" and source_of(app, lid) in (None, "")
    assert app.ai.calls == []


def test_api_detail_flags_unconfirmed(app):
    lid = legacy(app)
    _, d = app.call("GET", f"/api/listing/{lid}")
    assert (d.get("description_view") or {}).get("confirmed") is False, d.get("description_view")


# --- mini app at 390 px (real JS) ----------------------------------------------------------------------------
pw = pytest.importorskip("playwright.sync_api")


def _browser(p):
    b = p.chromium.launch(headless=True)
    return b, b.new_page(viewport={"width": 390, "height": 844})


def test_detail_screen_shows_post_marked_as_post(site):
    lid = _with_post(site)
    with pw.sync_playwright() as p:
        b, page = _browser(p)
        page.goto(f"{site.base}/v2/listings/{lid}?demo=1&broker_id={BROKER}", wait_until="networkidle")
        block = page.locator('[data-desc-kind="post"]')
        block.wait_for(timeout=10000)
        text = block.inner_text()
        assert POST_LINE in text, text
        assert "bài đăng" in text.lower(), "the block says it is the post"
        b.close()
    assert site.desc(lid) == ""


def test_detail_screen_marks_unconfirmed_description(site):
    lid = legacy(site)
    with pw.sync_playwright() as p:
        b, page = _browser(p)
        page.goto(f"{site.base}/v2/listings/{lid}?demo=1&broker_id={BROKER}", wait_until="networkidle")
        page.locator('[data-desc-kind="description"]').wait_for(timeout=10000)
        assert page.locator("[data-desc-unconfirmed]").count() >= 1
        b.close()


def test_form_button_shows_draft_then_use_fills_box_then_save_confirms(site):
    lid = site.listing(description="")
    with pw.sync_playwright() as p:
        b, page = _browser(p)
        puts = []
        page.on("request", lambda r: puts.append(r.url) if r.method == "PUT" and "/api/listing/" in r.url else None)
        page.goto(f"{site.base}/v2/listings/{lid}/edit?demo=1&broker_id={BROKER}", wait_until="networkidle")
        box = page.locator('textarea[name="description"]')
        box.wait_for()
        page.locator("[data-post-description]").click()
        draft = page.locator("[data-desc-draft]")
        draft.wait_for(timeout=10000)
        pw.expect(draft).to_contain_text(GOOD[0], timeout=10000)   # the block first shows "Đang soạn mô tả…", then the draft
        assert box.input_value() == "", "the draft does not go into the box before Dùng"
        page.locator("[data-desc-use]").click()
        page.wait_for_function(
            "() => (document.querySelector('textarea[name=\"description\"]') || {}).value.length > 0")
        assert GOOD[0] in box.input_value()
        assert puts == [] and site.desc(lid) == "", "Dùng does not save"
        assert source_of(site, lid) in (None, "")
        with page.expect_response(lambda r: r.request.method == "PUT" and "/api/listing/" in r.url):
            page.get_by_role("button", name="Lưu thay đổi").click()
        b.close()
    assert GOOD[0] in site.desc(lid)
    assert source_of(site, lid) == "broker"
