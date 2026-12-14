"""OPENFAST 14/12: mở mini app môi giới nhanh.

Gốc đo được (bản chép DB staging, Windows): lần mở ĐẦU sau khi máy chủ khởi động trả /api/today 386-529 ms vì phải nạp
danh mục địa chỉ (toà nhà ~1.070 mẫu regex, đường/phường JSON) và các module nạp muộn; mở lại 35-78 ms. Sửa: máy chủ
nạp sẵn lúc khởi động (luồng nền). Phía app: trang chính hỏi 4 lệnh ngay khi api2.js chạy xong, không chờ tải hết ~78 tệp.

(1) nạp sẵn không đổi câu trả lời (JSON giống từng byte, nạp nguội vs nạp sẵn);
(2) main() có gọi nạp sẵn, và nạp sẵn chạy ở luồng nền (cổng đã mở);
(3) sau nạp sẵn, lệnh đầu tiên không nạp lại danh mục;
(4) yêu cầu đến cùng lúc không xếp hàng: một lệnh chậm không giữ lệnh nhanh;
(5) app: /api/today gửi đi trước khi tải xong mã trang; profile/today mỗi thứ đúng một lệnh.
"""
import _layout  # noqa: F401
import http.client
import json
import os
import socketserver
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "webapp"))

import db  # noqa: E402
from core import config  # noqa: E402

B = 940114


@pytest.fixture
def seeded(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "openfast.db"))
    db.init_db()
    db.get_or_create_broker(B, "openfast", "Open Fast")
    db.update_broker(B, name="Open Fast", phone="0901234567", status="active")
    for _ in range(3):
        db.create_listing(B, status="submitted")
    db.create_client(B, name="Khach mo nhanh", urgency="urgent", status="new")
    return B


def _answers(bid):
    import api
    import api_clients_deals as api2
    from db import core, match
    out = {}
    with core.reuse_connections(), match.no_sweep():
        out["today"] = api.get_today(bid, first_name="Open")
        out["profile"] = api2.get_profile_api(bid, first_name="Open")
        out["terms"] = api.get_terms(bid)
    return {k: json.dumps(v, ensure_ascii=False, sort_keys=True, default=str) for k, v in out.items()}


def _cold(monkeypatch):
    from geo import buildings, locations
    monkeypatch.setattr(locations, "_DATA", None)
    monkeypatch.setattr(locations, "_DATA_BY_CITY", {})
    monkeypatch.setattr(buildings, "_CATALOG", None)


# ------------------------------------------------------------------ (1) không đổi câu trả lời
def test_warm_up_changes_no_answer(seeded, monkeypatch):
    import server
    _cold(monkeypatch)
    cold = _answers(seeded)
    _cold(monkeypatch)
    assert server.warm_caches() >= 0
    warm = _answers(seeded)
    assert cold == warm
    assert len(cold["today"]) > 200 and '"registered": false' not in cold["today"]


# ------------------------------------------------------------------ (2) main() gọi nạp sẵn, ở luồng nền
def test_main_starts_the_warm_up_in_the_background(monkeypatch):
    import server
    calls = []

    class FakeServer:
        def __init__(self, *a, **k):
            calls.append("bind")

        def serve_forever(self):
            calls.append("serve")
            raise KeyboardInterrupt

    monkeypatch.setattr(server, "Server", FakeServer)
    monkeypatch.setattr(server, "DEV_MODE", True)
    monkeypatch.setattr(server, "warm_caches", lambda: calls.append("warm") or 0)
    server.main()
    assert calls[0] == "bind" and "serve" in calls
    for _ in range(100):
        if "warm" in calls:
            break
        time.sleep(0.01)
    assert "warm" in calls                                   # bỏ start_warm_up() khỏi main -> đỏ


def test_warm_up_thread_does_not_hold_the_caller(monkeypatch):
    import server
    gate = threading.Event()
    monkeypatch.setattr(server, "warm_caches", lambda: gate.wait(5))
    t0 = time.perf_counter()
    t = server.start_warm_up()
    assert time.perf_counter() - t0 < 0.5 and t.daemon and t.is_alive()
    gate.set()
    t.join(5)


# ------------------------------------------------------------------ (3) sau nạp sẵn không nạp lại danh mục
def test_first_request_after_warm_up_reads_no_catalog_file(seeded, monkeypatch):
    import server
    import builtins
    _cold(monkeypatch)
    server.warm_caches()
    opened = []
    real_open = builtins.open

    def spy(file, *a, **k):
        if str(file).endswith(".json"):
            opened.append(str(file))
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", spy)
    from geo import buildings, locations
    locations._load()
    buildings.load_catalog()
    _answers(seeded)
    assert opened == []


def test_a_failing_loader_does_not_stop_the_warm_up(monkeypatch):
    import server
    seen = []

    def bad():
        raise RuntimeError("boom")
    monkeypatch.setattr(server, "_warm_loaders", lambda: (bad, lambda: seen.append("next")))
    assert server.warm_caches() >= 0 and seen == ["next"]


# ------------------------------------------------------------------ (4) không xếp hàng
@pytest.fixture
def live(seeded, monkeypatch):
    import server
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield srv
    srv.shutdown()
    srv.server_close()
    th.join(5)


def _get(port, path):
    t = time.perf_counter()
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    c.request("GET", path)
    r = c.getresponse()
    r.read()
    c.close()
    return r.status, time.perf_counter() - t


def _slow_and_fast(port):
    out = {}
    slow = threading.Thread(target=lambda: out.__setitem__("slow", _get(port, "/api/terms?demo=1&broker_id=%d" % B)))
    slow.start()
    time.sleep(0.05)
    out["fast"] = _get(port, "/api/bot-status")
    slow.join(10)
    return out


def test_a_slow_request_does_not_hold_a_fast_one(live, monkeypatch):
    import api
    real = api.get_terms
    # 0,6 s chờ (mạng/khoá), không giữ GIL: lệnh đến sau phải trả ngay.
    monkeypatch.setattr(api, "get_terms", lambda bid: (time.sleep(0.6), real(bid))[1])
    port = live.server_address[1]
    out = _slow_and_fast(port)
    assert out["slow"][0] == 200 and out["fast"][0] == 200
    assert out["slow"][1] >= 0.6
    assert out["fast"][1] < 0.3, out                         # máy chủ một luồng -> fast >= 0,55 s


def test_the_queue_check_can_fail(live, monkeypatch):
    """Đột biến trong tiến trình: phục vụ tuần tự thì lệnh nhanh phải chờ lệnh chậm (phép đo trên có khả năng đỏ)."""
    import api
    real = api.get_terms
    monkeypatch.setattr(api, "get_terms", lambda bid: (time.sleep(0.6), real(bid))[1])
    monkeypatch.setattr(type(live), "process_request", socketserver.TCPServer.process_request)
    out = _slow_and_fast(live.server_address[1])
    assert out["fast"][1] >= 0.45, out


# ------------------------------------------------------------------ (5) app hỏi dữ liệu sớm
def _open_hub(port, strip_prefetch=False, strip_share=False):
    from playwright.sync_api import sync_playwright
    reqs, done = [], {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        page = br.new_page(viewport={"width": 390, "height": 844})
        t0 = time.perf_counter()

        def late(route, request):                            # tệp mã cuối của môi giới về chậm 1,5 s
            time.sleep(1.5)
            route.continue_()
        page.route("**/static/v3/pages-matches.js*", late)
        if strip_prefetch:                                   # đột biến: bỏ lời gọi prefetchBroker trong loader
            def index(route, request):
                resp = route.fetch()
                body = resp.text().replace("TrueNestAPI.prefetchBroker(TrueNestPlatform.path());", "")
                route.fulfill(response=resp, body=body)
            page.route("**/v3/?demo=1*", index)

        if strip_share:                                      # đột biến: lệnh đọc sẵn không vào bảng lệnh đang bay
            def api2(route, request):
                resp = route.fetch()
                route.fulfill(response=resp, body=resp.text().replace("inflight[hk] = hit.p;", ""))
            page.route("**/static/v2/api2.js*", api2)

        def path_of(url):
            return url.split(str(port), 1)[-1].split("?")[0]
        page.on("request", lambda r: reqs.append((path_of(r.url), time.perf_counter() - t0)))
        page.on("requestfinished", lambda r: done.setdefault(path_of(r.url), time.perf_counter() - t0))
        page.goto("http://127.0.0.1:%d/v3/?demo=1&broker_id=%d" % (port, B))
        page.wait_for_function("() => { var a = document.querySelector('#app'); return a && /Chào/.test(a.innerText); }",
                               timeout=30000)
        page.wait_for_timeout(300)
        br.close()
    return reqs, done


def test_hub_asks_for_its_data_before_the_page_code_finishes(live):
    port = live.server_address[1]
    reqs, done = _open_hub(port)
    sent = {p: t for p, t in reversed(reqs)}
    assert "/static/v3/pages-matches.js" in done
    for p in ("/api/today", "/api/profile", "/api/terms", "/api/bot-status"):
        assert sent[p] < done["/static/v3/pages-matches.js"], (p, sent[p], done["/static/v3/pages-matches.js"])
    assert [p for p, _ in reqs].count("/api/profile") == 1   # router + trang chính dùng chung một lệnh
    assert [p for p, _ in reqs].count("/api/today") == 1


def test_without_prefetch_the_hub_waits_for_the_page_code(live):
    """Đột biến: bỏ lời gọi trong loader -> today chỉ gửi sau khi tệp mã cuối về (phép kiểm trên có khả năng đỏ)."""
    port = live.server_address[1]
    reqs, done = _open_hub(port, strip_prefetch=True)
    sent = {p: t for p, t in reversed(reqs)}
    assert sent["/api/today"] > done["/static/v3/pages-matches.js"]


def test_without_sharing_the_prefetched_profile_is_asked_twice(live):
    """Đột biến: router dùng lệnh đọc sẵn, trang chính hỏi lại -> 2 lệnh /api/profile (phép đếm trên có khả năng đỏ)."""
    reqs, _done = _open_hub(live.server_address[1], strip_share=True)
    assert [p for p, _ in reqs].count("/api/profile") == 2
