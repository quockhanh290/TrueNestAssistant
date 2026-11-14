"""Stop the bot without losing what it is doing (btn11, 07/11).

start-all.ps1 used Stop-Process -Force. A button tap that was being handled
was lost (Telegram had already handed it over) and the waiting state saved
up to 5 s earlier still said "confirming", so the next posts were queued
behind a card the broker had already confirmed.

Now start-all writes STOP_FILE and waits. The bot sees it within a second,
stops fetching updates, lets the intake's own background tasks (collect
windows, album flushes, photo saves) finish, then calls stop_running():
PTB finishes the handlers in flight and writes the state one last time.
start-all force-kills only if the bot has not exited by then.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from pathlib import Path

log = logging.getLogger("linh")

ROOT = os.path.normcase(os.path.dirname(os.path.abspath(__file__)))
# BOT_STOP_FILE (absolute path) overrides the default next to this file; the VPS sets it to a
# writable dir because the release dir is read-only for the service (ProtectSystem=strict).
STOP_FILE = Path(os.environ.get("BOT_STOP_FILE") or Path(__file__).with_name(".bot_stop"))
STOP_WAIT = 20          # seconds for the intake's own tasks
CHECK_EVERY = 1


def own_tasks():
    """Unfinished tasks whose coroutine is code of this repo (not PTB, not this file)."""
    me = asyncio.current_task()
    out = []
    for task in asyncio.all_tasks():
        if task is me or task.done():
            continue
        coro = task.get_coro()
        code = getattr(coro, "cr_code", None) or getattr(coro, "gi_code", None)
        if code is None:
            continue
        path = os.path.normcase(os.path.abspath(code.co_filename))
        if path.startswith(ROOT + os.sep) and path != os.path.normcase(os.path.abspath(__file__)):
            out.append(task)
    return out


async def wait_own_tasks(timeout=STOP_WAIT):
    """Wait until no own task is left (new ones may start while waiting), or timeout."""
    deadline = time.monotonic() + timeout
    while True:
        pending = own_tasks()
        left = deadline - time.monotonic()
        if not pending or left <= 0:
            return len(pending)
        await asyncio.wait(pending, timeout=left)


async def stop_gracefully(app):
    updater = getattr(app, "updater", None)
    if updater is not None and updater.running:
        await updater.stop()
    deadline = time.monotonic() + STOP_WAIT
    update_queue = getattr(app, "update_queue", None)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        if update_queue is not None:
            try:
                await asyncio.wait_for(update_queue.join(), timeout=remaining)
            except asyncio.TimeoutError:
                break
        pending = own_tasks()
        if not pending and (update_queue is None or update_queue.empty()):
            break
        if pending:
            await asyncio.wait(pending, timeout=max(0, deadline - time.monotonic()))
    left = len(own_tasks())
    queued = update_queue.qsize() if update_queue is not None else 0
    log.info("graceful stop: queued updates=%d, own tasks left=%d, stopping application",
             queued, left)
    app.stop_running()


async def check_stop_file(ctx):
    if not STOP_FILE.exists():
        return
    try:
        STOP_FILE.unlink()
    except OSError:
        pass
    log.info("graceful stop requested (%s)", STOP_FILE.name)
    await stop_gracefully(ctx.application)


def register(app):
    # A stop file left from an earlier run must not stop this one.
    try:
        STOP_FILE.unlink()
    except OSError:
        pass
    app.job_queue.run_repeating(check_stop_file, interval=CHECK_EVERY, first=CHECK_EVERY,
                                name="graceful_stop")
