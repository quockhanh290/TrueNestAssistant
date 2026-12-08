"""RANUT 08/12 buoc 4: mot GET cua mini app khong ghi DB, nen khong phai cho khoa ghi cua bot.

Do truoc khi sua: GET /api/today chay quet het han (UPDATE renter_requests ...) 2 lan moi lan goi; bot giu khoa ghi
400 ms thi quet cho 437 ms, doc thuong 11 ms. Quet nay bot van chay moi 30 s (outbox_housekeeping)."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import http.client
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.timeout(120)

WRITE = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", re.I)


@pytest.fixture()
def site(tmp_path, monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "nowrite.db"))
    monkeypatch.setattr(server, "DEV_MODE", True)
    db.init_db()
    bid = 790811
    db.get_or_create_broker(bid, "nowrite", "NO WRITE")
    db.update_broker(bid, name="Moi gioi doc", phone="0901234599", status="active")
    db.create_listing(bid, raw_text="NOWRITE", status="submitted",
                      parsed={"building_name": "Can NW", "price_vnd": 9_000_000, "district": "Sơn Trà"})
    c = sqlite3.connect(config.DB_PATH)
    c.execute("PRAGMA journal_mode=WAL")
    c.close()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield config.DB_PATH, srv.server_address[1], bid
    srv.shutdown(); srv.server_close(); th.join(timeout=2)


def _get(port, path, bid):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        conn.request("GET", "%s?demo=1&broker_id=%d" % (path, bid))
        resp = conn.getresponse()
        resp.read()
        return resp.status
    finally:
        conn.close()


def _hold_write(path, seconds, started):
    w = sqlite3.connect(path)
    w.execute("BEGIN IMMEDIATE")
    started.set()
    time.sleep(seconds)
    w.rollback()
    w.close()


def test_today_does_not_wait_for_the_bots_write_lock(site):
    path, port, bid = site
    assert _get(port, "/api/today", bid) == 200          # warm: first call may migrate
    started = threading.Event()
    th = threading.Thread(target=_hold_write, args=(path, 1.5, started))
    th.start()
    assert started.wait(5)
    t0 = time.perf_counter()
    status = _get(port, "/api/today", bid)
    ms = (time.perf_counter() - t0) * 1000
    th.join()
    assert status == 200
    assert ms < 1000, "GET /api/today waited %d ms for the bot's write lock" % ms


def test_hub_gets_send_no_data_write(site, monkeypatch):
    path, port, bid = site
    for p in ("/api/today", "/api/listings", "/api/clients", "/api/viewings"):
        _get(port, p, bid)                               # warm-up: migrations / first-run marks
    seen = []
    real = sqlite3.connect

    def spy(*a, **k):
        conn = real(*a, **k)
        conn.set_trace_callback(lambda s: WRITE.match(s or "") and seen.append(s[:80]))
        return conn

    monkeypatch.setattr(sqlite3, "connect", spy)
    for p in ("/api/today", "/api/listings", "/api/clients", "/api/viewings"):
        assert _get(port, p, bid) == 200
    assert [s for s in seen if "read_counts" not in s] == []


def test_bot_side_sweep_still_expires_old_requests(site):
    from db import match
    path, port, bid = site
    import db
    client = db.create_client(bid, name="Khach cu", phone="0907000001")
    cid = client["id"] if isinstance(client, dict) else client
    mr = match.create_match_request(bid, cid, "2PN Son Tra")
    old = time.time() - 9 * 86400
    c = sqlite3.connect(path)
    c.execute("UPDATE match_requests SET created_at=?, updated_at=? WHERE id=?", (old, old, mr))
    c.commit()
    c.close()
    with match.no_sweep():                               # a web GET: reads only
        assert match.expire_old_requests() == 0
    assert match.get_match_request(mr)["status"] == "open"
    assert match.expire_old_requests() == 1              # the bot's 30 s job still closes it
    assert match.get_match_request(mr)["status"] != "open"
