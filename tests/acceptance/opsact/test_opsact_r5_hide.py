"""OPSACT turn 5: Ẩn căn / Hiện lại (C08) on the bot and as the shared function (spec-5 section 3).

ACCEPTANCE FILE: written by the gate. Do not edit, skip or xfail.
"""
import re

import pytest

from opsact_r2_harness import ADMIN, BROKER, HOUR, STRANGER, BeforeSQL
from opsact_r5_harness import buttons_of, codes, need5, r5  # noqa: F401


# REDFIX4 13/12: since LISTINGHIST (0ee5a646, 06/12) set_listing_status writes listing_change_ctx right before its
# guarded UPDATE, in the same transaction; that write takes the SQLite write lock, so a "concurrent" change injected
# at the UPDATE from the same thread waited on that lock ("database is locked"). The change now lands right before
# the first write of the transaction: still after every read/check, so a SELECT-then-UPDATE still cannot pass.
FIRST_WRITE = ("insert or replace into listing_change_ctx", "delete from listing_change_ctx", "update tg_listings")


def hide_fn():
    return need5("account.ops_signals_data", "hide_listing")


def show_fn():
    return need5("account.ops_signals_data", "show_listing")


def waiting(r5, status="submitted"):
    lid = r5.listing(status=status)
    r5.report(lid, age=30 * HOUR)
    row, _, buttons = r5.raise_one("report_wait")
    assert ("Ẩn căn", "hide") in codes(buttons, row["id"]), buttons
    return lid, row["id"]


# ------------------------------------------------------------------ the shared function

def test_hide_listing_refuses_a_non_admin_and_changes_nothing(r5):
    lid = r5.listing()
    got = hide_fn()(lid, "submitted", STRANGER, now=r5.t, path=r5.path)
    assert got["ok"] is False and got["kind"] == "not_admin"
    assert r5.status(lid) == "submitted" and r5.events(lid) == []
    rows = [a for a in r5.audit() if a["action"] == "hide"]
    assert rows and rows[-1]["ok"] == 0 and rows[-1]["actor_id"] == STRANGER


def test_hide_listing_is_conditional_on_the_status_seen(r5):
    lid = r5.listing(status="negotiating")
    got = hide_fn()(lid, "submitted", ADMIN, now=r5.t, path=r5.path)
    assert got["ok"] is False and got["kind"] == "changed"
    assert r5.status(lid) == "negotiating" and r5.events(lid) == []


def test_hide_listing_unknown_id_is_not_found(r5):
    got = hide_fn()("nope123", "submitted", ADMIN, now=r5.t, path=r5.path)
    assert got["ok"] is False and got["kind"] == "not_found"


def test_hide_then_show_records_events_and_restores_the_old_status(r5):
    lid = r5.listing(status="negotiating")
    assert hide_fn()(lid, "negotiating", ADMIN, now=r5.t, path=r5.path)["kind"] == "ok"
    assert r5.status(lid) == "expired"
    assert show_fn()(lid, "negotiating", ADMIN, now=r5.t, path=r5.path)["kind"] == "ok"
    assert r5.status(lid) == "negotiating"
    assert r5.events(lid) == [{"old_status": "negotiating", "new_status": "expired", "changed_by": "admin"},
                              {"old_status": "expired", "new_status": "negotiating", "changed_by": "admin"}]
    again = show_fn()(lid, "negotiating", ADMIN, now=r5.t, path=r5.path)
    assert again["ok"] is False and again["kind"] == "changed"
    assert len(r5.events(lid)) == 2


@pytest.mark.parametrize("bad", ["expired", "deleted", "bogus"])
def test_show_listing_refuses_a_hidden_or_unknown_restore_status(r5, bad):
    lid = r5.listing()
    assert hide_fn()(lid, "submitted", ADMIN, now=r5.t, path=r5.path)["kind"] == "ok"
    got = show_fn()(lid, bad, ADMIN, now=r5.t, path=r5.path)
    assert got["ok"] is False and got["kind"] == "bad_status"
    assert r5.status(lid) == "expired"


def test_hide_listing_cas_lives_in_the_update_itself(r5, monkeypatch):
    lid = r5.listing()
    BeforeSQL(monkeypatch, FIRST_WRITE,
              lambda: r5.sql("UPDATE tg_listings SET status='negotiating' WHERE id=?", (lid,)))
    got = hide_fn()(lid, "submitted", ADMIN, now=r5.t, path=r5.path)
    assert got["ok"] is False and got["kind"] == "changed"
    assert r5.status(lid) == "negotiating" and r5.events(lid) == []


# ------------------------------------------------------------------ the bot button

def test_hide_asks_first_and_not_admin_changes_nothing(r5):
    lid, aid = waiting(r5)
    denied = r5.act(aid, "hide", actor=STRANGER)
    assert denied["kind"] == "not_admin"
    asked = r5.act(aid, "hide")
    assert asked["kind"] == "confirm", asked
    assert r5.status(lid) == "submitted"


def test_hide_confirm_says_it_can_be_shown_again(r5):
    """Khanh 23/11: câu hỏi lại của riêng nút Ẩn căn là "Có thể Hiện lại sau." (có nút Hiện lại), không phải câu chung."""
    _, aid = waiting(r5)
    asked = r5.act(aid, "hide")
    assert asked["kind"] == "confirm", asked
    assert asked["text"].endswith("\n\nXác nhận «Ẩn căn»? Có thể Hiện lại sau."), asked["text"]
    assert "Không hoàn tác được." not in asked["text"]


def test_hide_done_once_with_undo_button_and_no_broker_message(r5):
    lid, aid = waiting(r5)
    out_before = r5.outbox_count()
    r5.act(aid, "hide")
    done = r5.act(aid, "hide.ok")
    assert done["ok"] is True and done["kind"] == "done", done
    assert r5.status(lid) == "expired"
    assert codes(buttons_of(done["buttons"]), aid) == [("Hiện lại", "unhide")]
    twice = r5.act(aid, "hide.ok")
    assert twice["kind"] == "already"
    assert r5.events(lid) == [{"old_status": "submitted", "new_status": "expired", "changed_by": "admin"}]
    assert r5.outbox_count() == out_before
    assert r5.notices() == []


def test_status_changed_between_seen_and_press_is_stale_and_changes_nothing(r5):
    lid, aid = waiting(r5)
    r5.act(aid, "hide")
    r5.sql("UPDATE tg_listings SET status='negotiating' WHERE id=?", (lid,))      # still live: condition holds
    got = r5.act(aid, "hide.ok")
    assert got["ok"] is False and got["kind"] == "stale", got
    assert r5.status(lid) == "negotiating" and r5.events(lid) == []
    assert r5.alert(aid)["status"] == "stale"


def test_status_changed_inside_the_press_is_stale(r5, monkeypatch):
    lid, aid = waiting(r5)
    r5.act(aid, "hide")
    BeforeSQL(monkeypatch, FIRST_WRITE,
              lambda: r5.sql("UPDATE tg_listings SET status='deposited' WHERE id=?", (lid,)))
    got = r5.act(aid, "hide.ok")
    assert got["kind"] == "stale", got
    assert r5.status(lid) == "deposited" and r5.events(lid) == []


def test_unhide_restores_the_status_seen_exactly_once(r5):
    lid, aid = waiting(r5, status="negotiating")
    out_before = r5.outbox_count()
    r5.act(aid, "hide")
    r5.act(aid, "hide.ok")
    back = r5.act(aid, "unhide")
    assert back["ok"] is True and back["kind"] == "undone", back
    # OPSLOG 06/12 (Khanh): the only button left is the one «Xem chi tiết» row -> /v3/admin/ops/<id>
    assert len(back["buttons"]) == 1 and len(back["buttons"][0]) == 1, back["buttons"]
    label, value = back["buttons"][0][0]
    assert label == "Xem chi tiết" and re.fullmatch(r"https://[^/]+(/[^/]+)*/v3/admin/ops/[^/]+", value["web_app"]["url"]), back["buttons"]
    assert r5.status(lid) == "negotiating"
    again = r5.act(aid, "unhide")
    assert again["kind"] == "already"
    assert r5.events(lid) == [{"old_status": "negotiating", "new_status": "expired", "changed_by": "admin"},
                              {"old_status": "expired", "new_status": "negotiating", "changed_by": "admin"}]
    assert r5.outbox_count() == out_before
    presses = [(l["action"], l["result"]) for l in r5.log() if l["alert_id"] == aid]
    assert ("unhide", "undone") in presses and len(presses) >= 4


def test_unhide_on_an_open_alert_is_bad_action(r5):
    lid, aid = waiting(r5)
    got = r5.act(aid, "unhide")
    assert got["kind"] == "bad_action"
    assert r5.status(lid) == "submitted"


def test_report_fake_also_offers_hide_after_revoke(r5):
    from db import share
    need5("account.ops_signals_data")
    lid = r5.listing()
    rid = r5.report(lid, age=2 * HOUR)
    assert share.approve_listing_report_penalty(rid, path=r5.path)
    row, _, buttons = r5.raise_one("report_fake")
    assert codes(buttons, row["id"]) == [("Hủy phạt", "revoke"), ("Ẩn căn", "hide"), ("Bỏ qua", "dismiss")]
    r5.act(row["id"], "hide")
    done = r5.act(row["id"], "hide.ok")
    assert done["kind"] == "done", done
    assert r5.status(lid) == "expired"
    assert r5.events(lid) == [{"old_status": "submitted", "new_status": "expired", "changed_by": "admin"}]
