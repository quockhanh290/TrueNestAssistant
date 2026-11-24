"""ACCEPTANCE BRIDGEMON lượt 1 (docs/design/bridgemon-2026-11-24.md, M1-M4) — viết trước, Codex không sửa.

Khanh 24/11 chọn A: cầu chỉ ghi trạng thái; mọi tin báo đi qua OPSACT.
Không gọi mạng, không chạy cloudflared hay cầu thật.
"""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
URL1 = "https://gentle-river-1234.trycloudflare.com"
URL2 = "https://other-hill-98.trycloudflare.com"
BANNER = f"2026-11-23T10:00:00Z INF |  {URL1}                                    |"


def _node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(ROOT / "zalo_bridge" / script)], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]


def test_m1_m3_status_node_acceptance():
    _node("test_status.js")


def test_m2_session_node_acceptance():
    _node("test_session.js")


# ------------------------------------------------------------------ M4 tunnel_notify.py
@pytest.fixture
def tn():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        mod = importlib.import_module("tunnel_notify")
        return importlib.reload(mod)
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


def test_m4_new_address_is_written_once_without_any_message(tn, tmp_path, monkeypatch):
    from tgkit import admin_notify
    sent = []
    monkeypatch.setattr(admin_notify, "send_ops_sync", lambda *a, **k: sent.append(a) or True)
    state = tmp_path / "wa" / "tunnel_url"
    assert tn.handle_line(BANNER, str(state)) == URL1
    assert state.read_text(encoding="utf-8").strip() == URL1
    assert tn.handle_line(BANNER, str(state)) is None
    assert tn.handle_line("INF Registered tunnel connection", str(state)) is None
    assert tn.handle_line(f"INF | {URL2} |", str(state)) == URL2
    assert state.read_text(encoding="utf-8").strip() == URL2
    assert sent == [], "the tunnel never messages the ops bot (OPSACT does)"


def test_m4_no_ops_path_left_in_source(tn):
    src = (ROOT / "whatsapp_bridge" / "tunnel_notify.py").read_text(encoding="utf-8")
    assert "admin_notify" not in src and "send_ops_sync" not in src
    assert not hasattr(tn, "notify_ops")


def test_m4_state_file_is_0600(tn, tmp_path):
    import os
    state = tmp_path / "tunnel_url"
    tn.handle_line(BANNER, str(state))
    if os.name != "nt":
        assert (state.stat().st_mode & 0o777) == 0o600


def test_m4_unwritable_state_does_not_raise_and_is_not_repeated(tn, tmp_path, capsys):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    state = blocker / "tunnel_url"            # parent is a file: every write fails with OSError
    assert tn.handle_line(BANNER, str(state)) == URL1
    assert capsys.readouterr().err.strip(), "a write failure prints one warning on stderr"
    assert tn.handle_line(BANNER, str(state)) is None, "same address remembered in memory"
