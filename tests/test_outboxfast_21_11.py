"""OUTBOXFAST 21/11: web->bot outbox rows go out every 2 s; heavy work stays at 30 s."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bot
import db
from broker_clients import feat_match
from core import config
from intake import feat_intake


class _JQ:
    def __init__(self):
        self.reps = []

    def run_repeating(self, cb, interval=None, first=None, **kw):
        self.reps.append((cb, interval, first, kw))

    def run_daily(self, *a, **k):
        pass

    def run_once(self, *a, **k):
        pass

    def run_monthly(self, *a, **k):
        pass


def _jobs():
    jq = _JQ()
    bot.register_jobs(SimpleNamespace(job_queue=jq))
    return jq.reps


def test_fast_outbox_send_job_registered_every_two_seconds():
    fast = [r for r in _jobs() if r[0] is bot._outbox_send_job]
    assert len(fast) == 1
    assert fast[0][1] <= 2 and fast[0][2] <= 2
    assert fast[0][3]["job_kwargs"]["max_instances"] == 1


def test_heavy_work_stays_at_30s_and_not_in_fast_job():
    heavy = [r for r in _jobs() if r[0] is bot._outbox_poller]
    assert len(heavy) == 1 and heavy[0][1] == 30
    ctx = SimpleNamespace(bot=AsyncMock())
    with patch("db.renter_owner.sync_closed") as sync, \
         patch.object(feat_match, "release_expired_slots_tick", new=AsyncMock()) as rel, \
         patch.object(db.match, "expire_old_requests") as exp, \
         patch.object(db.match, "pending_close_notices", return_value=[]) as pend, \
         patch.object(db, "list_open_requests", return_value=[]) as lst:
        asyncio.run(bot._outbox_send_job(ctx))
        counts = [m.call_count for m in (sync, rel, exp, pend, lst)]
        assert counts == [0] * 5
        asyncio.run(bot._outbox_poller(ctx))
        assert sync.call_count == 1 and rel.call_count == 1 and exp.call_count == 1


def _ctx():
    return SimpleNamespace(bot=AsyncMock(), user_data={}, application=SimpleNamespace(user_data={}))


def test_web_draft_saved_sent_exactly_once_even_when_runs_overlap():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db()
        db.queue_notification("web_draft_saved", payload={"broker_id": 78, "listing_id": "tg:one"})
        async def slow(*a, **k):
            await asyncio.sleep(0.05)  # lets the second run interleave mid-send

        with patch.object(feat_intake, "handle_web_draft_saved", new=AsyncMock(side_effect=slow)) as h:
            async def go():
                await bot._outbox_send_job(_ctx())
                await bot._outbox_send_job(_ctx())
            asyncio.run(go())
            assert h.call_count == 1
            # overlapping runs on a fresh row: both pop it, only one may send
            db.queue_notification("web_draft_saved", payload={"broker_id": 78, "listing_id": "tg:ov"})

            async def overlap():
                await asyncio.gather(bot._outbox_send_job(_ctx()), bot._outbox_send_job(_ctx()))
            asyncio.run(overlap())
            assert h.call_count == 2
        # two runs racing to claim one row: exactly one wins
        db.queue_notification("web_draft_saved", payload={"broker_id": 78, "listing_id": "tg:two"})
        rows = db.pop_unsent_notifications()
        assert len(rows) == 1
        a = db.notify.claim_notification(rows[0]["id"])
        b = db.notify.claim_notification(rows[0]["id"])
        assert (a, b) == (True, False)


def test_failed_send_keeps_old_behaviour_row_dropped_not_retried():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db()
        db.queue_notification("web_draft_saved", payload={"broker_id": 78, "listing_id": "tg:one"})
        with patch.object(feat_intake, "handle_web_draft_saved",
                          new=AsyncMock(side_effect=RuntimeError("boom"))) as h:
            asyncio.run(bot._outbox_send_job(_ctx()))
            asyncio.run(bot._outbox_send_job(_ctx()))
            assert h.call_count == 1
        assert db.pop_unsent_notifications() == []
