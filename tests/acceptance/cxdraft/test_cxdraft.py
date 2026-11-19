"""CXDRAFT acceptance tests (Opus, round 0, 08/11/2026; gate rules G1, G10-G12, R21).

Spec: .coord/cxdraft/spec.md. Owner decision 08/11: a draft on the "Cần xem" screen that is the SAME home
as one the broker already has is shown like a duplicate question (old card + [Giữ làm căn mới] /
[Cập nhật căn cũ]); otherwise it stays [Xóa nháp] / [Mở form xác nhận]. Sameness = the DUPUPDATE rule
db.find_duplicate_listing, one function for bot and web (memory: bot = mini app).

Behaviour, not sentences (G10): ids, keys, HTTP status, DB rows. Reuses the CANXEM harness (real HTTP
server, fresh temporary SQLite per test, never broker_bot.db). Tests named test_control_* pin today's
behaviour and are green on main. Never import this file outside pytest.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/cxdraft -q -p no:cacheprovider
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

import db  # noqa: E402
import db.listing_dupupdate as dupupdate  # noqa: E402
import db.listings  # noqa: E402
from media import listing_photos  # noqa: E402
from cx_harness import FULL_PARSED, OTHER, OWNER, Harness  # noqa: E402
import itertools  # noqa: E402

V2 = ROOT / "webapp" / "static" / "v2"

# 64-bit hex photo hashes: A/B/C are >= 32 bits apart (DUPUPDATE treats <= 5 as the same photo).
H_A, H_B, H_C = "0f0f0f0f0f0f0f0f", "00ff00ff00ff00ff", "ffffffffffffffff"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    # DUPFIX L2: a fields-only duplicate needs the street on both sides, so the old home gets one.
    plain_listing = harness.listing
    harness.listing = lambda *a, **kw: plain_listing(*a, **{"street": STREET, **kw})
    return harness


def _not_done(status, body):
    return status in (400, 403, 404, 409, 410) and not (isinstance(body, dict) and body.get("ok"))


def _draft_item(h, lid, uid=OWNER):
    item = h.item("draft", lid, uid=uid)
    assert item is not None, ("a draft must stay listed as kind 'draft' (spec 3)", h.items(uid))
    return item


def _detail(h, lid, uid=OWNER):
    status, detail = h.web("GET", f"/api/canxem/draft/{lid}", uid=uid)
    assert status == 200, (status, detail)
    return detail


def _old_of(detail):
    old = detail.get("old")
    return old.get("id") if isinstance(old, dict) else None


_SEQ = itertools.count(1)
STREET = "Đường Hồ Nghinh"


def _draft(h, uid=OWNER, photos=1, raw="Nhà mới Sơn Trà 2PN, gửi lại", **over):
    """A draft whose photos have their OWN file ids (h.listing reuses lp0.. which would make the
    old home skip them by file id and hide the hash rule)."""
    parsed = dict(FULL_PARSED, street=STREET)
    parsed.update(over)
    parsed = {k: v for k, v in parsed.items() if v is not None}
    n = next(_SEQ)
    return db.create_listing(uid, status="draft", parsed=parsed, raw_text=raw,
                             photo_file_ids=[f"dn{n}_{i}" for i in range(photos)])


def _similar_draft(h, uid=OWNER, **over):
    """Same home as h.listing(): Sơn Trà, 2PN, price within 10% (DUPUPDATE fields rule)."""
    over.setdefault("price_vnd", 12_500_000)
    return _draft(h, uid, **over)


def _different_draft(h, uid=OWNER):
    return _draft(h, uid, raw="Nhà phố Hải Châu 3PN rộng",
                  district="Hải Châu", bedrooms=3, price_vnd=25_000_000)


def _open_conflicts(h, lid):
    if not h.rows("SELECT name FROM sqlite_master WHERE name='listing_supplement_conflicts'", ()):
        return []       # DUPUPDATE2 L3: no conflict was ever written, so the table may not exist
    return sorted(r["field"] for r in h.rows(
        "SELECT field FROM listing_supplement_conflicts WHERE listing_id=? AND status='open'", (lid,)))


def _with_hashes(lid, pairs):
    """Give each photo a public web_url and store its hash under that url, like photo_store.py:111."""
    row = db.get_listing(lid)
    entries = listing_photos.list_entries(row)
    for entry, value in zip(entries, pairs):
        url = f"https://img.example/{lid.replace(':', '_')}/{entry['id']}.jpg"
        entries = listing_photos.set_web_url(entries, entry["id"], url)
        db.update_listing(lid, photos=entries)
        db.add_photo_hash(lid, url, value)


# =============================================================== 1. what is shown (spec 1, 3)
def test_similar_draft_shows_old_card_and_dup_buttons(h):
    old = h.listing()
    lid = _similar_draft(h)
    item = _draft_item(h, lid)
    assert item.get("old_id") == old, item
    detail = _detail(h, lid)
    assert _old_of(detail) == old, detail
    assert old in (detail.get("old_ids") or []), detail
    assert "price_vnd" in (detail.get("diff") or []), detail
    # the form stays reachable for [Giữ làm căn mới]
    assert str(detail.get("form") or "").startswith(f"/listings/{lid}/edit"), detail


def test_control_different_draft_stays_as_today(h):
    h.listing()
    lid = _different_draft(h)
    item = _draft_item(h, lid)
    assert not item.get("old_id"), item
    status, detail = h.web("GET", f"/api/canxem/draft/{lid}")
    assert status == 200 and not _old_of(detail), detail
    assert str(detail.get("form") or "").startswith(f"/listings/{lid}/edit"), detail


def test_different_draft_has_explicit_null_old(h):
    """Spec 3: the key is always present, null when no home matches (the page branches on it)."""
    h.listing()
    lid = _different_draft(h)
    item = _draft_item(h, lid)
    assert "old_id" in item and item["old_id"] is None, item
    detail = _detail(h, lid)
    assert "old" in detail and detail["old"] is None, detail


def test_same_home_of_another_broker_is_never_shown(h):
    h.listing(uid=OTHER)
    lid = _similar_draft(h)
    item = _draft_item(h, lid)
    assert "old_id" in item and item["old_id"] is None, item
    detail = _detail(h, lid)
    assert "old" in detail and detail["old"] is None, detail


def test_rented_old_counts_deleted_old_does_not(h):
    """Spec 1: candidate set = DUPUPDATE's (rented counts, deleted never)."""
    rented = h.listing(status="rented")
    lid = _similar_draft(h)
    assert _draft_item(h, lid).get("old_id") == rented, h.items()
    db.update_listing(rented, status="deleted")
    item = _draft_item(h, lid)
    assert "old_id" in item and item["old_id"] is None, item


def _older_newer(h, older, newer):
    t = h.rows("SELECT created_at FROM tg_listings WHERE id=?", (newer,))[0]["created_at"]
    h.sql("UPDATE tg_listings SET created_at=? WHERE id=?", (t - 3600, older))


def test_q1_two_drafts_alike_ask_once_on_the_newer(h):
    """Khanh 08/11 Q1: drafts are merged too; only the NEWER draft asks, pointing at the OLDER one."""
    older = _similar_draft(h, price_vnd=12_000_000)
    newer = _similar_draft(h)
    _older_newer(h, older, newer)
    assert _draft_item(h, newer).get("old_id") == older, h.items()
    item = _draft_item(h, older)
    assert "old_id" in item and item["old_id"] is None, ("the question shows on one item only", item)
    detail = _detail(h, newer)
    assert _old_of(detail) == older and detail["old"].get("status") in ("draft", "pending_info"), detail


def test_published_home_wins_over_another_draft(h):
    """Khanh 08/11: a draft like both a published home and an older draft is offered the published one."""
    published = h.listing()
    older = _similar_draft(h, price_vnd=12_000_000)
    newer = _similar_draft(h)
    _older_newer(h, older, newer)
    assert _draft_item(h, newer).get("old_id") == published, h.items()
    assert _draft_item(h, older).get("old_id") == published, h.items()


def test_merge_into_older_draft_never_publishes_it_and_opens_its_form(h):
    """Khanh 08/11: [Gộp vào nháp kia] = dup_update rules into draft B (new photos added, differing
    price not overwritten, missing field filled), A deleted + duplicate_of=B, then B's confirm form.
    B stays unpublished even when the merge fills its last missing field."""
    older = _draft(h, photos=2, raw="Nháp cũ Sơn Trà 2PN", bathrooms=None)
    h.sql("UPDATE tg_listings SET status='pending_info' WHERE id=?", (older,))
    newer = _similar_draft(h, price_vnd=12_500_000)
    _older_newer(h, older, newer)
    assert db.get_listing(older)["parsed"].get("bathrooms") in (None, ""), "fixture: B lacks bathrooms"
    status, body = h.act("draft", newer, "update", {"old_id": older})
    assert status == 200 and body.get("ok") is True, (status, body)
    b = db.get_listing(older)
    assert b["status"] in ("draft", "pending_info"), ("the merge published draft B", b["status"])
    assert h.photo_count(older) == 3
    # DUPUPDATE2 L3 (19/11): with no accept_fields the app update = "Cập nhật tất cả" (bot = web,
    # the Đổi/Giữ chain is gone): the new price is taken, no conflict is left open.
    assert b["parsed"].get("price_vnd") == 12_500_000
    assert "price_vnd" not in _open_conflicts(h, older)
    assert b["parsed"].get("bathrooms") == 1, b["parsed"]
    a = db.get_listing(newer)
    assert a["status"] == "deleted" and a.get("duplicate_of") == older, a
    assert str(body.get("open") or "").startswith(f"/listings/{older}/edit"), body
    item = _draft_item(h, older)
    assert "old_id" in item and item["old_id"] is None, item


def test_keep_separate_draft_is_not_asked_again(h):
    older = _similar_draft(h, price_vnd=12_000_000)
    newer = _similar_draft(h)
    _older_newer(h, older, newer)
    status, body = h.act("draft", newer, "keep")
    assert status == 200 and str(body.get("open") or "").startswith(f"/listings/{newer}/edit"), body
    for lid in (newer, older):
        item = _draft_item(h, lid)
        assert "old_id" in item and item["old_id"] is None, item
        assert db.get_listing(lid)["status"] == "draft"


def test_photo_match_found_through_stored_hashes(h):
    old = h.listing(photos=2, raw="Tin cũ chữ khác hẳn")
    _with_hashes(old, (H_A, H_B))
    lid = _draft(h, photos=3, raw="Tin mới chữ khác nữa",
                 district="Hải Châu", price_vnd=40_000_000)   # fields alone would not match
    _with_hashes(lid, (H_A, H_B, H_C))
    detail = _detail(h, lid)
    assert _old_of(detail) == old and detail.get("match_by") == "photo", detail


# =============================================================== 2. one rule (spec 1)
def _spy(monkeypatch, result=None, passthrough=True):
    calls = []
    real = db.find_duplicate_listing

    def spy(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs) if passthrough else result
    monkeypatch.setattr(db, "find_duplicate_listing", spy)
    monkeypatch.setattr(db.listings, "find_duplicate_listing", spy)
    return calls


def test_screen_asks_the_dupupdate_function(h, monkeypatch):
    h.listing()
    lid = _similar_draft(h)
    calls = _spy(monkeypatch)
    h.items()
    mine = [kw for args, kw in calls if kw.get("exclude_id") == lid]
    assert mine, ("Cần xem must call db.find_duplicate_listing for the draft (spec 1)", calls)
    assert all((args[0] if args else kw.get("broker_id")) == OWNER
               for args, kw in calls if kw.get("exclude_id") == lid), calls


def test_no_second_rule_when_the_function_says_no_match(h, monkeypatch):
    h.listing()
    lid = _similar_draft(h)
    calls = _spy(monkeypatch, result=None, passthrough=False)
    item = _draft_item(h, lid)
    assert calls, "the shared function was not called"
    assert "old_id" in item and item["old_id"] is None, ("a match was found outside the shared rule", item)


def test_control_bot_paths_call_the_same_function():
    """Green on main: the bot forward path and the save path use db.find_duplicate_listing."""
    for rel in ("intake/feat_intake.py", "listings/write_core.py", "db/paste_drafts.py"):
        assert "find_duplicate_listing(" in (ROOT / rel).read_text(encoding="utf-8"), rel


# =============================================================== 3. [Cập nhật căn cũ] (spec 2)
def test_update_old_adds_new_photo_keeps_price_and_clears_draft(h):
    old = h.listing(photos=2)
    lid = _similar_draft(h, price_vnd=13_000_000)
    status, body = h.act("draft", lid, "update", {"old_id": old})
    assert status == 200 and body.get("ok") is True, (status, body)
    assert h.photo_count(old) == 3
    # DUPUPDATE2 L3 (19/11): app update = "Cập nhật tất cả" -> new price, no open conflict.
    assert db.get_listing(old)["parsed"].get("price_vnd") == 13_000_000
    assert "price_vnd" not in _open_conflicts(h, old)
    draft = db.get_listing(lid)
    assert draft["status"] == "deleted" and draft.get("duplicate_of") == old, draft
    assert [r["id"] for r in h.live_listings()] == [old]
    assert h.items() == [], h.items()
    assert str(body.get("open") or "") == f"/listings/{old}", body


def test_update_old_does_not_copy_photos_the_old_home_already_has(h):
    """Same photos (by stored hash) are skipped exactly like the bot path; only the new one is added."""
    old = h.listing(photos=2, raw="Tin cũ chữ khác hẳn")
    _with_hashes(old, (H_A, H_B))
    lid = _draft(h, photos=3, raw="Tin mới chữ khác nữa", price_vnd=13_000_000)
    _with_hashes(lid, (H_A, H_B, H_C))
    status, body = h.act("draft", lid, "update", {"old_id": old})
    assert status == 200 and body.get("ok") is True, (status, body)
    assert h.photo_count(old) == 3, listing_photos.list_entries(db.get_listing(old))


def test_update_old_reopens_a_rented_home_like_dupupdate(h):
    old = h.listing(status="rented")
    lid = _similar_draft(h)
    status, body = h.act("draft", lid, "update", {"old_id": old})
    assert status == 200 and body.get("ok") is True, (status, body)
    assert db.get_listing(old)["status"] == "submitted"


def test_update_refuses_foreign_or_wrong_target_and_changes_nothing(h):
    old = h.listing(photos=2)
    foreign = h.listing(uid=OTHER, photos=2)
    lid = _similar_draft(h)
    assert _old_of(_detail(h, lid)) == old, "precondition: the draft is offered its old home"
    status, body = h.act("draft", lid, "update", {"old_id": foreign})
    assert _not_done(status, body), (status, body)
    status, body = h.act("draft", lid, "update", {"old_id": old}, uid=OTHER)
    assert _not_done(status, body), (status, body)
    assert db.get_listing(lid)["status"] == "draft"
    assert h.photo_count(old) == 2 and h.photo_count(foreign) == 2


def test_update_twice_or_on_a_different_draft_is_refused(h):
    old = h.listing(photos=2)
    lid = _similar_draft(h)
    status, body = h.act("draft", lid, "update", {"old_id": old})
    assert status == 200, body
    status, body = h.act("draft", lid, "update", {"old_id": old})
    assert _not_done(status, body), (status, body)
    other = _different_draft(h)
    status, body = h.act("draft", other, "update", {"old_id": old})
    assert _not_done(status, body), (status, body)
    assert db.get_listing(other)["status"] == "draft" and h.photo_count(old) == 3


# =============================================================== 4. [Giữ làm căn mới] (spec 2)
def test_keep_opens_form_and_is_never_asked_again(h):
    old = h.listing()
    lid = _similar_draft(h)
    twin = _similar_draft(h, price_vnd=12_200_000)
    status, body = h.act("draft", lid, "keep")
    assert status == 200 and body.get("ok") is True, (status, body)
    assert str(body.get("open") or "").startswith(f"/listings/{lid}/edit"), body
    assert db.get_listing(lid)["status"] == "draft"
    item = _draft_item(h, lid)
    assert "old_id" in item and item["old_id"] is None, item
    detail = _detail(h, lid)
    assert "old" in detail and detail["old"] is None, detail
    # only this draft was answered
    assert _draft_item(h, twin).get("old_id") == old
    assert len(h.live_listings()) == 3


def test_answered_bot_question_is_not_asked_again_expired_one_is(h):
    """Spec 1: a duplicate question the broker answered in the bot counts; an expired one does not."""
    old = h.listing()
    lid = _similar_draft(h)
    hold = dupupdate.create_duplicate_hold(OWNER, lid, "listing", [old], chat_id=OWNER)
    dupupdate.claim_duplicate_hold(OWNER, hold["token"], status="expired")
    assert _draft_item(h, lid).get("old_id") == old, h.items()
    hold = dupupdate.create_duplicate_hold(OWNER, lid, "listing", [old], chat_id=OWNER)
    dupupdate.claim_duplicate_hold(OWNER, hold["token"])          # 'answered' (bot [Vẫn tạo tin mới])
    item = _draft_item(h, lid)
    assert "old_id" in item and item["old_id"] is None, item


# =============================================================== 5. page (spec 4)
def test_page_has_both_button_pairs_and_new_actions():
    src = (V2 / "pages-canxem.js").read_text(encoding="utf-8")
    for text in ("Giữ làm căn mới", "Cập nhật căn cũ", "Gộp vào nháp kia", "Giữ riêng",
                 "Xóa nháp", "Mở form xác nhận"):
        assert text in src, text
    assert "'keep'" in src or '"keep"' in src, "draft keep action is not called from the page"
