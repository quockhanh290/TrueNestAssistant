"""ACCEPTANCE ZALOQR (docs/design/zaloqr-2026-11-23.md, Q1-Q4) — viết trước, Codex không sửa.

Khanh 23/11 chọn cách B: quét QR ghép cầu Zalo trên trang Quản trị. Chỉ admin (kiểm initData + ADMIN ở
máy chủ), QR chỉ sống trong bộ nhớ cầu, webapp chuyển tiếp không ghi đĩa/log, hết hạn hoặc đã quét thì ẩn.
"""
import json
import logging
import re
import shutil
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from core import config

ROOT = Path(__file__).resolve().parents[1]
ZB = ROOT / "zalo_bridge"
V3 = ROOT / "webapp" / "static" / "v3"
ADMIN = 7_231_900
OTHER = 7_231_901
TOKEN = "123456:TEST-token"
VECTOR = "521a3c2393bd8f62e0547b2b0502000bb970efebd5f7e1a610bf54c99d41198b"
QR_B64 = "iVBORw0KGgoQR-SECRET-PAYLOAD-0002"


class _FakeBridge:
    """Stands in for the Node bridge's 127.0.0.1 server (Q1)."""

    def __init__(self, reply=None, code=200):
        self.seen = []
        self.reply = reply or {"status": "pairing", "qr_png_b64": QR_B64, "expires_in_s": 42}
        self.code = code
        outer = self

        class H(BaseHTTPRequestHandler):
            def _do(self):
                outer.seen.append((self.command, self.path, self.headers.get("X-Bridge-Key")))
                body = json.dumps(outer.reply).encode()
                self.send_response(outer.code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = _do

            def log_message(self, *a):
                pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def env(monkeypatch):
    from webapp import server
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setattr(server, "BOT_TOKEN", TOKEN)
    bridge = _FakeBridge()
    monkeypatch.setenv("ZALO_BRIDGE_PORT", str(bridge.port))
    yield bridge
    bridge.close()


def _call(method, path, uid=ADMIN, signed=True):
    from webapp import server
    for route in server.ROUTES:
        params = route.match(method, path)
        if params is not None:
            auth = {"id": uid} if signed else None
            data, code = route.fn(server.Req(uid, params, {}, {}, auth_user=auth))[:2]
            return code, data
    raise AssertionError(f"no route {method} {path}")


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


# ------------------------------------------------------------------ Q3 khoá chung
def test_q3_bridge_key_matches_the_node_vector():
    from webapp import zalo_qr
    assert zalo_qr.bridge_key(TOKEN) == VECTOR


# ------------------------------------------------------------------ Q3 quyền ở máy chủ
@pytest.mark.parametrize("method,path", [("GET", "/api/admin/zalo/qr"), ("POST", "/api/admin/zalo/pair")])
def test_q3_only_a_signed_admin_reaches_the_bridge(env, method, path):
    code, _ = _call(method, path, uid=OTHER)
    assert code == 403
    code, _ = _call(method, path, uid=ADMIN, signed=False)
    assert code == 401
    assert env.seen == [], "the bridge must not be called for a non-admin or unsigned request"


def test_q3_admin_get_relays_the_qr_with_the_shared_key(env):
    code, data = _call("GET", "/api/admin/zalo/qr")
    assert code == 200
    assert data["status"] == "pairing" and data["qr_png_b64"] == QR_B64 and data["expires_in_s"] == 42
    assert env.seen == [("GET", "/zalo/qr", VECTOR)]


def test_q3_admin_post_starts_pairing_on_the_bridge(env):
    env.reply = {"status": "pairing"}
    code, data = _call("POST", "/api/admin/zalo/pair")
    assert code == 200 and data["status"] == "pairing"
    assert env.seen == [("POST", "/zalo/pair", VECTOR)]


def test_q3_bridge_down_or_refusing_reads_offline(env, monkeypatch):
    monkeypatch.setenv("ZALO_BRIDGE_PORT", str(_free_port()))
    t = time.monotonic()
    code, data = _call("GET", "/api/admin/zalo/qr")
    assert code == 200 and data.get("status") == "offline" and not data.get("qr_png_b64")
    assert time.monotonic() - t < 5
    monkeypatch.setenv("ZALO_BRIDGE_PORT", str(env.port))
    env.code = 403
    code, data = _call("GET", "/api/admin/zalo/qr")
    assert code == 200 and data.get("status") == "offline"


def test_q3_qr_never_reaches_logs_or_disk(env, caplog, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    caplog.set_level(logging.DEBUG)
    _call("GET", "/api/admin/zalo/qr")
    env.code = 500
    _call("GET", "/api/admin/zalo/qr")
    assert QR_B64 not in caplog.text and "QR-SECRET" not in caplog.text
    assert list(tmp_path.iterdir()) == []
    src = (ROOT / "webapp" / "zalo_qr.py").read_text(encoding="utf-8")
    assert not re.search(r"\bopen\(|write_text|write_bytes|\.write\(", src), "zalo_qr.py must not write files"


# ------------------------------------------------------------------ Q4 màn /admin/zalo
def test_q4_admin_page_has_the_zalo_screen_without_storing_the_qr():
    src = (V3 / "pages-admin3.js").read_text(encoding="utf-8")
    assert "Cầu Zalo" in src
    i_zalo = src.find("App.route('/admin/zalo'")
    i_group = src.find("App.route('/admin/:group'")
    assert i_zalo != -1, "route /admin/zalo missing"
    assert i_group == -1 or i_zalo < i_group, "/admin/zalo must be registered before /admin/:group"
    api = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    assert "/api/admin/zalo/qr" in api and "/api/admin/zalo/pair" in api, "calls belong in the single API layer"
    assert "API.adminZaloQr(" in src and "API.adminZaloPair(" in src
    assert "fetch(" not in src
    assert "data:image/png;base64," in src
    assert "Tạo mã QR" in src
    assert not re.search(r"(localStorage|sessionStorage|CloudStorage)[^\n]*(qr|zalo)", src, re.I)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), "no hex colours outside tokens.css"


# ------------------------------------------------------------------ Q1/Q2 phía Node
def _node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return subprocess.run([node, str(ZB / script)], cwd=str(ROOT), capture_output=True,
                          text=True, encoding="utf-8", timeout=120)


def test_q1_q2_node_acceptance_tests_pass():
    r = _node("test_qr.js")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]


def test_z5_pairing_rules_still_hold():
    r = _node("test_vps.js")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]
