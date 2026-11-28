"""WARETRY 28/11 (Khanh duyệt): tin chép WhatsApp lỗi không thử lại mãi.

Lỗi tạm: tối đa 3 lần có giãn cách, rồi đánh dấu thất bại và rơi về Telegram.
Lỗi Meta 131047 (quá 24 giờ) / 131026: thất bại ngay. Tin rơi về không chép ngược sang WA.
"""
import importlib
import io
import json
import logging
import sys
import urllib.error
from contextlib import closing
from pathlib import Path

import pytest

import db
from core import config
from db import bridge as B
from db import whatsapp as wam

ROOT = Path(__file__).resolve().parent.parent
UID = 7_280_411
PHONE = "84905123456"


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "waretry.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "wa_retry", "Anh Thu Lai")
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Anh Thu Lai")
    B.open_session(UID, "whatsapp")
    bridge._engines.clear()
    tg = []
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: tg.append((tid, text)))
    calls = []
    plan = {"results": [], "code": None}

    def fake_post(payload):
        calls.append(payload)
        res = plan["results"].pop(0) if plan["results"] else False
        bridge._graph_err.code = None if res else plan["code"]
        return res
    monkeypatch.setattr(bridge, "_graph_post", fake_post)
    assert B.add_relay(UID, "whatsapp", "Câu hỏi cần trả lời", [], 501)
    yield bridge, calls, tg, plan
    bridge._engines.clear()


def _row():
    with closing(db.core.connect()) as c:
        return dict(c.execute("SELECT * FROM bridge_relay_out WHERE channel='whatsapp'"
                              " ORDER BY id LIMIT 1").fetchone())


def _count():
    with closing(db.core.connect()) as c:
        return c.execute("SELECT COUNT(*) FROM bridge_relay_out").fetchone()[0]


def _skip_backoff():
    with closing(db.core.connect()) as c:
        c.execute("UPDATE bridge_relay_out SET next_try_at=NULL")
        c.commit()


def test_transient_failure_stops_after_three_and_falls_back_to_telegram(env):
    bridge, calls, tg, plan = env
    plan["code"] = 131000
    bridge._tick_once()
    assert len(calls) == 1 and not tg
    bridge._tick_once()  # trong thời gian giãn cách: không gửi lại
    assert len(calls) == 1
    _skip_backoff()
    bridge._tick_once()
    assert len(calls) == 2 and not tg
    _skip_backoff()
    bridge._tick_once()
    assert len(calls) == 3
    r = _row()
    assert r["failed_at"] is not None and r["sent_at"] is None and r["attempts"] == 3
    assert len(tg) == 1 and tg[0][0] == UID
    assert "WhatsApp chưa nhận được tin này" in tg[0][1] and "Câu hỏi cần trả lời" in tg[0][1]
    _skip_backoff()
    bridge._tick_once()
    assert len(calls) == 3 and len(tg) == 1, "dòng thất bại không bị lấy lại"
    assert B.pending_relays("whatsapp") == []


def test_131047_fails_at_once(env):
    bridge, calls, tg, plan = env
    plan["code"] = 131047
    bridge._tick_once()
    r = _row()
    assert len(calls) == 1 and r["failed_at"] is not None and r["fail_code"] == "131047"
    assert len(tg) == 1
    bridge._tick_once()
    assert len(calls) == 1


def test_second_try_success_does_not_fall_back(env):
    bridge, calls, tg, plan = env
    plan["code"] = 131000
    plan["results"] = [False, "wamid.OK"]
    bridge._tick_once()
    _skip_backoff()
    bridge._tick_once()
    r = _row()
    assert r["sent_at"] is not None and r["failed_at"] is None and r["ext_msg_id"] == "wamid.OK"
    assert not tg


def test_fallback_is_not_relayed_back_to_whatsapp(env):
    bridge, calls, tg, plan = env
    plan["code"] = 131047
    before = _count()
    bridge._tick_once()
    assert len(tg) == 1
    assert _count() == before, "tin rơi về không được thêm dòng chép nào"
    bridge._tick_once()
    assert len(calls) == 1


def test_purge_removes_failed_rows(env):
    bridge, calls, tg, plan = env
    plan["code"] = 131047
    bridge._tick_once()
    assert B.purge(now=_row()["failed_at"] + B.RELAY_RETENTION_SECONDS + 5) == 1
    assert _count() == 0


def test_graph_post_reads_meta_error_code(env, monkeypatch):
    bridge, *_ = env
    importlib.reload(sys.modules["bridge"]) if False else None
    monkeypatch.undo()  # bỏ giả _graph_post; giả mạng bên dưới
    monkeypatch.setattr(bridge, "ACCESS_TOKEN", "tok")
    monkeypatch.setattr(bridge, "PHONE_NUMBER_ID", "123")
    body = json.dumps({"error": {"code": 131047, "message": "re-engage"}}).encode()

    def boom(req, timeout=0):
        raise urllib.error.HTTPError("u", 400, "bad", {}, io.BytesIO(body))
    monkeypatch.setattr(bridge.urllib.request, "urlopen", boom)
    assert bridge._graph_post({"to": PHONE}) is False
    assert bridge.last_graph_error() == 131047


def test_failure_log_masks_phone(env, caplog):
    bridge, calls, tg, plan = env
    plan["code"] = 131047
    with caplog.at_level(logging.WARNING, logger="wa_bridge2"):
        bridge._tick_once()
    msgs = " ".join(r.getMessage() for r in caplog.records)
    assert "131047" in msgs and PHONE not in msgs


def test_unlinked_sender_and_guide_are_logged_masked(env, caplog):
    from batch import Event
    bridge, calls, tg, plan = env
    stranger = "84907777123"
    bridge._guide_sent.pop(stranger, None)
    plan["results"] = ["wamid.G1"]
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        bridge.route_event(stranger, Event(sender=stranger, kind="text", body="xin chao", msg_id="m1"))
        bridge.route_event(stranger, Event(sender=stranger, kind="text", body="alo", msg_id="m2"))
    msgs = [r.getMessage() for r in caplog.records]
    assert any(m.startswith("unlinked sender ***123 kind=text pairing=False") for m in msgs), msgs
    assert any(m == "guide sent ***123" for m in msgs), msgs
    assert any(m == "guide skipped (interval) ***123" for m in msgs), msgs
    assert stranger not in " ".join(msgs)
