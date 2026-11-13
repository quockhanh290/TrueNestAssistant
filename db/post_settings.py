"""Persistent broker post settings."""
import json
from contextlib import closing
from .core import connect, _now
from listings.post_template import DEFAULT_POST_SETTINGS, validate_post_settings

def get_post_settings(broker_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT post_settings FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
    values = {}
    if row:
        try: values = json.loads(row["post_settings"] or "{}") or {}
        except (TypeError, ValueError): values = {}
    out = dict(DEFAULT_POST_SETTINGS)
    out.update({k: values[k] for k in DEFAULT_POST_SETTINGS if k in values})
    return out

def update_post_settings(broker_id, values, path=None):
    patch = validate_post_settings(values)
    out = get_post_settings(broker_id, path=path)
    out.update(patch)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE brokers SET post_settings = ?, updated_at = ? WHERE user_id = ?",
                     (json.dumps(out, ensure_ascii=False), _now(), broker_id))
        conn.commit()
    return out
