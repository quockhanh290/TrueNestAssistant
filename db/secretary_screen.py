"""SECSCREEN 15/12: data for the mini app screen Settings > Secretary that is not part of the settings themselves.

Kept apart from secretary_auto.py so the screen's extra fields do not touch the engine."""
import time

from . import fresh_ui, secretary, secretary_auto


def connection_view(broker_id, path=None):
    """``connected``: a Telegram Business connection that may reply is on right now («Đã kích hoạt»).
    ``stale_count``: listings not confirmed available in FRESH_DAYS days (the «N căn cần xác nhận» row).
    ``fresh_ui``: the screen that row opens (/listings/fresh) exists."""
    rows = secretary._rows("SELECT 1 FROM business_connections WHERE broker_id=? AND can_reply=1 LIMIT 1", (broker_id,), path)
    try:
        stale = len(secretary_auto.fresh_stale_ids(broker_id, time.time(), path))
    except Exception:
        stale = 0
    return {"connected": bool(rows), "stale_count": stale, "fresh_ui": fresh_ui.enabled(path)}


def screen_view(broker_id, path=None):
    """GET /api/secretary/auto: the settings view plus the connection fields."""
    out = secretary_auto.settings_view(broker_id, path)
    out.update(connection_view(broker_id, path))
    return out
