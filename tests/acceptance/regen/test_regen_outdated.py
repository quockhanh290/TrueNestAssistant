"""REGEN acceptance: a saved post knows when the listing changed (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Lane REGEN-B (outdated mark + regenerate), see _spec_regen.md "Lanes".

Owner 20/10 (memory project-regen-post-decisions-20-10, prompt section C):
store a fingerprint of the template inputs plus the broker setting with each
saved language; when it no longer matches, the bot and the mini app say
"Thông tin căn đã đổi" and offer "Tạo lại bài". A hand-edited post is never
overwritten silently. A post saved before REGEN becomes outdated only after
the next edit of a field the template reads.

Contract (_spec_regen.md section C): GET /api/post/<id>?lang=<l> carries
"outdated": true|false for that language; the bot post view
(writeview, feat_write.py:401) shows the banner text and a callback button
whose label contains "Tạo lại bài" only while outdated.
"""
import pytest

import db
from regen_harness import (OUTDATED_TEXT, REGEN_LABEL, Harness,
                           fake_translation, fold)



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _fresh(h, uid, langs=("vi",)):
    lid = h.listing(uid)
    for lang in langs:
        h.generated(uid, lid, lang)
    return lid


def _edit_ok(h, uid, lid, **fields):
    status, body = h.web_edit(uid, lid, fields)
    assert status == 200, (fields, status, body)


def _assert_leftover_rejected(h, uid):
    """D3 probe: an untranslated provider result is not a saved EN post."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def _bot_says_outdated(h, uid, lid, lang="vi"):
    view = h.bot_view(uid, lid, lang)
    banner = fold(OUTDATED_TEXT) in fold(view["text"])
    button = h.has_button(view, REGEN_LABEL)
    assert banner == button, (view["text"], [t for t, _d, _w in h.buttons(view)])
    return banner


def test_a_fresh_post_is_not_outdated_on_web_or_bot(h):
    uid = h.broker(53001)
    lid = _fresh(h, uid)
    assert h.outdated(uid, lid, "vi") is False
    assert _bot_says_outdated(h, uid, lid) is False


def test_price_edit_on_web_marks_outdated_and_keeps_the_old_text(h):
    uid = h.broker(53002)
    lid = _fresh(h, uid)
    before = h.stored_posts(lid)["vi"]
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.outdated(uid, lid, "vi") is True
    assert h.stored_posts(lid)["vi"] == before, "the post must not change by itself"
    assert _bot_says_outdated(h, uid, lid) is True


def test_price_edit_in_the_bot_marks_outdated_on_web(h):
    uid = h.broker(53003)
    lid = _fresh(h, uid)
    assert h.outdated(uid, lid, "vi") is False
    h.tap(uid, f"editfield:{lid}:price_vnd:0:s:a")       # feat_listings.py:853
    h.type_text(uid, "16tr")                              # bot.py:704 -> _handle_edit_answer
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 16_000_000, "the bot edit did not save"
    assert h.outdated(uid, lid, "vi") is True
    assert _bot_says_outdated(h, uid, lid) is True


def test_quick_value_button_in_the_bot_marks_outdated(h):
    uid = h.broker(53004)
    lid = _fresh(h, uid)
    h.tap(uid, f"editval:{lid}:furnishing:basic:0:s:a")   # feat_listings.py:1001
    assert h.outdated(uid, lid, "vi") is True


@pytest.mark.parametrize("fields", [
    {"private_note": "khách quen của chị Lan"},
    {"unit_number": "B0707"},
])
def test_fields_the_post_never_shows_do_not_mark_outdated(h, fields):
    uid = h.broker(53010 + len(next(iter(fields))))
    lid = _fresh(h, uid)
    _edit_ok(h, uid, lid, price_vnd=15_000_000)           # same value: no change
    assert h.outdated(uid, lid, "vi") is False
    _edit_ok(h, uid, lid, **fields)
    assert h.outdated(uid, lid, "vi") is False
    assert _bot_says_outdated(h, uid, lid) is False
    _edit_ok(h, uid, lid, price_vnd=16_000_000)           # the test can turn red
    assert h.outdated(uid, lid, "vi") is True


def test_editing_a_value_back_clears_the_mark(h):
    uid = h.broker(53020)
    lid = _fresh(h, uid)
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.outdated(uid, lid, "vi") is True
    _edit_ok(h, uid, lid, price_vnd=15_000_000)
    assert h.outdated(uid, lid, "vi") is False


def test_changing_the_post_setting_marks_that_brokers_posts_outdated(h):
    uid, other = h.broker(53030), h.broker(53031)
    lid, other_lid = _fresh(h, uid), _fresh(h, other)
    h.set_ok(uid, show_costs=False)
    assert h.outdated(uid, lid, "vi") is True
    assert h.outdated(other, other_lid, "vi") is False
    assert _bot_says_outdated(h, uid, lid) is True
    h.set_ok(uid, show_costs=True)
    assert h.outdated(uid, lid, "vi") is False


def test_a_hand_edited_post_is_kept_when_the_listing_changes(h):
    uid = h.broker(53040)
    lid = _fresh(h, uid)
    hand = h.stored_posts(lid)["vi"] + "\n\nLiên hệ sớm để xem nhà nhé!"
    status, body = h.web_save(uid, lid, "vi", hand)
    assert status == 200, body
    assert h.outdated(uid, lid, "vi") is False, "a hand edit alone is not 'listing changed'"
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.outdated(uid, lid, "vi") is True
    assert h.stored_posts(lid)["vi"] == hand


def test_a_post_saved_before_regen_is_outdated_only_after_a_template_field_edit(h):
    uid = h.broker(53050)
    lid = h.listing(uid)
    old = "🏠 Cho thuê Căn hộ 2PN — Toà A, Sơn Trà\n\nBài cũ trước REGEN."
    h.legacy_post(lid, {"vi": old})
    assert h.outdated(uid, lid, "vi") is False
    assert _bot_says_outdated(h, uid, lid) is False
    _edit_ok(h, uid, lid, private_note="không đổi bài")
    assert h.outdated(uid, lid, "vi") is False
    h.set_ok(uid, show_terms=False)
    assert h.outdated(uid, lid, "vi") is False, \
        "owner 20/10: an old post becomes outdated only after the next listing edit"
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.outdated(uid, lid, "vi") is True
    assert h.stored_posts(lid)["vi"] == old


def test_each_language_has_its_own_mark(h):
    uid = h.broker(53060)
    _assert_leftover_rejected(h, uid)
    lid = _fresh(h, uid, ("vi",))
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    h.translator = lambda _text, lang: f"Translated {lang}"
    h.generated(uid, lid, "en")                     # written after the edit
    assert h.outdated(uid, lid, "en") is False
    assert h.outdated(uid, lid, "vi") is True


def test_bot_button_cap_keeps_regenerate_copy_and_edit_reachable(h):
    """R16: with three language tabs the view is capped at six buttons
    (feat_write.py:454); the regenerate button must survive the cap."""
    uid = h.broker(53070, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = lambda _text, lang: f"Translated {lang}"
    lid = _fresh(h, uid, ("vi", "en", "ko"))
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    view = h.bot_view(uid, lid, "vi")
    texts = [t for t, _d, _w in h.buttons(view)]
    assert len(texts) <= 6, texts
    for label in (REGEN_LABEL, "Copy", "Sửa"):
        assert h.has_button(view, label), (label, texts)
    assert fold(OUTDATED_TEXT) in fold(view["text"])
