"""DESCFROMPOST acceptance, gate round 4: closes the mutation M16 gap known since round 2.

ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit, rename,
skip or xfail it.

Source: _spec_descfrompost.md B2: the use function writes through
listing_rules.edit_listing_field "so the edit is recorded and seen by REGEN's
outdated check like any description edit". For a post saved before REGEN (no
meta), edit_listing_field stores the baseline meta before the first edit of a
template field, so the post then reads as outdated. A direct
db.update_listing_field write (mutation M16) skips that.

Green on gate round 4 (main b420d41 + lane); must stay green.
"""
import pytest

import db
from dfp_harness import DESC, Harness, web_use_ok

EXTRA = "Chủ nhà dễ thương, hỗ trợ dọn vào cuối tuần."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_use_on_a_legacy_post_goes_through_the_shared_edit_and_marks_the_post_outdated(h):
    uid = h.broker(57301)
    source = h.listing(uid)
    post = h.generated(uid, source, "vi")
    lid = h.listing(uid)
    db.save_post(lid, post + "\n\n" + EXTRA, "vi")      # saved before REGEN: no meta
    assert not db.get_saved_post_meta(lid, "vi")
    assert h.outdated(uid, lid) is False

    web_use_ok(h, uid, lid)

    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"
    assert db.get_saved_post_meta(lid, "vi"), "no baseline meta: the shared edit path was skipped"
    assert h.outdated(uid, lid) is True
