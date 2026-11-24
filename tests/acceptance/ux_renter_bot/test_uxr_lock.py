"""UX bot khách đợt 1, section 0: the renter bot locks its buttons like the broker bot.
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 0 (0.1 data layer, 0.2 shared UI wrapper, 0.3 registry).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Callback names and i18n keys fixed by the gate: see the table at the top of uxr_harness.py. The renter lock's ✓ and ↩
buttons are found by position (row 1 = ✓, row 2 = ↩), never by their callback_data.
The broker-bot tests in tests/acceptance/btnlock/ stay the reference (spec 0.2) and are not rewritten here.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from uxr_harness import (  # noqa: F401
    UID, Renter, data_with, dc_answer, deal_check_bubble, edits, labels, prod, rows, rw, sends_or_replies, sent_label,
    spy, world)

LOCK_COLS = ("chat_id", "message_id", "kind", "callback_data", "chosen_label", "original_text",
             "original_keyboard_json", "user_id", "locked_at")


def _lock_api():
    from core import choice_lock
    return choice_lock


def _claim(path, chat, msg, data, bot=None):
    kw = {"path": path} if bot is None else {"path": path, "bot": bot}
    try:
        return _lock_api().claim(chat, msg, "A", data, "Yes", "Question?", '{"inline_keyboard": []}', chat, now=1.0,
                                 **kw)
    except TypeError as exc:
        raise AssertionError(f"choice_lock.claim takes no bot= yet (spec 0.1): {exc}")


def _get(path, chat, msg, bot=None):
    kw = {"path": path} if bot is None else {"path": path, "bot": bot}
    try:
        return _lock_api().get(chat, msg, **kw)
    except TypeError as exc:
        raise AssertionError(f"choice_lock.get takes no bot= yet (spec 0.1): {exc}")


@pytest.fixture
def lockdb(tmp_path):
    from db.core import init_db
    path = str(tmp_path / "locks.db")
    init_db(path)
    return path


# ---------------------------------------------------------------- 0.1 data layer

def test_same_message_id_in_broker_and_renter_bot_are_two_separate_locks(lockdb):
    assert _claim(lockdb, 501, 9, "rf:renew:x", bot="broker") is True, "setup: the broker lock is taken"
    assert _claim(lockdb, 501, 9, "rb:dc:x", bot="renter") is True, \
        "a renter-bot lock on the same (chat_id, message_id) must not be blocked by the broker-bot lock"
    renter_lock = _get(lockdb, 501, 9, bot="renter")
    broker_lock = _get(lockdb, 501, 9, bot="broker")
    assert renter_lock and renter_lock["callback_data"] == "rb:dc:x", f"renter lock read back: {renter_lock}"
    assert broker_lock and broker_lock["callback_data"] == "rf:renew:x", f"broker lock read back: {broker_lock}"
    try:
        _lock_api().release(501, 9, bot="renter", path=lockdb)
    except TypeError as exc:
        raise AssertionError(f"choice_lock.release takes no bot= yet (spec 0.1): {exc}")
    assert _get(lockdb, 501, 9, bot="renter") is None, "release(bot='renter') frees the renter lock"
    assert _get(lockdb, 501, 9, bot="broker") is not None, "releasing the renter lock must keep the broker lock"


def test_old_choice_locks_table_without_bot_column_keeps_its_row_as_a_broker_lock(tmp_path):
    """Staging has the table from 3ab76f13 (no `bot` column, key (chat_id, message_id)); init_db must rebuild it and
    keep every old row with bot='broker'."""
    path = str(tmp_path / "old.db")
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE choice_locks (chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL,"
                     " kind TEXT NOT NULL, callback_data TEXT NOT NULL, chosen_label TEXT NOT NULL,"
                     " original_text TEXT NOT NULL, original_keyboard_json TEXT NOT NULL, user_id INTEGER NOT NULL,"
                     " locked_at REAL NOT NULL, PRIMARY KEY (chat_id, message_id))")
        conn.execute("INSERT INTO choice_locks VALUES (?,?,?,?,?,?,?,?,?)",
                     (777, 42, "K", "delconfirm:abc", "Đã xoá", "Xoá căn?", '{"inline_keyboard": []}', 777, 123.0))
        conn.commit()
    from db.core import init_db
    init_db(path)
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        cols = {r[1] for r in conn.execute("PRAGMA table_info(choice_locks)")}
        got = [dict(r) for r in conn.execute("SELECT * FROM choice_locks")]
    assert "bot" in cols, f"init_db must add the bot column to the old table; columns are {sorted(cols)}"
    assert len(got) == 1 and got[0]["bot"] == "broker" and got[0]["callback_data"] == "delconfirm:abc" \
        and got[0]["locked_at"] == 123.0, f"the old row must survive as a broker lock: {got}"
    assert _get(path, 777, 42) is not None, "get() without bot= still finds the old broker lock"
    assert _claim(path, 777, 42, "rb:dc:x", bot="renter") is True, "the renter bot can lock the same ids"


def test_guard_claim_without_bot_still_works_like_before(lockdb):          # GUARD (broker bot code unchanged)
    api = _lock_api()
    assert api.claim(601, 1, "A", "rf:renew:x", "Yes", "Q", "{}", 601, path=lockdb) is True
    assert api.claim(601, 1, "A", "rf:renew:x", "Yes", "Q", "{}", 601, path=lockdb) is False
    assert api.get(601, 1, path=lockdb)["callback_data"] == "rf:renew:x"


# ---------------------------------------------------------------- 0.3 rb:dc (type A)

def _dc_scene(world, lang="en"):
    rid = world.request(tg=UID, lang=lang, bridge=False)
    renter = Renter(world, UID, lang)
    return rid, renter, deal_check_bubble(renter, rid)


def _a_lock_shape(bubble):
    """[(first char of each row's label)], rows of one button each."""
    return [tuple(label[:1] for label, _d in row) for row in rows(bubble)]


def test_rbdc_answer_leaves_check_with_original_label_and_choose_again_en(world):
    rid, renter, q = _dc_scene(world, "en")
    original = dict((d, l) for row in rows(q) for l, d in row if d)
    pick = data_with(q, f"rb:dc:{rid[3:]}:d:")
    renter.tap(q, pick)
    assert dc_answer(world, rid) == "deposited", "setup: the first tap stores the answer"
    assert len(rows(q)) == 2, f"type A keeps exactly two rows [✓ label][↩ ...]; keyboard is {rows(q)}"
    assert rows(q)[0][0][0] == "✓ " + original[pick], f"row 1 is '✓ <original label>': {rows(q)}"
    assert rows(q)[1][0][0] == "↩ Choose again", f"row 2 is '↩ Choose again' for an en renter: {rows(q)}"


def test_rbdc_choose_again_label_is_vietnamese_for_a_vi_renter(world):
    rid, renter, q = _dc_scene(world, "vi")
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:n:"))
    assert len(rows(q)) == 2 and rows(q)[1][0][0] == "↩ Chọn lại", f"vi renter: row 2 is '↩ Chọn lại': {rows(q)}"


def test_rbdc_tapping_the_check_only_toasts_and_writes_nothing(world):
    rid, renter, q = _dc_scene(world)
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:d:"))
    assert len(rows(q)) == 2, f"the answer must lock the message (type A, two rows); keyboard is {rows(q)}"
    states = world.q("SELECT COUNT(*) AS n FROM renter_home_states")[0]["n"]
    answered = world.q("SELECT answered_at FROM renter_deal_checks WHERE request_id=?", rid)
    out = renter.tap(q, rows(q)[0][0][1])
    assert out == [], f"tapping ✓ must not edit or send: {out}"
    assert any(t for t in renter.toasts()), "tapping ✓ shows a short toast (Already chosen)"
    assert world.q("SELECT COUNT(*) AS n FROM renter_home_states")[0]["n"] == states
    assert world.q("SELECT answered_at FROM renter_deal_checks WHERE request_id=?", rid) == answered


def test_rbdc_old_answer_button_on_a_locked_message_runs_nothing(world):
    """An old callback on the same message (bridge / leftover copy) only toasts."""
    rid, renter, q = _dc_scene(world)
    other = data_with(q, f"rb:dc:{rid[3:]}:x:")
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:d:"))
    out = renter.tap(q, other)
    assert dc_answer(world, rid) == "deposited", "a locked question must not take another answer"
    assert out == [], f"no edit, no message: {out}"


def test_rbdc_choose_again_within_10_minutes_restores_question_and_new_answer_counts(world):
    rid, renter, q = _dc_scene(world)
    text0, labels0 = q.text, labels(q)
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:d:"))
    assert len(rows(q)) == 2, f"the answer must lock the message (type A, two rows); keyboard is {rows(q)}"
    world.clock.t += 9 * 60
    renter.tap(q, rows(q)[1][0][1])
    assert q.text == text0, f"Choose again brings the question text back: {q.text!r}"
    assert labels(q) == labels0, f"Choose again brings the original buttons back: {labels(q)}"
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:n:"))
    assert dc_answer(world, rid) == "negotiating", "the new answer after Choose again must be stored"
    assert len(rows(q)) == 2 and rows(q)[0][0][0].startswith("✓ "), f"locked again: {rows(q)}"


def test_rbdc_choose_again_after_10_minutes_is_refused_and_keeps_only_the_check(world):
    rid, renter, q = _dc_scene(world)
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:d:"))
    assert len(rows(q)) == 2, f"the answer must lock the message (type A, two rows); keyboard is {rows(q)}"
    answered_text = q.text
    check = rows(q)[0][0][0]
    world.clock.t += 10 * 60 + 1
    renter.tap(q, rows(q)[1][0][1])
    assert any("10 minutes" in t for t in renter.toasts()), f"the toast says '10 minutes': {renter.toasts()}"
    assert q.text == answered_text, "the question must not come back after 10 minutes"
    assert labels(q) == [check], f"only the ✓ button stays: {labels(q)}"
    renter.tap(q, f"rb:dc:{rid[3:]}:x:L-dc-1")
    assert dc_answer(world, rid) == "deposited"


def test_guard_rbdc_first_tap_still_stores_the_answer(world):          # GUARD
    rid, renter, q = _dc_scene(world)
    renter.tap(q, data_with(q, f"rb:dc:{rid[3:]}:x:"))
    assert dc_answer(world, rid) == "not_renting"


# ---------------------------------------------------------------- 0.3 rb:pc:y (type G)

def _price_bubble(world, renter, rid, key="h1", price=12_000_000):
    outbox = prod("renter.feat_renter_outbox")
    request = prod("db.renter").get_request(rid)
    payload = {"key": key, "price_vnd": price, "question": "The price of Home A changed. Still ask?"}
    body, markup = outbox._content({"kind": "notice:price_changed", "payload": json.dumps(payload)}, request)
    return renter.show(body, markup)


def test_rbpc_yes_locks_with_sent_time_and_a_second_tap_asks_no_broker(world, monkeypatch):
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    asks = spy(monkeypatch, prod("renter.renter_stock"), "ask", result=({}, 200))
    q = _price_bubble(world, renter, rid)
    yes = data_with(q, "rb:pc:y:")
    renter.tap(q, yes)
    assert len(asks) == 1, "setup: Yes asks the broker once"
    assert labels(q) == [sent_label(world, "en")], f"type G: one button '✓ Sent HH:MM' (Vietnam time): {labels(q)}"
    out = renter.tap(q, yes)
    assert len(asks) == 1, "a second Yes on the same message must not ask the broker again"
    assert out == [], f"no edit, no message on the second tap: {out}"


# ---------------------------------------------------------------- 0.3 rb:closeyes (type G)

def test_rbcloseyes_locks_with_sent_time_and_a_second_tap_tells_no_broker(world, monkeypatch):
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    closes = spy(monkeypatch, prod("renter.renter_rules"), "close_request_for")
    feat = prod("renter.feat_renter")
    body, markup = feat._open_view(prod("db.renter").get_request(rid), "en", mine=True)
    q = renter.show(body, markup)
    renter.tap(q, "rb:close:" + rid)
    yes = data_with(q, "rb:closeyes:")
    renter.tap(q, yes)
    assert len(closes) == 1, "setup: Yes closes the request once (close_request_for tells the brokers)"
    assert labels(q) == [sent_label(world, "en")], f"type G: one button '✓ Sent HH:MM': {labels(q)}"
    out = renter.tap(q, yes)
    assert len(closes) == 1, "a second Yes on the same message must not run the close (and its broker notices) again"
    assert out == [], f"no edit, no message on the second tap: {out}"
