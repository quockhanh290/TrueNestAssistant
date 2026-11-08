"""DESCFROMPOST acceptance: "Dùng làm mô tả căn" (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 20/10 (memory project-desc-from-post-20-10): the button keeps only the
free text of the post; template lines are removed by rebuilding the template
(REGEN's assembler, empty description) and dropping the lines that match,
never by guessing from emoji; the broker confirms before the description is
replaced; one shared function for bot and web; regenerating afterwards never
duplicates a line.

Contract (_spec_descfrompost.md):
  POST /api/post/<id>/use-as-description {"lang": "vi"}
       200 {"description": text} | 400 {"error", "error_vi"} (no post, no
       free text, bad body) | 404 another broker's listing.
  Template lines are those of the rebuild with the inputs and setting the post
  was written with (stored by REGEN) and with the current ones.
  Free text keeps its order; runs of blank lines become one paragraph break;
  leading and trailing blank lines are dropped.
  bot: "Dùng làm mô tả căn" -> a question with a "Thay mô tả" button and a
       cancel button; only the confirm writes (edit_listing_field, source bot).
"""
import pytest

import db
from dfp_harness import (DESC, INBOX_VI, PHONE_SHOWN, CONFIRM_LABEL, USE_LABEL, Harness,
                         bot_ask, fake_translation, fold, lines_of, web_use,
                         web_use_ok)


EXTRA = "Chủ nhà dễ thương, hỗ trợ dọn vào cuối tuần."
PROMO = "🔥 Giảm 1 triệu tháng đầu cho khách ký 12 tháng"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _post_with_extra(h, uid, *extra_lines):
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    text = post + "\n\n" + "\n".join(extra_lines)
    status, body = h.web_save(uid, lid, "vi", text)
    assert status == 200, body
    return lid, text


def _assert_leftover_rejected(h, uid):
    """POSTLANG D3: fake output retaining Vietnamese must fail closed."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_free_text_is_kept_in_order_and_every_template_line_goes(h):
    uid = h.broker(56001)
    lid, _ = _post_with_extra(h, uid, EXTRA)
    body = web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"
    assert body.get("description") == h.description(lid)


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_a_line_from_an_older_template_build_is_removed_too(h):
    """The post was written at 15tr; the price changed to 16tr after. The
    old 💰 line must not leak into the description."""
    uid = h.broker(56002)
    lid, _ = _post_with_extra(h, uid, EXTRA)
    status, body = h.web_edit(uid, lid, {"price_vnd": 16_000_000})
    assert status == 200, body
    web_use_ok(h, uid, lid)
    desc = h.description(lid)
    assert desc == f"{DESC}\n\n{EXTRA}", desc
    assert "15.000.000" not in desc and "💰" not in desc


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_a_brokers_own_emoji_line_is_free_text(h):
    uid = h.broker(56003)
    lid, _ = _post_with_extra(h, uid, PROMO, EXTRA)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{PROMO}\n{EXTRA}"


def test_a_post_with_only_template_lines_is_refused_and_nothing_changes(h):
    uid = h.broker(56004)
    lid = h.listing(uid, description=None, highlights=None)
    h.generated(uid, lid, "vi")
    status, body = web_use(h, uid, lid)
    assert status == 400, (status, body)
    assert body.get("error_vi"), body
    assert not h.description(lid)


def test_no_saved_post_or_a_bad_body_is_400_not_500(h):
    uid = h.broker(56005)
    lid = h.listing(uid)
    status, body = web_use(h, uid, lid)
    assert status == 400 and body.get("error_vi"), (status, body)
    h.generated(uid, lid, "vi")
    for raw in ([], "vi", {"lang": "xx"}):
        status, body = h.web("POST", f"/api/post/{lid}/use-as-description", raw, uid)
        assert status == 400 and body.get("error_vi"), (raw, status, body)
    assert h.description(lid) == DESC


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_phone_line_written_before_the_setting_changed_is_still_removed(h):
    uid = h.broker(56006)
    lid, text = _post_with_extra(h, uid, EXTRA)
    assert f"📞 {PHONE_SHOWN} (Zalo/Call)" in lines_of(text)
    h.set_ok(uid, show_phone=False)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_inbox_line_written_with_phone_hidden_is_removed_after_phone_is_shown(h):
    uid = h.broker(56007)
    h.set_ok(uid, show_phone=False)
    lid, text = _post_with_extra(h, uid, EXTRA)
    assert INBOX_VI in lines_of(text)
    h.set_ok(uid, show_phone=True)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_regenerate_after_use_never_duplicates_a_line(h):
    uid = h.broker(56008)
    lid, _ = _post_with_extra(h, uid, EXTRA)
    web_use_ok(h, uid, lid)
    # the post carries the broker's extra line, so regenerate asks first (Q4)
    status, body = h.web_regenerate(uid, lid, confirm=True)
    assert status == 200, (status, body)
    post = h.stored_posts(lid)["vi"]
    filled = [x for x in lines_of(post) if x.strip()]
    assert len(filled) == len(set(filled)), post
    assert filled.count(DESC) == 1 and filled.count(EXTRA) == 1, post
    # and using it again gives the same description (fixed point)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_bot_asks_first_and_cancel_changes_nothing(h):
    uid = h.broker(56010)
    lid, _ = _post_with_extra(h, uid, EXTRA)
    confirm, cancel, ask = bot_ask(h, uid, lid)
    assert h.description(lid) == DESC, "asking must not write"
    assert fold("mô tả") in fold(ask["text"])
    h.tap(uid, cancel)
    assert h.description(lid) == DESC


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_bot_confirm_writes_the_same_description_as_the_web(h):
    uid = h.broker(56011)
    bot_lid, _ = _post_with_extra(h, uid, PROMO, EXTRA)
    web_lid, _ = _post_with_extra(h, uid, PROMO, EXTRA)
    confirm, _cancel, _ask = bot_ask(h, uid, bot_lid)
    entries = h.tap(uid, confirm)
    assert entries, "confirm answered nothing"
    web_use_ok(h, uid, web_lid)
    assert h.description(bot_lid) == h.description(web_lid) == f"{DESC}\n\n{PROMO}\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_bot_confirm_tapped_twice_or_after_restart_does_not_double_the_text(h):
    uid = h.broker(56012)
    lid, _ = _post_with_extra(h, uid, EXTRA)
    confirm, _cancel, _ask = bot_ask(h, uid, lid)
    h.tap(uid, confirm)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"
    assert h.tap(uid, confirm), "a second tap must still answer"
    h.restart()
    h.tap(uid, confirm)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_another_broker_cannot_use_the_post_on_web_or_bot(h):
    owner, other = h.broker(56020), h.broker(56021)
    lid, _ = _post_with_extra(h, owner, EXTRA)
    status, body = web_use(h, other, lid)
    assert status == 404, (status, body)
    confirm, _cancel, _ask = bot_ask(h, owner, lid)
    entries = h.tap(owner, confirm, as_user=other)
    assert entries and "không còn" in entries[-1]["text"], entries
    assert h.description(lid) == DESC
    web_use_ok(h, owner, lid)                       # the owner can
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_use_marks_the_change_like_any_description_edit(h):
    """POSTLANG D5 refreshes an untouched foreign post after description use."""
    uid = h.broker(56030)
    _assert_leftover_rejected(h, uid)
    h.translator = lambda text, lang: "\n".join(
        f"English {len(line)}" for line in text.splitlines()
        if line.strip())
    lid, _ = _post_with_extra(h, uid, EXTRA)
    h.generated(uid, lid, "en")
    before = h.stored_posts(lid)["en"]
    assert h.outdated(uid, lid, "en") is False
    web_use_ok(h, uid, lid)
    assert h.outdated(uid, lid, "en") is False
    after = h.stored_posts(lid)["en"]
    assert after != before
    assert f"English {len(EXTRA)}" in after
    row = db.get_listing(lid)
    assert row["parsed"]["description"] == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_only_the_vietnamese_post_can_become_the_description(h):
    """Owner 23/10 (Q9): another language is refused with 400 and the bot
    offers the button only on the Vietnamese post."""
    uid = h.broker(56040, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = lambda _text, lang: f"Translated {lang}"
    lid, _ = _post_with_extra(h, uid, EXTRA)
    h.generated(uid, lid, "en")
    status, body = web_use(h, uid, lid, "en")
    assert status == 400 and body.get("error_vi"), (status, body)
    assert h.description(lid) == DESC
    view = h.bot_view(uid, lid, "en")
    seen = [t for t, _d, _w in h.buttons(view)]
    if h.has_button(view, "Sửa"):
        nxt = h.tap(uid, h.callback_for(view, "Sửa"))
        seen += [t for e in nxt for t, _d, _w in h.buttons(e)]
    assert not any(fold(USE_LABEL) in fold(t) for t in seen), seen
    web_use_ok(h, uid, lid, "vi")                  # the vi post can
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"
