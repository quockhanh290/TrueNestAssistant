"""OPSBOT2b spec 15.5: `python -m tgkit.ops_report --env E <premium-list|premium-approve|bill-confirm|bill-reject|deallog>`.

RED on main (reason): tgkit/ops_report.py has no such commands (argparse rejects them -> exit 2).
The CLI is what the ops bot runs for every tap, one process per tap; it never talks to Telegram itself: a broker
notice is queued once in the outbox (admin_action_notice) and the broker bot delivers it.
"""
import json
import os
import subprocess
import sys

import pytest

from opsbot2b_harness import BROKER, ROOT, add_audit, bill_tok, deal_row, dump, need, outbox_rows, seed_deal


def cli(capsys, *argv):
    main = need("tgkit.ops_report", "main")
    capsys.readouterr()
    rc = main(["--env", "staging", *argv])
    return rc, capsys.readouterr().out.strip()


def cli_json(capsys, *argv):
    rc, out = cli(capsys, *argv)
    assert rc == 0, f"exit {rc}: {out}"
    data = json.loads(out)
    assert "notice" not in data, "the broker notice must not leave the CLI"
    return data


def test_bill_confirm_twice_queues_one_broker_notice(dbp, wire, capsys):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    first = cli_json(capsys, "bill-confirm", deal, tok)
    second = cli_json(capsys, "bill-confirm", deal, tok)
    assert (first["ok"], first["kind"], first["text"]) == (True, "confirmed", "Đã xác nhận nhận tiền.")
    assert (second["ok"], second["kind"]) == (False, "already_paid")
    rows = outbox_rows(dbp, "admin_action_notice")
    assert [r["payload"]["broker_id"] for r in rows] == [BROKER]
    assert rows[0]["payload"]["text"].startswith("✅ Đã xác nhận thanh toán, cảm ơn ")
    assert deal_row(dbp, deal)["paid"] == 1
    assert wire.calls == [] and wire.photos == []


def test_bill_reject_does_not_mark_paid_and_queues_one_notice(dbp, wire, capsys):
    deal = seed_deal(dbp)
    tok = bill_tok(dbp, deal)
    first = cli_json(capsys, "bill-reject", deal, tok)
    second = cli_json(capsys, "bill-reject", deal, tok)
    assert (first["ok"], first["kind"]) == (True, "rejected")
    assert (second["ok"], second["kind"]) == (False, "already_rejected")
    assert len(outbox_rows(dbp, "admin_action_notice")) == 1
    assert deal_row(dbp, deal)["paid"] == 0


def test_premium_approve_twice_queues_one_notice(dbp, wire, capsys):
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    first = cli_json(capsys, "premium-approve", str(BROKER))
    second = cli_json(capsys, "premium-approve", str(BROKER), "premium")
    assert (first["ok"], first["kind"]) == (True, "approved")
    assert (second["ok"], second["kind"]) == (False, "already_active")
    rows = outbox_rows(dbp, "admin_action_notice")
    assert len(rows) == 1
    assert rows[0]["payload"]["parse_mode"] == "HTML"
    assert db.get_tier(BROKER, path=dbp) == "premium"


def test_premium_list_prints_the_pending_requests(dbp, wire, capsys):
    import db
    db.create_premium_request(BROKER, "premium", path=dbp)
    rc, out = cli(capsys, "premium-list")
    assert rc == 0
    assert out.startswith("⏳ Yêu cầu Premium đang chờ:")
    assert f"/approve {BROKER} premium" in out


def test_deallog_prints_the_log_and_changes_nothing(dbp, wire, capsys):
    deal = seed_deal(dbp)
    add_audit(dbp, deal)
    before = dump(dbp)
    rc, out = cli(capsys, "deallog")
    assert rc == 0
    assert out.startswith("📒 Nhật ký deal — 7 ngày")
    assert dump(dbp) == before
    assert outbox_rows(dbp) == []


@pytest.mark.parametrize("argv", [
    ("premium-approve", "81o1"),
    ("premium-approve", "1234567890123456"),
    ("bill-confirm", "deal;rm -rf"),
    ("bill-reject", "d" * 49),
    ("bill-confirm", "deal:x", "BAD!"),
    ("bill-reject", "deal:x", "a" * 11),
])
def test_bad_ids_exit_2_and_touch_nothing(dbp, wire, capsys, argv):
    need("tgkit.ops_report", "main")
    main_mod = need("tgkit.ops_report")
    # the command itself must exist: a valid id is accepted (otherwise exit 2 proves nothing)
    ok_argv = {"premium-approve": (argv[0], str(BROKER)), "bill-confirm": (argv[0], "deal:x"),
               "bill-reject": (argv[0], "deal:x")}[argv[0]]
    assert main_mod.main(["--env", "staging", *ok_argv]) == 0, f"{argv[0]} chưa có (OPSBOT2b spec 15.5)"
    before = dump(dbp)
    rc, _ = cli(capsys, *argv)
    assert rc == 2
    assert dump(dbp) == before


def test_the_cli_and_the_shared_rule_do_not_import_telegram(dbp):
    code = ("import sys; import tgkit.ops_report, account.admin_billing; "
            "print(sorted(m for m in sys.modules if m == 'telegram' or m.startswith('telegram.')))")
    env = dict(os.environ, BOT_DB_PATH=dbp, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env, capture_output=True, text=True,
                       timeout=60, encoding="utf-8")
    assert p.returncode == 0, p.stderr[-800:]
    assert p.stdout.strip() == "[]"
