"""SILENCE3 (Khanh 02/12): the WhatsApp bridge and the bot heartbeat never leave a broker in silence.

C2 a webhook event that fails to be handled -> the broker gets the "trục trặc" line, once a minute
C2b do_forward failing (forward_to_bot raises / returns None) -> the broker is told (and the batch queued)
C3 the main bot's heartbeat older than 2 minutes -> one "em đang bận" line per outage; fresh again and
   stale again -> told again; no heartbeat row at all -> silent
Zalo (group line + busy line) is in zalo_bridge/test_silence3_02_12.js.

Run: python -m pytest tests/test_silence3_02_12.py --timeout=120 -q
"""
import hashlib
import hmac
import importlib.util
import json
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import db
from db import bridge as bridge_db
from test_channelq5_wa_27_11 import broker, wa  # noqa: F401  (fixtures: broker DB + WhatsApp bridge)

ROOT = Path(__file__).resolve().parents[1]
TROUBLE = "Em gặp trục trặc, anh gửi lại giúp em."
BUSY = "Em đang bận một chút, tin của anh em đã nhận và sẽ xử lý ngay khi em quay lại."


def _texts(graph):
    return [((p.get("text") or {}).get("body") or "") for p in graph]


def _text_event(phone, mid="wamid.S3"):
    from batch import Event
    return Event(sender=phone, kind="text", body="xin chào", msg_id=mid)


# ---------------------------------------------------------------- heartbeat store
def test_heartbeat_store_fresh_stale_and_missing(broker):  # noqa: F811
    assert bridge_db.last_beat("bot") is None
    assert bridge_db.stale_beat("bot") is None                      # never written = unknown
    bridge_db.beat("bot", now=time.time() - 60)
    assert bridge_db.stale_beat("bot") is None                      # 60 s old = fresh
    old = time.time() - 300
    bridge_db.beat("bot", now=old)
    assert bridge_db.stale_beat("bot") == pytest.approx(old)        # 5 min old = stale, value = outage id


def test_bot_registers_a_heartbeat_job_every_30_seconds():
    import bot
    seen = []

    class Q:
        def run_repeating(self, cb, interval=None, first=None, name=None, **kw):
            seen.append((name, interval, cb))

        def run_daily(self, *a, **k):
            pass

        def run_once(self, *a, **k):
            pass

    class App:
        job_queue = Q()

    try:
        bot.register_jobs(App())
    except Exception:
        pass                                                         # later jobs may need a real app; ours is first
    beat = [x for x in seen if x[0] == "bot_heartbeat"]
    assert beat and beat[0][1] == 30 and beat[0][2] is bot._heartbeat_job


def test_heartbeat_job_writes_the_row(broker):  # noqa: F811
    import asyncio
    import bot
    asyncio.run(bot._heartbeat_job(None))
    assert abs(bridge_db.last_beat("bot") - time.time()) < 5


# ---------------------------------------------------------------- C3 WhatsApp busy line
def test_wa_busy_line_once_per_outage_and_again_after_recovery(wa):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    bridge._busy_told.clear()
    bridge._rate.clear()
    bridge_db.beat("bot", now=time.time() - 300)                     # outage 1
    bridge.route_event(phone, _text_event(phone, "m1"))
    bridge.route_event(phone, _text_event(phone, "m2"))
    assert _texts(graph).count(BUSY) == 1, _texts(graph)
    bridge_db.beat("bot", now=time.time())                           # bot back: fresh
    bridge.route_event(phone, _text_event(phone, "m3"))
    assert _texts(graph).count(BUSY) == 1
    bridge_db.beat("bot", now=time.time() - 400)                     # outage 2 (a new last beat)
    bridge.route_event(phone, _text_event(phone, "m4"))
    bridge.route_event(phone, _text_event(phone, "m5"))
    assert _texts(graph).count(BUSY) == 2, _texts(graph)
    bridge._busy_told.clear()
    bridge._rate.clear()


def test_wa_no_heartbeat_row_means_no_busy_line(wa):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    bridge._busy_told.clear()
    bridge._rate.clear()
    assert bridge_db.last_beat("bot") is None
    bridge.route_event(phone, _text_event(phone, "n1"))
    assert BUSY not in _texts(graph)
    bridge._rate.clear()


def test_wa_fresh_heartbeat_is_silent(wa):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    bridge._busy_told.clear()
    bridge._rate.clear()
    bridge_db.beat("bot", now=time.time() - 20)
    bridge.route_event(phone, _text_event(phone, "f1"))
    assert BUSY not in _texts(graph)
    bridge._rate.clear()


# ---------------------------------------------------------------- C2 WhatsApp webhook failure
def _serve(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "APP_SECRET", "s3cret")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _post(srv, phone, mid):
    body = json.dumps({"entry": [{"changes": [{"value": {"messages": [
        {"from": phone, "id": mid, "type": "text", "text": {"body": "xin chào"}}]}}]}]}).encode()
    sig = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        f"http://127.0.0.1:{srv.server_address[1]}/wa-webhook", data=body, method="POST",
        headers={"X-Hub-Signature-256": sig, "Content-Type": "application/json"})
    assert urllib.request.urlopen(req, timeout=5).status == 200


def _wait(cond, secs=3.0):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return cond()


def test_wa_webhook_failure_sends_the_trouble_line_once_a_minute(wa, monkeypatch):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    bridge._trouble_at.clear()
    calls = []

    def boom(sender, ev):
        calls.append(ev.msg_id)
        raise RuntimeError("boom")

    monkeypatch.setattr(bridge, "route_event", boom)
    srv = _serve(bridge, monkeypatch)
    try:
        _post(srv, phone, "wamid.T1")
        assert _wait(lambda: TROUBLE in _texts(graph)), _texts(graph)
        _post(srv, phone, "wamid.T2")
        assert _wait(lambda: len(calls) == 2)
        time.sleep(0.3)
        assert _texts(graph).count(TROUBLE) == 1, "second failure within a minute stays quiet"
        bridge._trouble_at[phone] = time.time() - 61
        _post(srv, phone, "wamid.T3")
        assert _wait(lambda: _texts(graph).count(TROUBLE) == 2)
    finally:
        srv.shutdown()
        bridge._trouble_at.clear()


# ---------------------------------------------------------------- C2b do_forward failure
@pytest.fixture
def wa_real(broker, monkeypatch):  # noqa: F811
    """A second copy of the WhatsApp bridge module whose do_forward is the real one."""
    from db import whatsapp as wam
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        spec = importlib.util.spec_from_file_location("wa_bridge_s3", ROOT / "whatsapp_bridge" / "bridge.py")
        bridge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bridge)
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    graph = []
    monkeypatch.setattr(bridge, "_graph_post", lambda p: graph.append(p) or "wamid.T")
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    phone = "84905777999"
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), phone, "Anh WA")
    return bridge, graph, phone, broker


@pytest.mark.parametrize("how", ["raises", "none"])
def test_do_forward_failure_is_told_and_queued(wa_real, monkeypatch, how):
    bridge, graph, phone, tg = wa_real
    from batch import Batcher

    def fwd(*a, **k):
        if how == "raises":
            raise RuntimeError("bot db down")
        return None

    monkeypatch.setattr(bridge.bridge_save, "forward_to_bot", fwd)
    eng = Batcher()
    from batch import Event
    eng.on_event(Event(sender=phone, kind="text", body="Cho thuê căn hộ 2PN Sơn Trà 12tr 0905123456",
                       msg_id="wamid.F1"))
    b = eng.batches.get(phone)
    assert bridge.do_forward(phone, tg, b) is False
    told = [t for t in _texts(graph) if "Chuyển tin đang gặp trục trặc" in t]
    assert len(told) == 1, _texts(graph)
    assert bridge.st.due_outbox(time.time() + 120), "the batch waits in the outbox for a retry"
