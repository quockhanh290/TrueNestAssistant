"""POSTLANG acceptance, extra cases (same contract as test_postlang.py; R21)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import db  # noqa: E402
from test_postlang import (FAIL_MODES, RETRY, VI_DESC, EN_DESC, fold, gen_ok, mk,  # noqa: E402,F401
                           pl)

SOURCES = [("ko", "밝은 코너 유닛, 바다 전망, 새 가구"),
           ("zh", "明亮的转角单元，海景，全新家具"),
           ("ru", "Светлая угловая квартира с видом на море")]


@pytest.mark.parametrize("src,desc", SOURCES)
def test_vi_post_translates_a_non_english_source_with_its_own_language_code(pl, src, desc):
    uid, lid = mk(pl, description=desc, highlights=None)
    pl.fake.table[(desc, "vi")] = "Căn góc sáng sủa nhìn ra biển"
    text = gen_ok(pl, uid, lid, "vi")
    assert (desc, "vi", src) in pl.fake.calls, pl.fake.calls
    assert "Căn góc sáng sủa nhìn ra biển" in text and desc not in text


# "leftover" is dropped: it means "a foreign post still holds Vietnamese words", which has
# no meaning for a Vietnamese post (a Vietnamese result is exactly what is wanted).
@pytest.mark.parametrize("mode", [m for m in FAIL_MODES if m != "leftover"])
def test_vi_post_with_english_source_saves_nothing_when_translation_fails(pl, mode):
    uid, lid = mk(pl, description=EN_DESC, highlights=None)
    pl.fake.mode = mode
    status, body = pl.web_generate(uid, lid, "vi")
    assert status == 400 and body["error"] == "translation_failed", (mode, status, body)
    assert RETRY in fold(body["error_vi"])
    assert db.get_saved_post(lid, "vi") is None
    assert db.get_saved_post_langs(lid) == []


def test_bot_notice_for_a_kept_hand_edit_carries_a_working_regenerate_button(pl):
    uid = pl.broker(61030, tier="pro")
    lid = pl.listing(uid, description=VI_DESC)
    gen_ok(pl, uid, lid, "vi")
    gen_ok(pl, uid, lid, "en")
    assert pl.web_save(uid, lid, "en", "My own English wording")[0] == 200
    pl.tap(uid, f"writeedit:{lid}:vi")
    entries = pl.type_text(uid, "Bản sửa lần một")
    notice = [e for e in entries if "Tạo lại" in e["text"]]
    assert notice, [e["text"] for e in entries]
    entry = notice[-1]
    assert pl.has_button(entry, "Tạo lại"), pl.buttons(entry)
    tapped = pl.tap(uid, pl.callback_for(entry, "Tạo lại"))
    assert tapped and pl.has_button(pl.last_with_markup(tapped), "Vẫn tạo lại")
    assert db.get_saved_post(lid, "en") == "My own English wording"
