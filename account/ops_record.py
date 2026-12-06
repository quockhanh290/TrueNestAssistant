"""DB side of the ops_events record written by tgkit.admin_notify (kept out of tgkit: that module must not import db)."""
from db import ops_events


def begin(level, source, kind, text, broker_id=None, ref="", topic=None, path=None):
    """One ops_events row (delivered still NULL); its id."""
    return ops_events.record(level, source, kind, ops_events.title_of(text), detail=text, broker_id=broker_id,
                             ref=ref, topic=topic, path=path)


def end(event_id, ok, error="", path=None):
    ops_events.mark_delivered(event_id, ok, error, path=path)
