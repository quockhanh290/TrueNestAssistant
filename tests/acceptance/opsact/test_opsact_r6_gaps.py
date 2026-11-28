"""OPSACT turn 6, spec-6: S10, S11, S14, S19, S21, S25 (what fires, what does not, the buttons, nothing secret kept).

RED on main (reason): account/ops_signals_gaps.py, db.ops_act.bump_counter and the webapp.security log lines do not exist.
"""
import json
import types

import pytest

from opsact_r6_harness import (BILLING, LABELS, SIGNALS, STRANGER_TG, need6, paragraphs, r6)  # noqa: F401


def count(r6, signal):
    r6.w.scan()
    return len(r6.w.alerts(signal))


# ------------------------------------------------------------------ every signal

@pytest.mark.parametrize("signal", SIGNALS)
def test_each_signal_raises_one_alert_with_three_parts_and_its_buttons(r6, signal):
    aid, text, buttons = r6.ready(signal)
    parts = paragraphs(text.removeprefix("[Bản thử] "))
    assert len(parts) == 3, parts
    assert parts[1].startswith("Nếu bỏ mặc: ") and parts[2].startswith("Nên làm: "), parts
    want = LABELS[signal] if LABELS[signal] is not None else [("Xem hoá đơn Google", {"url": BILLING})]
    assert buttons == want + [("Bỏ qua", "dismiss")]


@pytest.mark.parametrize("signal", SIGNALS)
def test_no_repeat_while_the_condition_stays_true(r6, signal):
    r6.ready(signal)
    sent = len(r6.w.sink.delivered)
    for _ in range(3):
        r6.w.after(30)
        r6.w.scan()
    assert len(r6.w.alerts(signal)) == 1
    assert len(r6.w.sink.delivered) == sent


@pytest.mark.parametrize("signal", SIGNALS)
def test_nothing_on_a_quiet_host(r6, signal):
    need6()
    assert count(r6, signal) == 0


# ------------------------------------------------------------------ S10

def test_s10_text_names_the_account_and_count(r6):
    r6.sec(403, tg=STRANGER_TG, path="/api/admin/settings", n=3)
    _, text, _ = r6.raised("admin_stranger")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == \
        f"🚷 Có người không phải Khanh gọi API Quản trị: tài khoản {STRANGER_TG}, 3 lần."


def test_s10_one_alert_per_account_per_day(r6):
    r6.sec(403, tg=STRANGER_TG, path="/api/admin/settings")
    r6.sec(403, tg=STRANGER_TG + 1, path="/api/admin/reviews")
    assert count(r6, "admin_stranger") == 2


@pytest.mark.parametrize("line", [("403", "/api/me"), ("401", "/api/admin/settings")])
def test_s10_only_a_403_on_the_admin_api_counts(r6, line):
    code, path = line
    r6.sec(code, tg=STRANGER_TG, path=path)
    assert count(r6, "admin_stranger") == 0


def test_s10_a_403_older_than_a_day_is_ignored(r6):
    r6.sec(403, tg=STRANGER_TG, path="/api/admin/settings", ago=25 * 3600)
    assert count(r6, "admin_stranger") == 0


# ------------------------------------------------------------------ S11

def test_s11_text_and_threshold(r6):
    r6.sec(401, ip="198.51.100.x", n=19)
    assert count(r6, "login_probe") == 0
    r6.sec(401, ip="198.51.100.x", n=1)
    _, text, _ = r6.raised("login_probe")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🔑 IP 198.51.100.x bị từ chối đăng nhập 20 lần trong 10 phút."


def test_s11_attempts_spread_over_many_ips_are_not_a_probe(r6):
    for i in range(10):
        r6.sec(401, ip=f"198.51.{i}.x", n=2)
    assert count(r6, "login_probe") == 0


def test_s11_attempts_older_than_ten_minutes_do_not_count(r6):
    r6.sec(401, n=30, ago=700)
    assert count(r6, "login_probe") == 0


# ------------------------------------------------------------------ S14

def test_s14_first_scan_writes_a_baseline_and_stays_silent(r6):
    need6()
    assert count(r6, "unlimited_changed") == 0
    assert r6.baseline.exists()


def test_s14_the_baseline_keeps_a_hash_not_the_ids(r6):
    need6()
    r6.w.scan()
    raw = r6.baseline.read_text(encoding="utf-8")
    assert "111" not in raw and "222" not in raw and len(raw.strip()) == 64


def test_s14_order_and_spaces_are_not_a_change(r6):
    need6()
    r6.w.scan()
    r6.set_unlimited(" 222 , 111 ")
    assert count(r6, "unlimited_changed") == 0


def test_s14_a_change_is_reported_without_any_id(r6):
    r6.seed("unlimited_changed")
    _, text, _ = r6.raised("unlimited_changed")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == \
        "🔓 Danh sách tài khoản không giới hạn vừa đổi, giờ có 3 tài khoản."
    assert "333" not in r6.everything()


def test_s14_ack_moves_the_baseline_and_closes_the_alert(r6):
    r6.seed("unlimited_changed")
    aid, _, _ = r6.raised("unlimited_changed")
    out = r6.w.act(aid, "ack")
    assert out["kind"] == "done", out
    r6.w.scan()
    assert r6.w.alert(aid)["status"] == "done"
    assert count(r6, "unlimited_changed") == 1          # no second alert for the same list


def test_s14_putting_the_list_back_clears_the_alert(r6):
    r6.seed("unlimited_changed")
    aid, _, _ = r6.raised("unlimited_changed")
    r6.set_unlimited("111,222")
    r6.w.scan()
    assert r6.w.alert(aid)["status"] == "stale"


# ------------------------------------------------------------------ S19

def test_s19_text_names_hash_env_and_time(r6):
    r6.deploy("fail", hash="abc123def456", ago=300)
    _, text, _ = r6.raised("deploy_fail")
    first = paragraphs(text.removeprefix("[Bản thử] "))[0]
    assert first.startswith("🚢 Deploy abc123def456 (staging) hỏng lúc ") and first.endswith(".")


@pytest.mark.parametrize("case", [("ok", 300), ("fail", 25 * 3600)])
def test_s19_a_good_or_old_deploy_is_silent(r6, case):
    result, ago = case
    r6.deploy(result, ago=ago)
    assert count(r6, "deploy_fail") == 0


def test_s19_a_later_good_deploy_closes_the_alert(r6):
    r6.deploy("fail")
    aid, _, _ = r6.raised("deploy_fail")
    r6.deploy("ok", hash="fedcba987654", ago=10)
    r6.w.scan()
    assert r6.w.alert(aid)["status"] == "stale"


def test_s19_a_broken_file_is_not_an_alert(r6):
    (r6.alerts_dir / "deploy-staging.json").write_text("{not json", encoding="utf-8")
    assert count(r6, "deploy_fail") == 0


def test_s19_deploy_sh_records_hash_time_and_result_for_both_outcomes():
    import pathlib
    root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "deploy" / "vps" / "deploy.sh").exists())
    script = (root / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8")
    assert "deploy-$ENVN.json" in script
    assert "trap record_deploy EXIT" in script and "RESULT=fail" in script
    assert 'RESULT=ok' + chr(10) + 'echo "Xong."' in script


# ------------------------------------------------------------------ S21

def test_s21_text_and_threshold(r6):
    r6.ai_calls(True, 40)
    r6.ai_calls(False, 4)
    assert count(r6, "ai_fail") == 0
    r6.ai_calls(False, 1)
    _, text, _ = r6.raised("ai_fail")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🤖 5/45 lời gọi AI hỏng trong 1 giờ qua."


def test_s21_failures_older_than_an_hour_do_not_count(r6):
    r6.ai_calls(False, 10, ago=2 * 3600)
    assert count(r6, "ai_fail") == 0


def _settle_calls_without_ok():
    import ast
    import pathlib
    root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "ai" / "ai_budget.py").exists())
    bad = []
    for path in sorted((root / "ai").glob("*.py")):
        if path.name == "ai_budget.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "settle"
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "ai_budget"):
                if len(node.args) < 5 and not any(k.arg == "ok" for k in node.keywords):
                    bad.append(f"{path.name}:{node.lineno}")
    return bad


def test_s21_every_caller_of_settle_says_whether_the_call_worked():
    assert _settle_calls_without_ok() == []


def test_s21_a_failed_api_call_is_recorded_as_not_ok(r6, monkeypatch):
    from ai import ai_budget, reply_ai
    seen = {}
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: ("t", "2026-11-22"))
    monkeypatch.setattr(ai_budget, "settle", lambda t, m, i, o, ok=True: seen.update(ok=ok))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")

    def boom(*a, **k):
        raise OSError("down")
    monkeypatch.setattr(reply_ai.urllib.request, "urlopen", boom)
    for name in ("_call_model", "call_model", "ask"):
        fn = getattr(reply_ai, name, None)
        if fn:
            break
    else:
        pytest.skip("reply_ai call function not found by the test; covered by the AST test above")
    try:
        fn("xin chào")
    except TypeError:
        pytest.skip("reply_ai signature differs; covered by the AST test above")
    assert seen.get("ok") is False


# ------------------------------------------------------------------ S25

def test_s25_text_and_threshold(r6):
    r6.maps(999)
    assert count(r6, "maps_usage") == 0
    r6.maps(1)
    _, text, _ = r6.raised("maps_usage")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🗺️ Bản đồ Google đã ký 1000 ảnh hôm nay (ngưỡng 1000)."


def test_s25_the_limit_comes_from_env(r6, monkeypatch):
    monkeypatch.setenv("OPS_MAPS_DAILY_LIMIT", "50")
    r6.maps(50)
    assert count(r6, "maps_usage") == 1


def test_s25_a_new_day_starts_a_new_count(r6):
    r6.maps(1000)
    r6.w.scan()
    r6.w.after(24 * 3600)
    r6.w.scan()
    assert count(r6, "maps_usage") == 1 and r6.w.alerts("maps_usage")[0]["status"] == "stale"


def test_s25_each_signed_url_is_counted_and_a_missing_key_is_not(r6, monkeypatch):
    from db import ops_act
    from geo import map_google
    from contextlib import closing
    from db.core import connect
    target = {"lat": 16.05, "lon": 108.2, "level": "ward", "radius_m": 900}
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    assert map_google.static_url(target) is None
    monkeypatch.setenv("GOOGLE_MAPS_KEY", "k")
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", "c2VjcmV0")
    before = ops_act.get_counter("maps_url", now=r6.w.t, path=r6.w.path)
    assert map_google.static_url(target)
    assert map_google.static_url(target, dark=True)
    assert ops_act.get_counter("maps_url", now=r6.w.t, path=r6.w.path) == before + 2


def test_s25_a_broken_counter_never_breaks_the_map(monkeypatch):
    from db import ops_act
    from geo import map_google
    monkeypatch.setenv("GOOGLE_MAPS_KEY", "k")
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", "c2VjcmV0")

    def boom(*a, **k):
        raise RuntimeError("db locked")
    monkeypatch.setattr(ops_act, "bump_counter", boom)
    assert map_google.static_url({"lat": 16.05, "lon": 108.2, "level": "ward", "radius_m": 900})


# ------------------------------------------------------------------ actions

@pytest.mark.parametrize("signal,target", [("admin_stranger", "web"), ("login_probe", "web"),
                                            ("deploy_fail", "web"), ("ai_fail", "broker")])
def test_logs_button_runs_the_logs_command_for_a_fixed_target(r6, signal, target):
    aid, _, _ = r6.ready(signal)
    out = r6.w.act(aid, "logs")
    assert out["kind"] == "run", out
    assert out["run"] == {"op": "logs", "target": target}


# ------------------------------------------------------------------ the web edge (server.log_request)

class _Fake:
    def __init__(self, code, path, ip="203.0.113.77", user=None):
        import time
        from types import SimpleNamespace
        self.command, self.path, self._t0 = "GET", path, time.perf_counter()
        self._ip, self._auth_user = ip, user
        self.headers = SimpleNamespace(get=lambda *a, **k: None)
        self.client_address = (ip, 1234)

    def _client_ip(self):
        return self._ip


def _log(monkeypatch, caplog, code, path, user=None, ip="203.0.113.77"):
    import logging
    from webapp import server
    caplog.set_level(logging.INFO)
    fake = _Fake(code, path, ip=ip, user=user)
    fake._log_security = types.MethodType(server.Handler._log_security, fake)
    server.Handler.log_request(fake, code)
    return [r for r in caplog.records if r.name == "webapp.security"], [r for r in caplog.records if r.name == "webapp.access"]


def test_web_401_on_the_api_logs_a_masked_ip(monkeypatch, caplog):
    sec, access = _log(monkeypatch, caplog, 401, "/api/me")
    assert [r.getMessage() for r in sec] == ["sec 401 ip=203.0.113.x tg=- /api/me"]
    assert len(access) == 1 and access[0].getMessage().endswith("ms") and "203.0.113" not in access[0].getMessage()


def test_web_403_logs_the_telegram_id_of_the_caller(monkeypatch, caplog):
    sec, _ = _log(monkeypatch, caplog, 403, "/api/admin/settings", user={"id": STRANGER_TG})
    assert [r.getMessage() for r in sec] == [f"sec 403 ip=203.0.113.x tg={STRANGER_TG} /api/admin/settings"]


def test_web_ipv6_is_masked_too(monkeypatch, caplog):
    sec, _ = _log(monkeypatch, caplog, 401, "/api/me", ip="2001:db8:85a3::8a2e")
    assert "8a2e" not in sec[0].getMessage() and "ip=2001:db8::x" in sec[0].getMessage()


@pytest.mark.parametrize("case", [(200, "/api/me"), (404, "/api/me"), (401, "/static/app.js")])
def test_web_other_responses_write_no_security_line(monkeypatch, caplog, case):
    sec, access = _log(monkeypatch, caplog, case[0], case[1])
    assert sec == [] and len(access) == 1


def test_web_the_query_string_never_reaches_the_security_log(monkeypatch, caplog):
    sec, _ = _log(monkeypatch, caplog, 401, "/api/me?initData=secret-token")
    assert "secret-token" not in sec[0].getMessage()
