"""PHOTOFIX2 unit tests (coder's own): claim/finish rules of db.photo_retry and the stale-button text."""
import os
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="pf2unit_"), "import.db"))

from core import config  # noqa: E402
import db  # noqa: E402
from db import photo_retry  # noqa: E402


def _fresh(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "pf2unit.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


def test_overlapping_runs_claim_a_row_once(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    photo_retry.record("L1", "E1", "r2", now=1000)
    due = 1000 + photo_retry.RETRY_DELAYS[0] + 1
    assert len(photo_retry.claim_due(due)) == 1
    assert photo_retry.claim_due(due) == []


def test_failures_walk_the_delays_then_fail(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    photo_retry.record("L1", "E1", "fetch", now=0)
    now = 10 ** 6
    states = []
    for _ in photo_retry.RETRY_DELAYS:
        row = photo_retry.claim_due(now)[0]
        states.append(photo_retry.finish(row, "fail", now))
        now += 10 ** 6
    assert states == ["pending"] * (len(photo_retry.RETRY_DELAYS) - 1) + ["failed"]
    assert photo_retry.claim_due(now) == []
    assert photo_retry.count_failed() == 1


def test_gone_photo_is_dropped(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    photo_retry.record("L1", "E1", "r2", now=0)
    row = photo_retry.claim_due(10 ** 6)[0]
    assert photo_retry.finish(row, "gone", 10 ** 6) == "dropped"
    assert photo_retry.count_failed() == 0
