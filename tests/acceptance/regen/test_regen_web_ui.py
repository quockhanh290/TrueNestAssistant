"""REGEN acceptance: the mini app post screen, real v2 scripts in node (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Lane REGEN-B (outdated mark + regenerate), see _spec_regen.md "Lanes".

The page code of webapp/static/v2 (loaded in index.html order by
v2_page_harness.js) talks to the real webapp/server.py, so a click writes the
real temporary database. Labels are the owner texts of the preview
(Wbn8hAUaAec2vMs2YP3Y28): "Thông tin căn đã đổi", "Tạo lại bài".

Contract (_spec_regen.md sections C6 and D):
  /listings/:id/post   shows the banner and a "Tạo lại bài" control only
                       while GET /api/post says outdated; the control calls
                       POST /api/post/<id>/regenerate (api2.js, no fetch in
                       the page); the bottom bar keeps at most two buttons.
                       Over a hand-edited post (server 409 hand_edited) it asks
                       through PF.confirm and resends with confirm: true only
                       on a yes (owner 23/10, Q4); otherwise it does not ask.
"""
import pytest

from regen_harness import OUTDATED_TEXT, REGEN_LABEL, Harness, lines_of

pytestmark = pytest.mark.xfail(strict=True, reason="REGEN: mini app regenerate not built yet")

POST_ROUTE = "/listings/:id/post"
HAND = "Gọi em trước 9h tối nhé."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _page_ok(res):
    assert res.get("ok"), res.get("error")
    assert not res.get("loadErrors"), res["loadErrors"]
    return res


def _bottom_texts(snapshot):
    return [b["text"] for b in snapshot["buttons"]]


def _regen_posts(res, lid):
    return [r for r in res["requests"]
            if r["method"] == "POST" and f"/api/post/{lid}/regenerate" in r["url"]]


def test_post_screen_shows_the_banner_and_regenerates_through_the_server(h):
    uid = h.broker(55001)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    status, body = h.web_edit(uid, lid, {"price_vnd": 16_000_000})
    assert status == 200, body
    res = _page_ok(h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": REGEN_LABEL}]))
    first, last = res["snapshots"][0], res["snapshots"][-1]
    assert OUTDATED_TEXT in first["html"], first["html"][:2000]
    assert REGEN_LABEL in first["html"] or REGEN_LABEL in " ".join(_bottom_texts(first))
    assert res["clicked"] and res["clicked"][0], "no control labelled Tạo lại bài"
    assert len(_regen_posts(res, lid)) == 1, res["requests"]
    assert res["confirms"] == [], "no hand edit: regenerate must not ask"
    assert lines_of(h.stored_posts(lid)["vi"])[1].startswith("💰 16.000.000đ/tháng")
    assert OUTDATED_TEXT not in last["html"]
    assert len(last["buttons"]) <= 2, last["buttons"]
    assert h.outdated(uid, lid, "vi") is False


@pytest.mark.parametrize("answer", [False, True])
def test_post_screen_asks_before_regenerating_over_a_hand_edit(h, answer):
    uid = h.broker(55005 + answer)
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    assert h.web_save(uid, lid, "vi", post + "\n\n" + HAND)[0] == 200
    assert h.web_edit(uid, lid, {"price_vnd": 16_000_000})[0] == 200
    res = _page_ok(h.run_page(uid, POST_ROUTE, {"id": lid}, [{"click": REGEN_LABEL}],
                              confirm=answer))
    assert res["clicked"] and res["clicked"][0], "no control labelled Tạo lại bài"
    assert len(res["confirms"]) == 1, res["confirms"]
    text = h.stored_posts(lid)["vi"]
    if answer:
        assert lines_of(text)[1].startswith("💰 16.000.000đ/tháng") and HAND not in text
    else:
        assert HAND in text and h.outdated(uid, lid, "vi") is True
        assert len(_regen_posts(res, lid)) <= 1, res["requests"]


def test_post_screen_without_changes_has_no_banner_and_no_regenerate(h):
    uid = h.broker(55002)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    assert h.outdated(uid, lid, "vi") is False
    res = _page_ok(h.run_page(uid, POST_ROUTE, {"id": lid}, []))
    snap = res["snapshots"][0]
    assert h.stored_posts(lid)["vi"].split("\n")[0] in snap["html"]
    assert OUTDATED_TEXT not in snap["html"]
    assert REGEN_LABEL not in snap["html"] and REGEN_LABEL not in " ".join(_bottom_texts(snap))
    assert _bottom_texts(snap) == ["Sửa bài", "Sao chép"]
