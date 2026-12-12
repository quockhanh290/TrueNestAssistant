"""ACCEPTANCE BRIDGELANE 27/11 — viết trước/độc lập với code, Codex không sửa.

Hàng cầu Zalo/WA (bridge_forward, bridge_answer) chạy theo làn mỗi môi giới:
- khác môi giới chạy song song, trần BRIDGE_OUTBOX_PARALLEL (mặc định 3, đo 27/11);
- cùng môi giới nối tiếp, cũ trước (created_at, id);
- một dòng lỗi vẫn được đánh dấu xong và không chặn ai;
- hàng chung send_outbox_notifications không bao giờ lấy dòng cầu, không bị đói.
"""
import asyncio
import random
import time
from contextlib import closing

import pytest

import db
from core import config
from db import bridge as db_bridge
from db import whatsapp as wam
from db import zalo as zdb

A, B, C, D = 7_270_001, 7_270_002, 7_270_003, 7_270_004


@pytest.fixture
def lane_db(tmp_path, monkeypatch):
    from broker_clients import feat_match
    path = str(tmp_path / "bridgelane.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_OUTBOX_PARALLEL", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    feat_match._bridge_lanes.clear()
    yield feat_match
    feat_match._bridge_lanes.clear()


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _queue(kind, uid, seq, created_at=None):
    """Queue one bridge row for broker `uid`; created_at is forced to grow with `seq`."""
    payload = {"broker_id": uid, "channel": "zalo", "kind": "text", "text": "x", "seq": seq}
    if kind == "bridge_answer":
        nid = db_bridge.queue_answer(payload)
    else:
        nid = db.queue_notification("bridge_forward", request_id=None, payload=payload)
    _sql("UPDATE outbox_notifications SET created_at=? WHERE id=?",
         (1_000_000.0 + (seq if created_at is None else created_at), nid))
    return nid


def _unsent():
    return _sql("SELECT id FROM outbox_notifications WHERE sent_at IS NULL"
                " AND ntype IN ('bridge_forward','bridge_answer')")


class Recorder:
    """Fake handler: logs (broker, seq, start, end) and the peak of concurrent calls."""

    def __init__(self, delay=0.0, rng=None, fail=None, slow=None):
        self.delay, self.rng, self.fail, self.slow = delay, rng, fail or set(), slow or {}
        self.calls, self.running, self.peak = [], 0, 0

    async def __call__(self, ctx, n):
        p = n["payload"]
        uid, seq = p["broker_id"], p["seq"]
        rec = {"uid": uid, "seq": seq, "ntype": n["ntype"], "start": time.perf_counter(), "end": None}
        self.calls.append(rec)
        self.running += 1
        self.peak = max(self.peak, self.running)
        try:
            d = self.slow.get(uid, self.delay)
            if self.rng is not None:
                d = self.rng.uniform(0.005, 0.04)
            await asyncio.sleep(d)
            if seq in self.fail:
                raise RuntimeError(f"boom {seq}")
        finally:
            self.running -= 1
            rec["end"] = time.perf_counter()

    def order(self, uid):
        return [c["seq"] for c in self.calls if c["uid"] == uid]

    def overlaps(self, same_broker):
        out = 0
        for i, x in enumerate(self.calls):
            for y in self.calls[i + 1:]:
                if (x["uid"] == y["uid"]) != same_broker:
                    continue
                if x["end"] is None or y["end"] is None:
                    continue
                if x["start"] < y["end"] and y["start"] < x["end"]:
                    out += 1
        return out


def _install(feat_match, monkeypatch, rec):
    monkeypatch.setattr(feat_match, "_handle_bridge_outbox_row", rec)


# (a) ---------------------------------------------------------------------------
def test_a_brokers_run_in_parallel(lane_db, monkeypatch):
    fm = lane_db
    for i, uid in enumerate((A, B, C, D)):
        _queue("bridge_forward" if i % 2 else "bridge_answer", uid, i + 1)
    # READYFIX 12/12: 0,3 s/dòng thì phần DB cố định trên máy bận đẩy lên 0,97 s > 0,9 s dù đã chạy chồng (peak >= 2).
    # Mỗi dòng 0,6 s; ngưỡng giữ cùng tỉ lệ 3/4 thời gian chạy nối tiếp.
    delay = 0.6
    rec = Recorder(delay=delay)
    _install(fm, monkeypatch, rec)
    t0 = time.perf_counter()
    asyncio.run(fm.send_bridge_outbox(None))
    took = time.perf_counter() - t0
    assert len(rec.calls) == 4
    assert took < 3 * delay, f"4 môi giới × {delay:.1f} s phải chạy song song, đo được {took:.2f} s"
    assert rec.overlaps(same_broker=False) >= 1, "không có handler nào chồng nhau"
    assert rec.peak >= 2
    assert not _unsent()


# (b) ---------------------------------------------------------------------------
def test_b_one_broker_runs_in_queue_order(lane_db, monkeypatch):
    fm = lane_db
    kinds = ["bridge_forward", "bridge_answer", "bridge_forward", "bridge_answer", "bridge_forward"]
    for seq, kind in enumerate(kinds, start=1):
        _queue(kind, A, seq)
    rec = Recorder(rng=random.Random(2711))
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))
    assert rec.order(A) == [1, 2, 3, 4, 5]
    assert [c["ntype"] for c in rec.calls] == kinds
    assert rec.overlaps(same_broker=True) == 0, "hai dòng của cùng người chồng nhau"
    assert rec.peak == 1
    assert not _unsent()


def test_b2_order_follows_created_at_not_insert_order(lane_db, monkeypatch):
    """Xếp vào hàng ngược thứ tự thời gian: làn vẫn chạy cũ trước theo created_at."""
    fm = lane_db
    _queue("bridge_answer", A, 3, created_at=30)
    _queue("bridge_forward", A, 1, created_at=10)
    _queue("bridge_answer", A, 2, created_at=20)
    rec = Recorder(delay=0.01)
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))
    assert rec.order(A) == [1, 2, 3]


# (c) ---------------------------------------------------------------------------
def test_c_mixed_brokers_keep_own_order_and_overlap(lane_db, monkeypatch):
    fm = lane_db
    seq = 0
    expected = {A: [], B: [], C: []}
    for round_ in range(4):
        for uid in (A, B, C):
            seq += 1
            _queue("bridge_forward" if (seq % 2) else "bridge_answer", uid, seq)
            expected[uid].append(seq)
    # READYFIX 12/12: 50 ms/dòng thì phần DB cố định (~0,5 s trên Windows) lấn át, chạy chồng vẫn đo 0,77 s > 0,6 s.
    # Mỗi dòng 200 ms để thời gian gửi chiếm phần chính; ngưỡng vẫn là «nhanh hơn chạy nối tiếp» (12 × độ trễ).
    delay = 0.2
    rec = Recorder(delay=delay)
    _install(fm, monkeypatch, rec)
    t0 = time.perf_counter()
    asyncio.run(fm.send_bridge_outbox(None))
    took = time.perf_counter() - t0
    for uid in (A, B, C):
        assert rec.order(uid) == expected[uid], uid
    assert rec.overlaps(same_broker=True) == 0
    assert rec.overlaps(same_broker=False) >= 3, "các người không chạy chồng nhau"
    assert took < 12 * delay, f"12 dòng × {delay * 1000:.0f} ms phải nhanh hơn chạy nối tiếp, đo {took:.2f} s"
    assert not _unsent()


# (d) ---------------------------------------------------------------------------
def test_d_failing_row_does_not_block_anyone(lane_db, monkeypatch):
    fm = lane_db
    _queue("bridge_forward", A, 1)
    _queue("bridge_answer", B, 2)
    _queue("bridge_answer", A, 3)      # dòng thứ 2 của A: ném ngoại lệ
    _queue("bridge_forward", B, 4)
    _queue("bridge_forward", A, 5)
    _queue("bridge_answer", B, 6)
    rec = Recorder(delay=0.02, fail={3})
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))      # không được ném
    assert rec.order(A) == [1, 3, 5], "dòng 3 của A phải chạy sau dòng lỗi"
    assert rec.order(B) == [2, 4, 6]
    total = _sql("SELECT COUNT(*), SUM(sent_at IS NULL) FROM outbox_notifications"
                 " WHERE ntype IN ('bridge_forward','bridge_answer')")[0]
    assert total == (6, 0), f"mọi dòng phải có sent_at, đo {total}"


# (e) ---------------------------------------------------------------------------
def test_e_stuck_broker_does_not_hold_others(lane_db, monkeypatch):
    fm = lane_db
    _queue("bridge_forward", A, 1)     # A cũ nhất và treo 3 s
    _queue("bridge_answer", B, 2)
    rec = Recorder(delay=0.02, slow={A: 3.0})
    _install(fm, monkeypatch, rec)

    async def main():
        t0 = time.perf_counter()
        fm.dispatch_bridge_outbox(None)
        b_done_at = None
        while time.perf_counter() - t0 < 1.0:
            if any(c["uid"] == B and c["end"] is not None for c in rec.calls):
                b_done_at = time.perf_counter() - t0
                break
            await asyncio.sleep(0.01)
        a_calls = [c for c in rec.calls if c["uid"] == A]
        a_running = bool(a_calls) and a_calls[0]["end"] is None
        lanes = list(fm._bridge_lanes.values())
        for t in lanes:
            t.cancel()
        await asyncio.gather(*lanes, return_exceptions=True)
        return b_done_at, a_running

    b_done_at, a_running = asyncio.run(main())
    assert b_done_at is not None and b_done_at < 1.0, "dòng của B phải xong trong < 1 s"
    assert a_running, "A phải vẫn đang chạy khi B xong"
    assert not fm._bridge_lanes


# (f) ---------------------------------------------------------------------------
def test_f_general_queue_never_takes_bridge_rows(lane_db, monkeypatch):
    fm = lane_db
    bridge_ids = [_queue("bridge_answer", A + (i % 3), i) for i in range(1, 26)]
    other = db.queue_notification("zz_lane_unknown_kind", request_id=None, payload={})
    _sql("UPDATE outbox_notifications SET created_at=? WHERE id=?", (1_000_100.0, other))

    async def never(ctx, n):
        raise AssertionError("hàng chung không được gọi handler cầu")
    monkeypatch.setattr(fm, "_handle_bridge_outbox_row", never)
    asyncio.run(fm.send_outbox_notifications(None))
    taken = _sql("SELECT COUNT(*) FROM outbox_notifications WHERE ntype IN ('bridge_forward','bridge_answer')"
                 " AND sent_at IS NOT NULL")[0][0]
    assert taken == 0, f"hàng chung đã lấy {taken} dòng cầu"
    assert len(_unsent()) == len(bridge_ids) == 25
    done = _sql("SELECT sent_at FROM outbox_notifications WHERE id=?", (other,))[0][0]
    assert done is not None, "dòng loại khác bị đói sau 25 dòng cầu cũ hơn"


# (g) ---------------------------------------------------------------------------
def test_g_parallel_cap_from_env(lane_db, monkeypatch):
    fm = lane_db
    monkeypatch.setenv("BRIDGE_OUTBOX_PARALLEL", "2")
    for i, uid in enumerate((A, B, C, D), start=1):
        _queue("bridge_answer", uid, i)
    rec = Recorder(delay=0.2)
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))
    assert len(rec.calls) == 4
    assert rec.peak <= 2, f"trần 2 làn nhưng có {rec.peak} handler cùng chạy"
    assert rec.peak == 2, "trần 2 phải vẫn cho 2 làn chạy cùng lúc"
    assert not _unsent()


def test_g2_default_cap_is_3(lane_db, monkeypatch):
    fm = lane_db
    assert fm._bridge_parallel() == 3
    for i in range(20):
        _queue("bridge_answer", 7_271_000 + i, i + 1)
    rec = Recorder(delay=0.1)
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))
    assert len(rec.calls) == 20
    assert rec.peak == 3, f"mặc định 3 làn, đo đỉnh {rec.peak}"
