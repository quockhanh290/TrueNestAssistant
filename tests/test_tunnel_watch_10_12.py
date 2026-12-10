"""TUNNELWATCH 10/12: canh duong ham Cloudflare co ten (tgkit/tunnel_watch.py). Dong ho/HTTP/systemctl deu gia."""
from pathlib import Path

import pytest

from tgkit import admin_notify, tunnel_watch

BASE = "https://staging.truenest.vn"
UNIT = "truenest-tunnel-named-staging.service"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    sent = []
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append(text) or True)
    w = {"sent": sent, "ready": "", "public": "", "restarts": [], "restart_error": ""}

    def run():
        return tunnel_watch.check(
            "staging", BASE, 20251, UNIT,
            ready=lambda port: w["ready"],
            public=lambda url: w["public"],
            restart=lambda unit: w["restarts"].append(unit) or w["restart_error"])

    w["run"] = run
    return w


def test_healthy_is_silent(world):
    assert world["run"]() == "ok"
    assert world["sent"] == [] and world["restarts"] == []


def test_ready_zero_connections_two_runs_restart_and_one_message(world):
    world["ready"] = "cloudflared có 0 kết nối tới Cloudflare"
    assert world["run"]() == "fail" and world["sent"] == [] and world["restarts"] == []
    assert world["run"]() == "down"
    assert world["restarts"] == [UNIT]
    assert len(world["sent"]) == 1 and "0 kết nối" in world["sent"][0] and "chờ Khanh duyệt" not in world["sent"][0]


def test_public_url_failure_alone_counts(world):
    world["public"] = "mở từ ngoài trả mã HTTP 530"
    world["run"]()
    world["run"]()
    assert world["restarts"] == [UNIT] and len(world["sent"]) == 1 and "530" in world["sent"][0]


def test_single_failure_then_ok_is_silent_and_resets_counter(world):
    world["ready"] = "x"
    world["run"]()
    world["ready"] = ""
    assert world["run"]() == "ok"
    world["ready"] = "x"
    assert world["run"]() == "fail"            # counter restarted from 1, not 2
    assert world["sent"] == [] and world["restarts"] == []


def test_long_outage_one_message_and_restarts_only_every_fifth(world):
    world["ready"] = "x"
    for _ in range(12):
        world["run"]()
    assert len(world["sent"]) == 1
    assert len(world["restarts"]) == 3         # runs 2, 7, 12


def test_recovery_sends_exactly_one_reconnected_message_then_silence(world):
    world["ready"] = "x"
    world["run"]()
    world["run"]()
    world["ready"] = ""
    world["run"]()
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 2 and "đã nối lại" in world["sent"][1]


def test_new_incident_after_recovery_sends_again(world):
    world["ready"] = "x"
    world["run"]()
    world["run"]()
    world["ready"] = ""
    world["run"]()
    world["ready"] = "x"
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 3


def test_restart_failure_is_reported_in_the_single_message(world):
    world["ready"] = "x"
    world["restart_error"] = "sudo: a password is required"
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 1 and "password" in world["sent"][0]


def test_no_https_url_still_checks_ready_only(world):
    seen = []
    tunnel_watch.check("staging", "", 20251, UNIT, ready=lambda p: "x",
                       public=lambda u: seen.append(u) or "", restart=lambda u: "")
    assert seen == []


class _Resp:
    def __init__(self, body):
        self.body = body

    def read(self, n=-1):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.mark.parametrize("body,ok", [(b'{"status":200,"readyConnections":4}', True),
                                     (b'{"status":503,"readyConnections":0}', False),
                                     (b"not json", False)])
def test_probe_ready_parses_cloudflared_json(monkeypatch, body, ok):
    monkeypatch.setattr(tunnel_watch.urllib.request, "urlopen", lambda url, timeout=0: _Resp(body))
    assert (tunnel_watch.probe_ready(20251) == "") is ok


def test_probe_ready_unreachable(monkeypatch):
    def boom(url, timeout=0):
        raise OSError("refused")

    monkeypatch.setattr(tunnel_watch.urllib.request, "urlopen", boom)
    assert "không trả lời" in tunnel_watch.probe_ready(20251)


@pytest.mark.parametrize("raised,word", [(200, ""), (530, "530"), (TimeoutError("t"), "hết giờ"),
                                         (OSError("d"), "không kết nối")])
def test_probe_public(monkeypatch, raised, word):
    def fake(url, timeout=5):
        if isinstance(raised, BaseException):
            raise raised
        return raised

    monkeypatch.setattr(admin_notify, "_http_status", fake)
    out = tunnel_watch.probe_public(BASE + "/api/health", 1)
    assert (out == "") if not word else (word in out)


def test_restart_unit_uses_exact_sudo_command(monkeypatch):
    calls = []

    class P:
        returncode = 1
        stderr = "denied"
        stdout = ""

    monkeypatch.setattr(tunnel_watch.subprocess, "run", lambda argv, **kw: calls.append(argv) or P())
    assert tunnel_watch.restart_unit(UNIT) == "denied"
    assert calls == [["sudo", "-n", "/usr/bin/systemctl", "restart", UNIT]]


@pytest.mark.parametrize("env,port", [("staging", 20251), ("prod", 20252)])
def test_units_match_watch_defaults(env, port):
    text = (ROOT / f"deploy/vps/truenest-tunnel-named-{env}.service").read_text(encoding="utf-8")
    assert f"--metrics 127.0.0.1:{port}" in text and "--loglevel info" in text
    assert "TimeoutStopSec=10" in text and "StandardError=journal" in text
    assert tunnel_watch.TUNNELS[env] == (port, f"truenest-tunnel-named-{env}.service")


def test_watch_unit_and_install_script_wiring():
    svc = (ROOT / "deploy/vps/truenest-tunnel-watch@.service").read_text(encoding="utf-8")
    assert "tgkit.tunnel_watch --env %i" in svc
    assert "OnUnitActiveSec=2min" in (ROOT / "deploy/vps/truenest-tunnel-watch@.timer").read_text(encoding="utf-8")
    inst = (ROOT / "deploy/vps/install.sh").read_text(encoding="utf-8")
    assert "systemctl restart truenest-tunnel-named-%s.service" in inst
    assert "truenest-tunnel-watch@$e.timer" in inst
