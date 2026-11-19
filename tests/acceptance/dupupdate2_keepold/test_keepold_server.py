"""DUPUPDATE2 "Bỏ tin mới, giữ căn cũ" + "Căn này vẫn còn trống?" (Khanh 20/11), server + bot rule.

Owner decisions 20/11 (thử Telegram Web, lỗi "khó chịu" số 3, việc b + b2):
  1. A duplicate question can be closed by dropping the new post and keeping the old home as it is.
     It leaves Cần xem; the old home's data does not change.
  2. Before that the broker answers "Căn này vẫn còn trống phải không ạ?": Còn trống -> the old home
     gets confirmed_at = now (db.refresh_listing, audit-logged); Đã thuê -> the old home goes 'rented'
     through the usual status change.
  3. A duplicate with nothing new (no changed field, no empty field to fill, no new photo) is flagged
     ``nothing_new`` by the one rule (db.listing_dupupdate.nothing_new); bot and web ask the question.
  4. "Cập nhật" also stamps confirmed_at (sending the home again confirms it).
One function for bot and web: intake.review_queue.dup_keep_old.

Data: REAL Nhà Tốt posts of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json). The identical pair
is the same ad posted twice (same text, same photo codes). Pair D: 17tr -> 17.5tr, other district/area.
Never import this file outside pytest.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
L4B = HERE.parent / "dupupdate2_l4b"
SEC1 = HERE.parent / "sec1"
for p in (str(L4B), str(SEC1), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401
from rawdesc_harness import BROKER, OTHER  # noqa: E402
from test_l4b_server import PAIR_D, parsed_of, photo_count, pv_of, ADS  # noqa: E402

SAME_AD = "134735742"


def seed(w, ad_id, tag, status="submitted"):
    ad = ADS[ad_id]
    fids = [f"AgKO{tag}{ad_id}_{i}" for i in range(len(ad["dhashes"]))]
    lid = w.db.create_listing(BROKER, raw_text=ad["description"], photo_file_ids=fids,
                              parsed=parsed_of(ad_id), status=status, path=w.path)
    for fid, dh, ph in zip(fids, ad["dhashes"], ad["phashes"]):
        w.db.add_photo_hash(lid, f"telegram:{fid}", dh, ph, path=w.path)
    return lid


def identical(w, new_status="draft"):
    from db import listing_dupupdate as dupupdate
    old_id = seed(w, SAME_AD, "o")
    new_id = seed(w, SAME_AD, "n", status=new_status)
    hold = dupupdate.create_duplicate_hold_once(BROKER, new_id, [old_id])
    assert hold
    return old_id, new_id, hold["token"]


def pair_d(w):
    from db import listing_dupupdate as dupupdate
    old_id = seed(w, PAIR_D[0], "o")
    new_id = seed(w, PAIR_D[1], "n", status="draft")
    hold = dupupdate.create_duplicate_hold_once(BROKER, new_id, [old_id])
    return old_id, new_id, hold["token"]


def age(w, lid, seconds=10 * 86400):
    """Make the old home look confirmed long ago."""
    from contextlib import closing
    with closing(w.db.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = confirmed_at - ?, updated_at = updated_at - ?"
                     " WHERE id = ?", (seconds, seconds, lid))
        conn.commit()
    return w.db.get_listing(lid, path=w.path)["confirmed_at"]


def gone(w, new_id):
    row = w.db.get_listing(new_id, path=w.path)
    return row is None or row["status"] == "deleted"


def in_canxem(w, token):
    code, body = w.call("GET", "/api/canxem", BROKER)
    assert code == 200, body
    return any(str(token) in str(item.get("id")) for item in body["items"])


# ================================================================= 3. the one "nothing new" rule
def test_1_identical_post_is_nothing_new_and_a_real_change_is_not(app):
    old_id, _new, token = identical(app)
    pv = pv_of(token, old_id)
    assert pv["nothing_new"] is True, pv
    assert not pv["change"] and not pv["fill"] and not pv["photos_new"], pv
    old_d, _n, tok_d = pair_d(app)
    assert pv_of(tok_d, old_d)["nothing_new"] is False


def test_1b_web_item_carries_the_flag(app):
    old_id, _new, token = identical(app)
    code, body = app.call("GET", f"/api/canxem/dup/{token}", BROKER)
    assert code == 200, body
    olds = [o for o in body.get("olds") or [] if o.get("id") == old_id]
    assert olds and olds[0]["preview"]["nothing_new"] is True, body.get("olds")


# ================================================================= 1 + 2. keep the old home
def test_2_web_still_free_drops_new_keeps_old_and_stamps_confirmed_at(app):
    old_id, new_id, token = identical(app)
    before = app.db.get_listing(old_id, path=app.path)
    stamped = age(app, old_id)
    assert in_canxem(app, token)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/keepold", BROKER,
                          {"old_id": old_id, "available": True})
    assert code == 200, body
    after = app.db.get_listing(old_id, path=app.path)
    assert after["parsed"] == before["parsed"] and after["raw_text"] == before["raw_text"]
    assert after["status"] == "submitted"
    assert photo_count(app, old_id) == len(ADS[SAME_AD]["dhashes"])
    assert after["confirmed_at"] > stamped + 86400, "Còn trống phải đặt lại confirmed_at"
    assert gone(app, new_id), "tin mới phải bị bỏ"
    assert not in_canxem(app, token), "mục trùng phải rời Cần xem"
    code, _ = app.call("POST", f"/api/canxem/dup/{token}/keepold", BROKER, {"old_id": old_id, "available": True})
    assert code == 409, "bấm lần hai không làm lại"


def test_3_web_rented_marks_old_rented(app):
    old_id, new_id, token = identical(app)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/keepold", BROKER,
                          {"old_id": old_id, "available": False})
    assert code == 200, body
    assert app.db.get_listing(old_id, path=app.path)["status"] == "rented"
    assert gone(app, new_id)


def test_4_bot_equals_web(app):
    from intake import review_queue
    old_id, new_id, token = identical(app)
    done = review_queue.dup_keep_old(BROKER, token, old_id, still_available=False, source="bot")
    assert done.get("ok"), done
    assert app.db.get_listing(old_id, path=app.path)["status"] == "rented"
    assert gone(app, new_id)


def test_5_keepold_with_changes_still_keeps_old_data(app):
    """The link is offered on every L4 screen: the old home keeps its values even when the post differs."""
    old_id, new_id, token = pair_d(app)
    before = app.db.get_listing(old_id, path=app.path)["parsed"]
    code, body = app.call("POST", f"/api/canxem/dup/{token}/keepold", BROKER,
                          {"old_id": old_id, "available": True})
    assert code == 200, body
    assert app.db.get_listing(old_id, path=app.path)["parsed"] == before
    assert gone(app, new_id)


def test_6_bad_body_and_other_broker_change_nothing(app):
    old_id, new_id, token = identical(app)
    for bad in ({"old_id": old_id}, {"old_id": old_id, "available": "yes"}, {"old_id": 5, "available": True}):
        code, _ = app.call("POST", f"/api/canxem/dup/{token}/keepold", BROKER, bad)
        assert code == 400, bad
    code, _ = app.call("POST", f"/api/canxem/dup/{token}/keepold", OTHER, {"old_id": old_id, "available": True})
    assert code == 404
    assert not gone(app, new_id) and in_canxem(app, token)


# ================================================================= 4. "Cập nhật" stamps confirmed_at too
def test_7_update_stamps_confirmed_at(app):
    old_id, _new, token = pair_d(app)
    stamped = age(app, old_id)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/update", BROKER, {"old_id": old_id})
    assert code == 200, body
    assert app.db.get_listing(old_id, path=app.path)["confirmed_at"] > stamped + 86400
