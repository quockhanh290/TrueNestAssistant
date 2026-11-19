"""DUPUPDATE2-L4b acceptance, page layer (Opus, written before the code, 19/11/2026).

Owner decisions (Khanh 19/11, L4b), on the /v2/dupupdate/<token> screen of L4:
  - the "Sẽ tự thêm" group has ticks: one per empty field ([data-dupu-fill=<f>], role=checkbox) and one for the
    block of new photos ([data-dupu-photos-pick], role=checkbox); all ticked by default; a "Bỏ chọn hết / Chọn hết"
    link per group ([data-dupu-fill-all] for this group);
  - the page sends accept_fill (the ticked empty fields) and add_photos (the photo tick) with accept_fields;
  - the bottom button counts the real choice: changed fields ticked -> "Cập nhật N trường"; only photos / empty
    fields ticked -> the existing labels; nothing ticked -> the main button is off;
  - "Chỉ thêm ảnh và ô trống" sits on ONE line at 390px.

Real mini app in headless Chromium 390x844 on a temporary SQLite (the L4 page harness, re-used), REAL Nhà Tốt
ads of Da Nang (pair D: three changed fields, three empty fields filled, new photos).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupupdate2_l4b -q -p no:cacheprovider
"""
import sys
from pathlib import Path

L4 = Path(__file__).resolve().parents[1] / "dupupdate2_l4"
if str(L4) not in sys.path:
    sys.path.insert(0, str(L4))

import db  # noqa: E402
import test_l4_page as t  # noqa: E402
from test_l4_page import h, pages  # noqa: E402,F401  (fixtures)

FILLS = ["electricity_unit", "primary_phone", "water_unit"]


def fills(p):
    return p.eval("[data-dupu-fill]", "els => els.map(e => [e.getAttribute('data-dupu-fill'), "
                                      "e.getAttribute('role'), e.getAttribute('aria-checked')])")


def photo_tick(p):
    got = p.eval("[data-dupu-photos-pick]", "els => els.map(e => [e.getAttribute('role'), "
                                            "e.getAttribute('aria-checked')])")
    return got[0] if got else None


def sent_updates(p):
    return [b for path, b in p.posts if path.endswith("/update")]


def test_1_fill_rows_and_photo_block_have_ticks_all_on(h, pages):
    _old, _new, token = t.question(t.PAIR_D)
    p = pages()
    t.open_screen(p, token)
    got = fills(p)
    assert sorted(g[0] for g in got) == FILLS, got
    assert all(g[1] == "checkbox" and g[2] == "true" for g in got), got
    assert photo_tick(p) == ["checkbox", "true"], "khối ảnh mới có một ô chọn, mặc định chọn"
    link = p.eval("[data-dupu-fill-all]", "els => els.map(e => e.innerText.trim())")
    assert link == ["Bỏ chọn hết"], link
    assert p.m.main_button()["text"] == "Cập nhật 3 trường"


def test_2_untick_one_fill_and_photos_sends_the_choice_and_db_follows(h, pages):
    old, _new, token = t.question(t.PAIR_D)
    before = t.photo_count(old)
    p = pages()
    t.open_screen(p, token)
    p.m.tap('[data-dupu-fill="electricity_unit"]', "untick electricity unit")
    p.m.tap("[data-dupu-photos-pick]", "untick the photos")
    assert ["electricity_unit", "checkbox", "false"] in fills(p)
    assert photo_tick(p) == ["checkbox", "false"]
    assert p.m.main_button()["text"] == "Cập nhật 3 trường", "nút đếm trường khác nhau được chọn"
    p.m.press_main("save", r"Cập nhật 3 trường")
    p.m.page.wait_for_timeout(500)
    sent = sent_updates(p)
    assert sent, p.posts
    assert sorted(sent[-1]["accept_fill"]) == ["primary_phone", "water_unit"], sent[-1]
    assert sent[-1]["add_photos"] is False, sent[-1]
    parsed = db.get_listing(old)["parsed"]
    assert not parsed.get("electricity_unit"), "ô bỏ chọn vẫn trống"
    assert parsed.get("water_unit") and parsed.get("primary_phone")
    assert t.photo_count(old) == before, "bỏ khối ảnh thì không thêm ảnh"


def test_3_labels_follow_the_real_choice(h, pages):
    _old, _new, token = t.question(t.PAIR_D)
    pv = t.db_preview(token, _old)
    p = pages()
    t.open_screen(p, token)
    p.m.tap("[data-dupu-all]", "untick the changed fields")
    assert p.m.main_button()["text"] == "Chỉ thêm ảnh và ô trống"
    p.m.tap("[data-dupu-fill-all]", "untick fills + photos")
    assert all(g[2] == "false" for g in fills(p)) and photo_tick(p)[1] == "false"
    assert "Chọn hết" in p.eval("[data-dupu-fill-all]", "els => els.map(e => e.innerText)")[0]
    mb = p.m.main_button()
    assert mb["disabled"], "không chọn gì thì nút chính tắt"
    p.m.tap("[data-dupu-photos-pick]", "tick photos only")
    assert p.m.main_button() == {"text": f"Thêm {pv['photos_new']} ảnh", "disabled": False}
    p.m.tap("[data-dupu-photos-pick]", "untick photos")
    p.m.tap('[data-dupu-fill="primary_phone"]', "tick one fill")
    assert p.m.main_button() == {"text": "Điền 1 ô trống", "disabled": False}
    assert "Bỏ chọn hết" in p.eval("[data-dupu-fill-all]", "els => els.map(e => e.innerText)")[0], \
        "còn một ô chọn thì link là Bỏ chọn hết (như nhóm Khác nhau)"
    p.m.tap("[data-dupu-fill-all]", "untick the last fill")
    p.m.tap("[data-dupu-fill-all]", "tick every fill + photos")
    assert all(g[2] == "true" for g in fills(p)) and photo_tick(p)[1] == "true"
    p.m.tap('[data-dupu-field="price_vnd"]', "tick the price")
    assert p.m.main_button()["text"] == "Cập nhật 1 trường"
