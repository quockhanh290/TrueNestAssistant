"""CXDRAFT part 2 — bot side (Opus, round 0, 08/11/2026; gate rules G1, G10-G12, R21).

Owner decision 08/11: "nhận tin ngay, phát hiện trùng thì báo sau" — saving never waits for the duplicate
check; sameness = the ONE function db.find_duplicate_listing (photo hashes first); checked at save (also
incomplete drafts) and when the photo hashes arrive; each (new, old) pair asked once on the bot; a broker
answer is shared with "Cần xem" (one record: listing_duplicate_holds). Spec: .coord/cxdraft/spec.md §10.

Red on dc25b5d, by reason (coordinator's holes a-d):
  (a) write_core.submit_listing returns pending_info before any duplicate check;
  (b)(c) feat_intake._upload_photos_and_check_dups asks through db.find_photos_by_hash (second rule, no
         _fields_contradict), keeps the question only in ctx.user_data (imgdup:*), never writes a hold;
  (d) no hook when receipt-time hashes land (photo_store) -> review_queue.notice_duplicate missing.
test_control_* are green on dc25b5d and must stay green. Never import this file outside pytest.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/cxdraft -q -p no:cacheprovider
"""
import asyncio
import itertools
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

import db  # noqa: E402
import db.listings  # noqa: E402
from intake import feat_intake  # noqa: E402
from media import listing_photos  # noqa: E402
from listings import write_core  # noqa: E402
from cx_harness import FULL_PARSED, OWNER, Harness  # noqa: E402

H_A, H_B, H_C, H_D = "0f0f0f0f0f0f0f0f", "00ff00ff00ff00ff", "ffffffffffffffff", "f0f0f0f0f0f0f0f0"
_SEQ = itertools.count(1)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


# ---------------------------------------------------------------- fixtures
def _home(status="submitted", photos=2, raw=None, drop=(), **over):
    parsed = dict(FULL_PARSED)
    parsed.update(over)
    for key in drop:
        parsed.pop(key, None)
    n = next(_SEQ)
    return db.create_listing(OWNER, status=status, parsed=parsed,
                             raw_text=raw or f"Tin số {n} chữ riêng {n}",
                             photo_file_ids=[f"bp{n}_{i}" for i in range(photos)])


def _with_hashes(lid, values):
    row = db.get_listing(lid)
    entries = listing_photos.list_entries(row)
    for entry, value in zip(entries, values):
        url = f"https://img.example/{lid.replace(':', '_')}/{entry['id']}.jpg"
        entries = listing_photos.set_web_url(entries, entry["id"], url)
        db.update_listing(lid, photos=entries)
        db.add_photo_hash(lid, url, value)


def _published_with_photos():
    pub = _home(raw="Căn cũ đã đăng, chữ khác hẳn")
    _with_hashes(pub, (H_A, H_B))
    return pub


def _holds(h, lid, status=None):
    sql = "SELECT * FROM listing_duplicate_holds WHERE draft_id=?"
    args = [lid]
    if status:
        sql += " AND status=?"
        args.append(status)
    return h.rows(sql, tuple(args))


def _fake_photos(values):
    """photos module stand-in: the hashes 'arrive' when the upload task runs (late hashes)."""
    def upload_listing_photos(listing_id, file_ids, _token, store):
        done = []
        for fid, value in zip(file_ids, values):
            url = f"https://img.example/late/{fid}.jpg"
            store(listing_id, url, value, None)
            done.append((url, value, None))
        return done

    async def upload(listing_id, file_ids, token, store):
        return upload_listing_photos(listing_id, file_ids, token, store)
    return types.SimpleNamespace(R2_ENABLED=False, upload_listing_photos=upload,
                                 is_public_photo_url=lambda url: True)


def _late_task(h, lid, values):
    fids = [e["telegram_file_id"] for e in listing_photos.list_entries(db.get_listing(lid))]
    cursor = len(h.outbox)

    async def go():
        await feat_intake._upload_photos_and_check_dups(
            _fake_photos(values), lid, fids, "TOKEN", OWNER, OWNER, h.ctx(OWNER), "anh")
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def _buttons(entries):
    return [b.callback_data for e in entries if e.get("markup")
            for row in e["markup"].inline_keyboard for b in row
            if getattr(b, "callback_data", None)]


def _dup_questions(entries):
    """A duplicate question = a message with a dup:/imgdup: decision button."""
    return [e for e in entries if any(
        str(d).startswith(("dup:", "imgdup:")) for d in _buttons([e]))]


# ---------------------------------------------------------------- 1. at save, incomplete too (a)
def test_incomplete_draft_like_published_gets_a_question_at_save(h):
    pub = _published_with_photos()
    lid = _home(status="draft", photos=3, raw="Nháp mới thiếu WC", drop=("bathrooms",),
                price_vnd=12_500_000)
    _with_hashes(lid, (H_A, H_B, H_C))
    result = write_core.submit_listing(OWNER, lid, source="bot")
    assert result.get("ok") and result.get("kind") == "pending_info", result
    assert db.get_listing(lid)["status"] == "pending_info", "saving must not wait or change"
    open_holds = _holds(h, lid, "open")
    assert len(open_holds) == 1 and pub in open_holds[0]["old_ids"], (
        "(a) the pending_info branch returns before find_duplicate_listing", open_holds)
    notice = result.get("duplicate_notice") or {}
    assert notice.get("token") == open_holds[0]["token"], result
    assert any(i.get("kind") == "dup" and i.get("id") == notice.get("token") for i in h.items()), h.items()


# ---------------------------------------------------------------- 2. late hashes, asked once (b, d)
def test_hashes_arriving_after_save_ask_exactly_once_and_durably(h):
    pub = _published_with_photos()
    lid = _home(status="submitted", photos=3, raw="Tin mới đã đăng", price_vnd=12_500_000)
    first = _late_task(h, lid, (H_A, H_B, H_C))
    again = _late_task(h, lid, (H_A, H_B, H_C))
    holds = _holds(h, lid)
    assert len(holds) == 1 and pub in holds[0]["old_ids"], (
        "(b) the late question lives only in ctx.user_data (imgdup), no hold row", holds)
    asked = _dup_questions(first + again)
    assert len(asked) == 1, ("one question per (new, old) pair", [e["text"] for e in asked])
    token = holds[0]["token"]
    assert any(str(d).startswith("dup:") and token in str(d) for d in _buttons(asked)), _buttons(asked)


def test_draft_hash_completion_event_asks_once(h, monkeypatch):
    """(d) Receipt-time hashing (photo_store) is the event for drafts: when it ends the shared check
    runs and the registered notifier is called once; a second run asks nothing."""
    from media import photo_store
    from media import photos
    from intake import review_queue
    pub = _published_with_photos()
    lid = _home(status="draft", photos=3, raw="Nháp nhận ảnh", price_vnd=12_500_000)
    values = iter((H_A, H_B, H_C))

    async def fake_upload(listing_id, file_ids, _token, store):
        for fid in file_ids:
            store(listing_id, f"https://img.example/rcpt/{fid}.jpg", next(values, H_D), None)
    monkeypatch.setattr(photos, "upload_listing_photos", fake_upload)
    monkeypatch.setattr(photos, "is_public_photo_url", lambda url: True)
    told = []

    async def notifier(broker_id, hold):
        told.append((broker_id, hold.get("token")))
    setter = getattr(review_queue, "set_duplicate_notifier", None)
    assert callable(setter), "(d) review_queue.set_duplicate_notifier missing (spec §10.3)"
    setter(notifier)
    try:
        asyncio.run(photo_store.store_new_photos(lid, "TOKEN"))
        asyncio.run(photo_store.store_new_photos(lid, "TOKEN"))
    finally:
        setter(None)
    holds = _holds(h, lid)
    assert len(holds) == 1 and pub in holds[0]["old_ids"], holds
    assert told == [(OWNER, holds[0]["token"])], told


# ---------------------------------------------------------------- 3. one rule (c)
def test_one_shared_photo_with_clashing_fields_is_not_a_duplicate_late(h):
    """06/11 rule (An Cư 5 / An Thượng 38): one shared photo + clashing price/area is not the same home."""
    _published_with_photos()
    lid = _home(status="submitted", photos=3, raw="Nhà khác Hải Châu",
                district="Hải Châu", price_vnd=30_000_000)
    out = _late_task(h, lid, (H_A, H_C, H_D))
    assert _dup_questions(out) == [], ("(c) find_photos_by_hash asks on one shared photo", out)
    assert _holds(h, lid) == []


def test_control_one_shared_photo_with_clashing_fields_is_not_a_duplicate_at_save(h):
    _published_with_photos()
    lid = _home(status="draft", photos=3, raw="Nhà khác Hải Châu", drop=("bathrooms",),
                district="Hải Châu", price_vnd=30_000_000)
    _with_hashes(lid, (H_A, H_C, H_D))
    result = write_core.submit_listing(OWNER, lid, source="bot")
    assert result.get("kind") == "pending_info" and not result.get("duplicate_notice"), result
    assert _holds(h, lid) == []
    assert "find_duplicate_listing" in (ROOT / "listings/write_core.py").read_text(encoding="utf-8")


def test_late_path_goes_through_the_shared_function(h, monkeypatch):
    calls = []
    real = db.find_duplicate_listing

    def spy(*args, **kwargs):
        calls.append(kwargs.get("exclude_id"))
        return real(*args, **kwargs)
    monkeypatch.setattr(db, "find_duplicate_listing", spy)
    monkeypatch.setattr(db.listings, "find_duplicate_listing", spy)
    _published_with_photos()
    lid = _home(status="submitted", photos=2, raw="Tin mới")
    _late_task(h, lid, (H_A, H_B))
    assert lid in calls, ("(c) the late check must call db.find_duplicate_listing", calls)
    src = (ROOT / "intake/feat_intake.py").read_text(encoding="utf-8")
    assert "find_photos_by_hash(" not in src, "(c) second photo rule still in feat_intake"


# ---------------------------------------------------------------- 4. answer shared with Cần xem
def test_keep_on_bot_is_never_asked_again_here_or_in_canxem(h):
    pub = _published_with_photos()
    lid = _home(status="submitted", photos=3, raw="Tin mới đã đăng", price_vnd=12_500_000)
    out = _late_task(h, lid, (H_A, H_B, H_C))
    keep = [d for d in _buttons(out) if str(d).startswith("dup:save:")]
    assert keep, ("the late question must offer the durable dup:save:<token> button", _buttons(out))
    h.ctx(OWNER, fresh=True)                      # a bot restart: RAM is gone
    h.tap(OWNER, keep[0])
    holds = _holds(h, lid)
    assert holds and all(r["status"] != "open" for r in holds), holds
    assert [i for i in h.items() if i.get("kind") == "dup"] == [], h.items()
    assert _dup_questions(_late_task(h, lid, (H_A, H_B, H_C))) == []
    assert db.get_listing(lid)["status"] == "submitted" and db.get_listing(pub)["status"] == "submitted"


def test_keep_on_bot_for_a_draft_clears_its_canxem_question(h):
    _published_with_photos()
    lid = _home(status="draft", photos=3, raw="Nháp mới thiếu WC", drop=("bathrooms",),
                price_vnd=12_500_000)
    _with_hashes(lid, (H_A, H_B, H_C))
    token = (write_core.submit_listing(OWNER, lid, source="bot").get("duplicate_notice") or {}).get("token")
    assert token, "(a) no question at save"
    h.tap(OWNER, f"dup:save:{token}")
    item = h.item("draft", lid)
    assert item is not None and item.get("old_id") is None, h.items()
    assert [i for i in h.items() if i.get("kind") == "dup"] == [], h.items()


# ---------------------------------------------------------------- 5. never blocks saving
def test_control_failing_duplicate_check_never_blocks_saving(h, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("dup check down")
    for mod in (db, db.listings):
        monkeypatch.setattr(mod, "find_duplicate_listing", boom)
        if hasattr(mod, "find_photos_by_hash"):
            monkeypatch.setattr(mod, "find_photos_by_hash", boom)
    _published_with_photos()
    lid = _home(status="draft", photos=3, raw="Nháp thiếu WC", drop=("bathrooms",))
    _with_hashes(lid, (H_A, H_B, H_C))
    result = write_core.submit_listing(OWNER, lid, source="bot")
    assert result.get("ok") and db.get_listing(lid)["status"] == "pending_info", result
    pub2 = _home(status="submitted", photos=2, raw="Tin đã đăng khác")
    _late_task(h, pub2, (H_A, H_B))                   # must not raise
    assert db.get_listing(pub2)["status"] == "submitted"
