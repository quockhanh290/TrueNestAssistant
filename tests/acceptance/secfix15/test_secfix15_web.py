"""SECFIX15 acceptance (15/11/2026): web server items of .coord/security-review-2026-11-15/REPORT.md.

H1  a stranger must not hold a server thread: negative / huge / unfinished Content-Length is answered fast.
H2  CF-Connecting-IP is believed only from a configured trusted proxy, and only when it is one IP address.
M1  security headers; the /s/<token> page never sends its path (the token) to another site and is never framed.

Each test has its own temporary SQLite file (sec1 harness -> rawdesc world) and its own real server on 127.0.0.1.
"""
import http.client
import pathlib
import socket
import sys
import threading
import time
from types import SimpleNamespace

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec1"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import BOT_TOKEN, BROKER, RENTER_TOKEN, sec, sign, world  # noqa: E402,F401

ROOT = HERE.parents[2]


@pytest.fixture
def web(sec, monkeypatch):
    import webapp.server as server
    monkeypatch.setattr(server, "BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", RENTER_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    w = SimpleNamespace(server=server, port=srv.server_address[1], world=sec)
    yield w
    srv.shutdown()
    srv.server_close()


def raw(port, data, wait=3.0):
    """Send raw bytes; return (first response bytes, seconds until they came)."""
    s = socket.create_connection(("127.0.0.1", port), timeout=wait)
    try:
        s.sendall(data)
        t0 = time.time()
        try:
            got = s.recv(65536)
        except socket.timeout:
            got = b"<<NO RESPONSE>>"
        return got, time.time() - t0
    finally:
        s.close()


def status_of(resp):
    try:
        return int(resp.split(b" ", 2)[1])
    except (IndexError, ValueError):
        return None


def auth_header():
    return b"X-Telegram-Init-Data: " + sign(BROKER, BOT_TOKEN).encode() + b"\r\n"


# ---- H1 ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("request_bytes", [
    b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: -1\r\n\r\n",
    b"DELETE /api/clients/x HTTP/1.1\r\nHost: x\r\nContent-Length: 52428800\r\n\r\n",
    b"DELETE /api/listing/a/photo/b HTTP/1.1\r\nHost: x\r\nContent-Length: 52428800\r\n\r\n",
    b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n12345",
], ids=["negative", "delete-50MB", "delete-real-route-50MB", "declared-100-sent-5"])
def test_h1_stranger_with_a_lying_length_is_turned_away_at_once(web, request_bytes):
    resp, took = raw(web.port, request_bytes)
    assert status_of(resp) == 401, resp[:80]
    assert took < 1.0, f"answered after {took:.1f}s"


def test_h1_unread_body_closes_the_connection(web):
    """A 401 that leaves the declared body unread must not let those bytes be read as a second request."""
    resp, _ = raw(web.port, b"POST /api/clients HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n12345")
    assert b"connection: close" in resp.lower(), resp[:300]


def test_h1_expired_session_with_a_normal_body_always_reads_a_clean_401(web):
    """A real mini-app call whose initData expired sends a small JSON body. Leaving it unread must not
    reset the socket before the client reads the 401 (the app would show a network error, not 'het phien')."""
    import json as _json
    body = _json.dumps({"notes": "x" * 3000}).encode()
    bad = []
    # http.client sends the headers and the body in two writes. When the body lands after the server
    # has closed, the OS resets the socket and the client loses the 401 (about 1 in 150 fast calls,
    # measured 15/11). Sending the body 0.2 s later makes that order certain.
    for i in range(5):
        s = socket.create_connection(("127.0.0.1", web.port), timeout=5)
        try:
            s.sendall(b"PUT /api/deal/d%d HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n"
                      b"Content-Length: %d\r\n\r\n" % (i, len(body)))
            time.sleep(0.2)
            s.sendall(body)
            time.sleep(0.2)
            got = s.recv(65536)
            if status_of(got) != 401:
                bad.append(got[:60])
        except OSError as exc:
            bad.append(type(exc).__name__)
        finally:
            s.close()
    assert bad == [], bad[:5]


def test_h1_signed_negative_length_is_400(web):
    resp, took = raw(web.port, b"POST /api/clients HTTP/1.1\r\nHost: x\r\n" + auth_header()
                     + b"Content-Length: -1\r\n\r\n")
    assert status_of(resp) == 400, resp[:120]
    assert took < 1.0


def test_h1_signed_delete_with_a_huge_body_is_413(web):
    resp, took = raw(web.port, b"DELETE /api/listing/a/photo/b HTTP/1.1\r\nHost: x\r\n" + auth_header()
                     + b"Content-Length: 52428800\r\n\r\n")
    assert status_of(resp) == 413, resp[:120]
    assert took < 1.0


def test_h1_handler_has_a_socket_timeout_by_default(web):
    t = web.server.Handler.timeout
    assert isinstance(t, (int, float)) and 0 < t <= 30, t


def test_h1_signed_unfinished_body_gets_408_after_the_timeout(web, monkeypatch):
    monkeypatch.setattr(web.server.Handler, "timeout", 0.5)
    resp, took = raw(web.port, b"POST /api/clients HTTP/1.1\r\nHost: x\r\n" + auth_header()
                     + b"Content-Length: 100\r\n\r\n12345")
    assert status_of(resp) == 408, resp[:120]
    assert took < 2.0


def test_h1_public_booking_with_an_unfinished_body_gets_408(web, monkeypatch):
    monkeypatch.setattr(web.server.Handler, "timeout", 0.5)
    resp, took = raw(web.port, b"POST /s/abcdef/book HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n12345")
    assert status_of(resp) == 408, resp[:120]
    assert took < 2.0


def test_h1_normal_signed_post_still_works(web):
    c = http.client.HTTPConnection("127.0.0.1", web.port, timeout=10)
    try:
        c.request("POST", "/api/clients", body="{}", headers={
            "X-Telegram-Init-Data": sign(BROKER, BOT_TOKEN), "Content-Type": "application/json",
            "Idempotency-Key": "secfix15-1"})
        r = c.getresponse()
        r.read()
        assert r.status not in (401, 408, 413, 500), r.status
    finally:
        c.close()


# ---- H2 ------------------------------------------------------------------------------------------------------------
def fake(peer, header=None):
    headers = {} if header is None else {"CF-Connecting-IP": header}
    return SimpleNamespace(client_address=(peer, 5555), headers=headers)


def client_ip(server, peer, header=None):
    return server.Handler._client_ip(fake(peer, header))


def test_h2_no_trusted_proxy_means_the_header_is_ignored_even_from_loopback(web, monkeypatch):
    monkeypatch.setattr(web.server, "TRUSTED_PROXIES", web.server._parse_trusted_proxies(""))
    assert client_ip(web.server, "127.0.0.1", "9.9.9.9") == "127.0.0.1"


def test_h2_a_peer_outside_the_trusted_list_cannot_set_its_ip(web, monkeypatch):
    monkeypatch.setattr(web.server, "TRUSTED_PROXIES", web.server._parse_trusted_proxies("127.0.0.1"))
    assert client_ip(web.server, "203.0.113.7", "9.9.9.9") == "203.0.113.7"


def test_h2_the_trusted_proxy_header_is_used(web, monkeypatch):
    monkeypatch.setattr(web.server, "TRUSTED_PROXIES",
                        web.server._parse_trusted_proxies("127.0.0.1, ::1, 10.0.0.0/8"))
    assert client_ip(web.server, "127.0.0.1", "198.51.100.4") == "198.51.100.4"
    assert client_ip(web.server, "10.1.2.3", "198.51.100.5") == "198.51.100.5"
    assert client_ip(web.server, "127.0.0.1") == "127.0.0.1"


@pytest.mark.parametrize("bad", ["evil", "1.2.3.4, 5.6.7.8", "", " ", "999.1.1.1"])
def test_h2_a_header_that_is_not_one_ip_is_not_believed(web, monkeypatch, bad):
    monkeypatch.setattr(web.server, "TRUSTED_PROXIES", web.server._parse_trusted_proxies("127.0.0.1"))
    assert client_ip(web.server, "127.0.0.1", bad) == "127.0.0.1"


def test_h2_bad_entries_in_the_setting_are_skipped():
    import webapp.server as server
    nets = server._parse_trusted_proxies("127.0.0.1, nonsense, ,::1")
    assert len(nets) == 2


def _site_blocks(text):
    blocks, depth, cur, name = {}, 0, [], None
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if not s:
            continue
        if depth == 0 and s.endswith("{"):
            name, cur = s[:-1].strip(), []
        elif depth == 1 and s == "}":
            blocks[name] = "\n".join(cur)
        else:
            cur.append(s)
        depth += s.count("{") - s.count("}")
    return blocks


def test_h2_caddy_overwrites_the_header_with_the_ip_it_computed():
    text = (ROOT / "deploy" / "vps" / "Caddyfile.example").read_text(encoding="utf-8")
    blocks = _site_blocks(text)
    sites = {k: v for k, v in blocks.items() if "{$DOMAIN}" in k}
    assert len(sites) >= 2, list(blocks)
    for name, body in sites.items():
        assert "reverse_proxy" in body, name
        assert "header_up CF-Connecting-IP {client_ip}" in body, name
        assert "request_body" in body and "max_size" in body, name
        assert "Strict-Transport-Security" in body, name
    glob = blocks.get("", "")
    assert "trusted_proxies static" in glob and "client_ip_headers CF-Connecting-IP" in glob, glob
    assert "read_body" in glob and "read_header" in glob, glob


def test_h2_env_example_names_the_trusted_proxy_setting():
    text = (ROOT / "deploy" / "vps" / "env.example").read_text(encoding="utf-8")
    assert "\nWEBAPP_TRUSTED_PROXIES=127.0.0.1" in text


# ---- M1 ------------------------------------------------------------------------------------------------------------
def get(web, path):
    c = http.client.HTTPConnection("127.0.0.1", web.port, timeout=10)
    try:
        c.request("GET", path)
        r = c.getresponse()
        r.read()
        return r.status, {k.lower(): v for k, v in r.getheaders()}
    finally:
        c.close()


SAFE_REFERRER = {"no-referrer", "same-origin", "strict-origin"}   # none of these sends /s/<token> to another site


@pytest.mark.parametrize("path", ["/api/health", "/s/doesnotexist", "/v2/", "/nope"])
def test_m1_every_answer_has_nosniff_and_a_referrer_policy_that_keeps_the_path(web, path):
    _, h = get(web, path)
    assert h.get("x-content-type-options") == "nosniff", (path, h)
    assert h.get("referrer-policy") in SAFE_REFERRER, (path, h.get("referrer-policy"))


def test_m1_share_page_cannot_be_framed(web):
    _, h = get(web, "/s/doesnotexist")
    assert h.get("x-frame-options") == "DENY", h
    assert "frame-ancestors 'none'" in h.get("content-security-policy", ""), h


def test_m1_mini_app_is_not_forbidden_from_telegram_web_frames(web):
    """web.telegram.org shows mini apps in an iframe: /v2 must not get DENY (design choice, CLAUDE.md A7 context)."""
    _, h = get(web, "/v2/")
    assert h.get("x-frame-options") is None
    assert "frame-ancestors 'none'" not in h.get("content-security-policy", "")
