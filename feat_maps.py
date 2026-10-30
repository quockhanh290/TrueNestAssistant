"""Thin scheduled-job wrappers for listing map generation."""
import asyncio
import logging

import map_service


log = logging.getLogger(__name__)


async def map_tick_job(context=None):
    try:
        await asyncio.to_thread(map_service.run_map_batch, map_service.TICK_LIMIT)
    except Exception:
        log.exception("map tick failed")


async def map_nightly_job(context=None):
    try:
        await asyncio.to_thread(map_service.run_map_batch, map_service.NIGHTLY_LIMIT)
    except Exception:
        log.exception("nightly map batch failed")
