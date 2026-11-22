"""OPSACT turn 2, spec 2.5: the act: buttons in the ops bot.

RED on main (reason): build_app has no act: handler, so the generic handler eats the button.
The handler is found through build_app, so its name is free. subprocess.run is the fake, with stdout and stderr
kept apart, so the real run_act (and the untouched run_cmd) are what runs.
"""
import json
import re
import subprocess
from types import SimpleNamespace

import pytest

from opsact_r2_harness import ACTIONS, ADMIN, BROKER, BUTTONS, STRANGER, load_ops_bot, ops_cb, run

TOOL = "/x/opsreport"
FAKE_TOKEN = "123456789:TEST_TOKEN_opsact_r2_aaaaaaaaaaaaaaaaaaaa"
CALLBACK = re.compile(r"^act:([a-z][a-z0-9]{0,20}):(\d{1,12}):([a-z0-9_.]{1,20})$")
ORIGINAL = "🧾 Bill của Lan Anh đã chờ 30 giờ, số phí 1.234.567đ."


class Answer:
    def __init__(self):
        self.calls = []
        self.kw = []
        self.rc = 0
        self.err = ""
        self.boom = None
        self.out = json.dumps({"ok": True, "kind": "back", "text": ORIGINAL, "buttons": []}, ensure_ascii=False)

    def __call__(self, argv, **kw):
        self.calls.append(list(argv) if isinstance(argv, list) else argv)
        self.kw.append(kw)
        if self.boom:
            raise self.boom
        return completed(kw, self.rc, self.out, self.err)


def completed(kw, rc, out, err):
    if not (kw.get("text") or kw.get("universal_newlines") or kw.get("encoding") or kw.get("errors")):
        out, err = out.encode("utf-8"), err.encode("utf-8")
    return SimpleNamespace(returncode=rc, stdout=out, stderr=err)


@pytest.fixture
def ob(no_network, monkeypatch):
    mod = load_ops_bot("ops_bot_opsact_r2_acc")
    mod.CFG = mod.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN), "OPSREPORT_PATH": TOOL, "OPS_DEFAULT_ENV": "staging"})
    mod.fake = Answer()
    monkeypatch.setattr(subprocess, "run", mod.fake)
    return mod


def route(ob, data):
    """The callback Telegram would reach: the first callback-query handler whose pattern matches."""
    from telegram.ext import CallbackQueryHandler
    app = ob.build_app(FAKE_TOKEN)
    for group in sorted(app.handlers):
        for h in app.handlers[group]:
            if not isinstance(h, CallbackQueryHandler):
                continue
            if h.pattern is None or (h.pattern(data) if callable(h.pattern) else h.pattern.match(data)):
                return h.callback
    return None


def act_handler(ob, data="act:staging:1:confirm"):
    fn = route(ob, data)
    if fn is None or getattr(fn, "__name__", "") == "on_callback":
        pytest.fail("OPSACT r2: act: button chưa có handler trước handler chung")
    return fn


def tap(ob, data, uid=ADMIN, handler=None):
    fn = handler or act_handler(ob, data)
    update, q = ops_cb(uid, data)
    q.message.text = ORIGINAL
    q.message.reply_markup = "ORIGINAL-KEYBOARD"
    run(fn(update, SimpleNamespace(args=[], bot=None, user_data={}, bot_data={})))
    return q


def board(markup):
    if markup is None:
        return []
    data = markup.to_dict() if hasattr(markup, "to_dict") else markup
    return [[(b["text"], b["callback_data"]) for b in row] for row in data["inline_keyboard"]]


def test_act_buttons_are_routed_before_the_generic_handler(ob):
    act = act_handler(ob)
    for data, name in (("bill:staging:confirm:deal:x", "on_bill_callback"), ("rpt:staging:pen:1", "on_report_callback"),
                       ("ok:abcdef", "on_callback"), ("no:abcdef", "on_callback")):
        got = route(ob, data)
        assert got.__name__ == name
        assert got is not act


@pytest.mark.parametrize("env,aid,code", [("staging", "7", "confirm"), ("prod", "12", "confirm.ok"),
                                          ("staging", "3", "back"), ("demo2", "9", "dismiss"),
                                          ("a" * 21, "9" * 12, "c" * 17 + ".ok")])
def test_a_tap_runs_opsreport_with_an_argument_list(ob, env, aid, code):
    data = f"act:{env}:{aid}:{code}"
    assert len(data.encode()) <= 64
    tap(ob, data)
    assert ob.fake.calls == [[TOOL, env, "act", aid, code, "--actor", str(ADMIN)]]


def test_actor_is_the_person_who_tapped(ob):
    ob.CFG = ob.load_config({"ADMIN_TELEGRAM_ID": "555", "OPSREPORT_PATH": TOOL})
    tap(ob, "act:staging:7:confirm", uid=555)
    assert ob.fake.calls == [[TOOL, "staging", "act", "7", "confirm", "--actor", "555"]]


def test_argv_reaches_subprocess_without_a_shell(ob, monkeypatch):
    q = tap(ob, "act:staging:7:confirm.ok")
    assert len(ob.fake.calls) == 1
    argv, kw = ob.fake.calls[0], ob.fake.kw[0]
    assert kw.get("timeout"), "run_act needs a timeout"
    assert argv == [TOOL, "staging", "act", "7", "confirm.ok", "--actor", str(ADMIN)]
    assert not kw.get("shell")
    assert q.edits and q.edits[-1][0] == ORIGINAL


@pytest.mark.parametrize("ok,kind", [(True, "confirm"), (True, "back"), (False, "expired"), (False, "bad_action")])
def test_the_same_message_is_edited_with_text_and_buttons(ob, ok, kind):
    text = "Gửi câu này?\n<b>Hà</b> _A_ & [x](http://x)"
    rows = [[["Xác nhận", "act:staging:7:confirm.ok"], ["Hủy", "act:staging:7:back"]],
            [["Bỏ qua", "act:staging:7:dismiss"]]]
    ob.fake.out = json.dumps({"ok": ok, "kind": kind, "text": text, "buttons": rows}, ensure_ascii=False)
    q = tap(ob, "act:staging:7:confirm")
    assert len(q.edits) == 1
    got, kw = q.edits[0]
    assert got == text
    assert kw.get("parse_mode") is None
    assert board(kw.get("reply_markup")) == [[tuple(b) for b in row] for row in rows]
    assert q.answers, "the tap must be answered"
    assert q.message.replies == [], "edit this message, do not post a new one"


@pytest.mark.parametrize("ok,kind", [(True, "done"), (True, "dismissed"), (False, "already")])
def test_no_buttons_in_the_result_removes_the_buttons(ob, ok, kind):
    text = ORIGINAL + "\n✓ Đã xếp gửi · 00:30 22/11"
    ob.fake.out = json.dumps({"ok": ok, "kind": kind, "text": text, "buttons": []}, ensure_ascii=False)
    q = tap(ob, "act:staging:7:confirm.ok")
    assert [t for t, _ in q.edits] == [text]
    assert board(q.edits[0][1].get("reply_markup")) == []


@pytest.mark.parametrize("rc,out", [
    (1, "Traceback (most recent call last): boom"),
    (2, ""),
    (124, "het gio sau 60s"),
    (0, ""),
    (0, "not json"),
    (0, "{\"ok\": true"),
    (0, "[]"),
    (0, "null"),
    (0, "{\"ok\": true, \"kind\": \"done\"}"),
    (1, "{\"ok\": true, \"kind\": \"done\", \"text\": \"x\", \"buttons\": []}"),
])
def test_a_broken_tool_is_reported_and_the_buttons_stay(ob, rc, out):
    ob.fake.rc, ob.fake.out = rc, out
    q = tap(ob, "act:staging:7:confirm.ok")
    message = f"Không chạy được (staging), mã {rc}."
    said = [a for a, _ in q.answers] + [t for t, _ in q.message.replies] + [t for t, _ in q.edits]
    assert any(message in (s or "") for s in said), said
    for _, kw in q.edits:
        assert kw.get("reply_markup") == "ORIGINAL-KEYBOARD", "the buttons must stay"


def test_env_ops_is_refused(ob):
    act_handler(ob)
    q = tap(ob, "act:ops:7:confirm")
    assert ob.fake.calls == []
    assert q.edits == [], "a refused button leaves the message alone"


@pytest.mark.parametrize("data", [
    "act:", "act:staging", "act:staging:7", "act:staging:7:", "act:staging:x:confirm", "act:staging:-1:confirm",
    "act:Staging:7:confirm", "act:1env:7:confirm", "act:" + "a" * 22 + ":7:confirm",
    "act:staging:" + "9" * 13 + ":confirm", "act:staging:7:" + "c" * 21, "act:staging:7:CONFIRM",
    "act:staging:7:confirm;id", "act:staging:7:confirm extra", "act:staging:7:--force", "act:../x:7:confirm",
])
def test_a_malformed_button_runs_nothing(ob, data):
    act_handler(ob)
    assert not CALLBACK.match(data)
    tap(ob, data, handler=route(ob, data))
    assert ob.fake.calls == []


@pytest.mark.parametrize("code", ["dismiss", "confirm", "confirm.ok"])
def test_only_the_admin_can_tap(ob, code):
    q = tap(ob, f"act:staging:7:{code}", uid=STRANGER)
    assert ob.fake.calls == []
    assert q.edits == [] and q.message.replies == [] and q.answers == []


@pytest.mark.parametrize("signal,code", ACTIONS)
def test_every_real_callback_fits_64_bytes(w, signal, code):
    """Longest env (21), longest id (12 digits), every code the product makes."""
    w.use_env("a" * 21)
    w.seed(signal)
    row, _, sent = w.raised(signal)
    big = 999999999999
    w.sql("UPDATE ops_alerts SET id=? WHERE id=?", (big, row["id"]))
    asked = w.press(big, code)["buttons"]
    back = w.press(big, "back")["buttons"]
    data = [b[1] for rows in (sent, asked, back) for line in rows for b in line]
    assert len(data) == 2 * len(BUTTONS[signal]) + 2
    for d in data:
        assert len(d.encode()) <= 64 and CALLBACK.match(d), d


def test_from_alert_to_outbox_through_the_ops_bot(w, ob, monkeypatch):
    """scan -> tap -> Xác nhận, with the real CLI main in place of the opsreport process."""
    _, aid, text, buttons = w.ready("premium_due")

    def opsreport(argv, **kw):
        assert argv[:2] == [TOOL, "staging"]
        rc, out, err = w.cli(*argv[2:])
        return completed(kw, rc, out + "\n", err + "WARNING noise from the app\n")

    monkeypatch.setattr(subprocess, "run", opsreport)
    q = tap(ob, buttons[0][0][1])
    asked, kw = q.edits[-1]
    assert "gói Premium của anh hết hạn ngày 24/11/2026" in asked
    yes = board(kw["reply_markup"])[0][0]
    assert yes == ("Xác nhận", f"act:staging:{aid}:remind.ok")
    assert w.notices() == []
    q = tap(ob, yes[1])
    assert q.edits[-1][0].startswith("[Bản thử] " + text) and "Đã xếp gửi" in q.edits[-1][0]
    assert [n["broker_id"] for n in w.notices()] == [BROKER]


# ---------------------------------------------------------------- run_act (spec 2.5)

def run_act(ob):
    if not hasattr(ob, "run_act"):
        pytest.fail("OPSACT r2: ops_bot.run_act chưa có")
    return ob.run_act


def result(text, buttons=()):
    return json.dumps({"ok": True, "kind": "back", "text": text, "buttons": list(buttons)}, ensure_ascii=False)


@pytest.mark.parametrize("rc,size,err", [(0, 10, ""), (0, 10, "WARNING x\n"), (0, 9000, "WARNING x\n"),
                                         (1, 9000, "Traceback: boom")])
def test_run_act_returns_code_and_untouched_stdout(ob, rc, size, err):
    fn = run_act(ob)
    out = "  " + result("x" * size + " token=abc " + FAKE_TOKEN) + "\n"
    ob.fake.rc, ob.fake.out, ob.fake.err = rc, out, err
    argv = [TOOL, "staging", "act", "7", "back", "--actor", str(ADMIN)]
    assert tuple(fn(argv)) == (rc, out)
    assert ob.fake.calls == [argv] and not ob.fake.kw[0].get("shell")


@pytest.mark.parametrize("err", ["WARNING: something\n", "{\"not\": \"the result\"}", "x" * 20000])
def test_stderr_does_not_spoil_the_result(ob, err):
    ob.fake.err = err
    q = tap(ob, "act:staging:7:back")
    assert [t for t, _ in q.edits] == [ORIGINAL]


def test_json_longer_than_the_reply_limit_is_still_read(ob):
    rows = [[["Xác nhận", "act:staging:7:confirm.ok"]]]
    text = "đầu tin " + "x" * (ob.MAX_REPLY * 2)
    ob.fake.out, ob.fake.err = result(text, rows), "WARNING x"
    q = tap(ob, "act:staging:7:confirm")
    assert len(q.edits) == 1
    shown, kw = q.edits[0]
    assert shown == ob.clip(text)
    assert board(kw.get("reply_markup")) == [[("Xác nhận", "act:staging:7:confirm.ok")]]


def test_long_buttons_do_not_cut_the_json(ob):
    rows = [[["Nút " + "n" * 100, "act:staging:7:dismiss"]] for _ in range(50)]
    ob.fake.out = result(ORIGINAL, rows)
    assert len(ob.fake.out) > ob.MAX_REPLY
    q = tap(ob, "act:staging:7:back")
    assert [t for t, _ in q.edits] == [ORIGINAL]
    assert len(board(q.edits[0][1]["reply_markup"])) == 50


@pytest.mark.parametrize("secret", ["ghi chú token=bimatbimat hết", "lộ " + FAKE_TOKEN])
def test_the_shown_text_is_redacted(ob, secret):
    ob.fake.out = result(secret)
    q = tap(ob, "act:staging:7:back")
    assert [t for t, _ in q.edits] == [ob.redact(secret)]
    assert ob.redact(secret) != secret


def test_redaction_happens_before_cutting(ob):
    text = "x" * (ob.MAX_REPLY - 25) + " " + FAKE_TOKEN + " đuôi"
    ob.fake.out = result(text)
    q = tap(ob, "act:staging:7:back")
    assert [t for t, _ in q.edits] == [ob.clip(ob.redact(text))]
    assert "TEST_TOKEN" not in q.edits[0][0] and "123456789:" not in q.edits[0][0]


@pytest.mark.parametrize("boom", [subprocess.TimeoutExpired("opsreport", 60), FileNotFoundError("no opsreport")],
                         ids=["timeout", "missing"])
def test_a_tool_that_cannot_run_keeps_the_buttons(ob, boom):
    ob.fake.boom = boom
    q = tap(ob, "act:staging:7:back")
    said = [a for a, _ in q.answers] + [t for t, _ in q.message.replies] + [t for t, _ in q.edits]
    assert any("Không chạy được (staging), mã " in (s or "") for s in said), said
    assert all(kw.get("reply_markup") == "ORIGINAL-KEYBOARD" for _, kw in q.edits)


def test_stderr_is_never_shown(ob):
    ob.fake.rc, ob.fake.out, ob.fake.err = 1, "", "boom " + FAKE_TOKEN
    q = tap(ob, "act:staging:7:back")
    said = [a for a, _ in q.answers] + [t for t, _ in q.message.replies] + [t for t, _ in q.edits]
    assert said and all("boom" not in (s or "") and "TEST_TOKEN" not in (s or "") for s in said)


def test_run_cmd_is_unchanged(ob):
    """Regression: green before turn 2."""
    ob.fake.out, ob.fake.err = "kết quả " + FAKE_TOKEN, "cảnh báo"
    assert ob.run_cmd([TOOL, "staging", "report"]) == (0, "kết quả ***\ncảnh báo")
    ob.fake.out, ob.fake.err = "x" * (ob.MAX_REPLY + 9), ""
    assert ob.run_cmd([TOOL]) == (0, "x" * ob.MAX_REPLY + "\n... (cat bot, 9 ky tu nua)")
