"""DESCFROMPOST acceptance, gate round 3, NEW (rule G1: product bug shown by a reproduction).

ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit, rename,
skip or xfail it. Codex makes it pass by changing product code only.

Sources: _spec_descfrompost.md A1 (both template builds are made "with an
empty description"), owner answer A 23/10 (a legacy post is extracted with the
CURRENT template build plus the Q8 icon rule, never refused) and owner answer B
23/10 (the extracted text replaces the whole description).

Bug measured on gate round 3 (main b420d41 + lane): for a post saved before the
template meta existed (no meta, or built_text_hash None), the lane builds the
current template WITH the listing's current description, so the description
lines of the post are treated as template lines and dropped. The same post text
saved with meta keeps them. After confirm the listing loses its description.
On the live database (read only) 1 of the 5 legacy Vietnamese posts would lose
its 1-line description this way and 1 more (6-line description, 4 lines in the
post) has its control hidden as "no free text".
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


def _preview(h, uid, lid):
    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    assert status == 200, body
    return body["description"]


def _same_text_with_meta(h, uid):
    """The non-legacy reference: the same post text saved through the web save path."""
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    text = post + "\n\n" + EXTRA
    assert h.web_save(uid, lid, "vi", text)[0] == 200
    return lid, text


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_legacy_post_without_meta_keeps_the_description_like_a_post_with_meta(h):
    uid = h.broker(57101)
    ref_lid, text = _same_text_with_meta(h, uid)
    ref = _preview(h, uid, ref_lid)
    assert ref == f"{DESC}\n\n{EXTRA}"          # non-legacy behaviour (green today)

    lid = h.listing(uid)
    db.save_post(lid, text, "vi")                 # saved before REGEN: no meta at all
    assert not db.get_saved_post_meta(lid, "vi")
    assert _preview(h, uid, lid) == ref


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_legacy_post_with_none_hash_keeps_the_description_after_confirm(h):
    uid = h.broker(57102)
    _ref_lid, text = _same_text_with_meta(h, uid)

    lid = h.listing(uid)
    db.save_post(lid, text, "vi")
    db.save_post_meta(lid, "vi", {"built_text_hash": None})
    db.save_post(lid, text, "vi")

    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_must_stay_legacy_post_of_a_listing_without_description_still_refuses(h):
    """Must-stay probe (R17), not xfail: green today, must stay green after the fix."""
    uid = h.broker(57103)
    source = h.listing(uid, description=None, highlights=None)
    post = h.generated(uid, source, "vi")
    lid = h.listing(uid, description=None, highlights=None)
    db.save_post(lid, post, "vi")
    status, body = h.web("GET", f"/api/post/{lid}/description-preview?lang=vi", None, uid)
    assert status == 400 and body["error"] == "no_free_text"
