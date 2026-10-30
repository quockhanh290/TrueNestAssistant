"""POSTLANG gate additions (acceptance, R21: do not edit). Meaning-level checks (G10)."""
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_MULTI = _HERE.parents[0] / "multi"
for p in (str(_HERE), str(_MULTI)):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from test_postlang import (FAIL_MODES, RETRY, VI_DESC, fold, gen_ok, mk, pl)  # noqa: E402,F401

LEGACY_EN = "My hand written English post, kept as is"
RU_DESC_OK = "Мой край какой-то, общий вид строгий, большой мир"  # many words with й


def _legacy(pl, uid, desc=VI_DESC):
    """Vietnamese + English posts exactly as stored before provenance existed (no meta)."""
    lid = pl.listing(uid, description=desc)
    pl.legacy_post(lid, {"vi": "Bài việt cũ", "en": LEGACY_EN})
    assert not db.get_saved_post_meta(lid, "en")
    return lid


def _bot_edit_vi(pl, uid, lid, text="Bản sửa lần hai có thang máy"):
    pl.tap(uid, f"writeedit:{lid}:vi")
    return pl.type_text(uid, text)


# ---- 1. legacy en post + Vietnamese edit + translation failure ----------

@pytest.mark.parametrize("mode", [m for m in FAIL_MODES])
def test_legacy_english_post_survives_a_vietnamese_edit_when_translation_fails(pl, mode):
    uid = pl.broker(63001, tier="pro")
    web_lid, bot_lid = _legacy(pl, uid), _legacy(pl, uid)
    pl.fake.mode = mode
    status, body = pl.web_save(uid, web_lid, "vi", "Bản sửa lần một có thang máy")
    assert status == 200, body
    assert db.get_saved_post(web_lid, "en") == LEGACY_EN          # byte for byte
    assert "en" in body.get("kept", []) + body.get("failed", []), body
    assert "en" not in body.get("translated", []), body
    assert body.get("notice_vi"), body
    want = "Tạo lại" if "en" in body["kept"] else RETRY
    assert fold(want) in fold(body["notice_vi"]), body
    assert "generated" not in body or not body["generated"], body  # no Vietnamese stand-in
    entries = _bot_edit_vi(pl, uid, bot_lid)
    assert db.get_saved_post(bot_lid, "en") == LEGACY_EN
    joined = fold("\n".join(e["text"] for e in entries))
    assert fold(want) in joined, [e["text"] for e in entries]


# ---- 2. same case when translation would succeed ----------------------

def test_legacy_english_post_is_kept_like_a_hand_edit_even_if_translation_works(pl):
    uid = pl.broker(63002, tier="pro")
    web_lid, bot_lid = _legacy(pl, uid), _legacy(pl, uid)
    pl.fake.calls.clear()
    status, body = pl.web_save(uid, web_lid, "vi", "Bản sửa lần một có thang máy")
    assert status == 200, body
    assert body["kept"] == ["en"] and body["translated"] == [] and body["failed"] == [], body
    assert "Tạo lại" in body["notice_vi"]
    assert db.get_saved_post(web_lid, "en") == LEGACY_EN
    assert pl.fake.sent("en") == []
    assert pl.web_read(uid, web_lid, "en")[1]["vi_edit_pending"] is True
    entries = _bot_edit_vi(pl, uid, bot_lid)
    assert db.get_saved_post(bot_lid, "en") == LEGACY_EN
    notice = [e for e in entries if "Tạo lại" in e["text"]]
    assert notice and pl.has_button(notice[-1], "Tạo lại"), [e["text"] for e in entries]


# ---- 3. valid Russian translation with many "й" -------------------------

def test_valid_russian_translation_with_many_y_breve_letters_is_saved(pl):
    uid, lid = mk(pl, 63003, description=VI_DESC, highlights=None)
    pl.fake.table[(VI_DESC, "ru")] = RU_DESC_OK
    text = gen_ok(pl, uid, lid, "ru")
    assert RU_DESC_OK in text
    assert RU_DESC_OK in (db.get_saved_post(lid, "ru") or "")


# ---- 4. the mini app shows failed / notice_vi to the broker -------------

def _mini(pl, uid):
    pytest.importorskip("playwright.sync_api")
    from mt_harness import Mini
    return Mini(pl, uid)


def test_mini_app_shows_the_failed_notice_after_a_regenerate_that_could_not_translate(pl):
    uid, lid = mk(pl, 63004, description=VI_DESC, highlights=None)
    gen_ok(pl, uid, lid, "vi")
    gen_ok(pl, uid, lid, "en")
    assert pl.web_edit(uid, lid, {"price_vnd": 16_000_000})[0] == 200
    pl.fake.mode = "none"
    m = _mini(pl, uid)
    try:
        m.open(f"/listings/{lid}/post")
        m.tap("[data-regen]", "regenerate button")
        m.settle(400)
        assert RETRY in fold(m.text()), m.text()
    finally:
        m.close()
    assert db.get_saved_post(lid, "en")  # the old English post is still there


def test_mini_app_shows_the_kept_notice_after_saving_the_vietnamese_post(pl):
    uid = pl.broker(63005, tier="pro")
    twin = _legacy(pl, uid)
    expected = pl.web_save(uid, twin, "vi", "Bản sửa thử cho căn đôi")[1]["notice_vi"]
    assert expected
    lid = _legacy(pl, uid)
    m = _mini(pl, uid)
    try:
        m.open(f"/listings/{lid}/post")
        m.press_main("edit post", expect=r"Sửa")
        m.page.fill("#p-text", "Bản sửa lần hai có thang máy")
        m.page.click("[data-ok]")
        m.settle(500)
        assert fold(expected) in fold(m.all_text()), (expected, m.all_text())
    finally:
        m.close()
    assert db.get_saved_post(lid, "en") == LEGACY_EN
