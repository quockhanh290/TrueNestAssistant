"""Round-2 regression tests for DESCFROMPOST.

These use the real bot/web harness.  Each test exercises a product boundary
that becomes red when the corresponding round-2 guard is removed.
"""
import sys
from pathlib import Path

import pytest

import db
from db import listing_rules

REGEN_DIR = Path(__file__).resolve().parents[1] / "tests" / "acceptance" / "regen"
if str(REGEN_DIR) not in sys.path:
    sys.path.insert(0, str(REGEN_DIR))
DFP_DIR = Path(__file__).resolve().parents[1] / "tests" / "acceptance" / "descfrompost"
if str(DFP_DIR) not in sys.path:
    sys.path.insert(0, str(DFP_DIR))

from regen_harness import FULL, PHONE_SHOWN, Harness, fake_translation, fold  # noqa: E402
from dfp_harness import bot_ask  # noqa: E402


USE_LABEL = "Dùng làm mô tả căn"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _assert_leftover_rejected(h, uid):
    """D3 probe: a provider echoing Vietnamese must not create an EN post."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def test_outdated_english_post_still_opens_without_stopiteration(h):
    uid = h.broker(58101, tier="pro")
    _assert_leftover_rejected(h, uid)
    # POSTLANG D3: the fake must not return the Vietnamese source as a "translation".
    h.translator = lambda _text, lang: f"Translated {lang}"
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    h.generated(uid, lid, "en")
    assert h.web_edit(uid, lid, {"price_vnd": 16_000_000})[0] == 200

    view = h.bot_view(uid, lid, "en")

    assert view["text"]  # feat_write.py:528, the post view must render.
    assert not any(USE_LABEL in text for text, _data, _width in h.buttons(view))


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_bot_view_keeps_main_actions_and_uses_shared_flag(h):
    uid = h.broker(58102)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    view = h.bot_view(uid, lid, "vi")
    labels = [text for text, _data, _width in h.buttons(view)]

    # feat_write.py:502, 509, 512: these main actions must remain reachable.
    assert any("Bài đăng hiện gì" in text for text in labels)
    assert any("Chọn căn khác" in text for text in labels)
    edit = h.tap(uid, h.callback_for(view, "Sửa"))[-1]
    assert any(USE_LABEL in text for text, _data, _width in h.buttons(edit))

    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.setattr(listing_rules, "can_use_post_as_description",
                            lambda *_args: False)
        hidden = h.tap(uid, h.callback_for(view, "Sửa"))[-1]
        assert not any(USE_LABEL in text for text, _data, _width in h.buttons(hidden))
    finally:
        monkeypatch.undo()


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_error_vi_sentences_are_real_vietnamese_and_exact(h):
    uid = h.broker(58103)
    lid = h.listing(uid, description=None, highlights=None)

    status, body = h.web("POST", f"/api/post/{lid}/use-as-description", {"lang": "vi"}, uid)
    # db/listing_rules.py:409: no saved post is a Vietnamese refusal.
    assert status == 400 and body["error_vi"] == "Căn này chưa có bài đăng."

    h.generated(uid, lid, "vi")
    status, body = h.web("POST", f"/api/post/{lid}/use-as-description", [], uid)
    # webapp/api.py:694: non-object request bodies are a 400 with client text.
    assert status == 400 and body["error_vi"] == "Nội dung gửi lên phải là một đối tượng."

    status, body = h.web("POST", f"/api/post/{lid}/use-as-description", {"lang": "vi"}, uid)
    # db/listing_rules.py:414: no broker-authored lines cannot replace description.
    assert status == 400 and body["error_vi"] == "Bài đăng không có nội dung riêng để làm mô tả."


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_legacy_post_without_meta_previews_description_and_broker_lines_and_shows_control(h):
    uid = h.broker(58104)
    source_lid = h.listing(uid)
    post = h.generated(uid, source_lid, "vi")
    lid = h.listing(uid)
    broker_line = "Broker ghi chú riêng"
    db.save_post(lid, post + "\n\n" + broker_line, "vi")

    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)

    # db/listing_rules.py:438: legacy posts use the current template build and return free text.
    assert status == 200 and body["description"] == f"{FULL['description']}\n\n{broker_line}"
    assert PHONE_SHOWN not in body["description"]
    assert "15.000.000" not in body["description"]
    view = h.bot_view(uid, lid, "vi")
    edit = h.tap(uid, h.callback_for(view, "Sửa"))[-1]
    assert any(USE_LABEL in text for text, _data, _width in h.buttons(edit))


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_legacy_post_with_none_hash_previews_description_and_empty_legacy_post_refuses(h):
    uid = h.broker(58106)
    source_lid = h.listing(uid)
    post = h.generated(uid, source_lid, "vi")
    lid = h.listing(uid)
    db.save_post(lid, post, "vi")
    db.save_post_meta(lid, "vi", {"built_text_hash": None})
    broker_line = "Broker ghi chú sau backfill"
    db.save_post(lid, post + "\n\n" + broker_line, "vi")

    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    # db/listing_rules.py:438: built_text_hash=None is legacy, not a refusal.
    assert status == 200 and body["description"] == f"{FULL['description']}\n\n{broker_line}"
    assert PHONE_SHOWN not in body["description"]
    assert "15.000.000" not in body["description"]

    empty_lid = h.listing(uid, description=None, highlights=None)
    empty_source = h.listing(uid, description=None, highlights=None)
    empty_post = h.generated(uid, empty_source, "vi")
    db.save_post(empty_lid, empty_post, "vi")
    status, body = h.web("GET", f"/api/post/{empty_lid}/description-preview?lang=vi", None, uid)
    # db/listing_rules.py:441: an empty extraction remains the no_free_text refusal.
    assert status == 400 and body["error"] == "no_free_text"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_confirm_text_names_whole_description_replacement_and_icon_line_is_lost(h):
    uid = h.broker(58107)
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    icon_line = "💰 Giá thuê do môi giới sửa"
    extra = "Nội dung mới của môi giới"
    assert h.web_save(uid, lid, "vi", post + "\n" + icon_line + "\n\n" + extra)[0] == 200
    confirm, _cancel, ask = bot_ask(h, uid, lid)
    assert "Toàn bộ mô tả hiện tại sẽ được thay" in ask["text"]
    assert extra in ask["text"]
    h.tap(uid, confirm)
    assert db.get_listing(lid)["parsed"]["description"] == f"{FULL['description']}\n\n{extra}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_preview_is_read_only_and_returns_cuttable_description(h):
    uid = h.broker(58105)
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    extra = "Chủ nhà hỗ trợ dọn vào cuối tuần."
    assert h.web_save(uid, lid, "vi", post + "\n\n" + extra)[0] == 200

    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)

    assert status == 200 and body["description"].endswith(extra)
    assert db.get_listing(lid)["parsed"]["description"] == FULL["description"]
