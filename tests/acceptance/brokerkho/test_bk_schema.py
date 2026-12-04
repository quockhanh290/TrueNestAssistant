"""BROKER-KHO spec 2 + 4: schema in its own module (db/broker_page.py migrate), idempotent, never touches clients;
one feature code s_stock = premium in db/gate.py FEATURE_TIER."""
import sqlite3
from contextlib import closing

from brokerkho_harness import bp, world  # noqa: F401

TABLES = {"broker_pages", "broker_page_aliases", "broker_page_hidden", "broker_page_groups",
          "broker_page_group_items", "broker_phone_verifications"}


def _tables(path):
    with closing(sqlite3.connect(path)) as conn:
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _cols(path, table):
    with closing(sqlite3.connect(path)) as conn:
        return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def test_init_db_creates_every_broker_page_table(world):
    missing = TABLES - _tables(world.path)
    assert not missing, f"init_db chưa tạo bảng {sorted(missing)} (spec 2)"
    cols = _cols(world.path, "broker_pages")
    for col in ("broker_id", "slug", "slug_changed_at", "avatar_url", "cover_url", "palette", "list_style",
                "seo_index", "og_image_listing_id", "og_description", "created_at", "updated_at"):
        assert col in cols, f"broker_pages thiếu cột {col} (spec 2.1)"


def test_migrate_is_its_own_function_idempotent_and_leaves_clients_alone(world):
    mod = bp()
    assert hasattr(mod, "migrate"), "db/broker_page.py phải có migrate(conn) (spec 2, mẫu db/softreq.py)"
    import db
    before_clients = _cols(world.path, "clients")
    before_brokers = _cols(world.path, "brokers")
    db.init_db(world.path)          # second run: no error, nothing changes
    with closing(sqlite3.connect(world.path)) as conn:
        conn.row_factory = sqlite3.Row
        mod.migrate(conn)
        conn.commit()
    assert _cols(world.path, "clients") == before_clients, "migration trang kho không được đụng bảng clients (lượt 1b)"
    assert _cols(world.path, "brokers") == before_brokers, "migration trang kho không thêm cột vào brokers (spec 2)"


def test_slug_is_unique_case_insensitive_in_the_schema(world):
    bp()
    now = 1.0
    world.exec("INSERT INTO broker_pages(broker_id, slug, created_at, updated_at) VALUES (9301, 'minh-anh', ?, ?)",
               (now, now))
    try:
        world.exec("INSERT INTO broker_pages(broker_id, slug, created_at, updated_at) VALUES (9302, 'MINH-ANH', ?, ?)",
                   (now, now))
    except sqlite3.IntegrityError:
        return
    raise AssertionError("slug phải UNIQUE COLLATE NOCASE (spec 2.1)")


def test_s_stock_is_one_premium_feature_code():
    from db import gate
    assert gate.FEATURE_TIER.get("s_stock") == "premium", "FEATURE_TIER['s_stock'] = 'premium' (spec 4)"
    for code in ("auto_match", "viewings", "commission", "refresh", "send2client", "followup"):
        assert gate.FEATURE_TIER[code] == "free", f"{code} phải giữ free (bảng gói P1)"
