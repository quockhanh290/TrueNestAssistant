"""DEMANDHOOK lô A-4 — giữ nhật ký nhập lâu hơn trong đợt thử.

ACCEPTANCE FILE (rule R21): written by the gate (Opus). Do not edit, rename, skip or xfail.
Spec: .coord/demandhook-2026-11-29/spec.md, lô A-4.

HỢP ĐỒNG GIAO DIỆN cho người code:
  * ``db.intake_events.purge_intake_events()`` (giữ tên, không tham số bắt buộc mới).
  * Biến môi trường ``INTAKE_EVENTS_KEEP_DAYS`` (số ngày, mặc định 7), đọc lúc gọi
    ``record_intake_event`` / ``purge_intake_events`` (không đọc một lần lúc import).
  * Không đổi gì khác.

Ghi chú: hai test "mặc định 7 ngày" là test giữ hành vi cũ, nên ĐẠT trên main ngay từ đầu.
"""
import time

from contextlib import closing
import sqlite3

from db import intake_events

from dh_harness import BotHarness

DAY = 86400.0


def _seed(h, ages_days):
    now = time.time()
    ids = {}
    for i, age in enumerate(ages_days):
        ids[age] = intake_events.record_intake_event(
            broker_id=9901, kind="text", chat_id=9901, message_id=500 + i,
            received_at=now - age * DAY, text="Cho thuê căn hộ test")
        assert ids[age], ("seed failed", age)
    return ids


def _left(h):
    with closing(sqlite3.connect(h.db_path)) as conn:
        return {row[0] for row in conn.execute("SELECT id FROM intake_events")}


def test_default_still_purges_after_seven_days(monkeypatch, tmp_path):
    h = BotHarness(monkeypatch, tmp_path)
    monkeypatch.delenv("INTAKE_EVENTS_KEEP_DAYS", raising=False)
    ids = _seed(h, [6, 8, 29])
    intake_events.purge_intake_events()
    assert _left(h) == {ids[6]}, (_left(h), ids)


def test_keep_days_30_keeps_a_29_day_old_event(monkeypatch, tmp_path):
    h = BotHarness(monkeypatch, tmp_path)
    monkeypatch.setenv("INTAKE_EVENTS_KEEP_DAYS", "30")
    ids = _seed(h, [6, 8, 29, 31])
    intake_events.purge_intake_events()
    assert _left(h) == {ids[6], ids[8], ids[29]}, (
        "INTAKE_EVENTS_KEEP_DAYS=30 must keep events up to 30 days old", _left(h), ids)


def test_bad_value_falls_back_to_seven_days(monkeypatch, tmp_path):
    h = BotHarness(monkeypatch, tmp_path)
    monkeypatch.setenv("INTAKE_EVENTS_KEEP_DAYS", "abc")
    ids = _seed(h, [6, 8])
    intake_events.purge_intake_events()
    assert _left(h) == {ids[6]}, (_left(h), ids)
