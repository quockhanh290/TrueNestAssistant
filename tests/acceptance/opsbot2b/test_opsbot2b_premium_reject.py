"""OPSBOT2b spec 15.11 (Khanh quyết 21/11, ý 4): reject a Premium request — shared rule, CLI premium-reject, ops bot /reject.

RED on main (reason): account/admin_billing.py has no reject_premium; decide_premium_request has no `decided_now` and its
UPDATE is unconditional (two rejections at once both "win"; approve and reject racing both win); ops_report has no
premium-reject; ops_bot has no cmd_reject.
"""
import json
import time

import pytest

from opsbot2b_harness import (BROKER, DAY, FakeRun, Race, broker_row, dump, load_ops_bot, need, ops_ctx, ops_update,
                              outbox_rows, run)

REJECT_NOTICE = ("Chị ơi, em chưa xác nhận được chuyển khoản cho gói Premium 💎. Chị kiểm tra lại giúp em, "
                 "hoặc gửi lại yêu cầu bằng /premium nhé.")


def ab():
    return need("account.admin_billing")


def _request(path, pronoun="chị"):
    import db
    db.update_broker(BROKER, path=path, pronoun=pronoun)
    return db.create_premium_request(BROKER, "premium", path=path)


def _status(path, rid):
    import sqlite3
    conn = sqlite3.connect(path)
    try:
        return conn.execute("SELECT status FROM premium_requests WHERE id=?", (rid,)).fetchone()[0]
    finally:
        conn.close()


# ---------------------------------------------------------------- shared rule

def test_reject_premium_closes_the_request_and_tells_the_broker(dbp):
    import db
    rid = _request(dbp)
    r = need("account.admin_billing", "reject_premium")(BROKER, path=dbp)
    assert (r["ok"], r["kind"], r["text"]) == (True, "rejected", f"Đã từ chối yêu cầu Premium của {BROKER}.")
    assert r["notice"] == {"broker_id": BROKER, "parse_mode": None, "text": REJECT_NOTICE}
    assert _status(dbp, rid) == "rejected"
    assert db.get_tier(BROKER, path=dbp) == "free"


def test_reject_premium_twice_tells_the_broker_once(dbp):
    _request(dbp)
    fn = need("account.admin_billing", "reject_premium")
    fn(BROKER, path=dbp)
    r = fn(BROKER, path=dbp)
    assert (r["ok"], r["kind"], r["notice"]) == (False, "no_request", None)
    assert r["text"] == "Môi giới này không có yêu cầu Premium nào đang chờ."


def test_two_simultaneous_rejections_tell_the_broker_once(dbp, monkeypatch):
    _request(dbp)
    fn = need("account.admin_billing", "reject_premium")
    race = Race().install(monkeypatch, "premium_requests")
    a, b = race.run(lambda: fn(BROKER, path=dbp), lambda: fn(BROKER, path=dbp))
    assert len([x for x in (a, b) if x["notice"]]) == 1
    loser = a if not a["ok"] else b
    assert (loser["kind"], loser["text"]) == ("already_decided", "Yêu cầu này đã được xử lý rồi.")


def test_approve_and_reject_racing_only_one_side_wins(dbp, monkeypatch):
    import db
    rid = _request(dbp)
    mod = ab()
    need("account.admin_billing", "reject_premium")
    before = time.time()
    race = Race().install(monkeypatch, "premium_requests")
    ap, rj = race.run(lambda: mod.approve_premium(BROKER, "premium", path=dbp),
                      lambda: mod.reject_premium(BROKER, path=dbp))
    assert race.met == 2, "harness: both sides must have read the pending request"
    assert [ap["ok"], rj["ok"]].count(True) == 1, f"approve ok={ap['ok']} reject ok={rj['ok']}"
    assert len([x for x in (ap, rj) if x["notice"]]) == 1
    if ap["ok"]:
        assert _status(dbp, rid) == "approved"
        assert (broker_row(dbp, BROKER)["tier_expires_at"] - before) / DAY == pytest.approx(30, abs=0.01)
        assert rj["kind"] == "already_decided"
    else:
        assert _status(dbp, rid) == "rejected"
        assert db.get_tier(BROKER, path=dbp) == "free", "the losing approve granted Premium anyway"
        assert ap["kind"] == "already_decided"


def test_two_simultaneous_decide_rejections_decide_once(dbp, monkeypatch):
    import db
    rid = _request(dbp)
    race = Race().install(monkeypatch, "premium_requests")
    a, b = race.run(lambda: db.decide_premium_request(rid, False, path=dbp),
                    lambda: db.decide_premium_request(rid, False, path=dbp))
    assert sorted([bool(a.get("decided_now")), bool(b.get("decided_now"))]) == [False, True]


@pytest.mark.parametrize("target,kind,text", [
    (BROKER, "no_request", "Môi giới này không có yêu cầu Premium nào đang chờ."),
    (123456789, "no_broker", "Không tìm thấy broker này."),
])
def test_reject_premium_refusals_change_nothing(dbp, target, kind, text):
    before = dump(dbp)
    r = need("account.admin_billing", "reject_premium")(target, path=dbp)
    assert (r["ok"], r["kind"], r["text"], r["notice"]) == (False, kind, text, None)
    assert dump(dbp) == before


def test_a_rejected_broker_can_ask_again_and_be_approved(dbp):
    import db
    _request(dbp)
    mod = ab()
    need("account.admin_billing", "reject_premium")(BROKER, path=dbp)
    db.create_premium_request(BROKER, "premium", path=dbp)
    r = mod.approve_premium(BROKER, "premium", path=dbp)
    assert (r["ok"], r["kind"]) == (True, "approved")
    assert db.get_tier(BROKER, path=dbp) == "premium"


def test_pending_list_offers_the_reject_command(dbp):
    _request(dbp)
    t = need("account.admin_billing", "pending_premium_text")(path=dbp)
    assert f"/approve {BROKER} premium · /reject {BROKER}" in t


# ---------------------------------------------------------------- CLI

def _cli(capsys, *argv):
    main = need("tgkit.ops_report", "main")
    capsys.readouterr()
    rc = main(["--env", "staging", *argv])
    return rc, capsys.readouterr().out.strip()


def test_cli_premium_reject_twice_queues_one_notice(dbp, wire, capsys):
    _request(dbp)
    rc1, out1 = _cli(capsys, "premium-reject", str(BROKER))
    rc2, out2 = _cli(capsys, "premium-reject", str(BROKER))
    assert (rc1, rc2) == (0, 0), out1
    first, second = json.loads(out1), json.loads(out2)
    assert (first["ok"], first["kind"]) == (True, "rejected")
    assert (second["ok"], second["kind"]) == (False, "no_request")
    assert "notice" not in first
    rows = outbox_rows(dbp, "admin_action_notice")
    assert [(r["payload"]["broker_id"], r["payload"]["text"]) for r in rows] == [(BROKER, REJECT_NOTICE)]
    assert wire.calls == []


def test_cli_premium_reject_with_a_bad_id_exits_2_and_touches_nothing(dbp, wire, capsys):
    _request(dbp)
    rc_ok, _ = _cli(capsys, "premium-reject", "123456789")
    assert rc_ok == 0, "premium-reject chưa có (OPSBOT2b spec 15.11)"
    before = dump(dbp)
    rc, _ = _cli(capsys, "premium-reject", "81o1")
    assert rc == 2
    assert dump(dbp) == before


# ---------------------------------------------------------------- ops bot /reject

ADMIN_OPS = 4242
TOOL = "/x/opsreport"


@pytest.fixture
def ob(monkeypatch):
    mod = load_ops_bot("ops_bot_opsbot2b_reject")
    mod.CFG = mod.load_config({"ADMIN_TELEGRAM_ID": str(ADMIN_OPS), "OPSREPORT_PATH": TOOL,
                               "OPS_DEFAULT_ENV": "staging"})
    fr = FakeRun()
    monkeypatch.setattr(mod, "run_cmd", fr)
    mod.fake = fr
    return mod


def _cmd_reject(ob):
    if not hasattr(ob, "cmd_reject"):
        pytest.fail("ops_bot.cmd_reject chưa có (OPSBOT2b spec 15.11)")
    return ob.cmd_reject


def test_reject_command_runs_the_tool_and_replies_its_text(ob):
    ob.fake.answers[("prod", "premium-reject", "8101")] = (
        0, json.dumps({"ok": True, "kind": "rejected", "text": "Đã từ chối yêu cầu Premium của 8101."},
                      ensure_ascii=False))
    u, m = ops_update(ADMIN_OPS)
    run(_cmd_reject(ob)(u, ops_ctx(["prod", "8101"])))
    assert ob.fake.calls == [[TOOL, "prod", "premium-reject", "8101"]]
    assert m.replies[-1][0] == "Đã từ chối yêu cầu Premium của 8101."


@pytest.mark.parametrize("args,reply", [
    ([], "ID không hợp lệ."),
    (["81o1"], "ID không hợp lệ."),
    (["ops", "8101"], "Môi trường không hợp lệ: ops"),
])
def test_bad_reject_arguments_run_nothing(ob, args, reply):
    u, m = ops_update(ADMIN_OPS)
    run(_cmd_reject(ob)(u, ops_ctx(args)))
    assert ob.fake.calls == []
    assert m.replies[-1][0] == reply


def test_a_stranger_gets_nothing_from_reject(ob):
    u, m = ops_update(5151)
    run(_cmd_reject(ob)(u, ops_ctx(["8101"])))
    assert ob.fake.calls == [] and m.replies == []


def test_build_app_registers_reject_and_help_lists_it(ob):
    from telegram.ext import CommandHandler
    _cmd_reject(ob)
    app = ob.build_app("123456:TEST_TOKEN_opsbot2b_aaaaaaaaaaaaaaaaaaaa")
    commands = {c for g in app.handlers for h in app.handlers[g] if isinstance(h, CommandHandler) for c in h.commands}
    assert "reject" in commands
    u, m = ops_update(ADMIN_OPS)
    run(ob.cmd_help(u, None))
    assert "/reject" in m.replies[-1][0]
