"""CONCUR 6/11: one broker waiting for the AI must not hold the others, and
each broker's own messages must still be handled in the order they came."""
import asyncio
import time
from types import SimpleNamespace

from core import concurrency


def _upd(uid):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), effective_chat=None)


async def _feed(proc, items):
    """items: (uid, label, seconds). Start them in order like PTB does."""
    log = []

    async def work(label, secs):
        log.append(("start", label, time.monotonic()))
        await asyncio.sleep(secs)
        log.append(("end", label, time.monotonic()))

    tasks = []
    for uid, label, secs in items:
        tasks.append(asyncio.create_task(proc.process_update(_upd(uid), work(label, secs))))
        await asyncio.sleep(0)
    await asyncio.gather(*tasks)
    return log


def test_other_brokers_do_not_wait_for_a_slow_one():
    proc = concurrency.PerUserUpdateProcessor(8)
    t0 = time.monotonic()
    log = asyncio.run(_feed(proc, [(1, "a-slow", 0.6), (2, "b", 0.05), (3, "c", 0.05)]))
    ends = {label: t for kind, label, t in log if kind == "end"}
    assert ends["b"] - t0 < 0.3 and ends["c"] - t0 < 0.3, ends


def test_one_brokers_messages_run_one_at_a_time_in_order():
    proc = concurrency.PerUserUpdateProcessor(8)
    log = asyncio.run(_feed(proc, [(1, "m1", 0.2), (1, "m2", 0.01), (1, "m3", 0.01)]))
    order = [(kind, label) for kind, label, _ in log]
    assert order == [("start", "m1"), ("end", "m1"), ("start", "m2"), ("end", "m2"),
                     ("start", "m3"), ("end", "m3")]


def test_locks_are_released_when_idle():
    proc = concurrency.PerUserUpdateProcessor(8)
    asyncio.run(_feed(proc, [(1, "x", 0.01), (2, "y", 0.01)]))
    assert proc._locks == {} and proc._waiting == {}


def test_bot_builds_with_per_user_concurrency(monkeypatch):
    import bot
    from core import config
    seen = {}

    class _Builder:
        def token(self, _):
            return self

        def post_init(self, _):
            return self

        def persistence(self, _):
            return self

        def concurrent_updates(self, value):
            seen["c"] = value
            return self

        def build(self):
            raise SystemExit("stop after build")

    monkeypatch.setattr(bot.Application, "builder", staticmethod(lambda: _Builder()))
    monkeypatch.setattr(bot, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(bot.config, "BOT_TOKEN", "1:x", raising=False)
    monkeypatch.setattr(bot.db, "init_db", lambda *a, **k: None)
    try:
        bot.main()
    except SystemExit:
        pass
    assert isinstance(seen.get("c"), concurrency.PerUserUpdateProcessor)


def test_blocking_work_gets_a_bigger_thread_pool():
    """100 AI reads at once must not queue behind a 20-thread default pool."""
    proc = concurrency.PerUserUpdateProcessor(8)

    async def run():
        await proc.initialize()
        t0 = time.monotonic()
        await asyncio.gather(*[asyncio.to_thread(time.sleep, 0.2) for _ in range(60)])
        return time.monotonic() - t0

    assert asyncio.run(run()) < 0.45   # 20 threads would need 3 waves = 0.6 s
