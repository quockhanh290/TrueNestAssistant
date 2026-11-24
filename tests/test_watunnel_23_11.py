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


# T2 notify tests superseded by BRIDGEMON M4 (Khanh chose A 24/11): see tests/test_bridgemon_24_11.py.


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
    with pytest.raises(SystemExit) as e:
        tn.main()
    assert e.value.code == 3
    argv = calls[0]
    assert argv[1:] == ["tunnel", "--url", "http://127.0.0.1:18090", "--no-autoupdate"]
    assert (tmp_path / "s").read_text(encoding="utf-8").strip() == URL1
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
