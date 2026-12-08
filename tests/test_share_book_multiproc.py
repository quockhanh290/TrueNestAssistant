"""BOOKLOCK-DB (Khanh giao 26/11): khoa chong dat lich trung phai song o DB, dung ca khi chay nhieu tien trinh.

ACCEPTANCE FILE (rule R21): viet truoc khi co code. Codex khong sua/doi ten/skip/xfail tep nay va
tests/share_book_child.py; lam cho xanh bang cach sua code san pham.

Hop dong (dac ta trong de bai Codex):
- bang share_booking_locks(lock_key TEXT PRIMARY KEY, owner TEXT NOT NULL, locked_at REAL NOT NULL);
- lock_key = f"{broker_id}|{listing_id or ''}";
- db.share.BOOKING_LOCK_WAIT (giay cho toi da, mac dinh 10), db.share.BOOKING_LOCK_STALE (giay, mac dinh 60):
  dong khoa cu hon STALE duoc coi la cua tien trinh da chet va bi thay;
- het WAIT ma chua lay duoc khoa -> {"ok": False, "pending": {"kind": "booking_busy"}, "booking_id": None},
  khong ghi gi;
- xong (thanh cong, tu choi hay loi) thi xoa dong khoa cua chinh minh.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import listing, q, share_page, world  # noqa: E402
import db  # noqa: E402
from db import share as share_db  # noqa: E402

DAY1, DAY2 = "2026-11-11", "2026-11-12"
CHILD = pathlib.Path(__file__).resolve().parent / "share_book_child.py"
ROOT = CHILD.parent.parent


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def _two_processes(h, tmp_path, token, lid):
    marks = tmp_path / "marks"
    marks.mkdir()
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=h.db_path)
    procs = [subprocess.Popen(
        [sys.executable, str(CHILD), h.db_path, token, lid, day, repr(h.offset), str(marks), str(i)],
        cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        for i, day in enumerate((DAY1, DAY2))]
    time.sleep(1.5)                       # both children imported the app and wait on the 'go' file
    (marks / "go").write_text("go")
    outs = []
    for p in procs:
        stdout, stderr = p.communicate(timeout=60)
        assert p.returncode == 0, stderr[-2000:]
        outs.append(json.loads(stdout.strip().splitlines()[-1]))
    return outs


def test_two_real_processes_same_renter_same_listing_make_exactly_one_booking(h, tmp_path):
    lid = listing("MPROC Toa A")
    token = share_page([lid])
    outs = _two_processes(h, tmp_path, token, lid)
    ok = [o for o in outs if o["ok"] and not o["duplicate"]]
    refused = [o for o in outs if o["kind"] == "booking_exists"]
    assert len(ok) == 1 and len(refused) == 1, outs
    assert len(q(h, "SELECT id FROM share_bookings WHERE listing_id=?", lid)) == 1
    assert len(q(h, "SELECT id FROM viewings WHERE status IN ('pending','scheduled')")) == 1
    assert q(h, "SELECT * FROM share_booking_locks") == [], "lock rows must be released"


def _page(lid):
    token = share_page([lid])
    return token, db.get_share_page(token, bump_view=False)


def _book(page, token, lid, day=DAY1):
    return share_db.create_share_booking_with_pending(
        page, token, "Khach Thu", "0938471256", listing_id=lid, preferred_date=day,
        preferred_band="morning", contact_channel="zalo")


def _lock_key(page, lid):
    return f"{page['broker_id']}|{lid}"


def _insert_lock(h, key, age):
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("INSERT INTO share_booking_locks(lock_key, owner, locked_at) VALUES (?,?,?)",
                     (key, "other-process", time.time() - age))
        conn.commit()


def test_lock_left_by_a_dead_process_does_not_block_forever(h, monkeypatch):
    lid = listing("MPROC Toa Stale")
    token, page = _page(lid)
    _insert_lock(h, _lock_key(page, lid), age=share_db.BOOKING_LOCK_STALE + 5)
    out = _book(page, token, lid)
    assert out.get("ok") and not out.get("duplicate"), out
    assert q(h, "SELECT * FROM share_booking_locks") == []


def test_live_lock_held_elsewhere_gives_busy_and_writes_nothing(h, monkeypatch):
    monkeypatch.setattr(share_db, "BOOKING_LOCK_WAIT", 0.5)
    lid = listing("MPROC Toa Busy")
    token, page = _page(lid)
    key = _lock_key(page, lid)
    _insert_lock(h, key, age=0)
    began = time.monotonic()
    out = _book(page, token, lid)
    took = time.monotonic() - began
    assert out.get("ok") is False and (out.get("pending") or {}).get("kind") == "booking_busy", out
    assert 0.4 <= took < 5, took
    assert q(h, "SELECT id FROM share_bookings") == []
    assert q(h, "SELECT id FROM viewings") == []
    rows = q(h, "SELECT owner FROM share_booking_locks WHERE lock_key=?", key)
    assert [r["owner"] for r in rows] == ["other-process"], "must not remove a lock it does not own"


def test_lock_on_another_listing_does_not_block(h, monkeypatch):
    monkeypatch.setattr(share_db, "BOOKING_LOCK_WAIT", 0.5)
    lid, other = listing("MPROC Toa X"), listing("MPROC Toa Y")
    token, page = _page(lid)
    _insert_lock(h, _lock_key(page, other), age=0)
    out = _book(page, token, lid)
    assert out.get("ok") and not out.get("duplicate"), out


def test_lock_released_when_the_create_step_raises(h, monkeypatch):
    lid = listing("MPROC Toa Err")
    token, page = _page(lid)

    def boom(*a, **kw):
        raise RuntimeError("boom")
    monkeypatch.setattr(share_db, "booking_pending_viewing", boom)
    with pytest.raises(RuntimeError):
        _book(page, token, lid)
    assert q(h, "SELECT * FROM share_booking_locks") == []


def test_http_busy_reply_is_a_plain_failure_not_a_500(h, monkeypatch):
    monkeypatch.setattr(share_db, "BOOKING_LOCK_WAIT", 0.3)
    from webapp import share as share_web
    lid = listing("MPROC Toa Http")
    token, page = _page(lid)
    _insert_lock(h, _lock_key(page, lid), age=0)
    body = {"listing_id": lid, "name": "Khach Thu", "phone": "0938471256", "preferred_date": DAY1,
            "band": "morning", "contact_channel": "zalo", "lang": "vi", "consent": True}
    payload, status = share_web._handle_booking_raw(token, body)
    assert status == 400 and payload.get("error") == "booking_failed", (status, payload)
