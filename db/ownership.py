"""Who owns an id. One lookup per id kind, used by the webapp's ownership
layer (webapp/server.py) for every route parameter and body field that
names a listing, client, viewing, deal or share page."""
from .core import connect

# kind -> (table, id column). broker_id is the owner column in all of them.
OWNER_TABLES = {
    "listing": ("tg_listings", "id"),
    "client": ("clients", "id"),
    "viewing": ("viewings", "id"),
    "deal": ("deals", "id"),
    "share": ("share_pages", "token"),
    "template": ("templates", "id"),
}


def owner_of(kind, ident, path=None):
    """broker_id owning `ident`, or None when it does not exist."""
    table, col = OWNER_TABLES[kind]
    if not isinstance(ident, str) or not ident:
        return None
    conn = connect(path)
    try:
        # A deleted listing is an audit record, never a usable target.  Keep
        # this rule here so every authenticated web write gets the same 404.
        sql = f"SELECT broker_id FROM {table} WHERE {col} = ?"
        if kind == "listing":
            sql += " AND status != 'deleted'"
        row = conn.execute(sql, (ident,)).fetchone()
        return row[0] if row else None
    finally:
        conn.close()
