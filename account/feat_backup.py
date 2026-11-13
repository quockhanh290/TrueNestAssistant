"""Scheduled, non-blocking database backup job for the bot."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import asyncio
import logging
import os

import config
from scripts import backup_db


log = logging.getLogger("linh")
KEEP_DAILY_BACKUPS = 14


async def daily_backup_job(_context=None):
    """Create the daily backup without allowing a failure to stop the bot."""
    try:
        destination, *_ = await asyncio.to_thread(
            backup_db.backup_database, config.DB_PATH, keep=KEEP_DAILY_BACKUPS
        )
        log.info("daily backup created: %s (%d bytes)",
                 os.path.basename(destination), os.path.getsize(destination))
    except Exception:
        log.warning("daily backup failed", exc_info=True)
