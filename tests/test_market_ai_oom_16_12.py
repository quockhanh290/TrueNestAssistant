"""MKOOM 16/12 — AI doc tin khong nap ca van ban vao bo nho (staging oom-kill o MemoryMax=400M, 93k tin / 46 MB text).
Du lieu gia hoan toan; khong goi mang."""
import os
import sqlite3
import tracemalloc
from datetime import date, datetime, timedelta, timezone

import pytest

from db.market import ai_reader
from db.market import build as market_build

DAY = date(2026, 11, 29)
VN = timezone(timedelta(hours=7))


def _make(tmp_path, n, text_len=2000):
    supply, sweep = tmp_path / f"supply-{n}.db", tmp_path / f"sweep-{n}.db"
    s = sqlite3.connect(supply)
    s.execute("CREATE TABLE supply_items(post_id TEXT,kind TEXT,dup_of TEXT,first_seen_date TEXT)")
    w = sqlite3.connect(sweep)
    w.execute("CREATE TABLE stories(post_id TEXT,message_text TEXT)")
    for i in range(n):
        s.execute("INSERT INTO supply_items VALUES (?,?,NULL,?)", (str(i), "rent", DAY.isoformat()))
        body = (f"Cho thue can ho so {i} " + "x" * text_len)[:text_len]
        w.execute("INSERT INTO stories VALUES (?,?)", (str(i), body))
    s.commit(); w.commit(); s.close(); w.close()
    return supply, sweep


def _peak(fn):
    tracemalloc.start()
    try:
        fn()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_source_posts_is_a_stream_and_peak_does_not_grow_with_post_count(tmp_path):
    peaks = {}
    for n in (1000, 6000):
        supply, sweep = _make(tmp_path, n)
        def consume():
            count = 0
            for _pid, _day, text in ai_reader._source_posts(supply, sweep, DAY - timedelta(days=34), DAY):
                count += 1 if text else 0
            assert count == n
        peaks[n] = _peak(consume)
    # 6x posts, 12 MB of text: a list of every text would be >= 12 MB; a stream stays near one 500-row chunk.
    assert peaks[6000] < 6_000_000
    assert peaks[6000] < peaks[1000] * 2.5


def test_run_peak_stays_far_below_text_volume(tmp_path, monkeypatch):
    n = 6000
    supply, sweep = _make(tmp_path, n)
    monkeypatch.setenv("MARKET_AI_ENABLED", "1")
    monkeypatch.setattr(market_build, "_snapshot", lambda d, kind, t, c: str(supply if kind == "supply" else sweep))
    monkeypatch.setattr(ai_reader, "_post", lambda payload: (_ for _ in ()).throw(OSError("no network")))
    now = datetime(2026, 11, 30, 4, 30, tzinfo=VN)
    calls = []
    real = ai_reader._payload
    monkeypatch.setattr(ai_reader, "_payload", lambda batch: calls.append([i["text"] for i in batch]) or real(batch))
    peak = _peak(lambda: ai_reader.run(tmp_path, tmp_path / "ai.db", now=now))
    assert peak < 7_000_000          # texts total ~12 MB; candidates keep ids + hashes only
    assert calls and all(len(t) > 1000 for t in calls[0]), "batch text must still be re-read before sending"
