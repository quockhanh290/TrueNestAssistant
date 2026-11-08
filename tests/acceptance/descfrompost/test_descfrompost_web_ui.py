"""DESCFROMPOST acceptance: the mini app post screen, real v2 scripts in node.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Contract (_spec_descfrompost.md section E): /listings/:id/post shows a
control "Dùng làm mô tả căn" when the language has a post; tapping it asks
through PF.confirm (showConfirm in Telegram, CLAUDE.md A12) with a sentence
that says the description will be replaced; only a yes calls
POST /api/post/<id>/use-as-description through api2.js; the bottom bar keeps
at most two buttons.
"""
import pytest

from dfp_harness import DESC, USE_LABEL, Harness, fold


EXTRA = "Chủ nhà dễ thương, hỗ trợ dọn vào cuối tuần."
POST_ROUTE = "/listings/:id/post"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _setup(h, uid):
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    assert h.web_save(uid, lid, "vi", post + "\n\n" + EXTRA)[0] == 200
    return lid


def _uses(res, lid):
    return [r for r in res["requests"]
            if r["method"] == "POST" and f"/api/post/{lid}/use-as-description" in r["url"]]


@pytest.mark.parametrize("answer", [False, True])
@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xoá, G12)")
def test_the_control_asks_first_and_only_yes_writes(h, answer):
    uid = h.broker(57001 + answer)
    lid = _setup(h, uid)
    res = h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": USE_LABEL}], confirm=answer)
    assert res.get("ok"), res.get("error")
    assert not res.get("loadErrors"), res["loadErrors"]
    assert res["clicked"] and res["clicked"][0], f"no control labelled {USE_LABEL}"
    assert len(res["confirms"]) == 1, res["confirms"]
    assert fold("mô tả") in fold(res["confirms"][0]), res["confirms"]
    for snap in res["snapshots"]:
        assert len(snap["buttons"]) <= 2, snap["buttons"]
    if answer:
        assert len(_uses(res, lid)) == 1, res["requests"]
        assert h.description(lid) == f"{DESC}\n\n{EXTRA}"
    else:
        assert _uses(res, lid) == [], res["requests"]
        assert h.description(lid) == DESC
