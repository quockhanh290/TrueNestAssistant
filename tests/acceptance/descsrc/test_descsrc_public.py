"""DESCSRC customer surfaces (spec L2, L7): the post and the public page /s/ show a description only when
the broker confirmed it.  Khanh 08/11 Q1.  webapp/share.py is NOT edited by DESCSRC: the page is checked
through its real renderer, so any reader that bypasses the shared function turns these red."""
import pytest

from descsrc_harness import (BROKER, LEGACY, TYPED, confirmed, get, legacy, world)  # noqa: F401


def _post(w, lid, lang="vi"):
    from db.post_build import build_post_for_listing
    return build_post_for_listing(get(w, lid), lang, use_translation=False) or ""


def _page(w, lid, lang=None):
    from db import share as share_db
    from webapp import share
    token = share_db.create_share_page(BROKER, [lid], title="DESCSRC", lang=lang or "vi")
    html, status = share.render_share_page(token, lang)
    assert status == 200, status
    assert "Con Dau 18" in html, "sanity: the listing itself is on the page"
    return html


def test_post_leaves_out_unconfirmed_description(world):
    lid = legacy(world)
    post = _post(world, lid)
    assert post.strip(), "the post itself is still built"
    assert LEGACY not in post


def test_post_carries_confirmed_description(world):
    lid = confirmed(world)
    assert TYPED in _post(world, lid)


def test_regenerated_post_follows_the_rule(world):
    from db import listing_rules
    lid = legacy(world)
    assert listing_rules.generate_post_for(BROKER, lid, "vi")["ok"]
    assert LEGACY not in (world.db.get_saved_post(lid, "vi") or "")


def test_auto_post_at_submit_leaves_out_unconfirmed(world):
    """write_core.submit_listing saves a vi post on submit (write_core.py:141-146)."""
    from listings import write_core
    lid = world.listing(description=LEGACY, status="draft")
    res = write_core.submit_listing(BROKER, lid, source="bot", duplicate_action="new")
    assert res["kind"] == "submitted", res
    assert LEGACY not in (world.db.get_saved_post(lid, "vi") or "")


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_share_page_hides_unconfirmed_description(world, lang):
    lid = legacy(world)
    assert LEGACY not in _page(world, lid, lang)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_share_page_shows_confirmed_description(world, lang):
    lid = confirmed(world)
    assert TYPED in _page(world, lid, lang)


def test_unconfirmed_text_is_never_a_translation_source(world):
    from db import translations
    lid = legacy(world)
    assert translations.public_source_text(get(world, lid)) == ""
    lid2 = confirmed(world)
    assert TYPED in translations.public_source_text(get(world, lid2))


@pytest.mark.parametrize("lang", ["vi", "en", "ko"])
def test_public_render_drops_unconfirmed_for_every_language(world, lang):
    from ai import translate
    lid = legacy(world)
    out = translate.listing_for_public_render(get(world, lid), lang, schedule_missing=False)
    assert LEGACY not in str((out.get("parsed") or {}).get("description") or "")
