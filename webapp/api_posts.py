"""Read-only list of the broker's listings that can carry a ready-made post.

Mini app screen "Bài đăng sẵn".  The visible statuses come from the one shared
set (``POST_TARGET_STATUSES``) that the bot picker and the post endpoints use.
The saved posts live in a column of the listing row, so a single listing query
answers the whole screen: no per-listing lookups.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import db
import db.listing_rules as listing_rules
import photos
from listing_photos import list_entries, web_url
import schema as master_schema

import api

# Safety cap for one call; a broker with more posts than this gets the newest.
MAX_ITEMS = 500


def _langs(posts):
    """Same order as ``db.get_saved_post_langs``: Vietnamese first, then A-Z."""
    return sorted(posts, key=lambda k: (k != "vi", k))


def _cover(row):
    for entry in list_entries(row):
        url = web_url(entry)
        if photos.is_public_photo_url(url):
            return url
    return None


def _item(row):
    parsed = master_schema.normalize_parsed(row.get("parsed") or {})
    posts = db._parse_saved_post(row.get("saved_post"))
    return {
        "listing_id": row["id"],
        "title": api._title(parsed) or row["id"],
        "price": api._fmt_price(parsed.get("price_vnd")),
        "price_vnd": parsed.get("price_vnd"),
        "district": parsed.get("district"),
        "cover": _cover(row),
        "status": row.get("status"),
        "langs": _langs(posts),
        "vi_text": (posts.get("vi") or "").strip() or None,
        "confirmed_at": db.confirmed_ts(row),
    }


def list_posts_api(broker_id):
    """GET /api/posts: own, non-deleted listings in POST_TARGET_STATUSES,
    newest confirmed first.  Reads only."""
    rows = db.list_broker_listings(
        broker_id, limit=MAX_ITEMS, offset=0,
        statuses=listing_rules.POST_TARGET_STATUSES)
    rows = [r for r in rows if r.get("status") != "deleted"]
    rows.sort(key=lambda r: db.confirmed_ts(r), reverse=True)
    items = [_item(r) for r in rows]
    return {"items": items, "total": len(items)}, 200
