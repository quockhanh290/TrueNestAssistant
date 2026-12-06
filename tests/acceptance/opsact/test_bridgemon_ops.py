"""BRIDGEMON lượt 2 (docs/design/bridgemon-2026-11-24.md, M5-M7) — test chấp nhận, viết trước, Codex không sửa.

Khanh 24/11 chọn A: cầu chỉ ghi zalo/status.json và wa/tunnel_url; OPSACT đọc rồi báo bot ops, có nút
Khởi động lại cầu (qua đường RUN_TARGETS sẵn có) và Mở Quản trị › Cầu Zalo; báo một lần mỗi sự cố, hết thì
"đã nối lại". Hệ thống giả: subprocess.run chỉ nhận danh sách đối số; systemctl show trả Khoá=Giá trị.
"""
import asyncio
import hashlib
import importlib
import json
import re
import subprocess
from types import SimpleNamespace

import pytest

from opsact_r2_harness import ADMIN, STRANGER, flat, load_ops_bot

MOD = "account.ops_signals_bridge"
URL1 = "https://gentle-river-1234.trycloudflare.com"
URL2 = "https://other-hill-98.trycloudflare.com"
VERIFY = "Zalo yêu cầu xác thực tài khoản phụ: mở app Zalo trên điện thoại hoàn tất xác thực rồi quét QR lại."
REGISTRY = """
[[service]]
name = "web-staging"
kind = "web"
unit = "truenest-web@staging.service"
env = "staging"

[[service]]
name = "zalo-staging"
kind = "connector"
unit = "truenest-zalo@staging.service"
env = "staging"
log_file = "zalo_bridge.log"

[[service]]
name = "wa-staging"
kind = "connector"
unit = "truenest-wa@staging.service"
env = "staging"
log_file = "wa_bridge.log"

[[service]]
name = "web-prod"
kind = "web"
unit = "truenest-web@prod.service"
env = "prod"
"""
ZALO_UNIT = "truenest-zalo@staging.service"
WA_UNIT = "truenest-wa@staging.service"


def need5(attr=None):
    try:
        mod = importlib.import_module(MOD)
    except ImportError as exc:
        pytest.fail(f"BRIDGEMON: {MOD} chưa có ({exc})")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"BRIDGEMON: {MOD}.{attr} chưa có")
    return getattr(mod, attr)


class Host:
    """systemctl show answers from `units`; everything else rc 1."""

    def __init__(self):
        self.units = {
            ZALO_UNIT: {"UnitFileState": "enabled", "ActiveState": "active", "SubState": "running",
                        "NRestarts": "0", "StateChangeTimestampMonotonic": "111"},
            WA_UNIT: {"UnitFileState": "disabled", "ActiveState": "inactive", "SubState": "dead",
                      "NRestarts": "0", "StateChangeTimestampMonotonic": "222"},
        }
        self.calls = []

    def __call__(self, argv, *a, **kw):
        if isinstance(argv, (str, bytes)) or kw.get("shell"):
            raise AssertionError(f"BRIDGEMON: subprocess with a shell or a string: {argv!r}")
        argv = [str(x) for x in argv]
        self.calls.append(argv)
        text = kw.get("text") or kw.get("universal_newlines") or kw.get("encoding")
        out, rc = "", 1
        if argv[:2] == ["systemctl", "show"]:
            unit = argv[-1]
            props = self.units.get(unit, {"UnitFileState": "", "ActiveState": "inactive", "SubState": "dead",
                                          "NRestarts": "0", "StateChangeTimestampMonotonic": "0"})
            out, rc = "".join(f"{k}={v}\n" for k, v in reversed(list(props.items()))), 0   # order is not promised
        elif argv[:2] == ["systemctl", "is-active"]:
            out, rc = (self.units.get(argv[-1], {}).get("ActiveState") or "active") + "\n", 0
        return SimpleNamespace(returncode=rc, stdout=out if text else out.encode(), stderr="" if text else b"")


@pytest.fixture
def b(w, monkeypatch, tmp_path):
    from account import ops_act
    from core import config
    reg = tmp_path / "registry.toml"
    reg.write_text(REGISTRY, encoding="utf-8")
    bridge = tmp_path / "bridge"
    (bridge / "zalo").mkdir(parents=True)
    (bridge / "wa").mkdir(parents=True)
    monkeypatch.setenv("OPS_REGISTRY", str(reg))
    monkeypatch.setenv("OPS_BRIDGE_DIR", str(bridge))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://staging.example.test", raising=False)
    w.use_env("staging")
    host = Host()
    monkeypatch.setattr(subprocess, "run", host)
    monkeypatch.setattr(ops_act, "MODULES", (MOD,))
    w.host, w.bridge, w.registry = host, bridge, reg
    return w


def status(w, state, since, updated=None, code=None, tag=None):
    data = {"v": 1, "state": state, "since": int(since), "updated_at": int(w.t if updated is None else updated),
            "code": None if code is None else str(code), "tag": tag}
    (w.bridge / "zalo" / "status.json").write_text(json.dumps(data), encoding="utf-8")


def alerts(w, signal=None):
    from contextlib import closing
    from db.core import connect
    with closing(connect(w.path)) as conn:
        rows = conn.execute("SELECT * FROM ops_alerts ORDER BY id").fetchall()
    rows = [dict(r) for r in rows]
    return [r for r in rows if signal is None or r["signal"] == signal]


def codes(buttons):
    return [d.rsplit(":", 1)[-1] for _, d in flat(buttons) if isinstance(d, str)]


def web_apps(buttons):
    # OPSLOG 06/12 (Khanh): with an https WEBAPP_URL every ops message starts with exactly one row «Xem chi tiết»
    # -> /v3/admin/ops/<id> (none without https). It is checked here and left out of the list, so the remaining
    # web_app buttons stay as strict as before.
    from core import config
    buttons = list(buttons or [])
    detail = [r for r in buttons if any(isinstance(v, dict) and "/v3/admin/ops/" in v["web_app"]["url"] for _, v in r)]
    if str(config.WEBAPP_URL).startswith("https://"):
        assert len(detail) == 1 and buttons[0] is detail[0], buttons
        assert len(detail[0]) == 1 and detail[0][0][0] == "Xem chi tiết", detail
        assert re.fullmatch(r"https://staging\.example\.test/v3/admin/ops/[^/]+", detail[0][0][1]["web_app"]["url"]), detail
        buttons = buttons[1:]
    else:
        assert detail == [], detail
    out = []
    for row in buttons:
        for label, value in row:
            if isinstance(value, dict):
                out.append((label, value["web_app"]["url"]))
    return out


# ------------------------------------------------------------------ registry wiring
def test_ops_act_loads_the_bridge_module():
    from account import ops_act
    assert "account.ops_signals_bridge" in ops_act.MODULES
    readers = {r.__name__ for r in need5("READERS")}
    assert readers == {"bridge_conn", "bridge_session", "bridge_service", "bridge_tunnel"}


# ------------------------------------------------------------------ bridge_conn + "đã nối lại"
def test_conn_alert_after_two_minutes_once_then_recovered_once(b):
    status(b, "connecting", b.t - 100, code=1006)
    b.scan()
    assert alerts(b, "bridge_conn") == [], "not before 120 s"
    b.after(30)
    status(b, "connecting", b.t - 130, code=1006)
    b.scan()
    rows = alerts(b, "bridge_conn")
    assert len(rows) == 1 and rows[0]["key"] == f"bridge_conn:zalo:{int(b.t - 130)}"
    text, buttons = b.sink.delivered[-1]
    assert "Cầu Zalo mất kết nối tới Zalo" in text and "1006" in text and "staging" in text
    assert {"restart", "logs", "dismiss"} <= set(codes(buttons))
    assert web_apps(buttons) == [("Mở Quản trị › Cầu Zalo", "https://staging.example.test/v3/admin/zalo")]
    sent = len(b.sink.delivered)
    b.after(300)
    status(b, "connecting", b.t - 430, code=1006)
    b.scan()
    assert len(b.sink.delivered) == sent, "one message per outage"
    b.after(60)
    status(b, "connected", b.t - 5)
    b.scan()
    assert len(b.sink.delivered) == sent + 1
    text, buttons = b.sink.delivered[-1]
    assert text.startswith("✅ Cầu Zalo") and "đã nối lại" in text and "staging" in text
    assert buttons == [] or all(not row for row in buttons)
    b.after(300)
    status(b, "connected", b.t - 305)                 # the live bridge beats every 30 s
    b.scan()
    assert len(b.sink.delivered) == sent + 1, "recovered is said once"


def test_conn_to_lost_is_not_called_recovered(b):
    status(b, "connecting", b.t - 200)
    b.scan()
    sent = len(b.sink.delivered)
    status(b, "lost", b.t, tag="ZaloApiError: Đăng nhập thất bại")
    b.scan()
    new = [t for t, _ in b.sink.delivered[sent:]]
    assert not any("đã nối lại" in t for t in new), new
    assert any("mất phiên đăng nhập" in t and "ZaloApiError: Đăng nhập thất bại" in t for t in new), new


def test_restart_with_same_state_keeps_the_key(b):
    since = b.t - 500
    status(b, "lost", since, tag="ZaloApiError: Đăng nhập thất bại")
    b.scan()
    sent = len(b.sink.delivered)
    b.after(900)
    status(b, "lost", since, updated=b.t, tag="ZaloApiError: Đăng nhập thất bại")
    b.scan()
    assert len(b.sink.delivered) == sent
    assert len(alerts(b, "bridge_session")) == 1


# ------------------------------------------------------------------ bridge_session texts
@pytest.mark.parametrize("state,code,tag,must", [
    ("lost", None, "ZaloApiError: Đăng nhập thất bại", "Cầu Zalo mất phiên đăng nhập (ZaloApiError: Đăng nhập thất bại)"),
    ("verify", None, "ZaloApiError: Failed to fetch server info: verify", VERIFY),
    ("kicked", 3003, None, "Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã 3003"),
    ("unpaired", None, None, "Cầu Zalo chưa ghép tài khoản ở staging"),
])
def test_session_states_texts_and_buttons(b, state, code, tag, must):
    status(b, state, b.t - 10, code=code, tag=tag)
    b.scan()
    rows = alerts(b, "bridge_session")
    assert len(rows) == 1 and rows[0]["key"] == f"bridge_session:zalo:{state}:{int(b.t - 10)}"
    text, buttons = b.sink.delivered[-1]
    assert must in text, text
    assert {"restart", "logs"} <= set(codes(buttons))
    assert web_apps(buttons) and web_apps(buttons)[0][0] == "Mở Quản trị › Cầu Zalo"


def test_no_https_webapp_means_no_web_app_button(b, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "WEBAPP_URL", "http://127.0.0.1:8080", raising=False)
    status(b, "lost", b.t - 10, tag="x")
    b.scan()
    assert web_apps(b.sink.delivered[-1][1]) == []


def test_alert_data_is_whitelisted_and_never_has_long_digit_runs(b):
    status(b, "lost", b.t - 10, tag="ZaloApiError: uid <num>")
    b.scan()
    assert alerts(b) and b.sink.delivered, "the check must not pass on an empty list"
    for row in alerts(b):
        data = json.loads(row["data"])
        assert set(data) <= {"bridge", "env", "state", "since", "min", "code", "tag", "url", "n"}, data
    for text, _ in b.sink.delivered:
        assert not re.search(r"\d{6,}", text.replace(str(int(b.t)), "")), text


# ------------------------------------------------------------------ unmeasurable = unknown, not "fine"
@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_unreadable_status_neither_raises_alerts_nor_closes_them(b, damage):
    status(b, "connecting", b.t - 300)
    b.scan()
    assert len(alerts(b, "bridge_conn")) == 1
    sent = len(b.sink.delivered)
    p = b.bridge / "zalo" / "status.json"
    if damage == "missing":
        p.unlink()
    else:
        p.write_text("{not json", encoding="utf-8")
    b.after(300)
    b.scan()
    assert alerts(b, "bridge_conn")[0]["status"] == "open", "unknown must not mark the alert stale"
    assert len(b.sink.delivered) == sent


# ------------------------------------------------------------------ bridge_service
def test_dead_unit_alerts_and_disabled_wa_stays_silent(b):
    status(b, "connected", b.t - 1000)
    b.host.units[ZALO_UNIT].update(ActiveState="failed", SubState="failed", StateChangeTimestampMonotonic="999")
    b.scan()
    rows = alerts(b, "bridge_service")
    assert [r["key"] for r in rows] == ["bridge_service:zalo:dead:999"], "WA is disabled: nothing about it"
    text, buttons = b.sink.delivered[-1]
    assert "Cầu Zalo ở staging đã dừng" in text
    assert "restart" in codes(buttons)


def test_enabled_wa_dead_alerts_without_admin_page_button(b):
    status(b, "connected", b.t - 1000)
    b.host.units[WA_UNIT].update(UnitFileState="enabled", ActiveState="failed", StateChangeTimestampMonotonic="555")
    b.scan()
    rows = alerts(b, "bridge_service")
    assert [r["key"] for r in rows] == ["bridge_service:wa:dead:555"]
    text, buttons = b.sink.delivered[-1]
    assert "Cầu WhatsApp ở staging đã dừng" in text
    assert web_apps(buttons) == []


def test_hung_bridge_is_reported(b):
    status(b, "connected", b.t - 3000, updated=b.t - 400)
    b.scan()
    rows = alerts(b, "bridge_service")
    assert [r["key"] for r in rows] == [f"bridge_service:zalo:hung:{int(b.t - 400)}"]
    assert "không ghi trạng thái" in b.sink.delivered[-1][0]


def test_hang_soon_after_a_state_change_is_reported_too(b):
    status(b, "connected", b.t - 400, updated=b.t - 400)   # connected, then no beat for 400 s
    b.scan()
    rows = alerts(b, "bridge_service")
    assert [r["key"] for r in rows] == [f"bridge_service:zalo:hung:{int(b.t - 400)}"], "no 15-minute grace"


def test_restart_loop_three_in_fifteen_minutes_one_stable_alert(b):
    status(b, "connecting", b.t - 30)
    b.scan()                                          # NRestarts 0
    start = b.t
    for n in ("1", "2", "3"):
        b.after(300)
        status(b, "connecting", b.t - 30)
        b.host.units[ZALO_UNIT]["NRestarts"] = n
        b.scan()
    rows = alerts(b, "bridge_service")
    assert len(rows) == 1 and rows[0]["key"].startswith("bridge_service:zalo:loop:"), rows
    assert int(rows[0]["key"].rsplit(":", 1)[1]) == int(start), "loop_since = first sample of the rise"
    sent = len(b.sink.delivered)
    b.after(300)
    status(b, "connecting", b.t - 30)
    b.host.units[ZALO_UNIT]["NRestarts"] = "4"
    b.scan()
    assert len(alerts(b, "bridge_service")) == 1, "the key does not slide with the window"
    assert not any("khởi động lại" in t and "lần trong 15 phút" in t for t, _ in b.sink.delivered[sent:])


def test_restart_counter_reset_by_deploy_is_not_a_loop(b):
    status(b, "connected", b.t - 30)
    b.host.units[ZALO_UNIT]["NRestarts"] = "7"
    b.scan()
    b.after(300)
    status(b, "connected", b.t - 30)
    b.host.units[ZALO_UNIT]["NRestarts"] = "0"
    b.scan()
    b.after(300)
    status(b, "connected", b.t - 30)
    b.host.units[ZALO_UNIT]["NRestarts"] = "1"
    b.scan()
    assert alerts(b, "bridge_service") == []


# ------------------------------------------------------------------ bridge_tunnel
def test_tunnel_address_alert_once_per_address_and_done_closes_it(b):
    status(b, "connected", b.t - 10)
    (b.bridge / "wa" / "tunnel_url").write_text(URL1 + "\n", encoding="utf-8")
    b.scan()
    rows = alerts(b, "bridge_tunnel")
    assert [r["key"] for r in rows] == [f"bridge_tunnel:wa:{hashlib.sha256(URL1.encode()).hexdigest()[:12]}"]
    text, buttons = b.sink.delivered[-1]
    assert URL1 + "/wa-webhook" in text and "Meta" in text and "Callback URL" in text
    assert "done" in codes(buttons) and "restart" not in codes(buttons)
    res = b.act(rows[0]["id"], "done")
    assert res["ok"] is True
    sent = len(b.sink.delivered)
    b.after(300)
    status(b, "connected", b.t - 310)                 # Zalo keeps beating; only the tunnel is under test
    b.scan()
    assert len(b.sink.delivered) == sent, "same address: not again"
    (b.bridge / "wa" / "tunnel_url").write_text(URL2 + "\n", encoding="utf-8")
    b.after(300)
    status(b, "connected", b.t - 610)
    b.scan()
    new = [t for t, _ in b.sink.delivered[sent:]]
    assert len(new) == 1 and URL2 in new[0] and "đã nối lại" not in new[0]


# ------------------------------------------------------------------ restart through the existing OPSACT path
def test_restart_button_asks_first_and_names_a_fixed_target(b):
    status(b, "lost", b.t - 10, tag="x")
    b.scan()
    alert_id = alerts(b, "bridge_session")[0]["id"]
    assert b.act(alert_id, "restart", actor=STRANGER)["kind"] == "not_admin"
    ask = b.act(alert_id, "restart")
    assert ask["kind"] == "confirm"
    done = b.act(alert_id, "restart.ok")
    assert done["ok"] is True and done["kind"] == "run"
    assert done["run"] == {"op": "restart", "target": "zalo"}


def test_target_comes_from_a_fixed_table():
    target = need5("_target")
    assert target("bridge_conn", {"bridge": "zalo"}) == "zalo"
    assert target("bridge_service", {"bridge": "wa"}) == "wa"
    assert target("bridge_service", {"bridge": "web; rm -rf /"}) is None
    assert target("bridge_tunnel", {"bridge": "wa"}) is None


def test_ops_bot_whitelist_accepts_bridges_and_keeps_the_ok_rule(no_network):
    ob = load_ops_bot("ops_bot_bridgemon_acc")
    assert {"zalo", "wa"} <= set(ob.RUN_TARGETS["restart"]) and {"zalo", "wa"} <= set(ob.RUN_TARGETS["logs"])
    assert ob._run_allowed({"op": "restart", "target": "zalo"}, "restart.ok", "restart") is True
    assert ob._run_allowed({"op": "restart", "target": "zalo"}, "restart", "restart") is False
    assert ob._run_allowed({"op": "restart", "target": "radar"}, "restart.ok", "restart") is False


# ------------------------------------------------------------------ /cau and the 8:00 line
def test_bridges_cli_prints_one_line_per_bridge(b):
    status(b, "connected", b.t - 600)
    rc, out, _err = b.cli("bridges")
    assert rc == 0
    lines = out.splitlines()
    assert len(lines) == 2, lines
    assert lines[0].startswith("Zalo (staging): đã nối từ ")
    assert lines[1] == "WhatsApp (staging): chưa bật"
    status(b, "connecting", b.t - 420, code=1006)
    _rc, out, _err = b.cli("bridges")
    assert out.splitlines()[0] == "Zalo (staging): mất kết nối 7 phút (mã 1006)"
    b.use_env("prod")
    _rc, out, _err = b.cli("bridges")
    assert out == "Không có cầu nào ở prod."


def test_cau_command_runs_opsreport_bridges_for_admin_only(no_network, monkeypatch):
    ob = load_ops_bot("ops_bot_bridgemon_cau")
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": "/x/opsreport",
                             "OPSCTL_PATH": "/x/bin/opsctl", "OPS_BIN_DIR": "/x/bin", "OPS_DEFAULT_ENV": "staging"})
    calls = []

    def fake(argv, *a, **kw):
        argv = [str(x) for x in argv]
        calls.append(argv)
        out = "Zalo (staging): đã nối từ 09:12\nWhatsApp (staging): chưa bật\n" if argv[-1] == "bridges" else ""
        return SimpleNamespace(returncode=0, stdout=out, stderr="")
    monkeypatch.setattr(subprocess, "run", fake)
    from telegram.ext import CommandHandler
    app = ob.build_app("123456789:TEST_TOKEN_bridgemon_aaaaaaaaaaaaaaaaaaaa")
    cb = None
    for group in app.handlers.values():
        for h in group:
            if isinstance(h, CommandHandler) and "cau" in h.commands:
                cb = h.callback
    assert cb is not None, "/cau must be registered in build_app"

    class Msg:
        def __init__(self):
            self.replies = []

        async def reply_text(self, text, reply_markup=None, **kw):
            self.replies.append(text)

    for uid, allowed in ((STRANGER, False), (ADMIN, True)):
        msg = Msg()
        update = SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=msg, callback_query=None,
                                 effective_chat=SimpleNamespace(id=uid))
        calls.clear()
        asyncio.run(cb(update, SimpleNamespace(args=[], bot=None, user_data={}, bot_data={})))
        ran = [c for c in calls if c[-1] == "bridges"]
        if allowed:
            assert ran == [["/x/opsreport", "staging", "bridges"]], calls
            assert any("Zalo (staging): đã nối từ 09:12" in r for r in msg.replies), msg.replies
        else:
            assert ran == []
    src = (ob.__file__ and open(ob.__file__, encoding="utf-8").read()) or ""
    assert "/cau" in src, "/help lists /cau"


def test_daily_ops_block_has_exactly_one_bridge_line(b, tmp_path):
    from tgkit import ops_report
    (tmp_path / "var").mkdir(exist_ok=True)
    status(b, "connected", b.t - 600)
    lines, _ = ops_report._ops_block("staging", str(b.registry), str(tmp_path / "var"), b.t, False)
    bridge = [l for l in lines if l.startswith("• Cầu: ")]
    assert len(bridge) == 1, lines
    assert "Zalo" in bridge[0] and "WhatsApp" in bridge[0]
    lines, _ = ops_report._ops_block("prod", str(b.registry), str(tmp_path / "var"), b.t, False)
    assert not any(l.startswith("• Cầu") for l in lines)
