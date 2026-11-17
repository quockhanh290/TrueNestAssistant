"""DESCFROMPOST acceptance, gate round 3b (owner process rule 24/10: tests that
decide pass or fail are written by the Opus gate).

ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit, rename,
skip or xfail it. Codex makes it pass by changing product code only.

Sources: gate round 2 items 3 and 4, gate round 3 items 2, 3 and 5;
_spec_descfrompost.md A1 (a post line is a template line when it equals a line
of EITHER build), C2 (confirm before replace), Q11 (the mini app confirm shows
the text cut at 200 characters); owner answer B 23/10 (the confirm says the
whole description is replaced and shows the new text).

Every test here is green on gate round 3 (main b420d41 + lane) and is a
must-stay guard: the mutation named in each docstring (MUTATIONS.md) turns it
red. None needs a product change.
"""
import pytest

import db
from db import listing_rules
from dfp_harness import DESC, USE_LABEL, Harness, fold

EXTRA = "Chủ nhà dễ thương, hỗ trợ dọn vào cuối tuần."
POST_ROUTE = "/listings/:id/post"
NO_FREE_TEXT_VI = "Bài đăng không có nội dung riêng để làm mô tả."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _bot_edit_labels(h, uid, lid):
    view = h.bot_view(uid, lid, "vi")
    edit = h.tap(uid, h.callback_for(view, "Sửa"))[-1]
    return [text for text, _data, _width in h.buttons(edit)]


def _web_flag(h, uid, lid):
    status, body = h.web("GET", f"/api/post/{lid}?lang=vi", None, uid)
    assert status == 200, body
    assert "can_use_as_description" in body, body
    return body["can_use_as_description"]


def _writes(res, lid):
    return [r for r in res["requests"]
            if r["method"] != "GET" and f"/api/post/{lid}" in r["url"]]


# ---------------------------------------------------------------- item 2 (X1b)
@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_control_follows_the_real_rule_hidden_without_free_text_shown_with_it(h):
    """Mutation X1b (can_use_post_as_description true for any vi post) turns it red.
    No function is patched: the shared rule decides on both bot and mini app."""
    uid = h.broker(57201)
    lid = h.listing(uid, description=None, highlights=None)
    post = h.generated(uid, lid, "vi")
    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    assert status == 400 and body["error"] == "no_free_text"   # only template lines

    assert not any(USE_LABEL in t for t in _bot_edit_labels(h, uid, lid))
    assert _web_flag(h, uid, lid) is False

    assert h.web_save(uid, lid, "vi", post + "\n\n" + EXTRA)[0] == 200
    assert any(USE_LABEL in t for t in _bot_edit_labels(h, uid, lid))
    assert _web_flag(h, uid, lid) is True


# ---------------------------------------------------------------- item 3 (JX2)
def _setup(h, uid, extra=EXTRA):
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    assert h.web_save(uid, lid, "vi", post + "\n\n" + extra)[0] == 200
    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    assert status == 200, body
    return lid, body["description"]


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_mini_app_confirm_names_the_whole_replacement_and_shows_the_new_text(h):
    """Mutation JX2 (confirm without the preview) turns it red."""
    uid = h.broker(57202)
    lid, preview = _setup(h, uid)
    assert preview == f"{DESC}\n\n{EXTRA}"
    res = h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": USE_LABEL}], confirm=False)
    assert res.get("ok"), res.get("error")
    assert res["clicked"] and res["clicked"][0], f"no control labelled {USE_LABEL}"
    assert len(res["confirms"]) == 1, res["confirms"]
    msg = res["confirms"][0]
    assert fold("toàn bộ mô tả") in fold(msg), msg
    assert DESC in msg and EXTRA in msg, msg
    # nothing is written before a yes
    assert _writes(res, lid) == [], res["requests"]
    assert h.description(lid) == DESC


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_mini_app_confirm_cuts_a_long_preview_at_200_code_points(h):
    """Mutation JX3 (cut at 2000 instead of 200) and JX2 turn it red."""
    uid = h.broker(57203)
    long_line = "Phòng khách rộng, ánh sáng tự nhiên, gần chợ và trường học. " * 6
    lid, preview = _setup(h, uid, long_line.strip())
    assert len(preview) > 220
    res = h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": USE_LABEL}], confirm=False)
    assert res.get("ok"), res.get("error")
    assert len(res["confirms"]) == 1, res["confirms"]
    msg = res["confirms"][0]
    cut = "".join(list(preview)[:200])
    assert cut in msg, msg
    assert "".join(list(preview)[:201]) not in msg, msg
    assert _writes(res, lid) == [], res["requests"]


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_mini_app_no_free_text_at_tap_time_shows_the_server_sentence_and_no_confirm(h, monkeypatch):
    """The control was shown, then the post lost its free text before the tap
    (another tab or the bot). Setup only: the flag is forced true so the page
    shows the control for a template-only post; the preview route itself is real.
    Mutation JX4 (preview failure opens the confirm anyway) turns it red."""
    uid = h.broker(57204)
    lid = h.listing(uid, description=None, highlights=None)
    h.generated(uid, lid, "vi")
    monkeypatch.setattr(listing_rules, "can_use_post_as_description", lambda *_a: True)
    res = h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": USE_LABEL}], confirm=True)
    assert res.get("ok"), res.get("error")
    assert res["clicked"] and res["clicked"][0], f"no control labelled {USE_LABEL}"
    assert res["confirms"] == [], res["confirms"]
    assert any(NO_FREE_TEXT_VI in t for t in res["toasts"]), res["toasts"]
    assert _writes(res, lid) == [], res["requests"]


# ---------------------------------------------------------------- item 5 (M2)
@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_a_template_line_without_icon_from_the_older_build_is_removed(h):
    """The furnishing-only specs line has no icon, so Q8 does not drop it; only
    the snapshot build (spec A1) does. Mutation M2 (only the current build) turns it red."""
    uid = h.broker(57205)
    lid = h.listing(uid, bedrooms=None, bathrooms=None, area_m2=None)
    post = h.generated(uid, lid, "vi")
    assert "nội thất đầy đủ" in [l.strip() for l in post.split("\n")], post.count("\n")
    assert h.web_save(uid, lid, "vi", post + "\n\n" + EXTRA)[0] == 200
    listing_rules.edit_listing_field(uid, lid, "furnishing", "basic", source="webapp")
    assert (db.get_listing(lid)["parsed"] or {}).get("furnishing") == "basic"

    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    assert status == 200, body
    assert "nội thất đầy đủ" not in body["description"], body["description"]
    assert body["description"] == f"{DESC}\n\n{EXTRA}"
