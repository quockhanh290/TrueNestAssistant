"""SECFIX15b M11 (REPORT.md 15/11; Khanh duyet 15/11 "Duyet nhu de xuat").

Truoc ban sua: bot khach thue va /api/renter/* khong co tran tan suat nao; /api/renter/tgphoto tai lai anh tu
Telegram moi lan goi, khong gioi han so tai song song -> mot nguoi spam duoc may chu va han muc Bot API.
Quyet dinh:
  - bot khach: > 20 tin/phut/nguoi -> bo tin thua, moi phut bao mot lan
    "You're sending messages too fast — please wait a minute." theo ngon ngu khach;
  - /api/renter/*: > 120 yeu cau/phut/nguoi -> 429 (mini app hien loi mang san co);
  - /api/renter/tgphoto: co bo nho dem, toi da 4 luot tai song song.
"""
import asyncio
import datetime as dt
import pathlib
import sys
import threading
import time
import types

HERE = pathlib.Path(__file__).resolve().parent
for sub in ("clientbot", "sec1", "rawdesc"):
    sys.path.insert(0, str(HERE.parent / sub))

import http.client  # noqa: E402

import pytest  # noqa: E402

from cb_harness import Env, FakeBot, FakeChat, FakeMessage, FakeUpdate, FakeUser  # noqa: E402
from rawdesc_harness import world  # noqa: E402,F401
from sec1_harness import app, sec  # noqa: E402,F401


# --- renter bot ---------------------------------------------------------------------------------------------
@pytest.fixture
def env(monkeypatch, tmp_path):
    return Env(monkeypatch, str(tmp_path / "m11.db"))


def _gate():
    from renter import feat_renter
    app = feat_renter.build_application("123456:TEST-not-a-real-token")
    # TESTFIX A: GROUPGUARD 29/11 put a group-chat gate at -5; the flood gate is the earliest FloodGate handler.
    from core.flood_gate import FloodGate
    floods = sorted(g for g, hs in app.handlers.items() if any(isinstance(h, FloodGate) for h in hs))
    assert floods and floods[0] < 0, "bo chan phai o nhom chay truoc moi handler"
    first = floods[0]
    return app, next(h for h in app.handlers[first] if isinstance(h, FloodGate))


def _guard(env, uid, code="ko", text="hello"):
    """One message through the renter bot's real handler order. Returns (stopped, replies)."""
    from telegram.ext import ApplicationHandlerStop
    _, gate = _gate()
    user, ch = FakeUser(uid, code), FakeChat(uid)
    upd = FakeUpdate(user, ch, message=FakeMessage(env, ch, user, text=text))
    ctx = types.SimpleNamespace(bot=FakeBot(env), user_data={}, chat_data={}, application=None, args=[])
    start = len(env.out)
    stopped = False
    if gate.check_update(upd):
        try:
            asyncio.run(gate.callback(upd, ctx))
        except ApplicationHandlerStop:
            stopped = True
    return stopped, [o["text"] for o in env.out[start:]]


def test_renter_bot_drops_messages_past_20_a_minute_and_warns_once(env):
    from renter import renter_text
    uid = 881101
    for i in range(20):
        stopped, out = _guard(env, uid)
        assert not stopped and out == [], f"tin {i + 1}/20 bi chan"
    stopped, out = _guard(env, uid)
    assert stopped, "tin thu 21 trong mot phut van di vao bot"
    assert out == [renter_text.get("too_fast", "ko")], out
    stopped, out = _guard(env, uid)
    assert stopped and out == [], "bao 'gui qua nhanh' nhieu hon mot lan moi phut"
    other = _guard(env, 881102)
    assert other == (False, []), "nguoi khac bi chan theo"
    env.clock.advance(seconds=61)
    assert _guard(env, uid) == (False, []), "het phut van bi chan"


def test_too_fast_text_exists_in_every_renter_language():
    from renter import renter_text
    # RENTERCOPY 07/12 (C9, Khanh duyệt): the approved English line
    assert renter_text.get("too_fast", "en") == "I'm getting a lot of messages at once. Please wait about a minute, then send again."
    seen = {renter_text.get("too_fast", lang) for lang in ("en", "vi", "ru", "zh", "ko")}
    assert len(seen) == 5, "co ngon ngu dung lai cau tieng Anh"


def test_flood_gate_runs_before_every_renter_handler_and_lets_normal_messages_through(env):
    app, gate = _gate()
    assert gate.callback.__name__ == "flood_guard"
    user, ch = FakeUser(881199, "en"), FakeChat(881199)
    upd = FakeUpdate(user, ch, message=FakeMessage(env, ch, user, text="hi"))
    assert not gate.check_update(upd), "tin binh thuong bi bo chan bat (handler that khong chay)"


# --- /api/renter/* ------------------------------------------------------------------------------------------
def test_renter_api_answers_429_past_120_a_minute(app):
    uid, other = 7601, 7602
    codes = [app.call("GET", "/api/renter/me", uid, role="renter")[0] for _ in range(120)]
    assert 429 not in codes, codes
    status, data = app.call("GET", "/api/renter/me", uid, role="renter")
    assert status == 429, (status, data)
    assert app.call("GET", "/api/renter/me", other, role="renter")[0] != 429, "nguoi khac bi chan theo"


# --- /api/renter/tgphoto ------------------------------------------------------------------------------------
@pytest.fixture
def photo_srv(app, monkeypatch):
    server = app.server
    state = types.SimpleNamespace(active=0, peak=0, downloads=[], lock=threading.Lock())
    monkeypatch.setattr(server.renter_offers, "verify_photo_token", lambda v, t, n: ({"f": v}, None))
    monkeypatch.setattr(server.renter_offers, "renter_photo_file", lambda p, n: ("FILE-" + p["f"], None))
    monkeypatch.setattr(server.photos, "_get_file_path", lambda fid, tok, *a, **k: f"photos/{fid}.jpg")

    def download(path, tok, *a, **k):
        with state.lock:
            state.active += 1
            state.peak = max(state.peak, state.active)
            state.downloads.append(path)
        time.sleep(0.4)
        with state.lock:
            state.active -= 1
        return b"\xff\xd8\xff" + path.encode()
    monkeypatch.setattr(server.photos, "_download_file", download)
    return state


def _get(app, path):
    status, data = app.call("GET", path, role="renter")
    return status


def test_tgphoto_downloads_at_most_4_at_once(app, photo_srv):
    results = []

    def one(i):
        results.append(_get(app, f"/api/renter/tgphoto/tok{i}"))
    threads = [threading.Thread(target=one, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert len(photo_srv.downloads) == 10, "phep thu khong do duoc gi: khong du 10 luot tai"
    assert photo_srv.peak <= 4, f"{photo_srv.peak} luot tai Telegram cung luc (tran 4)"
    assert results.count(200) == 10, results


def test_tgphoto_serves_a_repeat_from_the_cache(app, photo_srv):
    assert _get(app, "/api/renter/tgphoto/same") == 200
    assert _get(app, "/api/renter/tgphoto/same") == 200
    assert len(photo_srv.downloads) == 1, "anh da tai van tai lai tu Telegram"


def test_tgphoto_cache_still_checks_the_token_first(app, photo_srv, monkeypatch):
    assert _get(app, "/api/renter/tgphoto/gone") == 200
    monkeypatch.setattr(app.server.renter_offers, "verify_photo_token", lambda v, t, n: (None, "expired"))
    assert _get(app, "/api/renter/tgphoto/gone") == 410, "anh trong bo dem bo qua kiem quyen"
