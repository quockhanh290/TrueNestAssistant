"""TUNNELWATCH: canh hai ban duong ham Cloudflare co ten (tgkit/tunnel_watch.py). Dong ho/HTTP/systemctl deu gia."""
from pathlib import Path

import pytest

from tgkit import admin_notify, tunnel_watch

BASE = "https://staging.truenest.vn"
UA = "truenest-tunnel-named-staging.service"
UB = "truenest-tunnel-named-staging-b.service"
REPLICAS = [("a", 20251, UA), ("b", 20253, UB)]
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    sent = []
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append(text) or True)
    w = {"sent": sent, "ready": {20251: "", 20253: ""}, "public": "", "restarts": [], "restart_error": "", "url": BASE}

    def run():
        return tunnel_watch.check(
            "staging", w["url"], REPLICAS,
            ready=lambda port: w["ready"][port],
            public=lambda url: w["public"],
            restart=lambda unit: w["restarts"].append(unit) or w["restart_error"])

    w["run"] = run
    return w


def test_healthy_is_silent(world):
    assert world["run"]() == "ok"
    assert world["sent"] == [] and world["restarts"] == []


def test_one_replica_dead_public_ok_restarts_only_that_one_and_light_notice_once(world):
    world["ready"][20253] = "cloudflared có 0 kết nối tới Cloudflare"
    assert world["run"]() == "fail" and world["sent"] == [] and world["restarts"] == []
    assert world["run"]() == "degraded"
    assert world["restarts"] == [UB]
    assert len(world["sent"]) == 1 and "bản b" in world["sent"][0] and "chờ Khanh duyệt" not in world["sent"][0]
    for _ in range(3):
        world["run"]()
    assert len(world["sent"]) == 1                      # same incident: no second message
    assert "sập" not in world["sent"][0] and "530" not in world["sent"][0]


def test_replica_recovery_sends_one_light_recovery(world):
    world["ready"][20251] = "x"
    world["run"]()
    world["run"]()
    world["ready"][20251] = ""
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 2 and "đã nối lại" in world["sent"][1] and "bản a" in world["sent"][1]


def test_single_replica_blip_is_silent(world):
    world["ready"][20251] = "x"
    world["run"]()
    world["ready"][20251] = ""
    assert world["run"]() == "ok"
    world["ready"][20251] = "x"
    assert world["run"]() == "fail"
    assert world["sent"] == [] and world["restarts"] == []


def test_public_failure_two_runs_is_the_only_down_message(world):
    world["public"] = "mở từ ngoài trả mã HTTP 530"
    assert world["run"]() == "fail" and world["sent"] == []
    assert world["run"]() == "down"
    assert len(world["sent"]) == 1 and "530" in world["sent"][0] and "chờ Khanh duyệt" not in world["sent"][0]
    world["run"]()
    assert len(world["sent"]) == 1
    world["public"] = ""
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 2 and "đã nối lại" in world["sent"][1]


def test_both_replicas_dead_and_public_down_restarts_both_one_down_message(world):
    world["ready"] = {20251: "x", 20253: "x"}
    world["public"] = "mở từ ngoài trả mã HTTP 530"
    world["run"]()
    world["run"]()
    assert sorted(world["restarts"]) == sorted([UA, UB])
    assert len(world["sent"]) == 1 and "Đã tự khởi động lại" in world["sent"][0]


def test_public_down_with_replicas_ready_bounces_one_replica_alternating(world):
    world["public"] = "x"
    for _ in range(12):
        world["run"]()
    assert world["restarts"] == [UA, UB, UA]            # runs 2, 7, 12
    assert len(world["sent"]) == 1


def test_no_public_url_all_replicas_bad_counts_as_down(world):
    world["url"] = ""
    world["ready"] = {20251: "x", 20253: "x"}
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 1 and "chờ Khanh duyệt" not in world["sent"][0]


def test_no_public_url_one_replica_bad_is_only_light(world):
    world["url"] = ""
    world["ready"][20253] = "x"
    world["run"]()
    assert world["run"]() == "degraded"
    assert len(world["sent"]) == 1 and "bản b" in world["sent"][0]


def test_long_replica_outage_restarts_every_fifth_run_no_extra_messages(world):
    world["ready"][20253] = "x"
    for _ in range(12):
        world["run"]()
    assert world["restarts"] == [UB, UB, UB]
    assert len(world["sent"]) == 1


def test_restart_failure_is_reported(world):
    world["ready"] = {20251: "x", 20253: "x"}
    world["public"] = "x"
    world["restart_error"] = "sudo: a password is required"
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 1 and "password" in world["sent"][0]


class _Resp:
    def __init__(self, body, status=200):
        self.body = body
        self.status = status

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
    def fake(url, timeout=5, agent=None):
        if isinstance(raised, BaseException):
            raise raised
        return raised

    monkeypatch.setattr(admin_notify, "_http_status", fake)
    out = tunnel_watch.probe_public(BASE + "/api/health", 1)
    assert (out == "") if not word else (word in out)


def test_probe_public_sends_own_user_agent_cloudflare_403_regression(monkeypatch):
    """10/12: Cloudflare answered 403 to the default Python-urllib agent; the probe must send its own."""
    import urllib.error
    seen = []

    def fake_urlopen(request, timeout=0):
        agent = request.get_header("User-agent")
        seen.append(agent)
        if agent is None or "Python-urllib" in agent:
            raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)
        return _Resp(b"ok", status=200)

    monkeypatch.setattr(admin_notify.urllib.request, "urlopen", fake_urlopen)
    assert tunnel_watch.probe_public(BASE + "/api/health", 1) == ""
    assert seen == [tunnel_watch.AGENT] and tunnel_watch.AGENT.startswith("TrueNest-tunnel-watch")
    assert admin_notify._http_status(BASE, 1) == 200 and seen[-1] == admin_notify.HTTP_AGENT


def test_4xx_means_probe_blocked_not_tunnel_down(world):
    world["public"] = tunnel_watch.BLOCKED + "mở từ ngoài trả mã HTTP 403"
    for _ in range(8):
        assert world["run"]() == "ok"
    assert world["restarts"] == []
    assert len(world["sent"]) == 1 and "bị chặn" in world["sent"][0] and "403" in world["sent"][0]
    world["public"] = ""
    world["run"]()
    world["public"] = tunnel_watch.BLOCKED + "mở từ ngoài trả mã HTTP 403"
    world["run"]()
    assert len(world["sent"]) == 2                      # a new blocked streak is a new notice


def test_blocked_probe_does_not_resolve_or_start_a_down_incident(world):
    world["public"] = "mở từ ngoài trả mã HTTP 530"
    world["run"]()
    world["run"]()
    assert len(world["sent"]) == 1                      # down
    world["public"] = tunnel_watch.BLOCKED + "mở từ ngoài trả mã HTTP 403"
    world["run"]()
    assert all("đã nối lại" not in m for m in world["sent"])


def test_restart_unit_uses_exact_sudo_command(monkeypatch):
    calls = []

    class P:
        returncode = 1
        stderr = "denied"
        stdout = ""

    monkeypatch.setattr(tunnel_watch.subprocess, "run", lambda argv, **kw: calls.append(argv) or P())
    assert tunnel_watch.restart_unit(UA) == "denied"
    assert calls == [["sudo", "-n", "/usr/bin/systemctl", "restart", UA]]


def _read(name):
    return (ROOT / "deploy/vps" / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("env,ports", [("staging", (20251, 20253)), ("prod", (20252, 20254))])
def test_unit_files_match_watch_table_and_use_separate_slices(env, ports):
    a, b = _read(f"truenest-tunnel-named-{env}.service"), _read(f"truenest-tunnel-named-{env}-b.service")
    for text, port, slc in ((a, ports[0], "a"), (b, ports[1], "b")):
        assert f"--metrics 127.0.0.1:{port}" in text and "--loglevel info" in text
        assert "TimeoutStopSec=10" in text and "StandardError=journal" in text and "MemoryMin=64M" in text
        assert f"Slice=truenest-tunnel-{slc}.slice" in text
    table = tunnel_watch.TUNNELS[env]
    assert [(p, u) for _l, p, u in table] == [(ports[0], f"truenest-tunnel-named-{env}.service"),
                                              (ports[1], f"truenest-tunnel-named-{env}-b.service")]
    assert a.split("ExecStart=")[1].split("\n")[0].split("--metrics")[1].split()[1:] == \
        b.split("ExecStart=")[1].split("\n")[0].split("--metrics")[1].split()[1:]      # same token file


def test_slice_budget_children_fit_parent():
    def val(name, key):
        line = [l for l in _read(name).splitlines() if l.startswith(key + "=")][0]
        return int(line.split("=")[1].rstrip("M"))
    parent_max = val("truenest.slice", "MemoryMax")
    children = (val("truenest-prod.slice", "MemoryMax") + val("truenest-staging.slice", "MemoryMax")
                + val("truenest-tunnel.slice", "MemoryMax") + 200)
    assert children <= parent_max
    assert val("truenest.slice", "MemoryHigh") < parent_max
    assert val("truenest-staging.slice", "MemoryHigh") == 1300 and val("truenest-staging.slice", "MemoryMax") == 1400
    assert (val("truenest-prod.slice", "MemoryHigh"), val("truenest-prod.slice", "MemoryMax")) == (1800, 2000)
    # MemoryMin of children must fit in what the parent protects
    assert val("truenest.slice", "MemoryMin") >= (val("truenest-prod.slice", "MemoryMin")
                                                  + val("truenest-staging.slice", "MemoryMin")
                                                  + val("truenest-tunnel.slice", "MemoryMin"))
    assert val("truenest-tunnel.slice", "MemoryMin") >= val("truenest-tunnel-a.slice", "MemoryMin") + val("truenest-tunnel-b.slice", "MemoryMin")
    assert val("truenest-tunnel-a.slice", "MemoryMin") >= 2 * 64
    assert 2 * 200 <= val("truenest-tunnel-a.slice", "MemoryMax")
    assert 2 * val("truenest-tunnel-a.slice", "MemoryMax") <= val("truenest-tunnel.slice", "MemoryMax")


def test_embed_has_own_caps():
    text = _read("truenest-embed@.service")
    assert "MemoryHigh=450M" in text and "MemoryMax=550M" in text


def test_ha_gate_script_only_touches_tunnel_units_and_restores_on_exit():
    text = _read("tunnel_ha_check.sh")
    assert "trap " in text and "kill -CONT" in text and "systemctl start" in text
    assert 'UA="truenest-tunnel-named-$ENV_NAME.service"' in text
    assert 'UB="truenest-tunnel-named-$ENV_NAME-b.service"' in text
    # EDGERETRY: three failure kinds, only the tunnel units + the tunnel-watch timer are ever touched
    for kind in ("kill -STOP", "kill -KILL", 'systemctl restart "$unit"'):
        assert kind in text
    assert 'unit="$UA"' in text and 'unit="$UB"' in text and "x-edge-retry" in text.lower()
    assert "/v3/" in text and "/api/health" in text and "sleep 1" in text and "--mode" in text and "--runs" in text
    touched = set(__import__("re").findall(r"systemctl (?:restart|start|stop) \"?\$\{?(\w+)", text))
    assert touched <= {"unit", "u", "WATCH_TIMER"}


def test_watch_unit_and_install_script_wiring():
    assert "tgkit.tunnel_watch --env %i" in _read("truenest-tunnel-watch@.service")
    assert "OnUnitActiveSec=2min" in _read("truenest-tunnel-watch@.timer")
    inst = _read("install.sh")
    assert "systemctl restart truenest-tunnel-named-%s.service" in inst
    assert "systemctl restart truenest-tunnel-named-%s-b.service" in inst
    assert "truenest-tunnel-watch@$e.timer" in inst
    assert "truenest-tunnel-named-$e-b.service" in inst
