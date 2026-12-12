"""ACCEPTANCE WAVPS (docs/design/wavps-2026-11-23.md, W1-W4) — viết trước, Codex không sửa.

Khanh 23/11: "Giao codex làm luôn whatsapp đi". Cầu WhatsApp (Cloud API) lên VPS bản thử như cầu Zalo:
chữ ký webhook, đóng khi thiếu cấu hình, báo token Meta hỏng, unit/registry/Caddy/env. Không gọi mạng thật.
"""
import hashlib
import hmac
import importlib
import io
import json
import logging
import re
import socket
import sys
import threading
import time
import urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VPS = ROOT / "deploy" / "vps"
SECRET = "app-SECRET-7231"
TOKEN = "EAAG-tok-SECRET-123"


@pytest.fixture
def bridge(monkeypatch, tmp_path):
    from core import config
    db_path = str(tmp_path / "wavps.sqlite")
    monkeypatch.setattr(config, "DB_PATH", db_path)
    monkeypatch.setenv("BOT_DB_PATH", db_path)
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        mod = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    monkeypatch.setattr(mod, "APP_SECRET", SECRET, raising=False)
    monkeypatch.setattr(mod, "ACCESS_TOKEN", TOKEN)
    monkeypatch.setattr(mod, "PHONE_NUMBER_ID", "100200300")
    monkeypatch.setattr(mod, "VERIFY_TOKEN", "verify-me")
    return mod


@pytest.fixture
def server(bridge, monkeypatch):
    seen = []
    monkeypatch.setattr(bridge, "_extract", lambda ev: (seen.append(ev), ([], []))[1])
    srv = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1], seen
    srv.shutdown()
    srv.server_close()


def _sig(body: bytes, secret=SECRET):
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _raw(port, head: str, body: bytes = b"", timeout=5):
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.sendall(head.encode() + b"\r\n" + body)
        data = b""
        while b"\r\n" not in data:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
    return int(data.split(b" ", 2)[1])


def _settle(seen, want, timeout=2.0):
    """The bridge answers before it handles the event, so wait for the handler (or for it not to run)."""
    end = time.monotonic() + timeout
    while len(seen) < want and time.monotonic() < end:
        time.sleep(0.02)
    if want == 0:
        time.sleep(0.3)
    return seen


def _post(port, body: bytes, sig=None):
    head = (f"POST /wa-webhook HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(body)}\r\nConnection: close\r\n")
    if sig is not None:
        head += f"X-Hub-Signature-256: {sig}\r\n"
    return _raw(port, head, body)


EVENT = json.dumps({"object": "whatsapp_business_account",
                    "entry": [{"changes": [{"value": {"messages": [{"from": "84905000111", "id": "wamid.1",
                                                                     "type": "text", "text": {"body": "Căn  hộ"}}]}}]}]},
                   ensure_ascii=False, indent=1).encode("utf-8")


# ------------------------------------------------------------------ W1 chữ ký + trần thân
def test_w1_signed_webhook_is_processed_on_the_exact_raw_bytes(server):
    port, seen = server
    assert _post(port, EVENT, _sig(EVENT)) == 200
    assert len(_settle(seen, 1)) == 1 and seen[0]["entry"][0]["changes"][0]["value"]["messages"][0]["id"] == "wamid.1"


@pytest.mark.parametrize("sig", [None, "", "sha256=", "sha256=" + "0" * 64, "sha1=abc",
                                 "__other_secret__", "__reserialized__"])
def test_w1_missing_or_wrong_signature_is_refused_and_not_processed(server, sig):
    port, seen = server
    if sig == "__other_secret__":
        sig = _sig(EVENT, "other-secret")
    elif sig == "__reserialized__":                      # signature of a re-dumped body, not of the bytes sent
        sig = _sig(json.dumps(json.loads(EVENT)).encode())
    assert _post(port, EVENT, sig) == 403
    assert _settle(seen, 0) == []


def test_w1_oversized_body_is_refused_without_reading_it(server):
    port, seen = server
    head = ("POST /wa-webhook HTTP/1.1\r\nHost: x\r\nContent-Length: 2000000\r\n"
            f"X-Hub-Signature-256: {_sig(b'x')}\r\nConnection: close\r\n")
    assert _raw(port, head, b"x") == 413
    assert _settle(seen, 0) == []


def test_w1_get_verification_still_works(server):
    port, _ = server
    ok = "GET /wa-webhook?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=42 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n"
    bad = ok.replace("verify-me", "nope")
    assert _raw(port, ok) == 200
    assert _raw(port, bad) == 403


def test_w1_uses_constant_time_compare():
    src = (ROOT / "whatsapp_bridge" / "bridge.py").read_text(encoding="utf-8")
    assert "compare_digest" in src and "X-Hub-Signature-256" in src and "WA_APP_SECRET" in src


# ------------------------------------------------------------------ W2 đóng khi thiếu cấu hình
def test_w2_check_config_names_every_missing_key_in_order(bridge, monkeypatch):
    assert bridge.check_config() == []
    monkeypatch.setattr(bridge, "APP_SECRET", "")
    monkeypatch.setattr(bridge, "PHONE_NUMBER_ID", "")
    assert bridge.check_config() == ["WA_PHONE_NUMBER_ID", "WA_APP_SECRET"]


def test_w2_main_exits_1_before_touching_db_or_port_and_never_logs_values(bridge, monkeypatch, caplog):
    monkeypatch.setattr(bridge, "APP_SECRET", "")
    touched = []
    monkeypatch.setattr(bridge.wam, "init_whatsapp_tables", lambda: touched.append("db"))
    monkeypatch.setattr(bridge, "ThreadingHTTPServer", lambda *a, **k: touched.append("port"))
    monkeypatch.setattr(bridge.st, "load_all_snapshots", lambda: touched.append("snapshots") or [])
    monkeypatch.setattr(bridge, "_tick_loop", lambda: None)
    caplog.set_level(logging.DEBUG)
    with pytest.raises(SystemExit) as e:
        bridge.main()
    assert e.value.code == 1
    assert touched == []
    assert "WA_APP_SECRET" in caplog.text
    assert TOKEN not in caplog.text and "verify-me" not in caplog.text


def test_w2_bot_token_falls_back_to_env_when_token_txt_is_absent(bridge, monkeypatch, tmp_path):
    monkeypatch.setattr(bridge, "ROOT", str(tmp_path))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:env-token")
    assert bridge._read_bot_token() == "123:env-token"
    (tmp_path / "token.txt").write_text("456:file-token\n", encoding="utf-8")
    assert bridge._read_bot_token() == "456:file-token"


# ------------------------------------------------------------------ W3 báo token Meta hỏng
def _http_error(code, body):
    return urllib.error.HTTPError("https://graph.facebook.com/x", code, "err", {}, io.BytesIO(body))


@pytest.fixture
def alerts(bridge, monkeypatch):
    from tgkit import admin_notify
    sent = []
    monkeypatch.setattr(admin_notify, "send_ops_sync", lambda text, buttons: sent.append(text) or True)
    clock = [1000.0]
    monkeypatch.setattr(bridge, "_now", lambda: clock[0], raising=False)
    return sent, clock


def test_w3_expired_token_alerts_ops_once_per_hour_without_the_token(bridge, alerts, monkeypatch):
    sent, clock = alerts

    def boom(*a, **k):
        raise _http_error(401, b'{"error":{"code":190,"message":"Session has expired"}}')

    monkeypatch.setattr(bridge.urllib.request, "urlopen", boom)
    assert bridge.wa_send_text("84905000111", "hi") is False
    assert bridge.wa_send_text("84905000111", "hi") is False
    assert len(sent) == 1
    assert "WhatsApp" in sent[0] and "WA_ACCESS_TOKEN" in sent[0] and TOKEN not in sent[0]
    clock[0] += 3601
    bridge.wa_send_text("84905000111", "hi")
    assert len(sent) == 2


def test_w3_code_190_on_another_status_and_media_download_also_alert(bridge, alerts, monkeypatch):
    sent, clock = alerts
    monkeypatch.setattr(bridge.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(_http_error(400, b'{"error":{"code":190}}')))
    assert bridge.download_media("m1") is None
    assert len(sent) == 1


def test_w3_other_errors_do_not_alert(bridge, alerts, monkeypatch):
    sent, _ = alerts
    monkeypatch.setattr(bridge.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(_http_error(500, b'{"error":{"code":2}}')))
    assert bridge.wa_send_text("84905000111", "hi") is False
    monkeypatch.setattr(bridge.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("network down")))
    assert bridge.wa_send_text("84905000111", "hi") is False
    assert sent == []


# ------------------------------------------------------------------ W4 triển khai VPS
def _directives(text):
    return {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")}


def test_w4_unit_matches_the_zalo_hardening_and_runs_the_bridge_locally():
    unit = (VPS / "truenest-wa@.service").read_text(encoding="utf-8")
    zalo = (VPS / "truenest-zalo@.service").read_text(encoding="utf-8")
    d = _directives(unit)
    assert "ExecStart=/opt/truenest/venv/bin/python /opt/truenest/app/current/%i/whatsapp_bridge/bridge.py" in d
    assert "EnvironmentFile=/etc/truenest/%i.env" in d and "ConditionPathExists=/etc/truenest/%i.env" in d
    env_line = " ".join(x for x in d if x.startswith("Environment="))
    assert "BRIDGE_HOST=127.0.0.1" in env_line and "BRIDGE_PORT=18090" in env_line
    hardening = {x for x in _directives(zalo)
                 if re.match(r"(Protect|Private|NoNewPrivileges|Restrict|ReadWritePaths|User=|Group=|Slice=|Restart=)", x)}
    assert hardening, "zalo unit hardening not found"
    missing = sorted(hardening - d)
    assert missing == [], missing


def test_w4_registry_env_example_and_caddy():
    reg = (VPS / "registry.toml").read_text(encoding="utf-8")
    assert re.search(r'kind = "connector"\s*\nunit = "truenest-wa@staging\.service"\s*\nenv = "staging"', reg)
    env = (VPS / "env.example").read_text(encoding="utf-8").splitlines()
    for key in ("WA_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID", "WA_VERIFY_TOKEN", "WA_APP_SECRET"):
        assert f"{key}=" in env, f"{key}= (empty) missing from env.example"
    assert "BRIDGE_PORT=18090" in env
    assert "WA_TUNNEL_TARGET=http://127.0.0.1:18090" in env
    caddy = (VPS / "Caddyfile.example").read_text(encoding="utf-8")
    staging = caddy[caddy.index("staging.{$DOMAIN}"):]
    staging = staging[:staging.index("\n}") + 2]
    assert "/wa-webhook*" in staging and "127.0.0.1:18090" in staging
    assert staging.index("127.0.0.1:18090") < staging.index("127.0.0.1:18081"), "webhook route must come first"
    prod = caddy[caddy.index("prod.{$DOMAIN}"):caddy.index("staging.{$DOMAIN}")]
    assert "18090" not in prod


def test_w4_readme_tells_how_to_wire_meta_and_roll_back():
    text = (VPS / "README.md").read_text(encoding="utf-8")
    i = text.find("## Cầu WhatsApp (truenest-wa@)")
    assert i != -1
    end = text.find("\n## ", i + 1)              # READYFIX 12/12: cả mục tới tiêu đề kế, không cắt cứng 4000 ký tự
    sec = text[i:end if end != -1 else len(text)]
    for needle in ("WA_APP_SECRET", "/wa-webhook", "systemctl enable --now truenest-wa@staging",
                   "systemctl disable --now truenest-wa@staging", "system user"):
        assert needle in sec, needle
