"""RANUT 08/12 buoc 5: moi lan bam nut trong bot ghi mot dong "bot.callback <loai> <tong>ms wait=<ms>" (giong log
truy cap cua web), de do duoc p50/p95 tu log nhu /api/today. Loai = phan truoc dau ':' cua callback data."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import asyncio
import logging
import re
from types import SimpleNamespace

import pytest

from core import concurrency

pytestmark = pytest.mark.timeout(60)

LINE = re.compile(r"^bot\.callback (\S+) (\d+)ms wait=(\d+)ms$")


def _cb(user_id, data):
    return SimpleNamespace(callback_query=SimpleNamespace(data=data), effective_user=SimpleNamespace(id=user_id),
                           effective_chat=None)


def _msg(user_id):
    return SimpleNamespace(callback_query=None, effective_user=SimpleNamespace(id=user_id), effective_chat=None)


async def _handler(seconds):
    await asyncio.sleep(seconds)


def _lines(caplog):
    return [LINE.match(r.getMessage()) for r in caplog.records if r.name == "bot.callback"]


def test_each_press_logs_kind_total_and_wait(caplog):
    caplog.set_level(logging.INFO, logger="bot.callback")
    proc = concurrency.PerUserUpdateProcessor()

    async def run():
        # same person: the second press waits for the first (per-person order)
        await asyncio.gather(proc.do_process_update(_cb(7, "lst:abc123:open"), _handler(0.15)),
                             proc.do_process_update(_cb(7, "vw:9"), _handler(0.05)),
                             proc.do_process_update(_msg(7), _handler(0.01)))

    asyncio.run(run())
    lines = _lines(caplog)
    assert len(lines) == 2 and all(lines), [r.getMessage() for r in caplog.records]
    by_kind = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in lines}
    assert set(by_kind) == {"lst", "vw"}               # no ids from the callback data
    total, wait = by_kind["lst"]
    assert 140 <= total < 1000 and wait < 50
    total, wait = by_kind["vw"]
    assert wait >= 130 and total >= wait + 40          # waited behind the first press, then ran 50 ms


def test_a_failing_handler_is_still_logged(caplog):
    caplog.set_level(logging.INFO, logger="bot.callback")
    proc = concurrency.PerUserUpdateProcessor()

    async def boom():
        raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        asyncio.run(proc.do_process_update(_cb(8, "deal"), boom()))
    lines = _lines(caplog)
    assert len(lines) == 1 and lines[0] and lines[0].group(1) == "deal"
