"""AVAILFWD 14/12 (Khanh): «Người ta còn chuyển tiếp thì là còn trống.» Bỏ hai luật của spec 2.1: (1) bản chép chữ giống
>= 0,9 không làm tươi tin cùng căn; (2) ngày gốc > AVAIL_NEW_POST_DAYS không làm tươi. Cổng cùng căn 1.2 và bất biến
«không ghi tin/nhật ký của MG khác» vẫn giữ."""
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "acceptance" / "khoreview"))
from khoreview_harness import A, B, C, DAY, world  # noqa: E402,F401

PHOTOS = ["P1", "P2", "P3"]
COLS = ("status", "confirmed_at", "last_shared_at", "updated_at")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)


def av():
    from db import availability
    return availability


def _add(world, lid, broker, photos, text=None, **over):
    world.add(lid, broker, photos, status="submitted", **over)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET raw_text=? WHERE id=?",
                     (text or f"Cho thue can ho dep ma {lid} lien he moi gioi {broker} xem nha ngay", lid))
        conn.commit()


def _age(world, lid, days):
    ts = time.time() - days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL WHERE id=?",
                     (ts, ts, ts, lid))
        conn.commit()


def _fresh(world):
    if not world.rows("SELECT name FROM sqlite_master WHERE name='kho_group_fresh'"):
        return {}
    return {r["listing_id"]: r["fresh_at"] for r in world.rows("SELECT listing_id, fresh_at FROM kho_group_fresh")}


def _state(world, *lids):
    q = ",".join("?" * len(lids))
    return world.rows(f"SELECT id, {', '.join(COLS)} FROM tg_listings WHERE id IN ({q}) ORDER BY id", lids)


def _pair(world, text=None):
    _add(world, "ka", A, PHOTOS, text=text)
    _add(world, "kb", B, PHOTOS, price_vnd=11_000_000, text=text)
    _age(world, "kb", 25)


def test_forward_with_identical_text_refreshes_other_brokers_listing(world, on):
    same = "Cho thue can ho 2PN view bien gia 11 trieu lien he 0909999999 xem nha ngay hom nay"
    _pair(world, text=same)
    assert av().on_confirmed("ka", "repost") == 1
    assert set(_fresh(world)) == {"kb"}


def test_forward_with_origin_30_days_old_still_refreshes(world, on):
    _pair(world)
    assert av().on_confirmed("ka", "repost", origin_ts=time.time() - 30 * DAY) == 1
    assert set(_fresh(world)) == {"kb"}


def test_post_failing_same_home_gate_still_refreshes_nobody(world, on):
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, ["P1", "P2"], price_vnd=11_000_000)     # 2 shared photos: below the gate
    _add(world, "kc", C, PHOTOS, price_vnd=20_000_000)           # 100 % price gap
    _age(world, "kb", 25)
    _age(world, "kc", 25)
    assert av().on_confirmed("ka", "repost", origin_ts=time.time() - 30 * DAY) == 0
    assert _fresh(world) == {}


def test_other_brokers_listing_row_and_logs_are_untouched(world, on):
    same = "Cho thue can ho 2PN view bien gia 11 trieu lien he 0909999999 xem nha ngay hom nay"
    _pair(world, text=same)
    before = _state(world, "kb")
    logs_before = world.rows("SELECT COUNT(*) AS n FROM listing_refresh_log WHERE listing_id='kb'")[0]["n"]
    assert av().on_confirmed("ka", "repost", origin_ts=time.time() - 30 * DAY) == 1
    assert _state(world, "kb") == before
    assert world.rows("SELECT COUNT(*) AS n FROM listing_refresh_log WHERE listing_id='kb'")[0]["n"] == logs_before
