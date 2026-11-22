"""OPSBOT2b spec 15.6: /approve, /deallog and the bill:<env>:confirm|reject:<deal> buttons in the ops bot.

RED on main (reason): ops_bot.py has no cmd_approve / cmd_deallog / on_bill_callback and build_app does not route
bill: buttons. The ops bot still imports nothing of TrueNest: it runs `opsreport <env> ...` (run_cmd, replaced by
FakeRun) and keeps no state in RAM, so a second tap is decided by the CLI/DB.
"""
import json

import pytest

from opsbot2b_harness import FakeRun, OPS_SRC, load_ops_bot, ops_cb, ops_ctx, ops_update, run

ADMIN = 4242
STRANGER = 5151
TOOL = "/x/opsreport"
CAPTION = "💰 Broker Lan Anh vừa up bill chuyển khoản!"


def _need(ob, name):
    if not hasattr(ob, name):
        pytest.fail(f"ops_bot.{name} chưa có (OPSBOT2b spec 15.6)")
    return getattr(ob, name)


@pytest.fixture
def ob(monkeypatch):
    mod = load_ops_bot()
    mod.CFG = mod.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": TOOL, "OPS_DEFAULT_ENV": "staging"})
    fr = FakeRun()
    monkeypatch.setattr(mod, "run_cmd", fr)
    mod.fake = fr
    return mod


def _j(ok, kind, text):
    return json.dumps({"ok": ok, "kind": kind, "text": text}, ensure_ascii=False)


# ---------------------------------------------------------------- /approve

def test_approve_without_arguments_lists_pending_requests_of_the_default_env(ob):
    ob.fake.answers[("staging", "premium-list")] = (0, "⏳ Yêu cầu Premium đang chờ:\n• 8101 Lan Anh")
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_approve")(u, ops_ctx()))
    assert ob.fake.calls == [[TOOL, "staging", "premium-list"]]
    assert m.replies[-1][0] == "⏳ Yêu cầu Premium đang chờ:\n• 8101 Lan Anh"


def test_approve_with_env_and_id_runs_the_tool_and_replies_its_text(ob):
    ob.fake.answers[("prod", "premium-approve", "8101", "premium")] = (
        0, _j(True, "approved", "Đã kích hoạt Premium 💎 cho 8101 (hết hạn 21/12/2026) ✅"))
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_approve")(u, ops_ctx(["prod", "8101"])))
    assert ob.fake.calls == [[TOOL, "prod", "premium-approve", "8101", "premium"]]
    assert m.replies[-1][0] == "Đã kích hoạt Premium 💎 cho 8101 (hết hạn 21/12/2026) ✅"


def test_second_approve_shows_the_tools_refusal(ob):
    ob.fake.answers[("staging", "premium-approve", "8101", "premium")] = (
        0, _j(False, "already_active", "Môi giới này đang dùng Premium tới 21/12/2026, không cộng thêm."))
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_approve")(u, ops_ctx(["8101", "premium"])))
    assert m.replies[-1][0] == "Môi giới này đang dùng Premium tới 21/12/2026, không cộng thêm."


@pytest.mark.parametrize("args,reply", [
    (["81o1"], "ID không hợp lệ."),
    (["8101", "GOLD!"], "Gói phải là Premium."),
    (["ops", "8101"], "Môi trường không hợp lệ: ops"),
])
def test_bad_approve_arguments_run_nothing(ob, args, reply):
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_approve")(u, ops_ctx(args)))
    assert ob.fake.calls == []
    assert m.replies[-1][0] == reply


def test_approve_reports_a_broken_tool(ob):
    ob.fake.answers[("staging", "premium-approve", "8101", "premium")] = (1, "Traceback ...")
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_approve")(u, ops_ctx(["8101"])))
    assert m.replies[-1][0] == "Không chạy được (staging), mã 1."


def test_a_stranger_gets_nothing_from_approve(ob):
    u, m = ops_update(STRANGER)
    run(_need(ob, "cmd_approve")(u, ops_ctx(["8101", "premium"])))
    assert ob.fake.calls == [] and m.replies == []


# ---------------------------------------------------------------- /deallog

def test_deallog_runs_the_tool_for_the_default_env(ob):
    ob.fake.answers[("staging", "deallog")] = (0, "📒 Nhật ký deal — 7 ngày\n\n👤 Lan Anh: 1 sửa, 0 xóa")
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_deallog")(u, ops_ctx()))
    assert ob.fake.calls == [[TOOL, "staging", "deallog"]]
    assert m.replies[-1][0] == "📒 Nhật ký deal — 7 ngày\n\n👤 Lan Anh: 1 sửa, 0 xóa"


def test_deallog_reports_a_failed_tool(ob):
    ob.fake.answers[("prod", "deallog")] = (1, "db locked")
    u, m = ops_update(ADMIN)
    run(_need(ob, "cmd_deallog")(u, ops_ctx(["prod"])))
    assert m.replies[-1][0] == "Không lấy được nhật ký deal (prod), mã 1.\ndb locked"


def test_a_stranger_gets_nothing_from_deallog(ob):
    u, m = ops_update(STRANGER)
    run(_need(ob, "cmd_deallog")(u, ops_ctx()))
    assert ob.fake.calls == [] and m.replies == []


# ---------------------------------------------------------------- bill buttons

def test_confirm_button_runs_the_tool_and_marks_the_photo_once(ob):
    ob.fake.answers[("staging", "bill-confirm", "deal:abc123")] = (0, _j(True, "confirmed", "Đã xác nhận nhận tiền."))
    u, q = ops_cb(ADMIN, "bill:staging:confirm:deal:abc123", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert ob.fake.calls == [[TOOL, "staging", "bill-confirm", "deal:abc123"]]
    assert q.answers == [("Đã xác nhận nhận tiền.", False)]
    assert len(q.captions) == 1
    caption, kw = q.captions[0]
    assert caption == CAPTION + "\n\n✅ Đã xác nhận nhận tiền"
    assert "reply_markup" in kw and kw["reply_markup"] is None


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_send_mark_reaches_the_tool_as_its_own_argument(ob, action):
    ob.fake.answers[("staging", f"bill-{action}", "deal:abc123", "mi8k2x1a")] = (0, _j(False, "changed", "Bill này đã thay đổi."))
    u, q = ops_cb(ADMIN, f"bill:staging:{action}:deal:abc123.mi8k2x1a", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert ob.fake.calls == [[TOOL, "staging", f"bill-{action}", "deal:abc123", "mi8k2x1a"]]
    assert q.answers == [("Bill này đã thay đổi.", True)] and q.captions == []


def test_second_confirm_tap_shows_already_paid_and_edits_nothing(ob):
    ob.fake.answers[("staging", "bill-confirm", "deal:abc123")] = (
        0, _j(False, "already_paid", "Deal này đã xác nhận thanh toán rồi."))
    u, q = ops_cb(ADMIN, "bill:staging:confirm:deal:abc123", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert q.answers == [("Deal này đã xác nhận thanh toán rồi.", True)]
    assert q.captions == [] and q.edits == []


def test_reject_button_runs_the_reject_tool(ob):
    ob.fake.answers[("prod", "bill-reject", "deal:abc123")] = (0, _j(True, "rejected", "Đã báo môi giới kiểm tra lại."))
    u, q = ops_cb(ADMIN, "bill:prod:reject:deal:abc123", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert ob.fake.calls == [[TOOL, "prod", "bill-reject", "deal:abc123"]]
    assert q.captions[0][0] == CAPTION + "\n\n❌ Chưa thấy tiền về"


def test_bill_button_reports_a_broken_tool(ob):
    ob.fake.answers[("staging", "bill-confirm", "deal:abc123")] = (124, "het gio sau 30s")
    u, q = ops_cb(ADMIN, "bill:staging:confirm:deal:abc123", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert q.answers == [("Không chạy được, mã 124.", True)]
    assert q.captions == []


@pytest.mark.parametrize("data", [
    "bill:ops:confirm:deal:abc",
    "bill:staging:delete:deal:abc",
    "bill:staging:confirm:deal;abc",
    "bill:Staging:confirm:deal:abc",
    "bill:staging:confirm:" + "d" * 49,
    "bill:staging:confirm:deal:abc.",
    "bill:staging:confirm:deal:abc.BAD",
    "bill:staging:confirm:deal:abc.1.2",
    "bill:staging:confirm:deal:abc." + "a" * 11,
    "bill:staging:confirm:deal:abc.1\n",
])
def test_malformed_bill_buttons_run_nothing(ob, data):
    u, q = ops_cb(ADMIN, data, CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert ob.fake.calls == []
    assert q.answers == [("Nút không hợp lệ.", False)]


def test_a_stranger_tapping_a_bill_button_runs_nothing_and_gets_no_answer(ob):
    u, q = ops_cb(STRANGER, "bill:staging:confirm:deal:abc123", CAPTION)
    run(_need(ob, "on_bill_callback")(u, ops_ctx()))
    assert ob.fake.calls == [] and q.answers == [] and q.captions == []


# ---------------------------------------------------------------- wiring

def test_build_app_registers_approve_deallog_and_bill_buttons_before_the_generic_handler(ob):
    from telegram.ext import CallbackQueryHandler, CommandHandler
    on_bill = _need(ob, "on_bill_callback")
    app = ob.build_app("123456:TEST_TOKEN_opsbot2b_aaaaaaaaaaaaaaaaaaaa")
    handlers = [h for group in sorted(app.handlers) for h in app.handlers[group]]
    commands = {c for h in handlers if isinstance(h, CommandHandler) for c in h.commands}
    assert {"approve", "deallog"} <= commands
    cbs = [h for h in handlers if isinstance(h, CallbackQueryHandler)]
    names = [getattr(h.callback, "__name__", "") for h in cbs]
    assert "on_bill_callback" in names, names
    i_bill, i_generic = names.index("on_bill_callback"), names.index("on_callback")
    assert i_bill < i_generic, "bill: buttons would be swallowed by the generic handler"
    assert cbs[i_bill].pattern.match("bill:staging:confirm:deal:x")
    assert not cbs[i_bill].pattern.match("rpt:staging:pen:1")
    assert on_bill.__name__ == "on_bill_callback"


def test_help_lists_approve_and_deallog(ob):
    u, m = ops_update(ADMIN)
    run(ob.cmd_help(u, None))
    assert "/approve" in m.replies[-1][0] and "/deallog" in m.replies[-1][0]


def test_ops_bot_still_imports_nothing_of_truenest():
    src = OPS_SRC.read_text(encoding="utf-8")
    for mod in ("db", "core", "account", "tgkit", "webapp", "broker_clients", "bot"):
        assert f"\nimport {mod}" not in src and f"\nfrom {mod}" not in src
        assert f"    import {mod}\n" not in src and f"    from {mod} " not in src
