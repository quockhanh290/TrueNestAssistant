"""P4 cutover: a copied chat id is not the same thing as starting the new bot."""
import asyncio
import json
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram.error import Forbidden

from core import config


BROKER = 91212001
RENTER = 91212002
NEVER_STARTED = Forbidden("Forbidden: bot can't initiate conversation with a user")
REAL_BLOCK = Forbidden("Forbidden: bot was blocked by the user")


@pytest.fixture
def world(tmp_path, monkeypatch):
    path = str(tmp_path / "p4.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    import db
    db.init_db()
    db.get_or_create_broker(BROKER, "p4", "P4 Broker")
    return SimpleNamespace(db=db, path=path)


def _outbox_row(world, nid):
    with closing(world.db.core.connect(world.path)) as conn:
        row = conn.execute("SELECT * FROM outbox_notifications WHERE id=?", (nid,)).fetchone()
        return dict(row)


def test_never_started_keeps_message_pending_without_consuming_retry_budget(world):
    nid = world.db.queue_notification(
        "broker_text", payload={"broker_id": BROKER, "text": "cutover"}, path=world.path)
    row = world.db.pop_unsent_notifications(path=world.path)[0]
    assert world.db.notify.claim_notification(nid, path=world.path)

    assert world.db.notify.classify_send_error(NEVER_STARTED) == "transient"
    assert world.db.notify.retry_outbox_row(row, NEVER_STARTED, path=world.path)

    parked = _outbox_row(world, nid)
    payload = json.loads(parked["payload"])
    assert parked["sent_at"] is None
    assert parked["not_before"] == world.db.notify.NOT_STARTED_PARK_UNTIL
    assert payload["_parked"] == "bot_not_started"
    assert "_attempts" not in payload
    assert world.db.pop_unsent_notifications(path=world.path) == []
    assert world.db.outbox_block.is_not_started(BROKER, world.path)
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)


def test_start_releases_parked_message_for_automatic_delivery(world):
    nid = world.db.queue_notification(
        "broker_text", payload={"broker_id": BROKER, "text": "after start"}, path=world.path)
    row = world.db.pop_unsent_notifications(path=world.path)[0]
    world.db.notify.claim_notification(nid, path=world.path)
    world.db.notify.retry_outbox_row(row, NEVER_STARTED, path=world.path)

    # bot.record_last_seen calls this for /start, any private message, or a callback.
    assert world.db.outbox_block.clear(BROKER, world.path)

    due = world.db.pop_unsent_notifications(path=world.path)
    assert [item["id"] for item in due] == [nid]
    assert _outbox_row(world, nid)["not_before"] is None
    assert not world.db.outbox_block.is_not_started(BROKER, world.path)


def test_real_block_stays_permanent_and_uses_existing_block_flag(world):
    assert world.db.notify.classify_send_error(REAL_BLOCK) == "permanent"
    assert world.db.outbox_block.is_blocked_error(REAL_BLOCK)
    assert not world.db.outbox_block.is_not_started_error(REAL_BLOCK)
    world.db.outbox_block.mark_blocked(BROKER, str(REAL_BLOCK), world.path)
    assert world.db.outbox_block.is_blocked(BROKER, world.path)
    assert not world.db.outbox_block.is_not_started(BROKER, world.path)


def test_reminder_and_feeblock_reopen_after_interaction(world):
    from db import broker_terms
    from reminders.feat_reminders import ReminderSender

    class Bot:
        async def send_message(self, *args, **kwargs):
            raise NEVER_STARTED

    result = asyncio.run(ReminderSender(Bot()).send(
        "viewing_pre", BROKER, [("viewing-1", "window-1")], "hello"))
    assert result == "skipped_not_started"
    with closing(world.db.core.connect(world.path)) as conn:
        reminder = conn.execute(
            "SELECT status FROM reminder_log WHERE broker_id=?", (BROKER,)).fetchone()
        conn.execute("INSERT OR REPLACE INTO feeblock_debt_state "
                     "(broker_id,active,notified_at,attempt_at) VALUES (?,1,NULL,NULL)", (BROKER,))
        conn.commit()
    assert reminder[0] == "skipped_not_started"

    broker_terms.mark_first_block_failed(
        BROKER, forbidden=True, now=1000, path=world.path, error=NEVER_STARTED)
    with closing(world.db.core.connect(world.path)) as conn:
        debt = conn.execute(
            "SELECT notified_at,attempt_at FROM feeblock_debt_state WHERE broker_id=?", (BROKER,)).fetchone()
    assert tuple(debt) == (None, 1000)
    assert broker_terms.first_block_due(path=world.path, now=1000) == []

    assert world.db.outbox_block.clear(BROKER, world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        assert conn.execute(
            "SELECT 1 FROM reminder_log WHERE broker_id=?", (BROKER,)).fetchone() is None
        debt = conn.execute(
            "SELECT notified_at,attempt_at FROM feeblock_debt_state WHERE broker_id=?", (BROKER,)).fetchone()
    assert tuple(debt) == (None, None)


def test_renter_never_started_parks_and_interaction_releases_notice(world):
    from db import renter
    from renter import renter_notify

    renter.migrate(world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        conn.execute(
            "INSERT INTO renter_message_queue "
            "(id,renter_telegram_id,request_id,kind,payload,created_at,next_try_at) "
            "VALUES ('p4-renter',?,NULL,'notice:test','{}',1,1)", (RENTER,))
        conn.commit()

    renter_notify.mark_failed(
        "p4-renter", 10, "Forbidden", path=world.path, error=NEVER_STARTED)
    with closing(world.db.core.connect(world.path)) as conn:
        row = conn.execute(
            "SELECT attempts,failed_at,next_try_at FROM renter_message_queue WHERE id='p4-renter'").fetchone()
    assert tuple(row) == (0, None, renter_notify.NOT_STARTED_PARK_UNTIL)
    assert renter_notify.is_not_started(RENTER, world.path)

    assert renter_notify.release_not_started(RENTER, world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        row = conn.execute(
            "SELECT failed_at,next_try_at FROM renter_message_queue WHERE id='p4-renter'").fetchone()
    assert tuple(row) == (None, 0)
    assert not renter_notify.is_not_started(RENTER, world.path)


def test_start_releases_parked_send_queue_row_but_not_a_quiet_hours_row(world):
    from db import send_queue

    send_queue.enqueue("share_booking_nudge", "sb:p4a", BROKER, {}, now=1.0, path=world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        conn.execute("UPDATE send_queue SET next_try_at=?", (253402300799.0,))
        conn.execute(
            "INSERT INTO outbox_notifications (ntype,payload,not_before,created_at) "
            "VALUES ('broker_text',?,?,1)",
            (json.dumps({"broker_id": BROKER, "text": "later"}), 4102444800.0))
        conn.commit()
    world.db.outbox_block.mark_not_started(BROKER, "never started", world.path)

    assert world.db.outbox_block.clear(BROKER, world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        assert conn.execute("SELECT next_try_at FROM send_queue").fetchone()[0] == 0
        assert conn.execute("SELECT not_before FROM outbox_notifications").fetchone()[0] == 4102444800.0



def test_feeblock_notice_already_sent_stays_sent_after_start(world):
    world.db.outbox_block.mark_not_started(BROKER, "never started", world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO feeblock_debt_state (broker_id,active,notified_at,attempt_at) "
                     "VALUES (?,1,500,500)", (BROKER,))
        conn.commit()
    world.db.outbox_block.clear(BROKER, world.path)
    with closing(world.db.core.connect(world.path)) as conn:
        row = conn.execute("SELECT notified_at FROM feeblock_debt_state WHERE broker_id=?", (BROKER,)).fetchone()
    assert row[0] == 500


def test_send_queue_never_started_parks_without_spending_attempts(world):
    from db import send_queue

    send_queue.enqueue("share_booking_nudge", "sb:p4b", BROKER, {}, now=1.0, path=world.path)

    async def send(_broker, _payload):
        raise NEVER_STARTED

    asyncio.run(send_queue.send_due(send, now=5000, path=world.path))
    with closing(world.db.core.connect(world.path)) as conn:
        row = conn.execute("SELECT status,attempts,next_try_at FROM send_queue").fetchone()
    assert tuple(row) == ("queued", 0, 253402300799.0)
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)
    assert world.db.outbox_block.is_not_started(BROKER, world.path)


def test_listing_match_notice_never_started_is_logged_not_blocked_and_reopens(world, monkeypatch):
    from db import listing_match_notice
    from reminders import feat_notify

    monkeypatch.setattr(listing_match_notice, "new_listing_match_notice", lambda *a, **k: {
        "text": "match", "buttons": [], "claims": [("listing-9", "w1")]})
    with closing(world.db.core.connect(world.path)) as conn:
        conn.execute("INSERT INTO reminder_log (kind,ref_id,window_key,broker_id,status,created_at) "
                     "VALUES ('listing_match','listing-9','w1',?,'claimed',1)", (BROKER,))
        conn.commit()

    class Bot:
        async def send_message(self, *args, **kwargs):
            raise NEVER_STARTED

    ctx = SimpleNamespace(bot=Bot())
    with pytest.raises(Forbidden):
        asyncio.run(feat_notify.send_listing_match_notice(ctx, {"broker_id": BROKER, "listing_id": 9}))
    with closing(world.db.core.connect(world.path)) as conn:
        status = conn.execute("SELECT status FROM reminder_log WHERE broker_id=?", (BROKER,)).fetchone()[0]
    assert status == "skipped_not_started"
    assert world.db.outbox_block.is_not_started(BROKER, world.path)
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)


def test_first_block_notice_never_started_is_retried_not_handled(world, monkeypatch):
    from db import broker_terms
    from renter import feat_renter_dispatch

    monkeypatch.setattr(broker_terms, "first_block_due", lambda *a, **k: [BROKER])
    monkeypatch.setattr(broker_terms, "first_block_text", lambda *a, **k: "fee")
    monkeypatch.setattr(feat_renter_dispatch, "_fee_pass", lambda bot: {})
    monkeypatch.setattr(feat_renter_dispatch, "_first_block_next_scan", 0.0)
    with closing(world.db.core.connect(world.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO feeblock_debt_state (broker_id,active,notified_at,attempt_at) "
                     "VALUES (?,1,NULL,NULL)", (BROKER,))
        conn.commit()

    class Bot:
        async def send_message(self, *args, **kwargs):
            raise NEVER_STARTED

    asyncio.run(feat_renter_dispatch.send_first_block_notices(SimpleNamespace(bot=Bot())))
    with closing(world.db.core.connect(world.path)) as conn:
        notified = conn.execute("SELECT notified_at FROM feeblock_debt_state WHERE broker_id=?",
                                (BROKER,)).fetchone()[0]
    assert notified is None
    assert world.db.outbox_block.is_not_started(BROKER, world.path)


def test_renter_private_message_releases_parked_notices(world):
    from db import renter
    from renter import feat_renter, renter_notify

    renter.migrate(world.path)
    renter_notify.mark_not_started(RENTER, "never started", world.path)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=RENTER, is_bot=False),
                             effective_chat=SimpleNamespace(type="private"))
    assert renter_notify.is_not_started(RENTER, world.path)
    asyncio.run(feat_renter.release_not_started(update, None))
    assert not renter_notify.is_not_started(RENTER, world.path)


# ---- P4 round 2: bot.py hook, bridge lane, match_close, renter outbox branches ----

def _park(world, ntype="broker_text", payload=None):
    nid = world.db.queue_notification(
        ntype, payload=payload or {"broker_id": BROKER, "text": "cutover"}, path=world.path)
    row = world.db.pop_unsent_notifications(path=world.path)[0]
    world.db.notify.claim_notification(nid, path=world.path)
    world.db.notify.retry_outbox_row(row, NEVER_STARTED, path=world.path)
    return nid


def _private_update(text):
    return SimpleNamespace(
        effective_user=SimpleNamespace(id=BROKER, is_bot=False),
        effective_chat=SimpleNamespace(type="private"),
        message=SimpleNamespace(text=text, date=None), callback_query=None)


def test_bot_record_last_seen_start_reopens_never_started_parked_rows(world):
    import bot

    nid = _park(world)
    assert world.db.outbox_block.is_not_started(BROKER, world.path)
    assert world.db.pop_unsent_notifications(path=world.path) == []
    asyncio.run(bot.record_last_seen(_private_update("/start"), SimpleNamespace()))

    assert not world.db.outbox_block.is_not_started(BROKER, world.path)
    assert _outbox_row(world, nid)["not_before"] is None
    assert [r["id"] for r in world.db.pop_unsent_notifications(path=world.path)] == [nid]


def test_bot_record_last_seen_still_clears_real_block(world):
    import bot

    world.db.outbox_block.mark_blocked(BROKER, "blocked", world.path)
    asyncio.run(bot.record_last_seen(_private_update("hi"), SimpleNamespace()))
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)


def test_bridge_lane_never_started_parks_row_and_start_reopens_it(world, monkeypatch):
    from broker_clients import feat_match

    nid = world.db.queue_notification(
        "broker_text", payload={"broker_id": BROKER, "text": "bridge"}, path=world.path)
    n = world.db.pop_unsent_notifications(path=world.path)[0]

    async def boom(ctx, row):
        raise NEVER_STARTED
    monkeypatch.setattr(feat_match, "_handle_bridge_outbox_row", boom)
    asyncio.run(feat_match._send_bridge_row(SimpleNamespace(), n))

    row = _outbox_row(world, nid)
    assert row["sent_at"] is None
    assert row["not_before"] == world.db.notify.NOT_STARTED_PARK_UNTIL
    assert world.db.outbox_block.is_not_started(BROKER, world.path)
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)
    assert world.db.outbox_block.clear(BROKER, world.path)
    assert [r["id"] for r in world.db.pop_unsent_notifications(path=world.path)] == [nid]


def test_bridge_lane_real_block_is_still_closed_and_flagged(world, monkeypatch):
    from broker_clients import feat_match

    nid = world.db.queue_notification(
        "broker_text", payload={"broker_id": BROKER, "text": "bridge"}, path=world.path)
    n = world.db.pop_unsent_notifications(path=world.path)[0]

    async def boom(ctx, row):
        raise REAL_BLOCK
    monkeypatch.setattr(feat_match, "_handle_bridge_outbox_row", boom)
    asyncio.run(feat_match._send_bridge_row(SimpleNamespace(), n))
    assert _outbox_row(world, nid)["sent_at"] is not None
    assert world.db.outbox_block.is_blocked(BROKER, world.path)


def test_match_close_notice_never_started_is_parked_not_dropped_and_reopens(world):
    from broker_clients import feat_match

    notice = {"broker_id": BROKER, "text_vi": "dong yeu cau", "request_id": "r-p4"}
    world.db.queue_notification("match_close", "r-p4", payload={"notices": [notice]}, path=world.path)

    class Bot:
        async def send_message(self, *args, **kwargs):
            raise NEVER_STARTED
    asyncio.run(feat_match.send_outbox_notifications(SimpleNamespace(bot=Bot())))

    assert world.db.outbox_block.is_not_started(BROKER, world.path)
    assert not world.db.outbox_block.is_blocked(BROKER, world.path)
    assert world.db.pop_unsent_notifications(path=world.path) == []
    with closing(world.db.core.connect(world.path)) as conn:
        parked = [dict(r) for r in conn.execute(
            "SELECT payload,not_before FROM outbox_notifications WHERE ntype='match_close' AND sent_at IS NULL")]
    assert len(parked) == 1 and parked[0]["not_before"] == world.db.notify.NOT_STARTED_PARK_UNTIL
    payload = json.loads(parked[0]["payload"])
    assert payload["notices"] == [notice] and "_attempts" not in payload

    assert world.db.outbox_block.clear(BROKER, world.path)
    due = world.db.pop_unsent_notifications(path=world.path)
    assert len(due) == 1 and due[0]["ntype"] == "match_close"


def test_renter_rc8_skips_never_started_and_parks_on_forbidden(world, monkeypatch):
    from db import renter, renter_consent
    from renter import feat_renter_outbox, renter_notify

    renter.migrate(world.path)
    monkeypatch.setattr(renter_consent, "enabled", lambda *a, **k: True)
    monkeypatch.setattr(renter_consent, "claim_rc8_candidates",
                        lambda **k: [{"renter_telegram_id": RENTER, "language": "en"}])
    monkeypatch.setattr(renter_notify, "outbox_batch", lambda now: [])
    monkeypatch.setattr(feat_renter_outbox, "_now", lambda: 2_000_000_000.0)
    calls = []

    class Bot:
        async def send_message(self, *args, **kwargs):
            calls.append(1)
            raise NEVER_STARTED
    ctx = SimpleNamespace(bot=Bot())
    asyncio.run(feat_renter_outbox._renter_tick(ctx))      # must not raise
    assert len(calls) == 1 and renter_notify.is_not_started(RENTER, world.path)
    asyncio.run(feat_renter_outbox._renter_tick(ctx))      # parked: no second send
    assert len(calls) == 1


def test_renter_askq_never_started_is_not_marked_blocked_but_real_block_is(world, monkeypatch):
    from db import renter
    from renter import feat_renter_outbox, renter_askq, renter_notify

    renter.migrate(world.path)
    marks = []
    monkeypatch.setattr(renter_askq, "mark_renter_delivery", lambda qid, value: marks.append((qid, value)))
    monkeypatch.setattr(feat_renter_outbox, "_content", lambda row, request: ("hi", None))
    item = {"row": {"id": "q1", "kind": "notice:askq_answer", "renter_telegram_id": RENTER,
                    "payload": json.dumps({"qid": "Q-1"})}, "request": {"id": "r"}}
    monkeypatch.setattr(renter_notify, "outbox_batch", lambda now: [item])
    monkeypatch.setattr(renter_notify, "mark_failed", lambda *a, **k: None)
    monkeypatch.setattr(renter_notify, "mark_sent", lambda *a, **k: None)

    def run(error):
        class Bot:
            async def send_message(self, *args, **kwargs):
                raise error
        asyncio.run(feat_renter_outbox._renter_tick(SimpleNamespace(bot=Bot())))

    run(NEVER_STARTED)
    assert marks == []
    run(REAL_BLOCK)
    assert marks == [("Q-1", "blocked")]
