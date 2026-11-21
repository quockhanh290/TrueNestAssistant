"""OPSBOT2 spec mục 6: `admin_notify check --registry` watches the web /api/health of this env.

RED on main (reason): `check` has no --registry option (argparse -> exit 2) and admin_notify has no _http_status.
HTTP is replaced at admin_notify._http_status; Telegram at admin_notify._post (Wire).
"""
import socket

import pytest

from opsbot2_harness import ADMIN, OPS_TOKEN, write_registry

DOWN = "🚨 Web/mini app không phản hồi (staging) 2 lần kiểm liền (khoảng 4 phút): {}. Xem /status trong bot ops."
UP = "✅ Web/mini app đã phản hồi lại (staging)."


class Http:
    def __init__(self):
        self.result = 200
        self.urls = []

    def __call__(self, url, timeout=5):
        self.urls.append(url)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


@pytest.fixture
def hc(wire, monkeypatch, tmp_path):
    import tgkit.admin_notify as an
    h = Http()
    monkeypatch.setattr(an, "_http_status", h, raising=False)
    reg = write_registry(tmp_path)
    hb = tmp_path / "hb"
    hb.mkdir()

    def check(env="staging", registry=reg):
        argv = ["check", "--env", env, "--health-dir", str(hb)]
        if registry:
            argv += ["--registry", registry]
        return an.main(argv)
    return an, h, check, wire


def _texts(wire):
    return [c[2]["text"] for c in wire.calls]


def test_two_failures_in_a_row_alert_once_then_recovery_once(hc):
    an, h, check, wire = hc
    h.result = 502
    assert check() == 0
    assert _texts(wire) == []                       # one failure (deploy restart) is not an incident
    assert check() == 0
    assert _texts(wire) == [DOWN.format("mã HTTP 502")]
    check()
    assert len(wire.calls) == 1                     # still down: no repeat
    h.result = 200
    check()
    assert _texts(wire) == [DOWN.format("mã HTTP 502"), UP]
    check()
    assert len(wire.calls) == 2
    token, method, payload = wire.calls[0]
    assert (token, method, payload["chat_id"]) == (OPS_TOKEN, "sendMessage", ADMIN)


def test_a_success_between_failures_resets_the_count(hc):
    an, h, check, wire = hc
    h.result = 500
    check()
    h.result = 200
    check()
    h.result = 500
    check()
    assert wire.calls == []
    check()
    assert _texts(wire) == [DOWN.format("mã HTTP 500")]


@pytest.mark.parametrize("exc,reason", [(socket.timeout("timed out"), "hết giờ chờ 5 giây"),
                                        (TimeoutError("t"), "hết giờ chờ 5 giây"),
                                        (ConnectionRefusedError(111, "refused"), "không kết nối được")])
def test_failure_reasons(hc, exc, reason):
    an, h, check, wire = hc
    h.result = exc
    check()
    check()
    assert _texts(wire) == [DOWN.format(reason)]


def test_only_the_web_service_of_this_env_is_called(hc):
    an, h, check, wire = hc
    check("staging")
    assert h.urls == ["http://127.0.0.1:18081/api/health"]


def test_without_registry_no_http_call_is_made(hc):
    an, h, check, wire = hc
    assert check(registry=None) == 0
    assert h.urls == []


def test_a_non_local_health_url_is_never_called(hc, tmp_path):
    an, h, check, wire = hc
    reg = write_registry(tmp_path, '[[service]]\nname = "web-staging"\nkind = "web"\n'
                                   'unit = "truenest-web@staging.service"\nenv = "staging"\n'
                                   'health = "https://example.com/api/health"\n')
    h.result = 500
    assert check(registry=reg) == 0
    assert check(registry=reg) == 0
    assert h.urls == [] and wire.calls == []


def test_alert_check_unit_passes_the_registry():
    import pathlib
    unit = (pathlib.Path(__file__).resolve().parents[3] / "deploy" / "vps" / "truenest-alert-check@.service")
    exec_line = [l for l in unit.read_text(encoding="utf-8").splitlines() if l.startswith("ExecStart=")][0]
    assert "-m tgkit.admin_notify check --env %i" in exec_line
    assert "--registry /etc/truenest/registry.toml" in exec_line
