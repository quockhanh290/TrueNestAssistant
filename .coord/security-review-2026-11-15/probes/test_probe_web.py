"""Security review 15/11 probes (evidence only, read-only on product code).
Run: python -m pytest tests/acceptance/zz_secprobe -s -q
"""
import http.client
import json
import pathlib
import socket
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "sec1"))
from sec1_harness import (BROKER, OTHER, BOT_TOKEN, RENTER_TOKEN, sign, app, world, sec)  # noqa: E402,F401


def _port(app):
    # the fixture does not expose the port; find it from a call path by reading server threads
    import threading
    for t in threading.enumerate():
        pass
    return None


def raw_http(port, request_bytes, wait=3.0):
    s = socket.create_connection(("127.0.0.1", port), timeout=wait)
    s.sendall(request_bytes)
    t0 = time.time()
    try:
        data = s.recv(65536)
    except socket.timeout:
        data = b"<<NO RESPONSE within %.0fs>>" % wait
    s.close()
    return data, time.time() - t0


def test_cross_broker_sweep(app):
    """Broker OTHER tries every owned-id route with BROKER's ids -> never 200."""
    lid = app.listing(broker=BROKER)
    st, cl = app.call("POST", "/api/clients", BROKER, {"name": "Khach A", "phone": "0905111222"})
    print("create client", st, str(cl)[:150])
    cid = (cl.get("client") or cl).get("id") if isinstance(cl, dict) else None
    token = app.db.create_share_page(BROKER, [lid], "t", path=app.path)
    routes = [r for r in app.server.ROUTES if not r.public and r.role == "broker"]
    seen = {"listing": lid, "client": cid, "share": token}
    bad, tried = [], 0
    for r in routes:
        kinds = [k for k in r.params if k in seen and seen[k]]
        if not kinds or len(kinds) != len([k for k in r.params if k in app.server.OWNED_KINDS]):
            continue
        if any(k not in seen or not seen[k] for k in r.params if k in app.server.OWNED_KINDS):
            continue
        path = "/" + "/".join(
            (seen[s[1:-1]] if s[1:-1] in seen else "x") if s.startswith("{") else s for s in r.segs)
        st, data = app.call(r.method, path, OTHER, {} if r.method != "GET" else None)
        tried += 1
        if st not in (404, 400, 403, 422):
            bad.append((r.method, r.pattern, st, str(data)[:100]))
    print("TRIED", tried, "BAD", bad)
    assert tried > 10
    assert not bad


def test_auth_matrix(app):
    srv = app.server
    # no header
    import urllib.request
    # demo shortcut with DEV_MODE False
    st, d = app.call("GET", "/api/listings?demo=1&broker_id=%d" % BROKER, 0)
    print("demo with bad uid 0 ->", st)
    # expired
    st, d = app.call("GET", "/api/listings", BROKER, auth_date=time.time() - 90000)
    print("expired 25h ->", st)
    assert st == 401
    # future
    st, d = app.call("GET", "/api/listings", BROKER, auth_date=time.time() + 3600)
    print("future +1h ->", st)
    assert st == 401
    # fresh ok
    st, d = app.call("GET", "/api/listings", BROKER)
    print("fresh ->", st)
    assert st == 200


def test_demo_param_and_forged(app):
    # call helper always signs; use http.client without header
    import threading
    srv = app.server
    # find the listening server: re-create one on a known port
    s = srv.Server(("127.0.0.1", 0), srv.Handler)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    port = s.server_address[1]

    def get(path, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", path, headers=headers or {})
        r = c.getresponse()
        body = r.read().decode("utf-8", "replace")
        return r.status, dict(r.getheaders()), body

    st, h, b = get("/api/listings?demo=1&broker_id=%d" % BROKER)
    print("demo=1 without header, DEV_MODE off ->", st, b[:80])
    assert st == 401
    # tampered hash
    init = sign(BROKER, BOT_TOKEN)
    st, h, b = get("/api/listings", {"X-Telegram-Init-Data": init[:-3] + "000"})
    print("tampered hash ->", st)
    assert st == 401
    # renter-signed initData on broker route
    st, h, b = get("/api/listings", {"X-Telegram-Init-Data": sign(BROKER, RENTER_TOKEN)})
    print("renter-token initData on broker route ->", st)
    assert st == 401
    # broker-signed initData on renter route
    st, h, b = get("/api/renter/me", {"X-Telegram-Init-Data": sign(BROKER, BOT_TOKEN)})
    print("broker-token initData on renter route ->", st)
    assert st == 401
    # headers on a page and an error
    for p in ("/v2/", "/api/health", "/s/doesnotexist", "/static/../etc", "/media/..%2f..%2fbroker_bot.db",
              "/static/..%5c..%5cbroker_bot.db", "/nope"):
        st, h, b = get(p)
        keys = {k.lower(): v for k, v in h.items()}
        print(p, "->", st, "| CSP" if "content-security-policy" in keys else "| noCSP",
              "| XCTO" if "x-content-type-options" in keys else "| noXCTO",
              "| XFO" if "x-frame-options" in keys else "| noXFO",
              "| ACAO=", keys.get("access-control-allow-origin"), "| body:", b[:60].replace("\n", " "))
    # raw sockets: negative / huge Content-Length, no auth
    for name, req in (
        ("POST CL=-1", b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: -1\r\n\r\n"),
        ("DELETE CL=50MB, no body sent", b"DELETE /api/clients/x HTTP/1.1\r\nHost: x\r\nContent-Length: 52428800\r\n\r\n"),
        ("POST CL=70000 no body", b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: 70000\r\n\r\n"),
        ("DELETE real route CL=50MB no body", b"DELETE /api/listing/a/photo/b HTTP/1.1\r\nHost: x\r\nContent-Length: 52428800\r\n\r\n"),
        ("POST CL=100 sent 5", b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n12345"),
    ):
        data, dt = raw_http(port, req, wait=3.0)
        print("RAW", name, "->", data[:40], "after %.1fs" % dt)
    s.shutdown()
