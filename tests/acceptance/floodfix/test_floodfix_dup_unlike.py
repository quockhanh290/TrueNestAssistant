"""FLOODFIX 3 (Khanh duyet 16/11): cau hoi trung da dong vi hai tin khong con giong nhau tra cau dung.

Staging 16/11 (2/8 album that forward tu DanangHomes): bot hoi "Tin nay co ve giong tin ..." luc luu tin, khi
ma anh chua co; anh ve sau (o day: hai dot), recheck_open_duplicate_holds thay tin moi khong con giong tin cu va dong cau hoi
('stale'). Moi gioi bam "Van tao tin moi" thi nhan "Cau hoi khong con dung vi tin da duoc sua" du ho khong sua gi.
Quyet dinh (cach it dung luong nhat; luong nhan tin MG dang dong bang 11/11): nut tra cau "tin moi khong con
giong tin cu, em giu la tin rieng" khi tin moi va tin cu deu con. Tin moi da xoa van tra "Tin nay khong con nua".

Du lieu that tu RID (tests/acceptance/dupfix/fixture_rid302.json, nhu TAIL4): tin moi L176, tin cu ten bang
truong cua L176 nhung anh khac han (mot can that khac). Anh cua tin moi ve hai dot: dot 1 luc hoi, dot 2 sau.
"""
import asyncio
import json
import sys
import types
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_DUPFIX = _HERE.parent / "dupfix"
sys.path.insert(0, str(_DUPFIX))
sys.path.insert(0, str(_HERE.parents[2]))

import db  # noqa: E402
from intake import feat_intake, review_queue  # noqa: E402
from dupfix_common import BROKER, fresh_db  # noqa: E402

_FIX = json.loads((_DUPFIX / "fixture_rid302.json").read_text(encoding="utf-8"))["listings"]
_BY = {x["id"]: x for x in _FIX}
NEW = _BY["L176"]


def _near(a, b):
    return bool(a and b and bin(int(a, 16) ^ int(b, 16)).count("1") <= 5)


def _shared(x, y):
    return sum(1 for p in x["photos"] if any(_near(a, b) for a in p for q in y["photos"] for b in q))


OTHER = next(x for x in _FIX if len(x["photos"]) >= 3 and x["id"] != "L176" and _shared(x, NEW) == 0
             and _shared(NEW, x) == 0)


def _fields(item, **over):
    f = {k: v for k, v in item["fields"].items() if v is not None}
    f.update(over)
    return f


def _add(item, **over):
    return db.create_listing(BROKER, status="submitted", parsed=_fields(item, **over),
                             raw_text=f"FLOODFIX3 fixture {item['id']} " + "x" * 40,
                             photo_file_ids=[f"ff3_{item['id']}_{i}" for i in range(max(1, len(item["photos"])))])


def _photos(lid, item, part):
    for i, (dh, ph) in list(enumerate(item["photos"]))[part]:
        db.add_photo_hash(lid, f"https://example.com/ff3/{item['id']}/{lid}/{i}.jpg", dh, ph)


@pytest.fixture
def scene(monkeypatch, tmp_path):
    """old = a real home with NEW's fields but far photos; new = L176 whose album lands in two parts."""
    fresh_db(monkeypatch, tmp_path)
    assert len(NEW["photos"]) >= 4
    old = _add(OTHER, district=NEW["fields"]["district"], street=NEW["fields"]["street"],
               bedrooms=NEW["fields"]["bedrooms"], price_vnd=NEW["fields"]["price_vnd"],
               property_type=NEW["fields"].get("property_type"))
    _photos(old, OTHER, slice(None))
    new = _add(NEW)
    # save time (write_core): no photo code yet, the fields rule names 'old'
    hold = review_queue.notice_duplicate(BROKER, new)
    assert hold and hold["status"] == "open" and hold["old_ids"] == [old], hold
    _photos(new, NEW, slice(0, 2))                       # part 1 of the album lands
    _photos(new, NEW, slice(2, None))                    # part 2: the rest of the album lands
    assert db.get_duplicate_hold(BROKER, hold["token"])["status"] == "stale", \
        "phep thu khong do duoc gi: anh dot 2 khong dong cau hoi"
    return {"old": old, "new": new, "token": hold["token"]}


def _tap(token, act="save"):
    answers, edits = [], []

    async def answer(text=None, show_alert=False, **k):
        answers.append(text)

    async def edit_message_text(text, **k):
        edits.append(text)

    async def bot_edit(*a, **k):
        edits.append(k.get("text"))
    q = types.SimpleNamespace(from_user=types.SimpleNamespace(id=BROKER), data=f"dup:{act}:{token}",
                              answer=answer, edit_message_text=edit_message_text,
                              message=types.SimpleNamespace(chat_id=BROKER, message_id=77, text="Tin này có vẻ giống",
                                                            text_html="Tin này có vẻ giống"))
    upd = types.SimpleNamespace(callback_query=q, effective_user=q.from_user,
                                effective_chat=types.SimpleNamespace(id=BROKER))
    ctx = types.SimpleNamespace(bot=types.SimpleNamespace(edit_message_text=bot_edit), user_data={},
                                chat_data={}, bot_data={})
    asyncio.run(feat_intake.dup_action_cb(upd, ctx))
    return answers, edits


def test_save_tap_after_the_album_made_the_posts_unlike_says_so(scene):
    answers, edits = _tap(scene["token"])
    assert answers, "nut khong tra loi gi"
    said = answers[0] or ""
    assert "sửa" not in said, f"moi gioi khong sua gi ma bot noi tin da duoc sua: {said!r}"
    assert "không còn giống" in said, said
    assert edits and "không còn giống" in edits[0], edits
    assert db.get_listing(scene["new"])["status"] != "deleted", "tin moi phai duoc giu"


def test_save_tap_uses_the_approved_text(scene):
    answers, edits = _tap(scene["token"])
    assert answers == [feat_intake.DUP_UNLIKE_TEXT], answers      # Khanh duyet nguyen cau 16/11


@pytest.fixture
def old_gone(monkeypatch, tmp_path):
    """FLOODFIX 3b: the question is open (fields rule, no photo yet), then the broker deletes the OLD post."""
    from db import listing_rules
    fresh_db(monkeypatch, tmp_path)
    old = _add(OTHER, district=NEW["fields"]["district"], street=NEW["fields"]["street"],
               bedrooms=NEW["fields"]["bedrooms"], price_vnd=NEW["fields"]["price_vnd"],
               property_type=NEW["fields"].get("property_type"))
    _photos(old, OTHER, slice(None))
    new = _add(NEW)
    hold = review_queue.notice_duplicate(BROKER, new)
    assert hold and hold["old_ids"] == [old], hold
    assert listing_rules.change_listing_status(BROKER, old, "deleted", source="bot")["ok"]
    closed = db.get_duplicate_hold(BROKER, hold["token"])
    assert closed["status"] == "stale" and closed["old_ids"] == [old], \
        f"phep thu khong do duoc gi: xoa tin cu khong dong cau hoi nhu staging ({closed})"
    return {"old": old, "new": new, "token": hold["token"]}


def test_save_tap_after_the_old_post_was_deleted_says_so(old_gone):
    answers, edits = _tap(old_gone["token"])
    said = answers[0] if answers else ""
    assert "sửa" not in (said or ""), f"tin cu da xoa ma bot noi tin da duoc sua: {said!r}"
    assert said == feat_intake.DUP_OLD_GONE_TEXT and "xoá" in said, said
    assert edits and edits[0].endswith(feat_intake.DUP_OLD_GONE_NOTE), edits
    assert db.get_listing(old_gone["new"])["status"] != "deleted", "tin moi phai duoc giu"


def test_gone_new_post_still_says_it_is_gone(scene):
    db.update_listing(scene["new"], status="deleted")
    answers, _ = _tap(scene["token"])
    assert answers and answers[0] == feat_intake.DUP_GONE_TEXT, answers
