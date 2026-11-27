"""PILOTPREP 27/11: kiểm sống mini app từ ngoài (tgkit/public_health.py)."""
from pathlib import Path

import pytest

from tgkit import admin_notify, public_health

URL = "https://old-tunnel.trycloudflare.com"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    sent = []
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append(text) or True)
    status = {"code": 200}

    def fake_status(url, timeout=5):
        status.setdefault("urls", []).append(url)
        value = status["code"]
        if isinstance(value, BaseException):
            raise value
        return value

    monkeypatch.setattr(admin_notify, "_http_status", fake_status)
    return sent, status, tmp_path / "alerts"


def test_healthy_url_sends_nothing_and_calls_api_health(env):
    sent, status, _ = env
    assert public_health.check("staging", URL + "/") == "ok"
    assert status["urls"] == [URL + "/api/health"]
    assert sent == []


def test_one_failure_is_quiet_two_in_a_row_alert_once_with_fix_command(env):
    sent, status, _ = env
    status["code"] = 530
    assert public_health.check("staging", URL) == "fail"
    assert sent == []
    public_health.check("staging", URL)
    public_health.check("staging", URL)
    assert len(sent) == 1
    assert "mã HTTP 530" in sent[0] and URL in sent[0] and "staging_tunnel_fix.sh" in sent[0]


@pytest.mark.parametrize("exc,word", [(TimeoutError("t"), "hết giờ"), (OSError("dns"), "không kết nối")])
def test_timeout_and_dns_failure_count_as_down(env, exc, word):
    sent, status, _ = env
    status["code"] = exc
    public_health.check("staging", URL)
    public_health.check("staging", URL)
    assert len(sent) == 1 and word in sent[0]


def test_recovery_resolves_once_and_resets_counter(env):
    sent, status, _ = env
    status["code"] = 502
    public_health.check("staging", URL)
    public_health.check("staging", URL)
    status["code"] = 200
    public_health.check("staging", URL)
    public_health.check("staging", URL)
    assert len(sent) == 2 and sent[1].startswith("✅")
    status["code"] = 502
    public_health.check("staging", URL)            # counter was reset: one failure stays quiet
    assert len(sent) == 2


def test_url_change_warns_that_old_share_links_are_dead(env):
    sent, _, _ = env
    public_health.check("staging", URL)
    assert sent == []                               # first run only records the address
    new = "https://new-tunnel.trycloudflare.com"
    public_health.check("staging", new)
    public_health.check("staging", new)
    assert len(sent) == 1
    assert URL in sent[0] and new in sent[0] and "/s/" in sent[0]


def test_envs_are_independent(env):
    sent, status, _ = env
    status["code"] = 500
    public_health.check("staging", URL)
    public_health.check("prod", "https://prod.example.com")
    assert sent == []


@pytest.mark.parametrize("value", ["", "http://127.0.0.1:18081", None])
def test_no_public_https_url_is_skipped(env, value):
    sent, status, _ = env
    assert public_health.check("staging", value) == "skip"
    assert "urls" not in status and sent == []


def test_cli_reads_webapp_url_and_exits_zero(env, monkeypatch, capsys):
    monkeypatch.setenv("WEBAPP_URL", URL)
    assert public_health.main(["--env", "staging"]) == 0
    assert capsys.readouterr().out.strip() == "ok"


def test_unit_runs_module_and_is_not_enabled_by_default():
    root = Path(__file__).resolve().parents[1] / "deploy" / "vps"
    svc = (root / "truenest-public-check@.service").read_text(encoding="utf-8")
    assert "-m tgkit.public_health --env %i" in svc
    assert "EnvironmentFile=/etc/truenest/%i.env" in svc
    timer = (root / "truenest-public-check@.timer").read_text(encoding="utf-8")
    assert "OnUnitActiveSec=3min" in timer
