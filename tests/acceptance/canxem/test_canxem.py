"""CANXEM acceptance tests (Opus, round 0, 08/11/2026; gate rules G1, G10-G12, R21).

Screen "Cần xem": the broker sees and settles every intake item the bot is holding for him.
Spec: .coord/canxem/spec.md. Owner decisions 07/11 (memory project-canxem-decisions-07-11):
  - entry = one line in "Hôm nay", only when something is held, always first; Today still shows at
    most 3 lines, the lowest one drops;
  - stray photos expire after 3 days like duplicate questions; the "Còn 1 ngày" label shows from
    day 2 (remaining time <= 1 day);
  - mock UI/mock-canxem-2026-11-07 approved: list, entry A1/A2, five detail screens; stray photo with
    no pick = merge disabled; no candidate = only "Tạo tin mới".
  - one shared function per action, bot = web (feedback-bot-web-parity).

Behaviour, not sentences (G10): kinds, ids, counts, HTTP status, DB rows. No Vietnamese sentence is
pinned. Every test is red on main because GET/POST /api/canxem, the review_queue module, the
"canxem" Today item and pages-canxem.js do not exist (and stray questions live only in
ctx.user_data). Tests named test_guard_* check the fixture itself and are green on main.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/canxem -q -p no:cacheprovider
"""
import re
from pathlib import Path

import pytest

import db
from db import today
from cx_harness import DAY, OTHER, OWNER, POST, Harness, core, fold, now

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _kinds(items):
    return sorted((i.get("kind"), str(i.get("id"))) for i in items)


def _not_done(status, body):
    """An action on an item that is already settled, expired or not ours: refused, no effect."""
    return status in (403, 404, 409, 410) and not (isinstance(body, dict) and body.get("ok"))


# =============================================================== 1. what is listed (spec 2)
def test_list_empty_when_nothing_is_held(h):
    status, body = h.web("GET", "/api/canxem")
    assert status == 200, body
    assert body.get("items") == [] and body.get("count") == 0, body


def test_kept_text_post_is_listed_as_hold(h):
    pid = h.kept_text(photos=("a1", "a2"))
    item = h.item("hold", pid)
    assert item, h.items()
    assert item.get("photo_count") == 2, item
    assert item.get("received_at") and item.get("expires_at"), item


def test_kept_photos_without_text_are_listed_as_photohold(h):
    pid = h.kept_photos(photos=("b1", "b2", "b3"))
    item = h.item("photohold", pid)
    assert item and item.get("photo_count") == 3, h.items()
    assert not h.item("hold", pid)


def test_photo_choice_hold_is_listed_as_stray(h):
    hid = h.choice_hold(photos=("c1",))
    item = h.item("stray", hid)
    assert item and item.get("photo_count") == 1, h.items()


def test_bot_stray_question_is_listed_as_stray(h):
    lid = h.listing()
    out = h.stray_question(lid, photos=("s1", "s2"))
    assert any(b.callback_data.startswith("stray:yes:")
               for e in out if e.get("markup") for row in e["markup"].inline_keyboard for b in row), out
    strays = [i for i in h.items() if i.get("kind") == "stray"]
    assert len(strays) == 1 and strays[0].get("photo_count") == 2, h.items()


def test_duplicate_question_on_kept_post_is_listed_once_as_dup(h):
    old = h.listing()
    token, draft_id = h.dup_hold_on_kept(old)
    items = h.items()
    assert [(i["kind"], str(i["id"])) for i in items] == [("dup", token)], items


def test_duplicate_question_on_draft_listing_is_listed_once_as_dup(h):
    old = h.listing()
    token, new_id = h.dup_hold_on_listing(old)
    items = h.items()
    assert [(i["kind"], str(i["id"])) for i in items] == [("dup", token)], items


def test_unsaved_drafts_listed_with_missing_count_published_and_deleted_not(h):
    draft = h.listing(status="draft", drop=("bathrooms", "deposit_months"))
    pending = h.listing(status="pending_info")
    h.listing(status="submitted")
    gone = h.listing(status="draft")
    db.update_listing(gone, status="deleted")
    items = h.items()
    assert _kinds(items) == sorted([("draft", draft), ("draft", pending)]), items
    by_id = {i["id"]: i for i in items}
    assert by_id[draft].get("missing_count") == 2, by_id[draft]


def test_settled_or_expired_duplicate_questions_not_listed(h):
    old = h.listing()
    t1, _ = h.dup_hold_on_kept(old)
    t2, _ = h.dup_hold_on_kept(old, text=POST + " 2")
    db.mark_duplicate_hold(OWNER, t1, status="answered")
    db.mark_duplicate_hold(OWNER, t2, status="expired")
    assert [i for i in h.items() if i.get("kind") == "dup"] == [], h.items()


def test_newest_first_and_count_matches(h):
    a = h.kept_text(text=POST + " A")
    b = h.kept_photos()
    c = h.choice_hold()
    t = now()
    h.sql("UPDATE paste_drafts SET created_at=? WHERE id=?", (t - 3000, a))
    h.sql("UPDATE paste_drafts SET created_at=? WHERE id=?", (t - 2000, b))
    h.sql("UPDATE paste_photo_holds SET created_at=? WHERE id=?", (t - 1000, c))
    status, body = h.web("GET", "/api/canxem")
    assert status == 200 and isinstance(body.get("items"), list), (status, body)
    assert [str(i["id"]) for i in body["items"]] == [c, b, a], body
    assert body.get("count") == 3, body


def test_other_broker_sees_nothing_and_cannot_act(h):
    pid = h.kept_text()
    lid = h.listing(status="draft")
    assert h.items(uid=OTHER) == []
    for kind, raw, action in (("hold", pid, "cancel"), ("draft", lid, "delete")):
        status, body = h.act(kind, raw, action, uid=OTHER)
        assert _not_done(status, body), (kind, status, body)
        status, body = h.web("GET", f"/api/canxem/{kind}/{raw}", uid=OTHER)
        assert status in (403, 404), (kind, status, body)
    assert db.get_paste_draft(pid, broker_id=OWNER)
    assert db.get_listing(lid)["status"] == "draft"


# =============================================================== 2. three days, "Còn 1 ngày" (spec 3)
def test_expiring_soon_flag_from_day_two(h):
    early = h.kept_text(text=POST + " early")
    late = h.kept_text(text=POST + " late")
    t = now()
    h.sql("UPDATE paste_drafts SET created_at=?, expires_at=? WHERE id=?",
          (t - 2 * DAY + 120, t + DAY + 120, early))      # 1 day 23 h 58 min old
    h.sql("UPDATE paste_drafts SET created_at=?, expires_at=? WHERE id=?",
          (t - 2 * DAY - 120, t + DAY - 120, late))       # just over 2 days old
    assert h.item("hold", early).get("expiring_soon") is False
    assert h.item("hold", late).get("expiring_soon") is True


def test_expired_kept_posts_and_photo_holds_are_gone(h):
    hold = h.kept_text()
    photohold = h.kept_photos()
    choice = h.choice_hold()
    t = now()
    h.sql("UPDATE paste_drafts SET expires_at=? WHERE id IN (?, ?)", (t - 1, hold, photohold))
    h.sql("UPDATE paste_photo_holds SET expires_at=? WHERE id=?", (t - 1, choice))
    assert h.items() == []
    status, body = h.act("hold", hold, "merge")
    assert _not_done(status, body), body


def test_duplicate_question_older_than_three_days_is_gone(h):
    old = h.listing()
    token, _ = h.dup_hold_on_kept(old)
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?", (now() - 3 * DAY - 60, token))
    assert [i for i in h.items() if i.get("kind") == "dup"] == []


def test_stray_question_keeps_its_time_and_lives_five_days(h):
    lid = h.listing()
    h.stray_question(lid)
    stray = [i for i in h.items() if i.get("kind") == "stray"][0]
    assert stray.get("received_at") and abs(stray["received_at"] - now()) < 120, stray
    assert abs(stray["expires_at"] - stray["received_at"] - 5 * DAY) < 5, stray
    rq = core()
    later = [i for i in rq.list_items(OWNER, now=now() + 4 * DAY + 60) if i.get("kind") == "stray"]
    assert later and later[0].get("expiring_soon") is True, later
    assert [i for i in rq.list_items(OWNER, now=now() + 5 * DAY + 60) if i.get("kind") == "stray"] == []


def test_expired_stray_is_told_once(h):
    lid = h.listing()
    h.stray_question(lid)
    rq = core()
    told = rq.expire_due(now=now() + 5 * DAY + 60)
    assert any(e.get("broker_id") == OWNER and e.get("kind") == "stray" for e in told), told
    again = rq.expire_due(now=now() + 5 * DAY + 120)
    assert not any(e.get("kind") == "stray" for e in again), again


# =============================================================== 3. actions, bot = web (spec 4, 5)
def test_web_cancel_kept_post_removes_it_and_bot_button_then_does_nothing(h):
    pid = h.kept_text()
    status, body = h.act("hold", pid, "cancel")
    assert status == 200 and body.get("ok") is True, body
    assert db.get_paste_draft(pid, broker_id=OWNER) is None
    assert h.item("hold", pid) is None
    h.tap(OWNER, f"paste:cancel:{pid}")
    assert h.live_listings() == []


def test_bot_cancel_kept_post_removes_it_from_the_screen(h):
    pid = h.kept_text()
    assert h.item("hold", pid)
    h.tap(OWNER, f"paste:cancel:{pid}")
    h.tap(OWNER, f"paste:cancelyes:{pid}")
    assert h.item("hold", pid) is None


def _buttons(entries):
    out = []
    for e in entries:
        markup = e.get("markup")
        for row in (getattr(markup, "inline_keyboard", None) or []):
            out.extend((b.text, b.callback_data) for b in row)
    return out


# TTL5 (13/11): "Hủy bài này" on a kept post / kept photos asks first, in the bot as in the mini app.
@pytest.mark.parametrize("make", ["kept_text", "kept_photos"])
def test_bot_cancel_button_only_asks_then_yes_deletes(h, make):
    pid = getattr(h, make)()
    out = h.tap(OWNER, f"paste:cancel:{pid}")
    assert db.get_paste_draft(pid, broker_id=OWNER) is not None, "deleted before the broker said yes"
    assert h.item("hold" if make == "kept_text" else "photohold", pid)
    buttons = _buttons(out)
    assert ("Có, bỏ", f"paste:cancelyes:{pid}") in buttons, buttons
    assert ("Giữ lại", f"paste:cancelno:{pid}") in buttons, buttons
    assert all(len(d.encode()) <= 64 for _t, d in buttons)
    assert "không lấy lại được" in h.texts(out).lower()
    h.tap(OWNER, f"paste:cancelyes:{pid}")
    assert db.get_paste_draft(pid, broker_id=OWNER) is None


def test_bot_cancel_then_keep_leaves_the_post_untouched(h):
    pid = h.kept_text()
    h.tap(OWNER, f"paste:cancel:{pid}")
    out = h.tap(OWNER, f"paste:cancelno:{pid}")
    assert db.get_paste_draft(pid, broker_id=OWNER) is not None
    assert h.item("hold", pid)
    assert ("Hủy bài này", f"paste:cancel:{pid}") in _buttons(out), _buttons(out)


def test_bot_cancel_confirm_of_someone_elses_post_deletes_nothing(h):
    pid = h.kept_text()
    h.broker(OWNER + 1)
    h.tap(OWNER + 1, f"paste:cancelyes:{pid}")
    h.tap(OWNER + 1, f"paste:cancel:{pid}")
    assert db.get_paste_draft(pid, broker_id=OWNER) is not None


def test_expiry_never_asks_the_broker(h):
    pid = h.kept_text()
    rq = core()
    rq.expire_due(now=now() + 5 * DAY + 60)       # machine expiry: no question, no confirm step
    assert rq.expiry_notice(2) == "2 tin chờ đã hết hạn, em đã bỏ rồi ạ."
    assert db.get_paste_draft(pid, broker_id=OWNER, now=now() + 5 * DAY + 60) is None


def test_kept_post_and_photos_live_five_days(h):
    pid = h.kept_text()
    row = db.get_paste_draft(pid, broker_id=OWNER)
    assert abs(row["expires_at"] - row["created_at"] - 5 * DAY) < 5, row
    assert db.PASTE_DRAFT_TTL == 5 * DAY
    assert core().DUP_TTL == 3 * DAY, "duplicate questions keep 3 days"


def test_mini_app_cancel_buttons_ask_through_confirm():
    src = (V2 / "pages-canxem.js").read_text(encoding="utf-8")
    for needle in ("ask('Hủy bài này?", "ask('Hủy các ảnh đang chờ?"):
        assert needle in src, needle


def test_web_merge_kept_post_with_photos_makes_one_unsaved_listing(h):
    pid = h.kept_text(photos=("m1", "m2"))
    status, body = h.act("hold", pid, "merge")
    assert status == 200 and body.get("ok") is True, body
    lid = body.get("listing_id")
    listing = db.get_listing(lid)
    assert listing and listing["broker_id"] == OWNER, body
    assert str(body.get("open") or "").rstrip("/") == f"/listings/{lid}", body   # owner 8/11 Q2
    assert listing["status"] in ("draft", "pending_info"), listing["status"]
    assert "Sơn Trà" in (listing.get("raw_text") or ""), listing.get("raw_text")
    assert h.photo_count(lid) == 2
    assert db.get_paste_draft(pid, broker_id=OWNER) is None
    # second surface: a repeat on the web and the old bot merge button make nothing more
    status, body = h.act("hold", pid, "merge")
    assert _not_done(status, body), body
    assert len(h.live_listings()) == 1


def test_web_text_for_photohold_makes_one_unsaved_listing_with_those_photos(h):
    pid = h.kept_photos(photos=("t1", "t2", "t3"))
    status, body = h.act("photohold", pid, "text", {"text": POST})
    assert status == 200 and body.get("ok") is True, body
    lid = body.get("listing_id")
    assert db.get_listing(lid)["status"] in ("draft", "pending_info")
    assert h.photo_count(lid) == 3
    assert db.get_paste_draft(pid, broker_id=OWNER) is None
    assert h.item("photohold", pid) is None


def test_web_text_for_photohold_refuses_empty_text(h):
    pid = h.kept_photos()
    status, body = h.act("photohold", pid, "text", {"text": "   "})
    assert status == 400 and not body.get("ok"), body
    assert db.get_paste_draft(pid, broker_id=OWNER)


def test_web_cancel_photohold(h):
    pid = h.kept_photos()
    status, body = h.act("photohold", pid, "cancel")
    assert status == 200 and body.get("ok") is True, body
    assert h.items() == []


def test_bot_stray_detail_offers_the_suggested_listing_first(h):
    lid = h.listing()
    h.stray_question(lid)
    stray = [i for i in h.items() if i.get("kind") == "stray"][0]
    status, detail = h.web("GET", f"/api/canxem/stray/{stray['id']}")
    assert status == 200, detail
    cands = detail.get("candidates")
    assert isinstance(cands, list) and cands and str(cands[0].get("id")) == lid, detail
    assert len(cands) <= 3, cands


def test_web_attach_stray_then_bot_yes_does_not_attach_twice(h):
    lid = h.listing(photos=3)
    h.stray_question(lid, photos=("y1", "y2"))
    stray = [i for i in h.items() if i.get("kind") == "stray"][0]
    status, body = h.act("stray", stray["id"], "attach", {"target_kind": "listing", "target_id": lid})
    assert status == 200 and body.get("ok") is True, body
    assert h.photo_count(lid) == 5
    h.tap(OWNER, f"stray:yes:{lid}")              # same ctx: the old in-chat button
    assert h.photo_count(lid) == 5
    assert [i for i in h.items() if i.get("kind") == "stray"] == []


def test_bot_stray_yes_works_after_restart_and_clears_the_screen(h):
    lid = h.listing(photos=1)
    h.stray_question(lid, photos=("r1",))
    h.ctx(OWNER, fresh=True)                       # bot restarted: no user_data
    h.tap(OWNER, f"stray:yes:{lid}")
    assert h.photo_count(lid) == 2
    assert [i for i in h.items() if i.get("kind") == "stray"] == []


def test_web_attach_stray_needs_a_target(h):
    hid = h.choice_hold()
    status, body = h.act("stray", hid, "attach", {})
    assert status == 400 and not body.get("ok"), body
    assert h.item("stray", hid)


def test_web_attach_choice_hold_to_listing(h):
    lid = h.listing(photos=2)
    hid = h.choice_hold(photos=("l1", "l2"))
    status, body = h.act("stray", hid, "attach", {"target_kind": "listing", "target_id": lid})
    assert status == 200 and body.get("ok") is True, body
    assert h.photo_count(lid) == 4
    assert db.peek_held_photos(OWNER, hid) is None
    h.tap(OWNER, f"paste:list:{lid}:{hid}")        # the old in-chat button
    assert h.photo_count(lid) == 4


def test_web_attach_choice_hold_to_kept_text_makes_listing(h):
    pid = h.kept_text()
    hid = h.choice_hold(photos=("k1", "k2"))
    status, body = h.act("stray", hid, "attach", {"target_kind": "hold", "target_id": pid})
    assert status == 200 and body.get("ok") is True, body
    lid = body.get("listing_id")
    assert lid and h.photo_count(lid) == 2, body
    assert db.get_paste_draft(pid, broker_id=OWNER) is None
    assert h.items() == [] or all(i.get("kind") == "draft" for i in h.items()), h.items()


def test_web_attach_refuses_other_brokers_target(h):
    foreign = h.listing(uid=OTHER, photos=1)
    hid = h.choice_hold()
    status, body = h.act("stray", hid, "attach", {"target_kind": "listing", "target_id": foreign})
    assert _not_done(status, body) or status == 400, body
    assert h.photo_count(foreign) == 1
    assert h.item("stray", hid)


def test_web_new_from_stray_keeps_photos_as_photohold(h):
    hid = h.choice_hold(photos=("n1", "n2"))
    status, body = h.act("stray", hid, "new")
    assert status == 200 and body.get("ok") is True, body
    items = h.items()
    assert [i.get("kind") for i in items] == ["photohold"], items
    assert items[0].get("photo_count") == 2
    h.tap(OWNER, f"paste:new:{hid}")               # old in-chat button: no second copy
    assert len(h.items()) == 1


def _open_conflicts(h, lid):
    """Open Đổi/Giữ questions of a listing; the table is created lazily, so no table means none."""
    if not h.rows("SELECT name FROM sqlite_master WHERE type='table' AND name='listing_supplement_conflicts'"):
        return []
    return sorted(r["field"] for r in h.rows(
        "SELECT field FROM listing_supplement_conflicts WHERE listing_id=? AND status='open'", (lid,)))


def test_web_dup_update_does_what_the_bot_button_does_once(h):
    """DUPUPDATE2 L3 (988e57cf, 20/11): "Cập nhật căn cũ" takes the new post: the new photo is added, the
    new price (13tr) replaces the old one with no Đổi/Giữ question left open, no second listing, once only."""
    old = h.listing(photos=2)
    token, _ = h.dup_hold_on_kept(old, text=POST.replace("12tr", "13tr"), photos=("u1",))
    status, detail = h.web("GET", f"/api/canxem/dup/{token}")
    assert status == 200 and detail.get("old", {}).get("id") == old, detail
    status, body = h.act("dup", token, "update", {"old_id": old})
    assert status == 200 and body.get("ok") is True, body
    assert db.get_duplicate_hold(OWNER, token)["status"] != "open"
    assert len(h.live_listings()) == 1
    assert h.photo_count(old) == 3
    assert db.get_listing(old)["parsed"].get("price_vnd") == 13_000_000
    assert _open_conflicts(h, old) == []
    h.tap(OWNER, f"dup:update:{token}:{old}")      # old in-chat button: nothing more
    assert len(h.live_listings()) == 1 and h.photo_count(old) == 3
    assert db.get_listing(old)["parsed"].get("price_vnd") == 13_000_000
    assert _open_conflicts(h, old) == []
    assert [i for i in h.items() if i.get("kind") == "dup"] == []


def test_control_bot_dup_update_baseline(h):
    """Control: the bot button outcome the web action must equal (see test above): new photo, new price, no question."""
    old = h.listing(photos=2)
    token, _ = h.dup_hold_on_kept(old, text=POST.replace("12tr", "13tr"), photos=("u1",))
    h.tap(OWNER, f"dup:update:{token}:{old}")
    assert h.photo_count(old) == 3 and len(h.live_listings()) == 1
    assert db.get_listing(old)["parsed"].get("price_vnd") == 13_000_000
    assert _open_conflicts(h, old) == []


def test_web_dup_new_creates_second_listing_once(h):
    old = h.listing()
    token, _ = h.dup_hold_on_kept(old, photos=("w1", "w2"))
    status, body = h.act("dup", token, "new")
    assert status == 200 and body.get("ok") is True, body
    new_id = body.get("listing_id")
    assert new_id and new_id != old and db.get_listing(new_id)["broker_id"] == OWNER, body
    assert len(h.live_listings()) == 2
    status, body = h.act("dup", token, "new")
    assert _not_done(status, body), body
    assert len(h.live_listings()) == 2


def test_bot_dup_save_clears_the_question_from_the_screen(h):
    """Measured on main b2d2f4e: after a restart, [Vẫn tạo tin mới] creates the listing but leaves
    listing_duplicate_holds.status 'open'; the screen would keep showing a settled question."""
    old = h.listing()
    token, _ = h.dup_hold_on_kept(old, photos=("v1",))
    h.ctx(OWNER, fresh=True)
    h.tap(OWNER, "dup:save")
    assert len(h.live_listings()) == 2
    assert db.get_duplicate_hold(OWNER, token)["status"] != "open"
    assert [i for i in h.items() if i.get("kind") == "dup"] == []


def test_web_delete_draft(h):
    lid = h.listing(status="draft")
    status, body = h.act("draft", lid, "delete")
    assert status == 200 and body.get("ok") is True, body
    assert db.get_listing(lid)["status"] == "deleted"
    assert h.items() == []


def test_control_web_delete_refuses_a_published_listing(h):
    lid = h.listing(status="submitted")
    status, body = h.act("draft", lid, "delete")
    assert _not_done(status, body) or status == 400, body
    assert db.get_listing(lid)["status"] == "submitted"


def test_draft_detail_names_missing_fields_and_opens_the_existing_form(h):
    lid = h.listing(status="draft", drop=("bathrooms",))
    status, detail = h.web("GET", f"/api/canxem/draft/{lid}")
    assert status == 200, detail
    assert [m.get("field") for m in detail.get("missing") or []] == ["bathrooms"], detail
    assert str(detail.get("form") or "").startswith(f"/listings/{lid}/edit"), detail


def test_shared_functions_are_what_bot_and_web_call():
    """Spec 4: one function per action; the bot handlers and the web API both go through it."""
    rq = core()
    for name in ("list_items", "get_item", "cancel", "merge", "add_text", "attach", "make_new",
                 "dup_update", "dup_new", "delete_draft", "expire_due"):
        assert callable(getattr(rq, name, None)), name
    api_src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "webapp").glob("*.py"))
    bot_src = (ROOT / "intake/feat_intake.py").read_text(encoding="utf-8")
    assert "review_queue" in api_src and "review_queue" in bot_src


# =============================================================== 4. "Hôm nay" line (spec 6)
def _three_line_today(h):
    stale = h.listing()
    t = now()
    for col in ("created_at", "updated_at", "confirmed_at"):
        try:
            h.sql(f"UPDATE tg_listings SET {col}=? WHERE id=?", (t - 20 * DAY, stale))
        except Exception:
            pass
    h.listing(drop=("bathrooms",))
    cid = db.create_client(OWNER, name="Lan Theo Doi", requirements={"bedrooms": 2})
    for col in ("created_at", "last_contact_at"):
        try:
            h.sql(f"UPDATE clients SET {col}=? WHERE id=?", (t - 10 * DAY, cid))
        except Exception:
            pass


def test_guard_bot_menu_shows_today_lines(h):
    _three_line_today(h)
    menu = fold(h.menu_text())
    assert all(fold(i["label"]) in menu for i in today.today_items(OWNER)), menu


def test_guard_fixture_gives_three_today_lines(h):
    _three_line_today(h)
    assert [i["kind"] for i in today.today_items(OWNER)] == ["stale", "missing_info", "followup"]


def test_control_today_has_no_canxem_line_when_nothing_is_held(h):
    _three_line_today(h)
    assert "canxem" not in [i["kind"] for i in today.today_items(OWNER)]


def test_today_line_alone_counts_items_and_opens_the_screen(h):
    h.kept_text()
    h.kept_photos()
    items = today.today_items(OWNER)
    assert [i["kind"] for i in items] == ["canxem"], items
    assert items[0].get("target") == "/canxem", items[0]
    assert items[0].get("count") == 2 and "2" in items[0].get("label", ""), items[0]


def _viewings_today(h, n):
    """n viewings later in today's Vietnam day (db/today.py:224-230 counts any not done/cancelled)."""
    import datetime as dt
    from db import vntime
    now_vn = vntime.now()
    start = vntime.to_ts(dt.datetime(now_vn.year, now_vn.month, now_vn.day))
    for k in range(n):
        db.create_viewing(OWNER, client_name=f"Khach Xem {k}", scheduled_at=start + 3600 * (20 + k))


# Owner 8/11 (Q8): the canxem line takes one of the 3 slots and the LOWEST-PRIORITY line drops. The
# priority is the one db/today.py:206-276 already applies: stale (:259) and missing_info (:264) reserve
# their slot ahead of viewings (:231-233); followup only fills what is left (:266-269). So with the
# canxem line the same rule runs on 2 slots.
def test_today_line_first_and_followup_drops_before_reserved_lines(h):
    _three_line_today(h)
    assert [i["kind"] for i in today.today_items(OWNER)] == ["stale", "missing_info", "followup"]
    h.kept_text()
    assert [i["kind"] for i in today.today_items(OWNER)] == ["canxem", "stale", "missing_info"]


def test_today_line_keeps_reserved_stale_line_and_drops_a_viewing(h):
    _viewings_today(h, 3)
    stale = h.listing()
    for col in ("created_at", "updated_at", "confirmed_at"):
        try:
            h.sql(f"UPDATE tg_listings SET {col}=? WHERE id=?", (now() - 20 * DAY, stale))
        except Exception:
            pass
    assert [i["kind"] for i in today.today_items(OWNER)] == ["viewing", "viewing", "stale"]
    h.kept_text()
    assert [i["kind"] for i in today.today_items(OWNER)] == ["canxem", "viewing", "stale"]


def test_today_line_same_on_bot_menu_and_web(h):
    h.kept_text()
    shared_items = today.today_items(OWNER)
    assert shared_items and shared_items[0]["kind"] == "canxem", shared_items
    shared = shared_items[0]
    status, body = h.web("GET", "/api/today")
    assert status == 200 and (body.get("today_items") or [{}])[0].get("kind") == "canxem", body
    assert fold(shared["label"]) in fold(h.menu_text())


# =============================================================== 5. page rules (spec 7, CLAUDE.md gate)
def _page():
    path = V2 / "pages-canxem.js"
    assert path.exists(), "webapp/static/v2/pages-canxem.js missing (spec 7)"
    return path.read_text(encoding="utf-8")


def test_page_routes_list_and_detail_two_taps_from_hub():
    src = _page()
    assert re.search(r"route\(\s*['\"]/canxem['\"]", src), "list route /canxem"
    assert re.search(r"route\(\s*['\"]/canxem/:", src), "detail route /canxem/:kind/:id"
    index = (V2 / "index.html").read_text(encoding="utf-8")
    assert "pages-canxem.js" in index
    api = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "/api/canxem" in api


def test_page_follows_ui_layer_rules():
    src = _page()
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), "hex colour outside tokens.css"
    for banned in ("fetch(", "window.Telegram", "location.search", "location.href"):
        assert banned not in src, banned
    assert "UI.load(" in src, "four states come from UI.load (loading/empty/error/401)"
    assert "PF.confirm(" in src, "irreversible actions ask again via the platform layer (rule A12)"


# =============================================================== 6. owner decisions 8/11
def test_q1_old_draft_is_never_expired_only_listed(h):
    """Q1: drafts do not expire (no 'giữ tới'), even 10 days old; expire_due never touches them."""
    lid = h.listing(status="draft")
    h.sql("UPDATE tg_listings SET created_at=?, updated_at=? WHERE id=?",
          (now() - 10 * DAY, now() - 10 * DAY, lid))
    item = h.item("draft", lid)
    assert item and item.get("expires_at") is None and item.get("expiring_soon") is False, item
    core().expire_due(now=now() + 30 * DAY)
    assert db.get_listing(lid)["status"] == "draft"
    assert h.item("draft", lid)


def test_q4_bot_new_from_stray_keeps_photos_waiting_for_text(h):
    """Q4: bot [Tin mới] on a stray photo keeps it as a photo-first kept post, like the web."""
    lid = h.listing(photos=1)
    h.stray_question(lid, photos=("q1", "q2"))
    h.tap(OWNER, f"stray:new:{lid}")
    kept = [r for r in db.list_paste_drafts(OWNER)
            if not (r.get("raw_text") or "").strip() and len(r.get("photo_file_ids") or []) == 2]
    assert len(kept) == 1, db.list_paste_drafts(OWNER)
    assert h.photo_count(lid) == 1
    assert [i.get("kind") for i in h.items()] == ["photohold"], h.items()


def test_q7_startapp_cx_opens_the_screen():
    """Q7 (rule B16): startapp code 'cx' maps to /canxem in the router's start_param map."""
    src = (V2 / "router.js").read_text(encoding="utf-8")
    assert re.search(r"\bcx\s*:\s*['\"]/canxem['\"]", src), "router.js fromStartParam needs cx: '/canxem'"
