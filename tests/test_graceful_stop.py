"""Graceful stop (btn11 07/11): start-all asks the bot to stop instead of
killing it, so a tap in flight is handled and the waiting state is saved.

Run: PYTHONUTF8=1 python -m pytest tests/test_graceful_stop.py -q -p no:cacheprovider
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import graceful_stop  # noqa: E402


class FakeUpdater:
    def __init__(self):
        self.running = True

    async def stop(self):
        self.running = False


class FakeApp:
    def __init__(self, log):
        self.updater = FakeUpdater()
        self.log = log

    def stop_running(self):
        self.log.append("stop_running")


class OwnTasks(unittest.IsolatedAsyncioTestCase):
    async def test_repo_coroutines_count_library_ones_do_not(self):
        done = asyncio.Event()

        async def outside():          # defined in tests/: inside the repo too
            await done.wait()

        lib = asyncio.create_task(asyncio.sleep(5))           # asyncio's own coroutine
        mine = asyncio.create_task(outside())
        found = graceful_stop.own_tasks()
        self.assertIn(mine, found)
        self.assertNotIn(lib, found)
        done.set()
        lib.cancel()
        await asyncio.gather(mine, lib, return_exceptions=True)

    async def test_wait_covers_tasks_started_while_waiting(self):
        order = []

        async def second():
            await asyncio.sleep(0.05)
            order.append("second")

        async def first():
            await asyncio.sleep(0.05)
            asyncio.create_task(second())   # like a flush starting a photo save
            order.append("first")

        asyncio.create_task(first())
        left = await graceful_stop.wait_own_tasks(timeout=2)
        self.assertEqual((left, order), (0, ["first", "second"]))

    async def test_wait_gives_up_at_timeout(self):
        async def stuck():
            await asyncio.sleep(10)

        t = asyncio.create_task(stuck())
        left = await graceful_stop.wait_own_tasks(timeout=0.1)
        self.assertEqual(left, 1)
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)


class StopFile(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.tmp = Path(tempfile.mkdtemp(prefix="gstop_")) / ".bot_stop"
        self._p = patch.object(graceful_stop, "STOP_FILE", self.tmp)
        self._p.start()

    def tearDown(self):
        self._p.stop()

    async def test_no_file_nothing_happens(self):
        log = []
        app = FakeApp(log)
        await graceful_stop.check_stop_file(SimpleNamespace(application=app))
        self.assertEqual(log, [])
        self.assertTrue(app.updater.running)

    async def test_file_stops_fetching_waits_for_work_then_stops(self):
        log = []
        app = FakeApp(log)

        async def flush():           # an intake collect window still running
            await asyncio.sleep(0.1)
            log.append("flush done")

        asyncio.create_task(flush())
        self.tmp.write_text("stop")
        await graceful_stop.check_stop_file(SimpleNamespace(application=app))
        self.assertFalse(app.updater.running)
        self.assertEqual(log, ["flush done", "stop_running"])
        self.assertFalse(self.tmp.exists())

    def test_register_removes_a_stale_file(self):
        self.tmp.write_text("stop")
        jobs = []
        app = SimpleNamespace(job_queue=SimpleNamespace(
            run_repeating=lambda cb, **kw: jobs.append((cb, kw))))
        graceful_stop.register(app)
        self.assertFalse(self.tmp.exists())
        self.assertIs(jobs[0][0], graceful_stop.check_stop_file)


class Wiring(unittest.TestCase):
    def test_bot_registers_it(self):
        src = open(os.path.join(ROOT, "bot.py"), encoding="utf-8").read()
        self.assertIn("graceful_stop.register(app)", src)

    def test_start_all_asks_before_killing(self):
        src = open(os.path.join(ROOT, "start-all.ps1"), encoding="utf-8").read()
        ask = src.index('".bot_stop"')
        kill = src.index("Stop-Process -Id $p.ProcessId -Force")
        self.assertLess(ask, kill)


if __name__ == "__main__":
    unittest.main()
