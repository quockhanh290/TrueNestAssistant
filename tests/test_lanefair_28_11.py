"""LANEFAIR 28/11 — làn cầu nhường lượt giữa các môi giới.

Đo 28/11 (bridge_load don10 zalo, 10 môi giới mỗi người dồn 10 bài): trần 3 làn, mỗi làn giữ
một môi giới tới hết 10 bài (~28 s vì gửi album phải chờ ~1 tin/giây của chat), nên môi giới
thứ 4–10 chờ cả đợt trước: thẻ đầu tới lúc 7 / 38 / 64 / 87 s. Khanh duyệt cổng: thẻ đầu ≤ 15 s.

Luật: khi có môi giới khác đang chờ mà hết làn, làn đang chạy làm xong MỘT dòng thì nhường;
dòng của một môi giới vẫn chạy nối tiếp, đúng thứ tự, không chồng nhau.
"""
import asyncio
import time

from test_bridgelane_27_11 import Recorder, _install, _queue, _unsent, lane_db  # noqa: F401

BROKERS = [7_280_000 + i for i in range(10)]


def _queue_burst():
    # mỗi môi giới dồn 10 bài trong ~1 giây, các môi giới gửi cùng lúc (xen kẽ thời điểm)
    seq = 0
    for k in range(10):
        for uid in BROKERS:
            seq += 1
            _queue("bridge_forward", uid, k + 1, created_at=seq)


def test_every_broker_gets_its_first_row_early_when_lanes_are_full(lane_db, monkeypatch):
    fm = lane_db
    _queue_burst()
    rec = Recorder(delay=0.1)
    _install(fm, monkeypatch, rec)
    t0 = time.perf_counter()
    asyncio.run(fm.send_bridge_outbox(None))
    assert len(rec.calls) == 100 and not _unsent()
    first = {uid: min(c["start"] for c in rec.calls if c["uid"] == uid) - t0 for uid in BROKERS}
    # 3 làn × 0,1 s/dòng: 10 môi giới đều có dòng đầu sau ~4 lượt (0,4 s). Giữ làn tới hết: ~3 s.
    assert max(first.values()) < 1.0, sorted(round(v, 2) for v in first.values())


def test_rows_of_one_broker_keep_order_and_never_overlap_while_lanes_rotate(lane_db, monkeypatch):
    fm = lane_db
    _queue_burst()
    rec = Recorder(delay=0.02)
    _install(fm, monkeypatch, rec)
    asyncio.run(fm.send_bridge_outbox(None))
    for uid in BROKERS:
        assert rec.order(uid) == list(range(1, 11)), uid
    assert rec.overlaps(same_broker=True) == 0
    assert rec.peak <= 3


def test_lone_broker_is_not_slowed_by_rotation(lane_db, monkeypatch):
    # Đo 09/12 trên Windows: 10 dòng tốn ~0,7 s dù không có chờ nào của làn: sleep(0,02) thật ra ~0,031 s
    # (đồng hồ 15,6 ms) và mỗi dòng có ~41 ms SQLite (claim + is_blocked + mark_sent, mỗi cái một kết nối +
    # commit ~8 ms) => ngưỡng tuyệt đối 0,6 s đo sai chi phí ổ đĩa. Nên so với chính đường gửi đó khi TẮT
    # nhường lượt (đối chứng): nhường lượt không được thêm đáng kể so với đối chứng.
    fm = lane_db

    def run(uid):
        for k in range(10):
            _queue("bridge_forward", uid, k + 1)
        rec = Recorder(delay=0.02)
        _install(fm, monkeypatch, rec)
        t0 = time.perf_counter()
        asyncio.run(fm.send_bridge_outbox(None))
        return time.perf_counter() - t0, rec

    with monkeypatch.context() as m:
        m.setattr(fm, "_others_waiting", lambda key: False)
        control, crec = run(BROKERS[1])
    assert crec.order(BROKERS[1]) == list(range(1, 11))
    took, rec = run(BROKERS[0])
    assert rec.order(BROKERS[0]) == list(range(1, 11))
    assert took < control * 1.3 + 0.1, (took, control)   # không thêm chờ giữa các dòng
