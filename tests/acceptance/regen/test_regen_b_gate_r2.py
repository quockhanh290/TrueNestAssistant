"""REGEN-B gate round 2. ACCEPTANCE FILE (rule R21): Codex must not edit,
rename, skip or xfail it; the gate removes each mark once its test passes.

H1  (NEW, strict xfail) The hand-edit question names no pronoun. Round 2 wrote
    "Bạn có muốn tạo lại không?", so a broker who chose "anh" or "chị" is
    called "bạn" on the web 409 and in the bot question (fix list round 1
    item 1: no pronoun in this domain string; PRONOUN rule 23/10).
H2  (guard, green today) M39 of MUTATIONS.md: regenerate never reuses a stored
    description translation whose source is an older description. Round 2
    gate measured that no test turned red when the reuse check was removed.
H3  (guard, green today) After the post settings change and the broker
    regenerates, the post is no longer marked outdated. Round 2 gate measured
    that a meta fingerprint built without the settings turned no test red.
H4  (guard, green today) Mini app, rendered page: a failed regenerate shows the
    server error_vi after the tap, and the outdated banner itself carries
    tn-banner--warn with a tn-btn control. Round 2 gate measured that the
    source-text checks in tests/test_regen_b_web_ui.py stay green when the
    404 message is dropped or the outdated banner gets the danger tint.
"""
import re

import pytest

import db
from regen_harness import HAND_EDITED_ERROR, Harness, fake_translation, fold

PRONOUNS = ("anh", "chị", "bạn")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _edit_ok(h, uid, lid, **fields):
    status, body = h.web_edit(uid, lid, fields)
    assert status == 200, (fields, status, body)


def _assert_leftover_rejected(h, uid):
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def _no_pronoun(text):
    assert text, text
    words = re.findall(r"\w+", fold(text))
    hits = [w for w in PRONOUNS if w in words]
    assert not hits, ("pronoun in a domain question", hits, text)


@pytest.mark.parametrize("pronoun", ["anh", "chị"])
def test_hand_edit_question_names_no_pronoun_on_web_and_bot(h, pronoun):
    uid = h.broker(59001)
    db.update_broker(uid, pronoun=pronoun)
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    assert h.web_save(uid, lid, "vi", post + "\n\nGọi trước 9h.")[0] == 200
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    status, body = h.web_regenerate(uid, lid)
    assert status == 409 and body.get("error") == HAND_EDITED_ERROR, (status, body)
    _no_pronoun(body.get("error_vi"))
    _data, entries = h.bot_regenerate(uid, lid)
    assert entries, "the bot answered nothing"
    _no_pronoun(entries[-1]["text"])


def test_regenerate_does_not_reuse_a_translation_of_an_older_description(h):
    from db import translations
    uid = h.broker(59002, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = lambda _text, lang: f"Translated {lang}"
    lid = h.listing(uid)
    old_src = db.get_listing(lid)["parsed"]["description"]
    assert old_src
    translations.save_translation(lid, "en", old_src, "Stored AI translation.", provider="ai")
    assert "Stored AI translation." in h.generated(uid, lid, "en")      # probe: reuse is live
    _edit_ok(h, uid, lid, description="Căn mới sơn lại, có chỗ để xe máy.")
    status, body = h.web_regenerate(uid, lid)
    assert status == 200 and "en" in body.get("regenerated", []), (status, body)
    en = h.stored_posts(lid)["en"]
    assert "Stored AI translation." not in en, en


def test_regenerate_after_a_settings_change_clears_the_outdated_mark(h):
    uid = h.broker(59003)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    assert h.outdated(uid, lid, "vi") is False
    h.set_ok(uid, show_deposit=False)
    assert h.outdated(uid, lid, "vi") is True
    status, body = h.web_regenerate(uid, lid)
    assert status == 200 and body.get("regenerated") == ["vi"], (status, body)
    assert h.outdated(uid, lid, "vi") is False
    assert "cọc" not in fold(h.stored_posts(lid)["vi"].split("\n")[1])


def test_mini_app_shows_a_failed_regenerate_reason_after_the_tap(h):
    uid = h.broker(59004)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    from db import listing_rules
    reason = "Không tìm thấy căn này nữa (thử nghiệm cổng)."
    h.mp.setattr(listing_rules, "regenerate_posts",
                 lambda *a, **k: {"ok": False, "kind": "not_found", "error_vi": reason})
    result = h.run_page(uid, "/listings/:id/post", {"id": lid}, [{"click": "Tạo lại bài"}])
    assert result["ok"], result
    assert any("/regenerate" in r.get("url", "") for r in result.get("requests", [])), result.get("requests")
    assert reason in result["snapshots"][-1]["html"]


def test_mini_app_outdated_banner_uses_the_warning_pattern_and_a_palette_button(h):
    uid = h.broker(59005)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    result = h.run_page(uid, "/listings/:id/post", {"id": lid}, [])
    assert result["ok"], result
    html = result["snapshots"][-1]["html"]
    banners = re.findall(r'<div class="([^"]*\btn-banner\b[^"]*)"[^>]*>(.*?)</div></div>', html, re.S)
    regen = [(cls, inner) for cls, inner in banners if "data-regen" in inner]
    assert len(regen) == 1, banners
    cls, inner = regen[0]
    assert "tn-banner--warn" in cls.split(), cls
    button = re.search(r'<button([^>]*)data-regen', inner)
    assert button and re.search(r'class="[^"]*\btn-btn\b', button.group(1)), inner
