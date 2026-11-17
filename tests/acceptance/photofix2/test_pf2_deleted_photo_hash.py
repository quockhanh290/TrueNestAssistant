"""PHOTOFIX2 lỗi 2: xóa ảnh thì mã băm của ảnh đó phải ra khỏi so trùng (spec mục 2).

Cơ chế trên main: write_core.delete_listing_photos (write_core.py:409-429) nhận từ listing_photos.delete_entry
(listing_photos.py:133-144) đúng tập khoá băm cần bỏ, nhưng chỉ dùng nó như cờ đúng/sai rồi ghi lại ``photos``;
photo_hashes/photo_phashes giữ nguyên. Luật trùng trong cùng môi giới (db/listings.py:1316-1317, DUPFIX: _DupContext
cũng đọc hai cột này) và luật cùng căn giữa môi giới (db/same_unit.py:93,105) đều đọc hai cột đó.
Bot (feat_listings.py:744) và web (webapp/api.py:703) cùng gọi write_core.delete_listing_photos: bot = web.
ACCEPTANCE FILE (R21).
"""
import pytest

import pf2_common as c
import db
from media import listing_photos
from media import photo_rules


@pytest.fixture
def env(monkeypatch, tmp_path):
    c.fresh_db(monkeypatch, tmp_path)
    web = c.Web(monkeypatch)
    yield web
    web.close()


def _delete_web(web, lid, entry_ids, uid=c.BROKER):
    for entry_id in entry_ids:
        status, body = web.call("DELETE", f"/api/listing/{lid}/photo/{entry_id}", uid)
        assert status == 200, body          # webapp/server.py:438 -> api.delete_listing_photo


def _delete_bot(lid, numbers, uid=c.BROKER):
    """numbers are what the broker types: 1-based (feat_listings.py:700-710)."""
    from listings import feat_listings
    shown = [e["id"] for e in c.entries(lid) if listing_photos.telegram_media(e)]   # feat_listings.py:739
    mask, sig = photo_rules.delete_choice_token(shown, numbers)                       # feat_listings.py:710
    q = c.tap(feat_listings.photo_delete_confirm_cb, uid, f"photos:del:{lid}:{mask}:{sig}")
    assert q.edits and "không còn" not in q.edits[-1], q.edits


def test_web_delete_drops_the_photo_hashes(env):
    pics = c.rid_photos(3)
    lid = c.listing_with_photos(pics)
    first = c.entries(lid)[0]
    _delete_web(env, lid, [first["id"]])
    keys = c.hash_keys(lid)
    assert first["web_url"] not in keys and "telegram:" + first["telegram_file_id"] not in keys
    assert pics[0]["dhash"] not in c.hash_values(lid) and pics[0]["phash"] not in c.hash_values(lid)
    # the two kept photos keep both their hashes (guard inside the red test)
    assert {pics[1]["dhash"], pics[1]["phash"], pics[2]["dhash"], pics[2]["phash"]} <= c.hash_values(lid)


def test_bot_delete_drops_the_photo_hashes_same_as_web(env):
    pics = c.rid_photos(3)
    by_web, by_bot = c.listing_with_photos(pics), c.listing_with_photos(pics)
    _delete_web(env, by_web, [c.entries(by_web)[0]["id"], c.entries(by_web)[2]["id"]])
    _delete_bot(by_bot, [1, 3])
    assert len(c.entries(by_bot)) == len(c.entries(by_web)) == 1
    assert c.hash_values(by_bot) == c.hash_values(by_web) == {pics[1]["dhash"], pics[1]["phash"]}


def test_deleted_photos_no_longer_make_a_duplicate(env):
    """2 ảnh chung là đủ báo trùng theo luật ảnh (main và DUPFIX); xóa 2 ảnh đó ở căn cũ thì hết trùng."""
    pics = c.rid_photos(4)
    old = c.listing_with_photos(pics)
    _delete_web(env, old, [c.entries(old)[0]["id"], c.entries(old)[1]["id"]])
    # Same place and rooms, price 33% higher: the field rule (+-10%) never names it, only the 2 photos can,
    # on main AND after DUPFIX (a different-rooms pair is "same building", not a duplicate, under DUPFIX2).
    new = c.listing_with_photos(pics[:2], status="draft", parsed=dict(c.PARSED, price_vnd=16_000_000))
    found = db.find_duplicate_listing(c.BROKER, parsed=db.get_listing(new)["parsed"],
                                      raw_text=db.get_listing(new)["raw_text"],
                                      photo_hashes=c.groups(new), exclude_id=new)
    assert old not in c.named(found)


def test_guard_kept_photos_still_make_a_duplicate(env):
    pics = c.rid_photos(4)
    old = c.listing_with_photos(pics)
    _delete_web(env, old, [c.entries(old)[0]["id"], c.entries(old)[1]["id"]])
    new = c.listing_with_photos(pics[2:], status="draft")
    found = db.find_duplicate_listing(c.BROKER, parsed=db.get_listing(new)["parsed"],
                                      raw_text=db.get_listing(new)["raw_text"],
                                      photo_hashes=c.groups(new), exclude_id=new)
    assert old in c.named(found)


def test_deleted_photos_no_longer_join_two_brokers_as_one_unit(env):
    """Luật H (db/same_unit.py, kho căn cho khách) cũng đọc photo_hashes: ảnh đã xóa không được ghép căn."""
    from db import same_unit
    pics = c.rid_photos(4)
    mine = c.listing_with_photos(pics)
    theirs = c.listing_with_photos(pics[:2], uid=c.BROKER_B)
    assert same_unit.same_unit(mine, theirs) is True        # 2 shared photos (same_unit.py:134)
    _delete_web(env, mine, [c.entries(mine)[0]["id"], c.entries(mine)[1]["id"]])
    assert same_unit.same_unit(mine, theirs) is False


def test_guard_two_brokers_sharing_kept_photos_stay_one_unit(env):
    from db import same_unit
    pics = c.rid_photos(4)
    mine = c.listing_with_photos(pics)
    theirs = c.listing_with_photos(pics[2:], uid=c.BROKER_B)
    _delete_web(env, mine, [c.entries(mine)[0]["id"]])
    assert same_unit.same_unit(mine, theirs) is True
    assert same_unit.same_unit_groups([mine, theirs]) == [[mine, theirs]] or \
        sorted(map(sorted, same_unit.same_unit_groups([mine, theirs]))) == [sorted([mine, theirs])]
