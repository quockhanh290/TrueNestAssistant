"""ACCEPTANCE WATUNNEL (docs/design/watunnel-2026-11-23.md, T1-T3) — viết trước, Codex không sửa.

Khanh 23/11 chọn A: đường hầm nhanh cố định cho webhook WhatsApp bản thử; địa chỉ đổi thì bot ops báo admin.
Không gọi mạng, không chạy cloudflared thật.
"""
import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VPS = ROOT / "deploy" / "vps"
URL1 = "https://gentle-river-1234.trycloudflare.com"
URL2 = "https://other-hill-98.trycloudflare.com"
BANNER = f"2026-11-23T10:00:00Z INF |  {URL1}                                    |"


@pytest.fixture
def tn():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("tunnel_notify")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


class _Notify:
    def __init__(self, ok=True, boom=False):
        self.texts, self.ok, self.boom = [], ok, boom

    def __call__(self, text):
        self.texts.append(text)
        if self.boom:
            raise RuntimeError("ops down")
        return self.ok


# ------------------------------------------------------------------ T2 đọc địa chỉ
@pytest.mark.parametrize("line,want", [
    (BANNER, URL1),
    ("INF Requesting new quick Tunnel on trycloudflare.com...", None),
    ("https://api.trycloudflare.com/tunnel", None),          # host API, không phải địa chỉ đường hầm
    ("", None),
    (f"x {URL1} y {URL2}", URL1),
])
def test_t2_extract_url(tn, line, want):
    assert tn.extract_url(line) == want


def test_t2_new_address_notifies_once_and_is_remembered(tn, tmp_path):
    state = tmp_path / "wa" / "tunnel_url"
    n = _Notify()
    assert tn.handle_line(BANNER, str(state), n) == URL1
    assert state.read_text(encoding="utf-8").strip() == URL1
    assert len(n.texts) == 1
    t = n.texts[0]
    assert URL1 + "/wa-webhook" in t and "Meta" in t and "Callback URL" in t
    assert tn.handle_line(BANNER, str(state), n) is None
    assert tn.handle_line("INF Registered tunnel connection", str(state), n) is None
    assert len(n.texts) == 1, "same address must not be announced twice"
    assert tn.handle_line(f"INF | {URL2} |", str(state), n) == URL2
    assert len(n.texts) == 2 and URL2 in n.texts[1]
    assert state.read_text(encoding="utf-8").strip() == URL2


@pytest.mark.parametrize("ok,boom", [(False, False), (True, True)])
def test_t2_failed_notice_is_retried_next_time(tn, tmp_path, ok, boom):
    state = tmp_path / "tunnel_url"
    n = _Notify(ok=ok, boom=boom)
    tn.handle_line(BANNER, str(state), n)               # must not raise
    assert not state.exists() or state.read_text(encoding="utf-8").strip() != URL1
    n.ok, n.boom = True, False
    assert tn.handle_line(BANNER, str(state), n) == URL1
    assert len(n.texts) == 2


def test_t2_default_notify_goes_through_ops_bot_at_call_time(tn, tmp_path, monkeypatch):
    from tgkit import admin_notify
    sent = []
    monkeypatch.setattr(admin_notify, "send_ops_sync", lambda text, buttons: sent.append((text, buttons)) or True)
    src = (ROOT / "whatsapp_bridge" / "tunnel_notify.py").read_text(encoding="utf-8")
    assert not re.search(r"from\s+tgkit\.admin_notify\s+import\s+send_ops_sync", src)
    assert tn.handle_line(BANNER, str(tmp_path / "s"), tn.notify_ops) == URL1
    assert sent and sent[0][1] == [] and URL1 in sent[0][0]


def test_t2_main_runs_cloudflared_on_the_bridge_port_and_exits_with_its_code(tn, tmp_path, monkeypatch, capsys):
    calls = []

    class FakeProc:
        def __init__(self, argv, **kw):
            calls.append(argv)
            self.stdout = iter([BANNER + "\n", "INF Registered tunnel connection\n"])
            self.returncode = None

        def wait(self):
            self.returncode = 3
            return 3

    monkeypatch.setattr(tn.subprocess, "Popen", FakeProc)
    monkeypatch.setenv("WA_TUNNEL_STATE", str(tmp_path / "s"))
    monkeypatch.setenv("WA_TUNNEL_TARGET", "http://127.0.0.1:18090")
    n = _Notify()
    monkeypatch.setattr(tn, "notify_ops", n)
    with pytest.raises(SystemExit) as e:
        tn.main()
    assert e.value.code == 3
    argv = calls[0]
    assert argv[1:] == ["tunnel", "--url", "http://127.0.0.1:18090", "--no-autoupdate"]
    assert len(n.texts) == 1
    assert "Registered tunnel connection" in capsys.readouterr().out


# ------------------------------------------------------------------ T1 unit
def _directives(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "[")) and "=" in line:
            k, v = line.split("=", 1)
            out.setdefault(k, []).append(v)
    return out


def test_t1_unit_is_permanent_and_restarts():
    d = _directives(VPS / "truenest-tunnel-wa@.service")
    assert d["ExecStart"] == ["/opt/truenest/venv/bin/python /opt/truenest/app/current/%i/whatsapp_bridge/tunnel_notify.py"]
    assert d["Restart"] == ["on-failure"]
    assert d["User"] == ["truenest"] and d["Group"] == ["truenest"]
    assert d["Slice"] == ["truenest-%i.slice"]
    assert "/etc/truenest/%i.env" in d["EnvironmentFile"][0]
    env = " ".join(d.get("Environment", []))
    assert "WA_TUNNEL_TARGET=http://127.0.0.1:18090" in env
    assert "WA_TUNNEL_STATE=/var/lib/truenest/%i/bridge/wa/tunnel_url" in env
    assert "ReadWritePaths" in d and "/var/lib/truenest/%i" in d["ReadWritePaths"][0]
    assert any("truenest-wa@%i.service" in v for v in d.get("After", []))


# ------------------------------------------------------------------ T3 README
def test_t3_readme_explains_the_tunnel():
    r = (VPS / "README.md").read_text(encoding="utf-8")
    for s in ("truenest-tunnel-wa@staging", "systemctl enable --now truenest-tunnel-wa@staging",
              "systemctl disable --now truenest-tunnel-wa@staging", "/var/lib/truenest/staging/bridge/wa/tunnel_url"):
        assert s in r, s
