import os

from core import config
import db
from db import share
from webapp import share as public_share


def test_old_share_pages_upgrade_lang_and_stay_open(tmp_path, monkeypatch):
    path = str(tmp_path / "old.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    broker = 91001
    db.get_or_create_broker(broker, "old", "Old")
    listing_id = db.create_listing(broker, status="submitted", photo_file_ids=["old-photo"],
                                   parsed={"district": "Sơn Trà", "bedrooms": 1})
    old_token = "old-token"
    conn = db.connect(path)
    try:
        conn.execute("ALTER TABLE share_pages DROP COLUMN lang")
        now = db._now()
        conn.execute(
            "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, title, created_at, expires_at, cancelled_at, view_count) "
            "VALUES (?, ?, NULL, ?, ?, ?, ?, NULL, 0)",
            (old_token, broker, __import__("json").dumps([listing_id]), "Old page", now, now + 30 * 86400),
        )
        conn.commit()
    finally:
        conn.close()

    db.init_db(path)  # db/core.py:_migrate_share_pages adds lang with vi default.
    conn = db.connect(path)
    try:
        row = conn.execute("SELECT lang FROM share_pages WHERE token=?", (old_token,)).fetchone()
        assert row["lang"] == "vi"  # db/core.py:_migrate_share_pages migration default.
    finally:
        conn.close()
    assert share.get_share_page(old_token, path=path, bump_view=False) is not None  # db/share.py:get_share_page keeps old pages live.
    rendered, status = public_share.render_share_page(old_token)
    assert status == 200 and "Old page" in rendered

    new_token = share.create_share_page(broker, [], lang="en", path=path)
    conn = db.connect(path)
    try:
        row = conn.execute("SELECT lang FROM share_pages WHERE token=?", (new_token,)).fetchone()
        assert row["lang"] == "en"  # db/share.py:create_share_page stores the chosen normalized language.
    finally:
        conn.close()
