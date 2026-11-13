"""PHOTOFIX2 lỗi 3: tin đã xoá hoặc đã gộp thì câu hỏi trùng liên quan phải đóng, bot = web (spec mục 3).

Cơ chế trên main: câu hỏi trùng là một dòng listing_duplicate_holds (db/listing_dupupdate.py:14-24). Xoá tin chỉ đổi
status của tg_listings (db/listing_rules.py:851 -> db.set_listing_status), gộp chỉ ghi status='deleted' cho tin nguồn
(db/listing_dupupdate.py:390); không chỗ nào đụng câu hỏi. Luật dọn câu hỏi (listing_dupupdate.py:194-211, 248-282)
chỉ đóng khi tin mới KHÔNG CÒN DÒNG nào (NOT EXISTS), mà xoá là xoá mềm nên dòng vẫn còn. DUPFIX2
(recheck_open_duplicate_holds) cũng bỏ qua tin đã xoá. Cần xem (review_queue.py:135-153) giấu câu hỏi khi tin MỚI
đã xoá, nhưng khi tin CŨ đã xoá thì vẫn hiện dòng "tin trùng" không có căn để gộp.
Trạng thái đóng: 'stale' (đóng bởi máy, giống DUPFIX2 db/listings.py recheck_open_duplicate_holds), spec 3.2.
ACCEPTANCE FILE (R21).
"""
import pytest

import pf2_common as c
import db
from db import listing_dupupdate as dupupdate


@pytest.fixture
def env(monkeypatch, tmp_path):
    c.fresh_db(monkeypatch, tmp_path)
    web = c.Web(monkeypatch)
    yield web
    web.close()


def _hold(new_id, old_ids):
    hold = dupupdate.create_duplicate_hold_once(c.BROKER, new_id, list(old_ids))   # listing_dupupdate.py:113
    assert hold and hold["status"] == "open"
    return hold["token"]


def _status(token):
    return dupupdate.get_duplicate_hold(c.BROKER, token)["status"]


def _old_ids(token):
    return list(dupupdate.get_duplicate_hold(c.BROKER, token).get("old_ids") or [])


def _web_delete(web, lid):
    status, body = web.call("PUT", f"/api/listing/{lid}/status", c.BROKER, {"status": "deleted"})   # server.py:441
    assert status == 200, body
    assert db.get_listing(lid)["status"] == "deleted"


def _bot_delete(lid):
    from listings import feat_listings
    q = c.tap(feat_listings.delete_confirm_cb, c.BROKER, f"delconfirm:{lid}:0:all")   # feat_listings.py:577
    assert db.get_listing(lid)["status"] == "deleted", q.edits


def _pair():
    pics = c.rid_photos(4)
    old = c.listing_with_photos(pics[:2])
    new = c.listing_with_photos(pics[:2], status="draft")
    return new, old


def test_web_delete_of_the_new_draft_in_can_xem_closes_its_question(env):
    new, old = _pair()
    token = _hold(new, [old])
    status, body = env.call("POST", f"/api/canxem/draft/{new}/delete", c.BROKER, {})   # api_canxem.py:75-76
    assert status == 200, body
    assert _status(token) == "stale"


def test_web_delete_of_the_old_listing_closes_the_question(env):
    new, old = _pair()
    token = _hold(new, [old])
    _web_delete(env, old)
    assert _status(token) == "stale"


def test_bot_delete_of_the_old_listing_closes_the_question_same_as_web(env):
    new, old = _pair()
    token = _hold(new, [old])
    _bot_delete(old)
    assert _status(token) == "stale"


def test_bot_delete_of_the_new_listing_closes_its_question(env):
    new, old = _pair()
    db.set_listing_status(new, "submitted")
    token = _hold(new, [old])
    _bot_delete(new)
    assert _status(token) == "stale"


def test_delete_of_one_old_listing_keeps_the_question_on_the_other(env):
    pics = c.rid_photos(6)
    old1 = c.listing_with_photos(pics[:2])
    old2 = c.listing_with_photos(pics[2:4])
    new = c.listing_with_photos(pics[:4], status="draft")
    token = _hold(new, [old1, old2])
    _web_delete(env, old1)
    assert _status(token) == "open"
    assert _old_ids(token) == [old2]


def test_merge_closes_questions_about_the_merged_listing(env):
    """'Cập nhật căn cũ' gộp tin A vào B (A thành deleted, duplicate_of=B, listing_dupupdate.py:390).
    Câu hỏi khác đang hỏi 'D giống A' phải đóng, vì A không còn."""
    pics = c.rid_photos(6)
    b = c.listing_with_photos(pics[:2])
    a = c.listing_with_photos(pics[:2], status="draft")
    d = c.listing_with_photos(pics[2:4], status="draft")
    first = _hold(a, [b])
    other = _hold(d, [a])
    status, body = env.call("POST", f"/api/canxem/dup/{first}/update", c.BROKER, {"old_id": b})   # api_canxem.py:69
    assert status == 200, body
    assert db.get_listing(a)["status"] == "deleted" and db.get_listing(a)["duplicate_of"] == b
    assert _status(first) == "answered"
    assert _status(other) == "stale"


def test_can_xem_no_longer_lists_a_question_whose_old_listing_is_gone(env):
    new, old = _pair()
    token = _hold(new, [old])
    status, body = env.call("GET", "/api/canxem", c.BROKER)
    assert status == 200 and any(i["kind"] == "dup" and i["id"] == token for i in body["items"])
    _bot_delete(old)
    status, body = env.call("GET", "/api/canxem", c.BROKER)
    assert status == 200
    assert not any(i["kind"] == "dup" and i["id"] == token for i in body["items"])   # review_queue.py:99


def test_closing_on_delete_tells_the_bot_to_take_the_buttons_off(env):
    """Câu hỏi đã có tin nhắn bot (msgs) thì khi đóng vì xoá tin phải xếp 'dup_question_closed' vào outbox
    (bộ phát feat_match.py:932-937 gỡ nút), kể cả khi xoá từ bot: tin nhắn bị bấm là tin xoá, không phải câu hỏi."""
    new, old = _pair()
    token = _hold(new, [old])
    dupupdate.record_duplicate_message(c.BROKER, token, 4242, "Có thể trùng", chat_id=c.BROKER)
    _bot_delete(old)
    queued = [n for n in db.pop_unsent_notifications(limit=50)
              if n["ntype"] == "dup_question_closed"]
    assert [((n.get("payload") or {}).get("broker_id"), (n.get("payload") or {}).get("token")) for n in queued] \
        == [(c.BROKER, token)]


def test_guard_deleting_an_unrelated_listing_leaves_the_question_open(env):
    pics = c.rid_photos(6)
    new, old = _pair()
    other = c.listing_with_photos(pics[4:6])
    token = _hold(new, [old])
    _web_delete(env, other)
    _bot_delete(c.listing_with_photos(pics[4:5]))
    assert _status(token) == "open" and _old_ids(token) == [old]


def test_guard_rented_is_not_deleted(env):
    """Đổi sang 'đã thuê' không phải xoá: câu hỏi giữ nguyên (luật chỉ áp cho deleted)."""
    new, old = _pair()
    token = _hold(new, [old])
    status, body = env.call("PUT", f"/api/listing/{old}/status", c.BROKER, {"status": "rented"})
    assert status == 200, body
    assert _status(token) == "open"
