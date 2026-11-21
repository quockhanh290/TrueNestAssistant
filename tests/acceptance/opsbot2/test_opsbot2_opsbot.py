"""OPSBOT2 spec mục 5: /metrics, /baocao and the rpt: buttons in the ops bot (which still imports nothing of TrueNest).

RED on main (reason): ops_bot.py has no cmd_metrics / cmd_baocao / on_report_callback, no Config.opsreport /
default_env. The ops bot runs `opsreport <env> ...` through run_cmd (replaced by FakeRun); no state in RAM.
"""
import json
import re

import pytest

from opsbot2_harness import OPS_SRC, FakeRun, cb_update, ctx, load_ops_bot, ops_update, page_json, run

ADMIN = 4242
TOOL = "/x/opsreport"
PAGE = page_json("🚩 1 báo cáo gần nhất — trang 1/2\n\n#5 · …",
                 [[{"text": "⚠️ Phạt #5", "action": "pen", "id": 5}, {"text": "✅ Bỏ qua #5", "action": "dismiss", "id": 5}],
                  [{"text": "➡️ Xem thêm", "action": "page", "id": 1}]])
PAGE_AFTER = page_json("🚩 1 báo cáo gần nhất — trang 1/2\n\n#5 · … ⚠️ đã phạt",
                       [[{"text": "↩️ Gỡ phạt #5", "action": "unpen", "id": 5}]])


def _need(ob, name):
    if not hasattr(ob, name):
        pytest.fail(f"ops_bot.{name} chưa có (OPSBOT2 spec 5)")
    return getattr(ob, name)


@pytest.fixture
def ob(monkeypatch):
    mod = load_ops_bot()
    mod.CFG = mod.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": TOOL, "OPS_DEFAULT_ENV": "staging"})
    fr = FakeRun()
    monkeypatch.setattr(mod, "run_cmd", fr)
    mod.fake = fr
    return mod


def _datas(markup):
    return [[b.callback_data for b in row] for row in markup.inline_keyboard]


def _labels(markup):
    return [[b.text for b in row] for row in markup.inline_keyboard]


# ---------------------------------------------------------------- config

def test_config_reads_the_tool_path_and_default_env():
    mod = load_ops_bot()
    c = mod.load_config({"ADMIN_TELEGRAM_ID": "1", "OPSREPORT_PATH": TOOL, "OPS_DEFAULT_ENV": "staging"})
    assert list(getattr(c, "opsreport", [])) == [TOOL]
    assert getattr(c, "default_env", None) == "staging"
    d = mod.load_config({"ADMIN_TELEGRAM_ID": "1", "OPS_BIN_DIR": "/b"})
    assert list(getattr(d, "opsreport", [])) == ["/b/opsreport"]
    assert getattr(d, "default_env", None) == "prod"


# ---------------------------------------------------------------- /metrics

def test_metrics_runs_the_report_tool_for_the_default_env(ob):
    ob.fake.answers[("staging", "metrics")] = (0, "📊 Số liệu kinh doanh 7 ngày (staging)\n• Công nợ: không có")
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_metrics")(u, ctx()))
    assert ob.fake.calls == [[TOOL, "staging", "metrics"]]
    assert u.message.replies[-1][0] == "📊 Số liệu kinh doanh 7 ngày (staging)\n• Công nợ: không có"


def test_metrics_with_an_env_argument(ob):
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_metrics")(u, ctx(["prod"])))
    assert ob.fake.calls == [[TOOL, "prod", "metrics"]]


@pytest.mark.parametrize("bad", ["Bad;rm", "ops", "../etc", "a" * 30])
def test_metrics_refuses_a_bad_env_without_running_anything(ob, bad):
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_metrics")(u, ctx([bad])))
    assert ob.fake.calls == []
    assert u.message.replies[-1][0] == f"Môi trường không hợp lệ: {bad}"


def test_metrics_tool_failure_is_explained(ob):
    ob.fake.answers[("staging", "metrics")] = (1, "loi DB")
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_metrics")(u, ctx()))
    assert u.message.replies[-1][0] == "Không lấy được số liệu (staging), mã 1.\nloi DB"


def test_strangers_get_nothing_from_metrics_or_baocao(ob):
    for name in ("cmd_metrics", "cmd_baocao"):
        u = ops_update(999)
        run(_need(ob, name)(u, ctx()))
        assert u.message.replies == []
    assert ob.fake.calls == []


# ---------------------------------------------------------------- /baocao

def test_baocao_builds_buttons_with_env_in_the_callback(ob):
    ob.fake.answers[("staging", "reports", "--page", "0")] = (0, PAGE)
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_baocao")(u, ctx()))
    assert ob.fake.calls == [[TOOL, "staging", "reports", "--page", "0"]]
    text, markup = u.message.replies[-1]
    assert text == json.loads(PAGE)["text"]
    assert _datas(markup) == [["rpt:staging:pen:5", "rpt:staging:dismiss:5"], ["rpt:staging:page:1"]]
    assert _labels(markup) == [["⚠️ Phạt #5", "✅ Bỏ qua #5"], ["➡️ Xem thêm"]]


def test_baocao_without_buttons_sends_no_keyboard(ob):
    ob.fake.answers[("staging", "reports", "--page", "0")] = (0, page_json("📭 Chưa có báo cáo nào từ trang chia sẻ.", []))
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_baocao")(u, ctx()))
    assert u.message.replies[-1] == ("📭 Chưa có báo cáo nào từ trang chia sẻ.", None)


def test_baocao_broken_output_is_explained(ob):
    ob.fake.answers[("staging", "reports", "--page", "0")] = (0, "Traceback ...")
    u = ops_update(ADMIN)
    run(_need(ob, "cmd_baocao")(u, ctx()))
    assert u.message.replies[-1][0] == "Không lấy được báo cáo (staging), mã 0."


# ---------------------------------------------------------------- rpt: buttons (R11)

def _tap(ob, data, uid=ADMIN):
    u, q = cb_update(uid, data)
    run(_need(ob, "on_report_callback")(u, ctx()))
    return q


def test_unpen_runs_the_action_then_refreshes_the_page(ob):
    ob.fake.answers[("staging", "report-action", "unpen", "5")] = (
        0, json.dumps({"ok": True, "text": "↩️ Đã gỡ phạt báo cáo #5 cho môi giới 8101: còn 0 lượt phạt."}))
    ob.fake.answers[("staging", "reports", "--page", "0")] = (0, PAGE_AFTER)
    q = _tap(ob, "rpt:staging:unpen:5")
    assert ob.fake.calls == [[TOOL, "staging", "report-action", "unpen", "5"], [TOOL, "staging", "reports", "--page", "0"]]
    assert q.answers == [("↩️ Đã gỡ phạt báo cáo #5 cho môi giới 8101: còn 0 lượt phạt.", False)]
    text, markup = q.edits[-1]
    assert text == json.loads(PAGE_AFTER)["text"]
    assert _datas(markup) == [["rpt:staging:unpen:5"]]


def test_tap_twice_second_answer_is_an_alert_from_the_db_result(ob):
    replies = iter([(0, json.dumps({"ok": True, "text": "Đã phạt môi giới."})),
                    (0, json.dumps({"ok": False, "text": "Báo cáo đã xử lý hoặc không thể phạt."}))])
    calls = []

    def fake(argv, timeout=None):
        calls.append(list(argv))
        return next(replies) if argv[2] == "report-action" else (0, PAGE_AFTER)
    ob.run_cmd = fake
    q1 = _tap(ob, "rpt:staging:pen:5")
    q2 = _tap(ob, "rpt:staging:pen:5")
    assert q1.answers == [("Đã phạt môi giới.", False)]
    assert q2.answers == [("Báo cáo đã xử lý hoặc không thể phạt.", True)]
    assert [c[2] for c in calls].count("report-action") == 2      # both taps reach the DB; no memory in RAM


def test_page_button_edits_the_message(ob):
    ob.fake.answers[("staging", "reports", "--page", "1")] = (0, PAGE_AFTER)
    q = _tap(ob, "rpt:staging:page:1")
    assert ob.fake.calls == [[TOOL, "staging", "reports", "--page", "1"]]
    assert q.edits[-1][0] == json.loads(PAGE_AFTER)["text"]


def test_buttons_of_two_envs_run_against_their_own_env(ob):
    _tap(ob, "rpt:prod:dismiss:7")
    _tap(ob, "rpt:staging:dismiss:7")
    assert [c[1] for c in ob.fake.calls if c[2] == "report-action"] == ["prod", "staging"]


@pytest.mark.parametrize("data", ["rpt:staging:unpen:abc", "rpt:Bad:pen:1", "rpt:staging:drop:1", "rpt:ops:pen:1",
                                  "rpt:staging:pen:", "rpt:staging:pen:1:extra", "rpt:unpen:5"])
def test_malformed_or_old_format_buttons_run_nothing(ob, data):
    q = _tap(ob, data)
    assert ob.fake.calls == []
    assert q.answers == [("Nút không hợp lệ.", False)]


def test_a_strangers_tap_runs_nothing_and_answers_nothing(ob):
    q = _tap(ob, "rpt:staging:unpen:5", uid=999)
    assert ob.fake.calls == [] and q.answers == [] and q.edits == []


def test_tap_after_reload_still_works(ob, monkeypatch):
    fresh = load_ops_bot("ops_bot_opsbot2_reloaded")
    fresh.CFG = fresh.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": TOOL})
    fr = FakeRun({("staging", "report-action", "dismiss", "5"): (0, json.dumps({"ok": True, "text": "Đã bỏ qua báo cáo."}))})
    monkeypatch.setattr(fresh, "run_cmd", fr)
    q = _tap(fresh, "rpt:staging:dismiss:5")
    assert fr.calls[0] == [TOOL, "staging", "report-action", "dismiss", "5"]
    assert q.answers == [("Đã bỏ qua báo cáo.", False)]


# ---------------------------------------------------------------- wiring

def test_commands_and_report_callback_are_registered_before_the_generic_callback():
    src = OPS_SRC.read_text(encoding="utf-8")
    assert re.search(r'\(\s*"metrics"\s*,\s*cmd_metrics\s*\)', src), "build_app chưa đăng ký /metrics"
    assert re.search(r'\(\s*"baocao"\s*,\s*cmd_baocao\s*\)', src), "build_app chưa đăng ký /baocao"
    m = re.search(r'CallbackQueryHandler\(\s*on_report_callback\s*,\s*pattern\s*=\s*r?["\']\^rpt:["\']\s*\)', src)
    assert m, "chưa có CallbackQueryHandler(on_report_callback, pattern=r'^rpt:')"
    generic = src.index("CallbackQueryHandler(on_callback)")
    assert m.start() < generic, "on_report_callback phải đăng ký trước on_callback (không pattern)"


def test_help_lists_the_new_commands(ob):
    u = ops_update(ADMIN)
    run(ob.cmd_help(u, None))
    text = u.message.replies[-1][0]
    assert "/metrics" in text and "/baocao" in text and "/admin" in text


def test_ops_bot_still_imports_nothing_of_truenest():
    src = OPS_SRC.read_text(encoding="utf-8")
    for mod in ("core", "db", "tgkit", "webapp", "account"):
        assert not re.search(rf"^\s*(?:from|import)\s+{mod}\b", src, re.M), mod
