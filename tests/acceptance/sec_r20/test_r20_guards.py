"""SEC-R20 guards (spec 3.3): lines typed after the post that ARE about the home (GIU in holdout 7) must keep
joining the post, with no redirect.  The off-topic fix must not turn them away.

H7-3-16 and H7-3-18 are already red before any fix (the >= 40-char not-rental line gets the 'nội dung sửa tin'
question instead of joining: paste_drafts.route_intake 'fixask'); they are listed in spec 3.3.
"""
import pytest

from r20_harness import (FIX_QUESTION, GUARDS, REDIRECT_BESIDE_POST, bot_world, holds, listings, play, run)


@pytest.mark.parametrize("cid", sorted(GUARDS))
def test_home_line_after_post_still_joins(monkeypatch, tmp_path, cid):
    steps, line, price = GUARDS[cid]
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9400 + int(cid[-2:]), "anh")
    run(play(h, uid, steps, cid[-4:].replace("-", "")))
    rows, replies = listings(uid), h.texts_to(uid)
    h.close()
    assert len(rows) == 1 and rows[0]["parsed"].get("price_vnd") == price, [
        (r["parsed"].get("price_vnd"), r["raw_text"]) for r in rows]
    assert REDIRECT_BESIDE_POST not in replies, f"{cid}: thông tin căn bị coi là lạc đề"
    assert not any(FIX_QUESTION in r for r in replies), f"{cid}: thông tin căn bị giữ lại hỏi 'nội dung sửa'"
    assert holds([rows[0]["raw_text"]], line), f"{cid}: dòng thông tin căn không được ghép vào bài: {line!r}"
