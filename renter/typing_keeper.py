"""Renter bot: show "typing" while a slow (AI) call runs.  Signal only, no text.

Telegram drops the indicator after ~5 s, so it is sent at once and renewed every
TYPING_INTERVAL seconds until the block ends.  Every send goes through
core.utils.send_soft_signal, which never raises (rate limiter may drop it).
"""
import asyncio
import contextlib

TYPING_INTERVAL = 4.0


async def _renew(chat, interval):
    from core.utils import send_soft_signal
    while True:
        await send_soft_signal("typing", chat)
        await asyncio.sleep(interval)


@contextlib.asynccontextmanager
async def typing_while(chat, interval=None):
    """Keep "typing" on `chat` for the duration of the `async with` block."""
    if chat is None:
        yield
        return
    task = asyncio.ensure_future(_renew(chat, TYPING_INTERVAL if interval is None else interval))
    try:
        await asyncio.sleep(0)  # let the first signal start before the caller's slow work
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task
