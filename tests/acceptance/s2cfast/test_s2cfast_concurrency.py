"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 2.2.

PTB's BaseUpdateProcessor.process_update takes one of the
max_concurrent_updates slots BEFORE do_process_update waits for the person's
lock (telegram/ext/_baseupdateprocessor.py:152, PTB 21.6). A person's taps
that wait for their own turn hold slots other people need. Owner 11/11: take
the person's lock first, then a slot; the cap on updates RUNNING at once,
per-person order and zero lost updates stay.
Driven through process_update, exactly as Application calls it.
"""
import asyncio
from types import SimpleNamespace

from core import concurrency


def _upd(uid):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid), effective_chat=None)


def _run(coro):
    return asyncio.run(asyncio.wait_for(coro, timeout=20))


def test_waiting_taps_of_one_person_do_not_take_another_persons_slot():
    async def main():
        proc = concurrency.PerUserUpdateProcessor(4)
        release = asyncio.Event()
        started = []

        async def slow(label):
            started.append(label)
            await release.wait()

        async def quick(label):
            started.append(label)

        tasks = [asyncio.create_task(proc.process_update(_upd(1), slow(f"a{i}")))
                 for i in range(6)]
        await asyncio.sleep(0.05)
        tasks.append(asyncio.create_task(proc.process_update(_upd(2), quick("b"))))
        for _ in range(40):
            if "b" in started:
                break
            await asyncio.sleep(0.01)
        b_ran = "b" in started
        release.set()
        await asyncio.gather(*tasks)
        return b_ran, started

    b_ran, started = _run(main())
    assert b_ran, started
    assert [s for s in started if s.startswith("a")] == [f"a{i}" for i in range(6)]


def test_guard_cap_on_running_updates_holds():
    async def main():
        proc = concurrency.PerUserUpdateProcessor(4)
        release = asyncio.Event()
        running = [0]
        peak = [0]

        async def work():
            running[0] += 1
            peak[0] = max(peak[0], running[0])
            await release.wait()
            running[0] -= 1

        tasks = [asyncio.create_task(proc.process_update(_upd(100 + i), work()))
                 for i in range(10)]
        await asyncio.sleep(0.1)
        seen = peak[0]
        release.set()
        await asyncio.gather(*tasks)
        return seen, peak[0]

    seen, peak = _run(main())
    assert seen == 4 and peak == 4, (seen, peak)


def test_guard_order_and_no_loss_with_many_people():
    async def main():
        proc = concurrency.PerUserUpdateProcessor(3)
        log = []

        async def work(uid, n):
            await asyncio.sleep(0.001 * ((uid + n) % 3))
            log.append((uid, n))

        tasks = []
        for n in range(8):
            for uid in range(1, 6):
                tasks.append(asyncio.create_task(proc.process_update(_upd(uid), work(uid, n))))
                await asyncio.sleep(0)
        await asyncio.gather(*tasks)
        return proc, log

    proc, log = _run(main())
    assert len(log) == 40
    for uid in range(1, 6):
        assert [n for u, n in log if u == uid] == list(range(8))
    assert proc._locks == {} and proc._waiting == {}


def test_guard_default_cap_still_32():
    proc = concurrency.PerUserUpdateProcessor()
    assert proc.max_concurrent_updates == 32
