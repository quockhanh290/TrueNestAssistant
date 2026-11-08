"""INTAKERACE C1a acceptance tests (Opus, round 0, 6/11/2026; gate rules G1, G10-G12).

Spec: .coord/intakerace/c1-spec.md sections 2.1-2.5, 4.5, 8; gate .coord/intakerace/c1-gate.md
(I11, I14, lane C1a). Owner 5/11: event content is kept 7 days, then deleted.

What C1a must deliver, as behaviour:
- every intake text, photo (album = one row per photo) and intake button tap leaves exactly one
  row in intake_events, written before routing, with one door;
- a Telegram update delivered twice (same update_id) leaves one row and has no second effect;
- a DB failure while writing the event never blocks intake;
- the purge removes rows whose 7 days are over (exactly 7 days: kept; 7 days + 1 s: deleted)
  in intake_events and intake_batches, and bot.post_init schedules it daily.

Handler tests enter through the real handlers (bot.on_text, feat_intake.on_photo, bot.on_callback)
with the tests/test_flows.py harness (temp DB, instant sleeps). The mock updates there carry no
update_id; tests that need one set it on the mock, the way Telegram's Update has it.

Assumed names (spec gives them or they are recorded under "Questions from test writer"):
db.record_intake_event(**columns) -> event id (falsy on a duplicate), db.purge_intake_events().
Tests named test_control_* are green on main and must stay green; every other test is red on
main because the table / functions do not exist yet.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/c1 -q -p no:cacheprovider
"""
import inspect
from contextlib import contextmanager
import os
import re
import sqlite3
import sys
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT), str(_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["LISTING_AI"] = "0"

import test_flows as tf  # noqa: E402  (sets a temp BOT_DB_PATH before config is read)

bot = tf.bot
config = tf.config
db = tf.db
feat_intake = tf.feat_intake
_buffers = tf._buffers
_media_groups = tf._media_groups

DAY = 86400.0
WEEK = 7 * DAY
POST = ("Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng full nội thất 1 WC apartment available now "
        "thuê tối thiểu 1 tháng cọc 1 tháng pet allowed")

DOORS = {
    "basket", "album", "forward_text", "forward_album", "card_correction", "card_queue",
    "card_photo", "supplement", "choice_nudge", "awaiting", "adding_photos", "guided",
    "web_target", "receipt", "refused", "renter", "search", "repeat", "duplicate",
    "rejected_window", "rate_limited", "banned", "other_flow",
}
EVENT_COLUMNS = {
    "id", "broker_id", "chat_id", "update_id", "message_id", "kind", "received_at", "tg_date",
    "media_group_id", "file_id", "file_unique_id", "caption", "text", "callback_data",
    "forward_source", "forward_origin_ts", "forward_origin_key", "reply_to_message_id",
    "reply_to_is_bot", "door", "batch_id", "status", "meta", "purge_after",
}
BATCH_COLUMNS = {
    "id", "broker_id", "opened_at", "closed_at", "snapshot", "legacy_effects",
    "shadow_decision", "verdict", "diff_class", "purge_after",
}


# --------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------
@contextmanager
def _conn():
    """Commit and CLOSE: the harness deletes the DB file in setUp (Windows locks open files)."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _table_exists(name):
    with _conn() as c:
        return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                         (name,)).fetchone() is not None


def _columns(name):
    with _conn() as c:
        return {r["name"] for r in c.execute(f"PRAGMA table_info({name})")}


def _need_table(case, name="intake_events"):
    case.assertTrue(_table_exists(name),
                    f"table {name} does not exist after db.init_db() (C1a not built)")


def _events(case, uid=None):
    _need_table(case)
    with _conn() as c:
        if uid is None:
            rows = c.execute("SELECT * FROM intake_events ORDER BY id").fetchall()
        else:
            rows = c.execute("SELECT * FROM intake_events WHERE broker_id=? ORDER BY id",
                             (uid,)).fetchall()
    return [dict(r) for r in rows]


def _record():
    fn = getattr(db, "record_intake_event", None)
    assert fn is not None, "db.record_intake_event does not exist (spec 2.5)"
    return fn


def _purge():
    fn = getattr(db, "purge_intake_events", None)
    assert fn is not None, ("db.purge_intake_events does not exist (spec 2.4 purge; "
                            "name assumed, see Questions from test writer)")
    return fn


class _Frozen:
    """One frozen clock for time.time(), whatever module reads it."""

    def __init__(self, t):
        self.t = float(t)

    def __call__(self):
        return self.t


def _at(t):
    return patch("time.time", _Frozen(t))


class _Upd(tf.MockUpdate):
    """MockUpdate plus Telegram's update_id."""

    def __init__(self, update_id, **kw):
        super().__init__(**kw)
        self.update_id = update_id


# --------------------------------------------------------------------------------------
# A. Schema
# --------------------------------------------------------------------------------------
class TestA_Schema(tf.LinhFlowTest):

    async def test_a1_init_db_creates_intake_events_with_the_spec_columns(self):
        _need_table(self)
        missing = EVENT_COLUMNS - _columns("intake_events")
        self.assertFalse(missing, f"intake_events lacks columns {sorted(missing)}")

    async def test_a2_init_db_creates_intake_batches_with_the_spec_columns(self):
        _need_table(self, "intake_batches")
        missing = BATCH_COLUMNS - _columns("intake_batches")
        self.assertFalse(missing, f"intake_batches lacks columns {sorted(missing)}")

    async def test_a3_update_id_is_unique_at_db_level(self):
        """Spec 2.1: UNIQUE(update_id) WHERE update_id IS NOT NULL. Two raw inserts with the
        same update_id must not both land; two with NULL update_id must."""
        _need_table(self)
        base = dict(broker_id=1, chat_id=1, kind="text", received_at=1.0, purge_after=2.0)
        cols = ", ".join(list(base) + ["update_id", "message_id"])
        q = f"INSERT INTO intake_events ({cols}) VALUES (?,?,?,?,?,?,?)"
        with _conn() as c:
            c.execute(q, (*base.values(), None, 1))
            c.execute(q, (*base.values(), None, 2))
            c.execute(q, (*base.values(), 77, 3))
            with self.assertRaises(sqlite3.IntegrityError,
                                   msg="a second row with update_id 77 was accepted"):
                c.execute(q, (*base.values(), 77, 4))

    async def test_a4_init_db_twice_keeps_existing_events(self):
        uid = self.broker(phone="0905123456")
        with _at(1_000_000.0):
            _record()(broker_id=uid, chat_id=uid, update_id=5, message_id=5, kind="text",
                      text=POST)
        db.init_db()
        self.assertEqual(len(_events(self, uid)), 1, "init_db wiped or doubled intake_events")


# --------------------------------------------------------------------------------------
# B. record_intake_event (plain DB function)
# --------------------------------------------------------------------------------------
class TestB_Record(tf.LinhFlowTest):

    async def test_b1_text_event_is_one_open_row_with_content_and_7_day_purge(self):
        uid = self.broker(phone="0905123456")
        t = 1_700_000_000.123
        with _at(t):
            eid = _record()(broker_id=uid, chat_id=uid, update_id=11, message_id=21,
                            kind="text", text=POST)
        self.assertTrue(eid, "record_intake_event returned no event id")
        rows = _events(self, uid)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["id"], eid)
        self.assertEqual((r["kind"], r["text"], r["chat_id"], r["message_id"], r["update_id"]),
                         ("text", POST, uid, 21, 11))
        self.assertEqual(r["status"], "open")
        self.assertAlmostEqual(r["received_at"], t, places=2, msg="received_at lost ms precision")
        self.assertAlmostEqual(r["purge_after"], r["received_at"] + WEEK, places=2,
                               msg="purge_after must be received_at + 7 days")

    async def test_b2_photo_event_keeps_file_ids_caption_and_group(self):
        uid = self.broker(phone="0905123456")
        _record()(broker_id=uid, chat_id=uid, update_id=12, message_id=22, kind="photo",
                  file_id="f1", file_unique_id="u1", caption="Cho thuê 2PN", media_group_id="mg9")
        r = _events(self, uid)[0]
        self.assertEqual((r["kind"], r["file_id"], r["file_unique_id"], r["caption"],
                          r["media_group_id"]), ("photo", "f1", "u1", "Cho thuê 2PN", "mg9"))

    async def test_b3_album_of_six_is_six_rows_one_per_photo(self):
        uid = self.broker(phone="0905123456")
        for i in range(6):
            _record()(broker_id=uid, chat_id=uid, update_id=100 + i, message_id=200 + i,
                      kind="photo", file_id=f"a{i}", file_unique_id=f"ua{i}",
                      media_group_id="mgA", caption="Cho thuê 2PN" if i == 0 else None)
        rows = _events(self, uid)
        self.assertEqual(len(rows), 6)
        self.assertEqual({r["file_id"] for r in rows}, {f"a{i}" for i in range(6)})
        self.assertEqual({r["media_group_id"] for r in rows}, {"mgA"})

    async def test_b4_button_tap_is_a_callback_row_with_its_data(self):
        uid = self.broker(phone="0905123456")
        _record()(broker_id=uid, chat_id=uid, update_id=13, message_id=23, kind="callback",
                  callback_data="buf:done")
        r = _events(self, uid)[0]
        self.assertEqual((r["kind"], r["callback_data"]), ("callback", "buf:done"))

    async def test_b5_same_update_id_twice_writes_one_row_and_says_duplicate(self):
        uid = self.broker(phone="0905123456")
        first = _record()(broker_id=uid, chat_id=uid, update_id=14, message_id=24, kind="text",
                          text=POST)
        second = _record()(broker_id=uid, chat_id=uid, update_id=14, message_id=24, kind="text",
                           text=POST)
        self.assertEqual(len(_events(self, uid)), 1, "re-delivered update wrote a second row")
        self.assertTrue(first)
        self.assertFalse(second, "a duplicate must return no event id so the handler can stop")

    async def test_b6_same_chat_and_message_without_update_id_writes_one_row(self):
        """Coordinator's brief: chat_id + message_id is the second duplicate key for message
        items (text, photo). See Questions from test writer: spec 2.1 names only update_id."""
        uid = self.broker(phone="0905123456")
        for _ in range(2):
            _record()(broker_id=uid, chat_id=uid, update_id=None, message_id=25, kind="photo",
                      file_id="f25")
        self.assertEqual(len(_events(self, uid)), 1)

    async def test_b7_two_taps_on_the_same_bot_message_are_two_rows(self):
        """A button sits on one bot message: two real taps share chat_id + message_id but have
        their own update_id. Both are real events."""
        uid = self.broker(phone="0905123456")
        for upd in (31, 32):
            _record()(broker_id=uid, chat_id=uid, update_id=upd, message_id=40, kind="callback",
                      callback_data="paste:merge")
        self.assertEqual(len(_events(self, uid)), 2)

    async def test_b8_record_is_one_insert_and_does_not_touch_other_brokers(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0905123457")
        _record()(broker_id=a, chat_id=a, update_id=51, message_id=1, kind="text", text="x")
        _record()(broker_id=b, chat_id=b, update_id=52, message_id=1, kind="text", text="y")
        self.assertEqual([r["text"] for r in _events(self, a)], ["x"])
        self.assertEqual([r["text"] for r in _events(self, b)], ["y"])


# --------------------------------------------------------------------------------------
# C. Handlers write the event first (spec 2.5, 4.5; gate I11)
# --------------------------------------------------------------------------------------
class TestC_Handlers(tf.LinhFlowTest):

    def _one_door(self, row):
        self.assertIn(row["door"], DOORS, f"event {row['id']} ({row['kind']}) has door "
                                          f"{row['door']!r}; want exactly one door from spec 2.3")

    async def test_c1_hand_pasted_text_leaves_one_text_row_with_a_door(self):
        uid = self.broker(phone="0905123456")
        await self.text(uid, POST)
        rows = _events(self, uid)
        self.assertEqual([r["kind"] for r in rows], ["text"], f"rows: {rows}")
        self.assertEqual(rows[0]["text"], POST)
        self.assertEqual(rows[0]["chat_id"], uid)
        self._one_door(rows[0])

    async def test_c2_single_photo_leaves_one_photo_row_with_a_door(self):
        uid = self.broker(phone="0905123456")
        await self.photo(uid, "p1", caption=POST)
        rows = _events(self, uid)
        self.assertEqual([(r["kind"], r["file_id"]) for r in rows], [("photo", "p1")])
        self._one_door(rows[0])

    async def test_c3_album_of_six_leaves_six_photo_rows_each_with_a_door(self):
        uid = self.broker(phone="0905123456")
        ids = [f"m{i}" for i in range(6)]
        await self.album(uid, ids, caption=POST, mg_id="mg6")
        await self.drain()
        rows = _events(self, uid)
        self.assertEqual(sorted(r["file_id"] for r in rows), sorted(ids), f"rows: {rows}")
        self.assertTrue(all(r["kind"] == "photo" and r["media_group_id"] == "mg6" for r in rows))
        for r in rows:
            self._one_door(r)

    async def test_c4_intake_button_tap_leaves_one_callback_row(self):
        uid = self.broker(phone="0905123456")
        await self.text(uid, POST)
        before = len(_events(self, uid))
        await self.cb(uid, "buf:done")
        rows = _events(self, uid)[before:]
        self.assertEqual([(r["kind"], r["callback_data"]) for r in rows],
                         [("callback", "buf:done")])

    async def test_c5_non_intake_button_tap_leaves_no_row(self):
        """Spec 4.5: only the intake families are events; menu taps are not."""
        uid = self.broker(phone="0905123456")
        _need_table(self)
        await self.cb(uid, "menu:home")
        self.assertEqual(_events(self, uid), [])

    async def test_c6_text_and_photo_of_two_brokers_stay_with_their_sender(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0905123457")
        await self.text(a, POST)
        await self.photo(b, "pb", caption=POST)
        self.assertEqual([r["kind"] for r in _events(self, a)], ["text"])
        self.assertEqual([r["kind"] for r in _events(self, b)], ["photo"])

    async def test_c7_redelivered_text_update_adds_no_row_and_no_second_effect(self):
        """Gate I11: Telegram re-delivers after a restart. Second delivery: no row, no reply,
        no second copy of the text in the basket."""
        uid = self.broker(phone="0905123456")
        upd = _Upd(9001, message=self._msg(uid, text=POST))
        await bot.on_text(upd, self.ctx(uid))
        await self.drain()
        mark = len(self.outbox)
        texts_before = list(_buffers.get(uid, {}).get("texts") or [])
        await bot.on_text(upd, self.ctx(uid))
        await self.drain()
        self.assertEqual(len(_events(self, uid)), 1, "second delivery wrote a second row")
        self.assertEqual(self.outbox[mark:], [], "second delivery sent messages again")
        self.assertEqual(list(_buffers.get(uid, {}).get("texts") or []), texts_before,
                         "second delivery changed the text basket")

    async def test_c8_redelivered_photo_update_adds_no_row_and_no_second_photo(self):
        uid = self.broker(phone="0905123456")
        await self.text(uid, POST)
        upd = _Upd(9002, message=self._msg(uid, photo_ids=["rp1"]))
        await feat_intake.on_photo(upd, self.ctx(uid))
        await self.drain()
        photos_before = list(_buffers.get(uid, {}).get("photos") or [])
        await feat_intake.on_photo(upd, self.ctx(uid))
        await self.drain()
        rows = [r for r in _events(self, uid) if r["kind"] == "photo"]
        self.assertEqual(len(rows), 1, "second delivery wrote a second photo row")
        self.assertEqual(list(_buffers.get(uid, {}).get("photos") or []), photos_before,
                         "second delivery added the photo to the basket again")

    async def test_c9_db_write_failure_never_blocks_intake_and_is_logged(self):
        """Spec 2.5: a DB error while writing the event logs and intake goes on the legacy path.
        The failure is real (table gone), so it works however the write is wrapped."""
        uid = self.broker(phone="0905123456")
        _need_table(self)
        with _conn() as c:
            c.execute("DROP TABLE intake_events")
        with self.assertLogs(level="WARNING") as logs:
            await self.text(uid, POST)
        self.assertIn(uid, _buffers, "intake stopped when the event write failed")
        self.assertTrue(self.outbox, "broker got no reply when the event write failed")
        joined = "\n".join(logs.output).lower()
        self.assertTrue("intake" in joined and "event" in joined and "fail" in joined,
                        f"no 'intake event write failed' log line: {logs.output}")

    async def test_control_text_still_opens_a_basket_and_replies(self):
        """Behaviour that C1a must not change (green on main)."""
        uid = self.broker(phone="0905123456")
        await self.text(uid, POST)
        self.assertIn(uid, _buffers)
        self.assertTrue(self.outbox)

    async def test_control_album_still_reaches_the_media_group_cache(self):
        uid = self.broker(phone="0905123456")
        await self.album(uid, ["k1", "k2"], caption=POST, mg_id="mgK")
        seen = any(set(e.get("photos") or []) >= {"k1", "k2"} for e in _media_groups.values()) \
            or set((_buffers.get(uid) or {}).get("photos") or []) >= {"k1", "k2"} \
            or any(self.ctx(uid).user_data.values())
        self.assertTrue(seen, "album photos went nowhere")


# --------------------------------------------------------------------------------------
# D. Retention (spec 2.4; gate I14; owner 5/11)
# --------------------------------------------------------------------------------------
class TestD_Purge(tf.LinhFlowTest):

    T0 = 1_750_000_000.0

    def _seed(self, uid):
        """Three events: received at T0 (old), T0 + 1 s (boundary) and T0 + 3 days (young)."""
        for i, t in enumerate((self.T0, self.T0 + 1, self.T0 + 3 * DAY)):
            with _at(t):
                _record()(broker_id=uid, chat_id=uid, update_id=700 + i, message_id=700 + i,
                          kind="text", text=f"post {i}")

    def _seed_batches(self, uid):
        _need_table(self, "intake_batches")
        with _conn() as c:
            for bid, t in (("ib:old", self.T0), ("ib:edge", self.T0 + 1),
                           ("ib:young", self.T0 + 3 * DAY)):
                c.execute("INSERT INTO intake_batches (id, broker_id, opened_at, purge_after) "
                          "VALUES (?,?,?,?)", (bid, uid, t, t + WEEK))

    def _batch_ids(self):
        with _conn() as c:
            return {r["id"] for r in c.execute("SELECT id FROM intake_batches")}

    async def test_d1_purge_deletes_rows_past_7_days_and_keeps_the_row_at_exactly_7_days(self):
        uid = self.broker(phone="0905123456")
        self._seed(uid)
        # now = T0 + 7 days + 1 s: the T0 row is 1 s past its week, the T0 + 1 row is exactly
        # at its week (kept), the young row is kept.
        with _at(self.T0 + WEEK + 1):
            _purge()()
        self.assertEqual([r["text"] for r in _events(self, uid)], ["post 1", "post 2"])

    async def test_d2_purge_before_any_row_is_due_deletes_nothing(self):
        uid = self.broker(phone="0905123456")
        self._seed(uid)
        with _at(self.T0 + WEEK):
            _purge()()
        self.assertEqual(len(_events(self, uid)), 3, "a row exactly 7 days old was deleted")

    async def test_d3_purge_also_clears_intake_batches_by_the_same_rule(self):
        uid = self.broker(phone="0905123456")
        self._seed_batches(uid)
        with _at(self.T0 + WEEK + 1):
            _purge()()
        self.assertEqual(self._batch_ids(), {"ib:edge", "ib:young"})

    async def test_d4_after_purge_no_row_older_than_7_days_remains(self):
        uid = self.broker(phone="0905123456")
        self._seed(uid)
        now = self.T0 + 30 * DAY
        with _at(now):
            _purge()()
        old = [r for r in _events(self, uid) if r["received_at"] < now - WEEK]
        self.assertEqual(old, [])

    async def test_d5_bot_schedules_a_daily_intake_purge(self):
        """Spec 2.4 says bot.post_init; on main the daily jobs (reminder purge included) are
        registered in bot.register_jobs. Either place counts: run a fake app through
        register_jobs and look for a daily job whose callback is about intake."""
        calls = []

        class _JQ:
            def run_daily(self, cb, *a, **k):
                calls.append(getattr(cb, "__name__", repr(cb)))

            def run_repeating(self, *a, **k):
                pass

            def run_once(self, *a, **k):
                pass

        class _App:
            job_queue = _JQ()

        bot.register_jobs(_App())
        if not any("intake" in c.lower() for c in calls):
            src = inspect.getsource(bot)
            calls += re.findall(r"run_daily\(\s*([\w.]+)", src)
        self.assertTrue(any("intake" in c.lower() for c in calls),
                        f"no daily intake purge job; run_daily targets: {calls}")


if __name__ == "__main__":
    import unittest
    unittest.main()
