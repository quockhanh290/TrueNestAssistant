"""Coverage for draining queued updates during graceful stop."""
import asyncio
import time
import unittest
from unittest.mock import patch

import graceful_stop


class FakeUpdater:
    def __init__(self, app=None):
        self.app = app
        self.running = True

    async def stop(self):
        self.running = False
        if self.app is not None:
            asyncio.get_running_loop().call_soon(self.app.start_handler)


class LateAlbumApp:
    def __init__(self):
        self.update_queue = asyncio.Queue()
        self.update_queue.put_nowait("album photo")
        self.updater = FakeUpdater(self)
        self.flush_finished = asyncio.Event()
        self.handler_task = None
        self.flush_task = None
        self.flush_finished_at_stop = None

    def start_handler(self):
        self.handler_task = asyncio.create_task(self.handle_one_update())

    async def handle_one_update(self):
        await self.update_queue.get()
        self.flush_task = asyncio.create_task(self.flush_album())
        self.update_queue.task_done()

    async def flush_album(self):
        await asyncio.sleep(0.03)
        self.flush_finished.set()

    def stop_running(self):
        self.flush_finished_at_stop = self.flush_finished.is_set()

    async def finish_background_work(self):
        while self.handler_task is None:
            await asyncio.sleep(0)
        await self.handler_task
        if self.flush_task is not None:
            await self.flush_task


class StuckQueueApp:
    def __init__(self):
        self.update_queue = asyncio.Queue()
        self.update_queue.put_nowait("never handled")
        self.updater = FakeUpdater()
        self.stop_calls = 0

    def stop_running(self):
        self.stop_calls += 1


class SoftStop2(unittest.IsolatedAsyncioTestCase):
    async def test_waits_for_flush_started_by_queued_update(self):
        app = LateAlbumApp()

        await graceful_stop.stop_gracefully(app)
        stopped_after_flush = app.flush_finished_at_stop
        await app.finish_background_work()

        self.assertTrue(stopped_after_flush)
        self.assertTrue(app.update_queue.empty())

    async def test_stuck_queue_uses_budget_then_still_stops(self):
        app = StuckQueueApp()
        budget = 0.05

        started = time.monotonic()
        with patch.object(graceful_stop, "STOP_WAIT", budget):
            await graceful_stop.stop_gracefully(app)
        elapsed = time.monotonic() - started

        self.assertEqual(app.stop_calls, 1)
        self.assertFalse(app.update_queue.empty())
        self.assertGreaterEqual(elapsed, budget * 0.8)
        self.assertLess(elapsed, 0.5)


if __name__ == "__main__":
    unittest.main()
