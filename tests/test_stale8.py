from contextlib import closing
import asyncio
import importlib
import sqlite3
import time
from types import SimpleNamespace

import pytest

import bot
from core import config
import db
from listings import feat_stale


class Query:
    _next_message_id = 10_001

    def __init__(self, data, message_id=8800):
        self.data = data
        self.from_user = SimpleNamespace(id=8808)
        self.sent = []
        self.sent_messages = []
        self.message = SimpleNamespace(message_id=message_id, text=None,
                                       reply_text=self.reply_text)
        self.answers = []
        self.edits = []

    async def answer(self, *args, **kwargs):
        self.answers.append((args, kwargs))

    async def edit_message_text(self, text, **kwargs):
        self.edits.append((text, kwargs.get("reply_markup")))

    async def reply_text(self, text, **kwargs):
        self.sent.append((text, kwargs.get("reply_markup")))
        message = SimpleNamespace(
            message_id=Query._next_message_id,
            text=text, reply_markup=kwargs.get("reply_markup"),
            reply_text=self.reply_text)
        Query._next_message_id += 1
        self.sent_messages.append(message)
        return message


def listing(n):
    return {"id": f"stale8-{n}", "broker_id": 8808}


def run(query):
    update = SimpleNamespace(callback_query=query, effective_user=query.from_user)
    ctx = SimpleNamespace(user_data={})
    asyncio.run(bot.on_callback(update, ctx))


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Use the current schema so stale callbacks exercise durable storage."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "stale8.db"))
    db.init_db()
    db.get_or_create_broker(8808, "stale8", "Stale 8")
    db.update_broker(8808, tier="pro")


def setup(monkeypatch, listings, *, reset=True, db_items=None):
    feat_stale._STALE_SESSIONS.clear()
    if reset:
        feat_stale.stale_review.delete_broker(8808)
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief",
                        lambda item, now=None: item["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker",
                        lambda uid, path=None, now=None: list(listings))
    db_items = listings if db_items is None else db_items
    monkeypatch.setattr(feat_stale.db, "get_listing",
                        lambda item_id: next((x for x in db_items
                                              if x["id"] == item_id), None))
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: False)


def test_unsure_advances_and_is_counted_as_skipped(monkeypatch):
    """Mutation red: removing the explicit unsure skip shows stale8-1 again."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: {"ok": True})

    query = Query("stale:unsure:stale8-1")
    run(query)
    assert "stale8-2" in query.edits[-1][0]
    assert "stale8-1" not in query.edits[-1][0]


def test_old_button_does_not_write_after_external_update(monkeypatch):
    """Mutation red: making the stale re-read include the old row writes it."""
    all_items = [listing(1), listing(2)]
    current = list(all_items)
    setup(monkeypatch, current)
    monkeypatch.setattr(feat_stale.db, "get_listing",
                        lambda item_id: next((x for x in all_items
                                              if x["id"] == item_id), None))
    writes = []
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: writes.append(args) or {"ok": True})
    current[:] = [all_items[1]]

    query = Query("stale:rented:stale8-1")
    run(query)
    assert writes == []
    assert any(args and "thay đổi" in args[0]
               for args, _ in query.answers)
    assert "stale8-2" in query.edits[-1][0]


def test_failed_refresh_is_not_counted(monkeypatch):
    """Mutation red: counting the failed refresh makes the summary wrong."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items, db_items=list(items))
    def refresh(uid, item_id, *args, **kwargs):
        if item_id == "stale8-1":
            return {"ok": False, "kind": "not_found"}
        items.pop(1)
        return {"ok": True, "kind": "refreshed"}
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        refresh)

    query = Query("stale:ok:stale8-1")
    run(query)
    assert "stale8-2" in query.edits[-1][0]
    query = Query("stale:ok:stale8-2")
    run(query)
    assert "Đã cập nhật 1 tin, bỏ qua 1 tin" in query.edits[-1][0]


def test_three_ok_presses_across_restarts_have_no_wrong_count(monkeypatch):
    """Mutation red: resetting the durable round after reload loses progress."""
    items = [listing(1), listing(2), listing(3)]
    all_items = list(items)
    setup(monkeypatch, items, db_items=all_items)
    def refresh(uid, item_id, *args, **kwargs):
        items[:] = [x for x in items if x["id"] != item_id]
        return {"ok": True, "kind": "refreshed"}
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", refresh)
    for number in (1, 2, 3):
        query = Query(f"stale:ok:stale8-{number}")
        run(query)
        if number < 3:
            importlib.reload(feat_stale)
            setup(monkeypatch, items, reset=False, db_items=all_items)
    assert "Đã cập nhật 3 tin" in query.edits[-1][0]
    assert "Đã cập nhật 1 tin" not in query.edits[-1][0]


def test_restart_old_changed_button_never_returns_to_l1(monkeypatch):
    """Mutation red: rebuilding from current stale rows shows passed L1."""
    all_items = [listing(1), listing(2), listing(3)]
    items = list(all_items)
    setup(monkeypatch, items, db_items=all_items)
    first = Query("stale:skip:stale8-1")
    run(first)
    items[:] = [all_items[0], all_items[2]]
    importlib.reload(feat_stale)
    setup(monkeypatch, items, reset=False, db_items=all_items)
    old = Query("stale:skip:stale8-2")
    run(old)
    assert "stale8-1" not in old.edits[-1][0]
    assert "stale8-3" in old.edits[-1][0]


def test_failed_refresh_message_is_vietnamese(monkeypatch):
    """Mutation red: treating a failed refresh as success hides the error."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: {"ok": False})
    query = Query("stale:ok:stale8-1")
    run(query)
    assert any(args and "Không thể cập nhật" in args[0]
               for args, _ in query.answers)


def test_unknown_skip_keeps_expired_note(monkeypatch):
    """Mutation red: accepting an unknown skip renders the first listing."""
    setup(monkeypatch, [listing(1)])
    query = Query("stale:skip:stale8-missing")
    run(query)
    assert any(kwargs.get("show_alert") for _, kwargs in query.answers)
    assert "Phiên cập nhật tin cũ" in query.edits[-1][0]


def test_abandoned_round_expires_for_a_new_message(monkeypatch):
    """Mutation red: reusing broker-only state hides yesterday's skipped L1."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    clock = [1_000_000.0]
    monkeypatch.setattr(feat_stale.stale_review.time, "time",
                        lambda: clock[0])
    old = Query("stale:skip:stale8-1", message_id=901)
    run(old)
    clock[0] += feat_stale.stale_review.ROUND_TTL + 1
    importlib.reload(feat_stale)
    setup(monkeypatch, items, reset=False)
    key = (8808, 902)
    session = feat_stale._start_stale_session(8808, key)
    text, _ = feat_stale._stale_session_view(8808, key, session)
    assert "stale8-1" in text


def test_two_open_messages_share_active_passed_ids(monkeypatch):
    """Mutation red: ignoring another open message re-shows X's skipped L3."""
    all_items = [listing(i) for i in (1, 2, 3, 4)]
    items = list(all_items)
    setup(monkeypatch, items, db_items=all_items)
    def refresh(uid, item_id, *args, **kwargs):
        items[:] = [x for x in items if x["id"] != item_id]
        return {"ok": True}
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", refresh)
    x = Query("stale:skip:stale8-1", message_id=910)
    run(x)
    y = Query("stale:ok:stale8-2", message_id=911)
    run(y)
    x = Query("stale:skip:stale8-3", message_id=910)
    run(x)
    y = Query("stale:ok:stale8-4", message_id=911)
    run(y)
    assert "stale8-3" not in y.edits[-1][0]
    assert "Đã cập nhật 2 tin, bỏ qua 2 tin" in y.edits[-1][0]


def test_unsure_is_only_skipped_in_summary(monkeypatch):
    """Mutation red: incrementing updated for unsure makes the summary wrong."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: {"ok": True})
    first = Query("stale:unsure:stale8-1", message_id=920)
    run(first)
    second = Query("stale:skip:stale8-2", message_id=920)
    run(second)
    assert "Đã cập nhật 0 tin, bỏ qua 2 tin" in second.edits[-1][0]


def _repeat_case(monkeypatch, first, second, message_id):
    all_items = [listing(1), listing(2)]
    current = list(all_items)
    setup(monkeypatch, current, db_items=all_items)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: {"ok": True})
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: {"ok": True})
    run(Query(f"stale:{first}:stale8-1", message_id=message_id))
    repeated = Query(f"stale:{second}:stale8-1", message_id=message_id)
    run(repeated)
    final = Query(f"stale:skip:stale8-2", message_id=message_id)
    run(final)
    assert "Xong!" in final.edits[-1][0]
    assert "Đã cập nhật 1 tin, bỏ qua 1 tin" in final.edits[-1][0]
    return final.edits[-1][0]


def test_repeated_ok_does_not_double_count(monkeypatch):
    """Mutation red: allowing passed IDs into _mark_passed counts OK twice."""
    assert _repeat_case(monkeypatch, "ok", "ok", 930) == (
        "Xong! Đã cập nhật 1 tin, bỏ qua 1 tin.")


def test_repeated_ok_then_skip_does_not_double_count(monkeypatch):
    """Mutation red: repeated Skip after OK increments skipped_count."""
    assert _repeat_case(monkeypatch, "ok", "skip", 931) == (
        "Xong! Đã cập nhật 1 tin, bỏ qua 1 tin.")


def test_repeated_rented_then_unsure_does_not_double_count(monkeypatch):
    """Mutation red: repeated Unsure after Rented changes the completed count."""
    assert _repeat_case(monkeypatch, "rented", "unsure", 932) == (
        "Xong! Đã cập nhật 1 tin, bỏ qua 1 tin.")


def test_skip_then_ok_moves_to_updated(monkeypatch):
    """Mutation red: removing skipped-to-updated leaves 1 updated, 1 skipped."""
    all_items = [listing(1), listing(2)]
    current = list(all_items)
    setup(monkeypatch, current, db_items=all_items)
    def refresh(uid, item_id, *args, **kwargs):
        current[:] = [item for item in current if item["id"] != item_id]
        return {"ok": True}
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", refresh)
    run(Query("stale:skip:stale8-1", message_id=933))
    run(Query("stale:ok:stale8-1", message_id=933))
    final = Query("stale:ok:stale8-2", message_id=933)
    run(final)
    assert "Đã cập nhật 2 tin, bỏ qua 0 tin" in final.edits[-1][0]


def test_corrupt_saved_round_is_repaired_without_crash(monkeypatch):
    """Mutation red: restoring the production assert crashes this tap."""
    items = []
    all_items = [listing(1), listing(2)]
    setup(monkeypatch, items, db_items=all_items)
    feat_stale.stale_review.save_round(8808, 934, {
        "ids": ["stale8-1", "stale8-2"], "passed": {"stale8-1"},
        "skipped_ids": set(), "updated": 9, "skipped_count": 8,
    })
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: {"ok": False})
    query = Query("stale:ok:stale8-1", message_id=934)
    run(query)
    # _stale_session_view normalizes counts to passed - skipped_ids.
    assert "Đã cập nhật 1 tin, bỏ qua 0 tin" in query.edits[-1][0]


def test_old_button_after_ttl_is_expired(monkeypatch):
    """Mutation red: removing get_round's TTL check processes an old button."""
    items = [listing(1), listing(2), listing(3)]
    setup(monkeypatch, items)
    clock = [2_000_000.0]
    monkeypatch.setattr(feat_stale.stale_review.time, "time",
                        lambda: clock[0])
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda uid, item_id, *args, **kwargs: items.remove(
                            next(x for x in items if x["id"] == item_id)) or {"ok": True})
    run(Query("stale:ok:stale8-1", message_id=935))
    run(Query("stale:ok:stale8-2", message_id=935))
    clock[0] += feat_stale.stale_review.ROUND_TTL + 1
    importlib.reload(feat_stale)
    setup(monkeypatch, items, reset=False)
    old = Query("stale:ok:stale8-3", message_id=935)
    run(old)
    assert "Phiên cập nhật tin cũ" in old.edits[-1][0]


@pytest.mark.parametrize("action", ["ok", "rented", "unsure", "skip"])
def test_cached_round_expires_without_reload_after_other_broker_tap(monkeypatch,
                                                                    action):
    """Mutation red: skipping the durable TTL check lets cached buttons write."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    feat_stale.stale_review.delete_broker(9999)
    clock = [2_100_000.0]
    monkeypatch.setattr(feat_stale.stale_review.time, "time",
                        lambda: clock[0])
    writes = []
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: writes.append(args) or {"ok": True})
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: writes.append(args) or {"ok": True})
    run(Query("stale:skip:stale8-1", message_id=950))
    clock[0] += feat_stale.stale_review.ROUND_TTL + 1
    other = Query("stale:more:0", message_id=951)
    other.from_user.id = 9999
    run(other)
    old = Query(f"stale:{action}:stale8-1", message_id=950)
    run(old)
    # feat_stale.py:189-193 is the expired-button response contract.
    assert any(kwargs.get("show_alert") for _, kwargs in old.answers)
    assert writes == []


def test_round2_schema_migration_supports_repeated_save(monkeypatch):
    """Mutation red: omitting the round_key unique index breaks ON CONFLICT."""
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("DROP TABLE IF EXISTS stale_review_rounds")
        conn.execute("""
            CREATE TABLE stale_review_rounds (
                broker_id INTEGER PRIMARY KEY, started_at REAL NOT NULL,
                listing_ids TEXT NOT NULL DEFAULT '[]',
                passed_ids TEXT NOT NULL DEFAULT '[]',
                updated_count INTEGER NOT NULL DEFAULT 0,
                skipped_count INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""INSERT INTO stale_review_rounds
                      (broker_id, started_at, listing_ids, passed_ids,
                       updated_count, skipped_count)
                      VALUES (8808, 1, '[]', '[]', 0, 0)""")
        conn.commit()
    feat_stale.db.init_db()
    feat_stale.db.init_db()
    session = {"ids": ["stale8-1"], "passed": set(),
               "skipped_ids": set(), "updated": 0, "skipped_count": 0}
    feat_stale.stale_review.save_round(8808, 936, session)
    feat_stale.stale_review.save_round(8808, 936, session)
    feat_stale.stale_review.save_round(8808, 111, session)
    feat_stale.stale_review.save_round(8808, 222, session)
    assert feat_stale.stale_review.get_round(8808, 111) is not None
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM stale_review_rounds "
            "WHERE broker_id=8808 AND message_id IN (111, 222)"
        ).fetchone()[0] == 2


def test_more_zero_round_survives_reload_with_position_and_count(monkeypatch):
    """Mutation red: removing the page-zero durable start loses position."""
    items = [listing(1), listing(2), listing(3)]
    setup(monkeypatch, items)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda uid, item_id, *args, **kwargs: items.remove(
                            next(x for x in items if x["id"] == item_id))
                        or {"ok": True})
    first = Query("stale:more:0", message_id=944)
    run(first)
    importlib.reload(feat_stale)
    setup(monkeypatch, items, reset=False)
    second = Query("stale:ok:stale8-1", message_id=944)
    run(second)
    # feat_stale.py:231-239 renders the first unpassed durable position.
    assert "stale8-2" in second.edits[-1][0]
    saved = feat_stale.stale_review.get_round(8808, 944)
    # db/stale_review.py:77-91 persists the durable counters.
    assert saved["updated"] == 1
    assert saved["skipped_count"] == 0


def test_more_zero_round_is_durable_before_any_listing_tap(monkeypatch):
    """Mutation red: the legacy page-zero path has no durable round."""
    setup(monkeypatch, [listing(1), listing(2)])
    clock = [4_000_000.0]
    monkeypatch.setattr(feat_stale.stale_review.time, "time", lambda: clock[0])
    first = Query("stale:more:0", message_id=947)
    run(first)
    # db/stale_review.py: save_round persists the round under the callback message.
    saved = feat_stale.stale_review.get_round(8808, 947)
    assert saved is not None
    clock[0] += feat_stale.stale_review.ROUND_TTL + 1
    importlib.reload(feat_stale)
    expired = Query("stale:ok:stale8-1", message_id=947)
    run(expired)
    assert any(kwargs.get("show_alert") for _, kwargs in expired.answers)


def test_completed_round_tombstone_rejects_same_message_old_button(monkeypatch):
    """Mutation red: making delete_round a no-op revives a completed button."""
    all_items = [listing(1)]
    items = list(all_items)
    setup(monkeypatch, items, db_items=all_items)
    writes = []
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: items.clear() or {"ok": True})
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: writes.append(args) or {"ok": True})
    run(Query("stale:more:0", message_id=945))
    finished = Query("stale:ok:stale8-1", message_id=945)
    run(finished)
    old = Query("stale:skip:stale8-1", message_id=945)
    run(old)
    # feat_stale.py:241-245 completes and tombstones the message round.
    assert any(kwargs.get("show_alert") for _, kwargs in old.answers)
    assert writes == []


def test_morning_brief_stale_button_sends_new_message(monkeypatch):
    """Mutation red: editing the callback message destroys the morning brief."""
    items = [listing(1)]
    setup(monkeypatch, items)
    brief = Query("stale:more:0", message_id=946)
    original_text = "☀️ Chào buổi sáng anh!\n\n🏠 Tin cũ: 1"
    original_markup = object()
    brief.message.text = original_text
    brief.message.reply_markup = original_markup
    run(brief)
    # feat_stale.py:289-293 identifies the daily brief by its title.
    assert brief.edits == []
    assert len(brief.sent) == 1
    sent_text, markup = brief.sent[0]
    # feat_stale.py:253-270 is the first stale-card text and button contract.
    assert sent_text == ("📋 Anh có <b>1</b> tin cũ cần cập nhật "
                         "(đang hiện 1/1):\n\n"
                         "1. stale8-1\n\n"
                         "Chọn trạng thái hoặc bỏ qua tin này nhé 👇\n"
                         "✅ Còn trống · ❌ Đã cho thuê · ❓ Ko chắc")
    assert [button.callback_data for row in markup.inline_keyboard for button in row] == [
        "stale:ok:stale8-1", "stale:rented:stale8-1",
        "stale:unsure:stale8-1", "stale:skip:stale8-1", "menu:back"]


def test_morning_brief_always_stays_unchanged_and_new_round_is_durable(monkeypatch):
    items = [listing(1)]
    setup(monkeypatch, items)
    original = "☀️ Chào buổi sáng anh!"
    brief = Query("stale:more:0", message_id=948)
    brief.message.text = original
    run(brief)
    new_id = brief.sent_messages[0].message_id
    assert brief.edits == []
    assert feat_stale.stale_review.get_round(8808, new_id) is not None

    completed = Query("stale:ok:stale8-1", message_id=new_id)
    run(completed)
    second = Query("stale:more:0", message_id=948)
    second.message.text = original
    run(second)
    assert second.edits == []
    assert len(second.sent) == 1
    assert second.sent_messages[0].text == brief.sent_messages[0].text
    assert second.sent_messages[0].message_id != new_id

    clock = [time.time() + feat_stale.stale_review.ROUND_TTL + 1]
    monkeypatch.setattr(feat_stale.stale_review.time, "time", lambda: clock[0])
    old = Query("stale:ok:stale8-1",
                message_id=second.sent_messages[0].message_id)
    run(old)
    assert any(kwargs.get("show_alert") for _, kwargs in old.answers)
    assert "Phiên cập nhật tin cũ đã hết" in old.edits[-1][0]


def test_manual_merge_migration_handles_fresh_main_and_round2_db(tmp_path):
    """Mutation red: removing expired_at or the rebuild breaks one schema."""
    from db.stale_review import _migrate_stale_review as migrate

    fresh = sqlite3.connect(tmp_path / "fresh.db")
    fresh.row_factory = sqlite3.Row
    migrate(fresh)
    migrate(fresh)
    cols = {row["name"] for row in fresh.execute(
        "PRAGMA table_info(stale_review_rounds)")}
    assert "expired_at" in cols
    fresh.close()

    main = sqlite3.connect(tmp_path / "main.db")
    main.row_factory = sqlite3.Row
    migrate(main)
    main.execute("""INSERT INTO stale_review_rounds
                  (round_key, broker_id, message_id, started_at)
                  VALUES ('7:11', 7, 11, 2)""")
    main.commit()
    migrate(main)
    assert main.execute("SELECT COUNT(*) FROM stale_review_rounds").fetchone()[0] == 1
    main.close()

    old = sqlite3.connect(tmp_path / "round2.db")
    old.row_factory = sqlite3.Row
    old.execute("""
        CREATE TABLE stale_review_rounds (
            broker_id INTEGER PRIMARY KEY, started_at REAL NOT NULL,
            listing_ids TEXT NOT NULL, passed_ids TEXT NOT NULL,
            updated_count INTEGER NOT NULL, skipped_count INTEGER NOT NULL
        )
    """)
    old.execute("INSERT INTO stale_review_rounds VALUES (7, 1, '[]', '[]', 0, 0)")
    old.commit()
    migrate(old)
    migrate(old)
    row = old.execute("SELECT round_key, expired_at FROM stale_review_rounds").fetchone()
    assert row["round_key"] == "7:0"
    assert row["expired_at"] is None
    old.close()


def test_rewrite_foreign_listing_is_a_real_refusal(monkeypatch):
    """Mutation red: replacing the owner refusal with the neutral toast hides it."""
    setup(monkeypatch, [listing(1)])
    foreign = listing(1)
    foreign["broker_id"] = 9999
    monkeypatch.setattr(feat_stale.db, "get_listing", lambda item_id: foreign)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: True)
    query = Query("stale:rewrite:stale8-1")
    run(query)
    assert any(kwargs.get("show_alert") and args and "không thuộc về" in args[0]
               for args, kwargs in query.answers)


def test_restart_without_saved_round_rebuilds_position(monkeypatch):
    """Mutation red: dropping positional rebuild shows already-passed L1."""
    items = [listing(i) for i in (1, 2, 3)]
    setup(monkeypatch, items)
    feat_stale._STALE_SESSIONS.clear()
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: items.pop(1) or {"ok": True})
    query = Query("stale:ok:stale8-2", message_id=937)
    run(query)
    assert "stale8-3" in query.edits[-1][0]
    assert "stale8-1" not in query.edits[-1][0]


def test_more_zero_starts_a_new_message_round(monkeypatch):
    """Mutation red: reusing another message's round skips the new L1."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    run(Query("stale:skip:stale8-1", message_id=938))
    fresh = Query("stale:more:0", message_id=939)
    run(fresh)
    assert "stale8-1" in fresh.edits[-1][0]


def test_expired_round_survives_another_brokers_more_tap(monkeypatch):
    """Mutation red: global expiry deletion lets the old button start fresh."""
    items = [listing(1), listing(2)]
    setup(monkeypatch, items)
    clock = [3_000_000.0]
    monkeypatch.setattr(feat_stale.stale_review.time, "time",
                        lambda: clock[0])
    run(Query("stale:skip:stale8-1", message_id=941))
    clock[0] += feat_stale.stale_review.ROUND_TTL + 1
    importlib.reload(feat_stale)
    setup(monkeypatch, items, reset=False)
    other = Query("stale:skip:stale8-1", message_id=942)
    other.from_user.id = 9999
    run(other)
    old = Query("stale:ok:stale8-2", message_id=941)
    run(old)
    assert "Phiên cập nhật tin cũ" in old.edits[-1][0]
    assert not any("Đã cập nhật" in text for text, _ in old.edits)


def test_keep_button_refreshes_listing_confirmation_date(monkeypatch):
    """Mutation red: omitting the keep write leaves the stale date unchanged."""
    real_id = db.create_listing(8808, status="submitted")
    with db.connect() as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = 1 WHERE id = ?", (real_id,))
        conn.commit()
    item = db.get_listing(real_id)
    setup(monkeypatch, [item], db_items=[item])
    run(Query("stale:more:0", message_id=949))
    run(Query(f"stale:ok:{real_id}", message_id=949))
    with db.connect() as conn:
        refreshed = conn.execute(
            "SELECT confirmed_at FROM tg_listings WHERE id = ?", (real_id,)
        ).fetchone()
    # db/listings.py:274 writes confirmed_at when a broker keeps a listing available.
    assert refreshed["confirmed_at"] > 1


def test_empty_more_state_uses_exact_completion_text(monkeypatch):
    """Mutation red: changing the empty-state copy breaks this contract."""
    setup(monkeypatch, [])
    query = Query("stale:more:0", message_id=943)
    run(query)
    # feat_stale.py:318 is the canonical empty stale-list message.
    assert query.edits[-1][0] == "Hết tin cũ rồi ạ, tất cả đã cập nhật ✓"
