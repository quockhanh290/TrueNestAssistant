"""REGEN acceptance: "Tạo lại bài" rewrites every saved language (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 20/10 (memory project-regen-post-decisions-20-10): regenerate rewrites
every saved language from the template; paid languages (ko/zh/ru) stay behind
the tier gate (db/gate.py fb_multilang); no AI writes the description, free
text in other languages goes through the translator once and is stored.
Owner 23/10 (memory project-language-decisions-19-10): editing the vi post
and retranslating still translates the whole edited vi post; REGEN does not
change that path (translate.retranslate_posts, translate.py:130).

Contract (_spec_regen.md section D):
  POST /api/post/<id>/regenerate {} -> 200 {"regenerated": [lang...],
       "skipped": [{"lang", "error_vi"}...]} ; 400 {"error", "error_vi"} when
       the listing has no saved post ; 404 for another broker's listing ;
       409 {"error": "hand_edited", "error_vi", "langs": [...]} when a saved
       language differs from the text the template built for it (owner 23/10,
       Q4) and the body has no "confirm": true.
  bot: the "Tạo lại bài" button of the post view does the same through the
       same shared function and then shows the post view again; over a hand
       edit it first asks, with a "Vẫn tạo lại" button and a cancel button.

Lane REGEN-B (outdated mark + regenerate), see _spec_regen.md "Lanes".
"""
import pytest

import db
from listings.post_template import build_post
from regen_harness import (HAND_EDITED_ERROR, OUTDATED_TEXT, REGEN_CONFIRM_LABEL,
                           REGEN_LABEL, Harness, fake_translation, fold, lines_of)

NEW_PRICE_VI = "💰 16.000.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng"


def clean_translation(text, lang):
    """Provider result with no Vietnamese leftover (POSTLANG D3)."""
    lines = [line for line in text.splitlines() if line.strip()]
    return "\n".join(f"Translated {lang}" for _ in lines)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _template_now(h, uid, lang, **over):
    """What /generate writes today for a twin listing with these values."""
    twin = h.listing(uid, **over)
    return h.generated(uid, twin, lang)


def _edit_ok(h, uid, lid, **fields):
    status, body = h.web_edit(uid, lid, fields)
    assert status == 200, (fields, status, body)


def _assert_leftover_rejected(h, uid):
    """D3 probe: provider output retaining Vietnamese cannot be persisted."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def _regen_ok(h, uid, lid):
    status, body = h.web_regenerate(uid, lid)
    assert status == 200, (status, body)
    return body


def test_web_regenerate_rewrites_every_saved_language(h):
    uid = h.broker(54001, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = clean_translation
    lid = h.listing(uid)
    for lang in ("vi", "en", "ko"):
        h.generated(uid, lid, lang)
    _edit_ok(h, uid, lid, price_vnd=16_000_000, description="Mới sơn lại toàn bộ.")
    body = _regen_ok(h, uid, lid)
    assert sorted(body.get("regenerated") or []) == ["en", "ko", "vi"], body
    assert not body.get("skipped"), body
    posts = h.stored_posts(lid)
    assert lines_of(posts["vi"])[1] == NEW_PRICE_VI
    assert "Mới sơn lại toàn bộ." in lines_of(posts["vi"])
    assert clean_translation("Mới sơn lại toàn bộ.", "en") in lines_of(posts["en"])
    for lang in ("vi", "en", "ko"):
        assert posts[lang] == _template_now(h, uid, lang, price_vnd=16_000_000,
                                            description="Mới sơn lại toàn bộ."), lang
        assert h.outdated(uid, lid, lang) is False, lang


HAND = "Gọi em trước 9h tối nhé."


def _hand_edited_and_outdated(h, uid):
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    hand = h.stored_posts(lid)["vi"] + "\n\n" + HAND
    assert h.web_save(uid, lid, "vi", hand)[0] == 200
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.stored_posts(lid)["vi"] == hand
    return lid, hand


def test_regenerate_over_a_hand_edit_asks_first_on_the_web(h):
    """Owner 23/10 (Q4): the server refuses with 409 hand_edited until the
    request carries confirm: true; nothing changes before that."""
    uid = h.broker(54002)
    lid, hand = _hand_edited_and_outdated(h, uid)
    status, body = h.web_regenerate(uid, lid)
    assert status == 409, (status, body)
    assert body.get("error") == HAND_EDITED_ERROR and body.get("error_vi"), body
    assert body.get("langs") == ["vi"], body
    assert h.stored_posts(lid)["vi"] == hand
    assert h.outdated(uid, lid, "vi") is True
    status, body = h.web_regenerate(uid, lid, confirm=True)
    assert status == 200, (status, body)
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI
    assert HAND not in h.stored_posts(lid)["vi"]


def test_regenerate_without_a_hand_edit_does_not_ask(h):
    """Q4: asks only when the post differs from the template it was built
    from; a listing edit alone is not a hand edit."""
    uid = h.broker(54007)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    status, body = h.web_regenerate(uid, lid)
    assert status == 200, (status, body)
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI


def test_bot_regenerate_over_a_hand_edit_asks_and_cancel_keeps_it(h):
    uid = h.broker(54008)
    lid, hand = _hand_edited_and_outdated(h, uid)
    data, entries = h.bot_regenerate(uid, lid)
    assert h.stored_posts(lid)["vi"] == hand, "asking must not write"
    ask = h.last_with_markup(entries)
    confirm = h.callback_for(ask, REGEN_CONFIRM_LABEL)
    cancels = [d for t, d, _w in h.buttons(ask)
               if d and any(w in fold(t) for w in ("hủy", "hủy"))]
    assert cancels, [t for t, _d, _w in h.buttons(ask)]
    h.tap(uid, cancels[0])
    assert h.stored_posts(lid)["vi"] == hand
    h.restart()
    h.tap(uid, confirm)                      # works after a restart too
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI
    assert HAND not in h.stored_posts(lid)["vi"]
    assert h.outdated(uid, lid, "vi") is False


def test_free_broker_keeps_a_paid_language_and_it_stays_outdated(h):
    uid = h.broker(54003)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    old_ko = "🏠 한국어 옛 게시물"
    h.legacy_post(lid, {"vi": h.stored_posts(lid)["vi"], "ko": old_ko})
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    assert h.outdated(uid, lid, "ko") is True
    status, ask = h.web_regenerate(uid, lid)
    assert status == 409 and ask["error"] == HAND_EDITED_ERROR, ask
    status, body = h.web_regenerate(uid, lid, confirm=True)
    assert status == 200, body
    assert body.get("regenerated") == ["vi"], body
    skipped = body.get("skipped") or []
    assert [s.get("lang") for s in skipped] == ["ko"], body
    assert skipped[0].get("error_vi"), body
    assert h.stored_posts(lid)["ko"] == old_ko
    assert h.outdated(uid, lid, "ko") is True
    assert h.outdated(uid, lid, "vi") is False


def test_regenerate_without_a_saved_post_is_a_400_with_a_reason(h):
    uid = h.broker(54004)
    lid = h.listing(uid)
    status, body = h.web_regenerate(uid, lid)
    assert status == 400, (status, body)
    assert body.get("error_vi"), body
    assert h.stored_posts(lid) == {}


def test_another_brokers_listing_is_404_and_untouched(h):
    owner, other = h.broker(54005), h.broker(54006)
    lid = h.listing(owner)
    h.generated(owner, lid, "vi")
    _edit_ok(h, owner, lid, price_vnd=16_000_000)
    before = h.stored_posts(lid)
    status, body = h.web_regenerate(other, lid)
    assert status == 404, (status, body)
    assert h.stored_posts(lid) == before
    _regen_ok(h, owner, lid)                       # the owner can
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI


def test_bot_regenerate_button_rewrites_and_shows_the_fresh_view(h):
    uid = h.broker(54010)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    data, entries = h.bot_regenerate(uid, lid)
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI
    assert entries, "the bot answered nothing"
    last = entries[-1]
    assert NEW_PRICE_VI in last["text"], last["text"]
    assert fold(OUTDATED_TEXT) not in fold(last["text"])
    assert not h.has_button(last, REGEN_LABEL)


def test_bot_regenerate_tapped_twice_after_restart_or_from_an_old_message(h):
    """R11: same button twice, after a restart, and an old message after a
    later edit (it must use the listing as it is now)."""
    uid = h.broker(54011)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    data, _ = h.bot_regenerate(uid, lid)
    first = h.stored_posts(lid)
    second_entries = h.tap(uid, data)
    assert second_entries, "a second tap must still answer"
    assert h.stored_posts(lid) == first
    _edit_ok(h, uid, lid, price_vnd=17_000_000)
    h.restart()
    h.tap(uid, data)                                # old button, new process
    assert lines_of(h.stored_posts(lid)["vi"])[1].startswith("💰 17.000.000đ/tháng")
    assert h.outdated(uid, lid, "vi") is False


def test_another_broker_tapping_the_regenerate_button_changes_nothing(h):
    owner, other = h.broker(54012), h.broker(54013)
    lid = h.listing(owner)
    h.generated(owner, lid, "vi")
    _edit_ok(h, owner, lid, price_vnd=16_000_000)
    data, _ = h.bot_regenerate(owner, lid)          # owner works first
    assert lines_of(h.stored_posts(lid)["vi"])[1] == NEW_PRICE_VI
    _edit_ok(h, owner, lid, price_vnd=17_000_000)
    before = h.stored_posts(lid)
    entries = h.tap(owner, data, as_user=other)
    assert h.stored_posts(lid) == before
    assert entries and "không còn" in entries[-1]["text"], entries


def test_bot_and_web_regenerate_store_the_same_posts(h):
    uid = h.broker(54020, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = clean_translation
    bot_lid, web_lid = h.listing(uid), h.listing(uid)
    for lid in (bot_lid, web_lid):
        for lang in ("vi", "en"):
            h.generated(uid, lid, lang)
        _edit_ok(h, uid, lid, price_vnd=16_000_000, highlights=["view sông Hàn"])
    h.bot_regenerate(uid, bot_lid)
    _regen_ok(h, uid, web_lid)
    assert h.stored_posts(bot_lid) == h.stored_posts(web_lid)
    assert set(h.stored_posts(bot_lid)) == {"vi", "en"}
    assert lines_of(h.stored_posts(bot_lid)["vi"])[1] == NEW_PRICE_VI


def test_translation_unavailable_during_regenerate_keeps_vietnamese_free_text(h):
    uid = h.broker(54030)
    h.translator = clean_translation
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    h.generated(uid, lid, "en")
    _edit_ok(h, uid, lid, description="Có chỗ đậu ô tô.")
    en_before = h.stored_posts(lid)["en"]
    h.translator = lambda text, lang: None
    body = _regen_ok(h, uid, lid)
    assert [item["lang"] for item in body["failed"]] == ["en"]
    assert h.stored_posts(lid)["en"] == en_before
    assert "Có chỗ đậu ô tô." in h.stored_posts(lid)["vi"]


def test_vi_hand_edit_still_retranslates_the_whole_post_and_failure_keeps_old(h):
    """POSTLANG D3/R-G: no Vietnamese template fallback on provider failure."""
    uid = h.broker(54040)
    h.translator = clean_translation
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    h.generated(uid, lid, "en")
    edited = h.stored_posts(lid)["vi"] + "\n\nNhà mới, vào ở ngay."
    assert h.web_save(uid, lid, "vi", edited)[0] == 200
    actual_lines = lines_of(h.stored_posts(lid)["en"])
    translated_lines = lines_of(clean_translation(edited, "en"))
    vi_lines = lines_of(edited)
    price_index = next(i for i, line in enumerate(vi_lines)
                       if line.startswith("💰"))
    # TRIALFIX L1: post_template.py:166 builds code-owned listing lines.
    listing_price = next(
        line for line in lines_of(build_post(db.get_listing(lid)["parsed"], "en"))
        if line.startswith("💰"))
    assert actual_lines and len(actual_lines) == len(translated_lines)
    expected_lines = list(translated_lines)
    expected_lines[price_index] = listing_price
    assert actual_lines == expected_lines
    en_before = h.stored_posts(lid)["en"]
    # Translation down: keep the last valid foreign post byte-for-byte.
    h.translator = lambda text, lang: None
    edited2 = edited + " Có thang máy."
    status, body = h.web_save(uid, lid, "vi", edited2)
    assert status == 200 and body["failed"] == ["en"], body
    assert h.stored_posts(lid)["en"] == en_before
    assert db.get_listing(lid)["parsed"]["description"] == "Căn góc, thoáng, nội thất mới."
