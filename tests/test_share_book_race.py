"""Khanh 24/11: hai POST /book dong thoi cho cung khach + cung can -> dung MOT lich (khoa quanh kiem + tao).

Goi thang create_share_booking_with_pending tu hai luong. Diem dong bo: open_booking_for duoc boc de moi luong
doi o rao chan (barrier) NGAY SAU khi kiem xong, ep xen ke kieu "ca hai deu thay chua co lich".
"""
import pathlib
import sys
import threading

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import BROKER, listing, q, share_page, world  # noqa: E402
import db  # noqa: E402
from db import share as share_db  # noqa: E402

DAY1, DAY2 = "2026-11-11", "2026-11-12"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def _force_interleave(monkeypatch):
    barrier = threading.Barrier(2)
    real = share_db.open_booking_for

    def wrapped(*a, **kw):
        found = real(*a, **kw)
        try:
            barrier.wait(timeout=1.5)     # both threads have now looked; with the lock only one gets here
        except threading.BrokenBarrierError:
            pass
        return found
    monkeypatch.setattr(share_db, "open_booking_for", wrapped)


def _run_two(token, lid, days=(DAY1, DAY2), phone="0938471256"):
    page = db.get_share_page(token, bump_view=False)
    out = [None, None]

    def go(i):
        out[i] = share_db.create_share_booking_with_pending(
            page, token, "Khach Thu", phone, listing_id=lid, preferred_date=days[i],
            preferred_band="morning", contact_channel="zalo")
    ts = [threading.Thread(target=go, args=(i,)) for i in range(2)]
    [t.start() for t in ts]
    [t.join(30) for t in ts]
    return out


def _assert_one(h, out):
    ok = [o for o in out if o and o.get("ok") and not o.get("duplicate")]
    refused = [o for o in out if o and (o.get("pending") or {}).get("kind") == "booking_exists"]
    assert len(ok) == 1 and len(refused) == 1, out
    assert len(q(h, "SELECT id FROM share_bookings")) == 1
    assert len(q(h, "SELECT id FROM viewings WHERE status IN ('pending','scheduled')")) == 1


def test_two_threads_forced_interleave_make_exactly_one_booking(h, monkeypatch):
    _force_interleave(monkeypatch)
    lid = listing("RACE Toa A")
    _assert_one(h, _run_two(share_page([lid]), lid))


def test_twenty_rounds_unforced_always_one_booking(h):
    for i in range(20):
        lid = listing(f"RACE Toa {i}")
        # BOOKALL 08/12: the same guest/day/band now merges into one visit, so each round is its own guest
        out = _run_two(share_page([lid]), lid, phone="09384712%02d" % i)
        ok = [o for o in out if o and o.get("ok") and not o.get("duplicate")]
        assert len(ok) == 1, (i, out)
        assert len(q(h, "SELECT id FROM share_bookings WHERE listing_id=?", lid)) == 1, i


def test_single_thread_unchanged(h):
    lid = listing("RACE Toa S")
    token = share_page([lid])
    page = db.get_share_page(token, bump_view=False)
    a = share_db.create_share_booking_with_pending(page, token, "Khach Thu", "0938471256", listing_id=lid,
                                                   preferred_date=DAY1, preferred_band="morning")
    b = share_db.create_share_booking_with_pending(page, token, "Khach Thu", "0938471256", listing_id=lid,
                                                   preferred_date=DAY2, preferred_band="morning")
    assert a.get("ok") and not a.get("duplicate"), a
    assert (b.get("pending") or {}).get("kind") == "booking_exists", b
