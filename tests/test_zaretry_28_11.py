"""ZARETRY 28/11 (cùng quyết định WARETRY): lệnh relay_failed của save_cli (cầu Zalo)."""
import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

import db
from core import config
from db import bridge as B

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "zalo_bridge" / "save_cli.py"
UID = 7_280_412


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "zaretry.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "za_retry", "Anh Thu Lai")
    B.open_session(UID, "zalo")
    assert B.add_relay(UID, "zalo", "Câu hỏi Zalo", [], 601)
    return path


def _row():
    with closing(db.core.connect()) as c:
        return dict(c.execute("SELECT * FROM bridge_relay_out WHERE channel='zalo'").fetchone())


def _worker(path, *reqs):
    env = {**os.environ, "BOT_DB_PATH": path, "PYTHONIOENCODING": "utf-8"}
    inp = "".join(json.dumps({"id": i, **r}) + "\n" for i, r in enumerate(reqs, 1))
    p = subprocess.run([sys.executable, str(CLI), "worker"], input=inp, capture_output=True,
                       text=True, encoding="utf-8", env=env, timeout=60, cwd=str(ROOT))
    return [json.loads(x)["result"] for x in p.stdout.strip().splitlines()]


def test_relay_failed_counts_then_fails_third_time_with_note(env):
    rid = _row()["id"]
    r1, r2, r3 = _worker(env, *[{"cmd": "relay_failed", "row_id": rid, "code": "500"}] * 3)
    assert r1 == {"ok": True, "failed": False}
    assert r2 == {"ok": True, "failed": False}
    assert r3["failed"] is True and r3["tg_id"] == UID
    assert r3["note"].startswith("Zalo chưa nhận được tin này nên em gửi ở đây.")
    row = _row()
    assert row["attempts"] == 3 and row["failed_at"] is not None and row["fail_code"] == "500"
    assert row["sent_at"] is None


def test_failed_row_leaves_relay_pending_and_backoff_hides_it(env):
    import time
    rid = _row()["id"]
    t0 = time.time()
    (r1,) = _worker(env, {"cmd": "relay_failed", "row_id": rid, "code": "500"})
    assert r1["failed"] is False
    # giãn RELAY_RETRY_DELAYS[0] (5 s) tính từ lúc ghi lỗi
    assert _row()["next_try_at"] >= t0 + B.RELAY_RETRY_DELAYS[0] - 0.01
    # READYFIX 12/12: mỗi lần mở save_cli trên máy bận mất > 5 s nên hạn thật có thể đã qua khi relay_pending chạy;
    # đẩy hạn ra xa để kiểm «chưa tới hạn thì relay_pending không trả dòng» không phụ thuộc tốc độ máy.
    with closing(db.core.connect()) as c:
        c.execute("UPDATE bridge_relay_out SET next_try_at=?", (time.time() + 3600,))
        c.commit()
    (pend,) = _worker(env, {"cmd": "relay_pending"})
    assert pend == []
    with closing(db.core.connect()) as c:
        c.execute("UPDATE bridge_relay_out SET next_try_at=NULL")
        c.commit()
    (pend,) = _worker(env, {"cmd": "relay_pending"})
    assert [p["id"] for p in pend] == [rid]
    _worker(env, {"cmd": "relay_failed", "row_id": rid, "code": "500", "permanent": True})
    (pend,) = _worker(env, {"cmd": "relay_pending"})
    assert pend == []


def test_permanent_fails_at_once(env):
    rid = _row()["id"]
    (r,) = _worker(env, {"cmd": "relay_failed", "row_id": rid, "code": "blocked", "permanent": True})
    assert r["failed"] is True and _row()["attempts"] == 1 and _row()["fail_code"] == "blocked"


def test_failed_note_uses_broker_pronoun(env):
    with closing(db.core.connect()) as c:
        before = c.execute("SELECT COUNT(*) FROM bridge_relay_out").fetchone()[0]
    rid = _row()["id"]
    (r,) = _worker(env, {"cmd": "relay_failed", "row_id": rid, "permanent": True})
    from db.brokers import broker_pronoun
    you = broker_pronoun(UID)
    assert f"{you[:1].upper() + you[1:]} nhắn 1 tin bất kỳ vào Zalo TrueNest" in r["note"]
    with closing(db.core.connect()) as c:
        assert c.execute("SELECT COUNT(*) FROM bridge_relay_out").fetchone()[0] == before
