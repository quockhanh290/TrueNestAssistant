"""BTNLOCK lượt 2a (24/11/2026): one shared button lock, broker bot. Spec: docs/specs/btnlock-r2-2026-11-24.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder.

Every question here is a message with its own text and keyboard (ask()); a tap that edits the message changes that same
message, as Telegram does, so a later tap sees the locked keyboard. A tap with the OLD callback data on the same message
stands for the Zalo/WA bridge or a leftover copy: the bridge rebuilds the callback with the original message id.
"""
from contextlib import closing

import pytest

import db
from db.core import connect
from btnlock_harness import (OTHER, OWNER, ask, button_data, h, labels, sends, tap_on, texts, toasts)  # noqa: F401

RF_TEXT = "Căn Toà Test đăng đã lâu. Căn còn trống không ạ?"


def _rf_question(h, lid):
    return ask(h, OWNER, RF_TEXT, [[("✅ Còn trống", f"rf:renew:{lid}")],
                                   [("🏠 Đã thuê", f"rf:rented:{lid}")],
                                   [("💸 Giảm giá", f"rf:discount:{lid}")],
                                   [("Bỏ qua", "rf:skip:")]])


def _refreshes(lid):
    with closing(connect()) as conn:
        return conn.execute("SELECT COUNT(*) FROM listing_refresh_log WHERE listing_id = ?", (lid,)).fetchone()[0]


# ---------------------------------------------------------------- A: rf:renew / rf:rented

def test_a_answer_keeps_only_the_chosen_button_and_choose_again(h):
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    assert labels(q) == ["✓ ✅ Còn trống", "↩ Chọn lại"], labels(q)
    assert "còn trống" in (q.msg.text or "").lower(), "the handler's own answer text stays"


def test_a_tapping_the_check_says_already_chosen_and_does_nothing(h):
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    before = _refreshes(lid)
    out = tap_on(h, q, button_data(q, "✓"))
    assert out == [], f"tapping ✓ must not edit or send: {out}"
    assert any("Đã chọn rồi" in t for t in toasts(h)), toasts(h)
    assert _refreshes(lid) == before


def test_a_old_renew_button_again_refreshes_nothing(h):
    """Measured 24/11: a second rf:renew ran refresh_listing again (log row + speed check that can alert the admin)."""
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    assert _refreshes(lid) == 1, "setup: the first tap logs one refresh"
    out = tap_on(h, q, f"rf:renew:{lid}")
    assert _refreshes(lid) == 1, "the old button ran the refresh again"
    assert sends(out) == [] and [e for e in out if e["kind"] in ("edit", "markup")] == []
    assert any("Đã chọn rồi" in t for t in toasts(h)), toasts(h)


def test_a_choose_again_within_10_minutes_restores_the_question_and_a_new_answer_counts(h):
    lid = h.listing()
    q = _rf_question(h, lid)
    original = labels(q)
    tap_on(h, q, f"rf:renew:{lid}")
    h.clock.advance(9 * 60)
    tap_on(h, q, button_data(q, "Chọn lại"))
    assert q.msg.text == RF_TEXT, f"the question text comes back: {q.msg.text!r}"
    assert labels(q) == original, labels(q)
    tap_on(h, q, f"rf:rented:{lid}")
    assert db.get_listing(lid)["status"] == "rented", "the new answer after Chọn lại must count"
    assert labels(q) == ["✓ 🏠 Đã thuê", "↩ Chọn lại"], labels(q)


def test_a_choose_again_after_10_minutes_is_refused(h):
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    answered = q.msg.text
    h.clock.advance(10 * 60 + 1)
    tap_on(h, q, button_data(q, "Chọn lại"))
    assert any("10 phút" in t for t in toasts(h)), toasts(h)
    assert q.msg.text == answered, "the question must not come back after 10 minutes"
    assert labels(q) == ["✓ ✅ Còn trống"], labels(q)
    out = tap_on(h, q, f"rf:rented:{lid}")
    assert db.get_listing(lid)["status"] != "rented" and sends(out) == []


def test_a_refused_answer_is_not_locked(h):
    lid = h.listing()
    from db import listing_rules
    listing_rules.change_listing_status(OWNER, lid, "deleted", source="bot")
    assert not listing_rules.usable_listing(OWNER, lid), "setup: the listing is gone"
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    assert not any(lbl.startswith("✓") for lbl in labels(q)), f"a refusal is not an answer: {labels(q)}"


def test_a_lock_belongs_to_the_message_not_the_button(h):
    """A NEW question about the same listing (a new message) is answered normally."""
    lid = h.listing()
    tap_on(h, _rf_question(h, lid), f"rf:renew:{lid}")
    h.clock.advance(3600)
    fresh = _rf_question(h, lid)
    tap_on(h, fresh, f"rf:rented:{lid}")
    assert db.get_listing(lid)["status"] == "rented"
    assert labels(fresh) == ["✓ 🏠 Đã thuê", "↩ Chọn lại"], labels(fresh)


# ---------------------------------------------------------------- B is never locked

def test_b_menu_buttons_are_not_locked(h):
    q = ask(h, OWNER, "Menu", [[("👥 Khách hàng", "menu:clients")]])
    first = tap_on(h, q, "menu:clients")
    assert first, "setup: the menu answers"
    second = tap_on(h, ask(h, OWNER, "Menu", [[("👥 Khách hàng", "menu:clients")]]), "menu:clients")
    again = tap_on(h, q, "menu:clients")
    assert again or second, "menus keep working"
    assert not any("rồi" in t for t in toasts(h)), f"a menu tap is not an answered question: {toasts(h)}"


# ---------------------------------------------------------------- G: client:xpostok (send) after the client:xpost preview
# Coordinator 24/11 (ux-broker-rest, Khanh item 8): client:xpost is now only a PREVIEW; the real send is
# client:xpostok:<cid>. That button comes with the ux-broker-rest merge: until then the two send tests below are SKIPPED
# (coordinator 24/11: no red test on main); they run again by themselves once the button exists. Codex must NOT build client:xpostok here.

def _has_xpostok():
    """True once the client:xpostok send button exists in the broker bot code (ux-broker-rest item 8)."""
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[3]
    # The lock registry in bot.py names client:xpostok too, so bot.py counts only its route (startswith), not the word.
    route = 'startswith("client:xpostok' in (root / "bot.py").read_text(encoding="utf-8", errors="ignore")
    handler = any("xpostok" in f.read_text(encoding="utf-8", errors="ignore")
                  for f in sorted((root / "broker_clients").glob("*.py")))
    return route or handler


_NEEDS_XPOSTOK = pytest.mark.skipif(not _has_xpostok(), reason="chờ ux-broker-rest mục 8 (nút client:xpostok)")


def _xpost_question(h):
    cid = h.client(name="Khách G")
    h.listing(uid=OTHER)
    q = ask(h, OWNER, "Chưa có tin khớp. Nhờ môi giới khác tìm giúp?",
            [[("📢 Gửi cho MG khác", f"client:xpostok:{cid}")], [("⬅️ Quay lại", f"client:{cid}:0:a:a")]])
    return cid, q


def _requests(uid):
    return [r for r in db.list_broker_requests(uid) if r["status"] in ("open", "matched")]


@_NEEDS_XPOSTOK
def test_g_sent_question_shows_only_sent_with_the_time(h):
    cid, q = _xpost_question(h)
    out = tap_on(h, q, f"client:xpostok:{cid}")
    assert len(_requests(OWNER)) == 1, f"setup: the request is posted: {texts(out)}"
    assert labels(q) == ["✓ Đã gửi 08:00"], labels(q)


@_NEEDS_XPOSTOK
def test_g_second_tap_sends_nothing(h):
    cid, q = _xpost_question(h)
    tap_on(h, q, f"client:xpostok:{cid}")
    assert len(_requests(OWNER)) == 1, "setup"
    h.flush_outbox() if hasattr(h, "flush_outbox") else None
    queued = len(h.outbox_rows()) if hasattr(h, "outbox_rows") else None
    out = tap_on(h, q, f"client:xpostok:{cid}")
    assert out == [] and len(_requests(OWNER)) == 1
    assert any("Đã gửi rồi" in t for t in toasts(h)), toasts(h)
    if queued is not None:
        assert len(h.outbox_rows()) == queued, "no new notification row for the other brokers"


def test_g_preview_is_never_locked(h):
    """client:xpost only previews: it must never turn into '✓ Đã gửi'."""
    cid = h.client(name="Khách G xem")
    q = ask(h, OWNER, "Nhờ môi giới khác tìm?", [[("📢 Nhờ MG khác tìm", f"client:xpost:{cid}")]])
    tap_on(h, q, f"client:xpost:{cid}")
    assert not any(lbl.startswith("✓ Đã gửi") for lbl in labels(q)), labels(q)


def test_noop_done_does_nothing(h):
    """ux-broker-rest leaves a single '✓' button with callback noop:done on K answers (mreq:closeyes, vw:del:ok,
    vw:cancelrem:y) until the shared lock is merged: a tap on it does nothing but a toast."""
    q = ask(h, OWNER, "Đã đóng yêu cầu ✓", [[("✓ Đã đóng", "noop:done")]])
    out = tap_on(h, q, "noop:done")
    assert out == [], f"noop:done must not edit or send: {out}"
    assert labels(q) == ["✓ Đã đóng"]


# ---------------------------------------------------------------- K: delete listing / delete client

def test_k_listing_delete_locks_to_deleted(h):
    lid = h.listing()
    q = ask(h, OWNER, "Xoá căn này? Xoá rồi không thể hoàn tác.",
            [[("🗑 Xoá", f"delconfirm:{lid}:0:a"), ("Giữ", f"delcancel:{lid}:0:a")]])
    tap_on(h, q, f"delconfirm:{lid}:0:a")
    assert db.get_listing(lid)["status"] == "deleted", "setup"
    assert labels(q) == ["✓ Đã xoá"], labels(q)
    out = tap_on(h, q, button_data(q, "✓"))
    assert out == [] and any("Đã xoá rồi" in t for t in toasts(h)), (out, toasts(h))


def test_k_client_delete_locks_to_deleted(h):
    cid = h.client(name="Khách K")
    q = ask(h, OWNER, "Xoá khách này?", [[("🗑 Xoá", f"client:delconfirm:{cid}"), ("Không", f"client:{cid}:0:a:a")]])
    tap_on(h, q, f"client:delconfirm:{cid}")
    assert db.get_client(cid, broker_id=OWNER)["status"] == "cancelled", "setup"
    assert labels(q) == ["✓ Đã xoá"], labels(q)
    before = db.get_client(cid, broker_id=OWNER)
    h.clock.advance(60)
    out = tap_on(h, q, f"client:delconfirm:{cid}")
    assert out == [] and db.get_client(cid, broker_id=OWNER) == before


# ---------------------------------------------------------------- the bridge hook (spec 1.6)

def test_lock_calls_the_bridge_hook_when_it_exists(h, monkeypatch):
    import db.bridge as bridge
    calls = []
    # signature from the bridge session (BRIDGEREPLY, coordinator 24/11):
    # mark_relay_answered(broker_id: int, tg_message_id: int, *, now=None, path=None) -> int
    def fake(broker_id, tg_message_id, *, now=None, path=None):
        calls.append((broker_id, tg_message_id))
        return 1
    monkeypatch.setattr(bridge, "mark_relay_answered", fake, raising=False)
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    assert calls == [(OWNER, q.msg.message_id)], calls
    tap_on(h, q, f"rf:renew:{lid}")
    assert len(calls) == 1, "exactly once: a tap refused by the lock does not call the hook again"


def test_lock_closes_the_real_bridge_relay_of_that_message(h):
    """BRIDGEREPLY is on main (c832fefd): the real db.bridge.mark_relay_answered closes the Zalo/WA relay row of the
    tapped Telegram message once the answer is locked; a relay of another message stays open."""
    import time
    import db.bridge as bridge
    lid = h.listing()
    q = _rf_question(h, lid)
    other_msg = q.msg.message_id + 1000
    with closing(bridge.connect()) as conn:
        bridge.migrate(conn)
        for msg_id in (q.msg.message_id, other_msg):
            conn.execute("INSERT INTO bridge_relay_out(broker_id,channel,text,options_json,tg_message_id,created_at)"
                         " VALUES (?,?,?,?,?,?)", (OWNER, "zalo", RF_TEXT, '[{"n":1}]', msg_id, time.time()))
        conn.commit()

    def answered():
        with closing(bridge.connect()) as conn:
            return {r[0]: r[1] for r in conn.execute(
                "SELECT tg_message_id, answered_at FROM bridge_relay_out WHERE broker_id=?", (OWNER,))}
    tap_on(h, q, f"rf:renew:{lid}")
    got = answered()
    assert got[q.msg.message_id] is not None, "the relay of the tapped message is still open after the lock"
    assert got[other_msg] is None, "a relay of another message was closed"


def test_bridge_hook_is_not_called_when_nothing_was_locked(h, monkeypatch):
    import db.bridge as bridge
    from db import listing_rules
    calls = []
    monkeypatch.setattr(bridge, "mark_relay_answered", lambda *a, **k: calls.append(a) or 1, raising=False)
    lid = h.listing()
    listing_rules.change_listing_status(OWNER, lid, "deleted", source="bot")
    tap_on(h, _rf_question(h, lid), f"rf:renew:{lid}")
    assert calls == [], "a refused answer is not locked, so the relay stays open"


def test_lock_works_without_the_bridge_hook_and_survives_its_errors(h, monkeypatch):
    import db.bridge as bridge
    monkeypatch.delattr(bridge, "mark_relay_answered", raising=False)
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    assert labels(q) == ["✓ ✅ Còn trống", "↩ Chọn lại"]

    def boom(*_a, **_k):
        raise RuntimeError("bridge down")
    monkeypatch.setattr(bridge, "mark_relay_answered", boom, raising=False)
    lid2 = h.listing()
    q2 = _rf_question(h, lid2)
    tap_on(h, q2, f"rf:renew:{lid2}")
    assert labels(q2) == ["✓ ✅ Còn trống", "↩ Chọn lại"], "a failing bridge hook must not break the answer"


# ---------------------------------------------------------------- the lock lives in the DB (spec 0)

def test_lock_survives_a_restart(h):
    """A restart loses ctx.user_data and module memory; the DB row still refuses the old button."""
    lid = h.listing()
    q = _rf_question(h, lid)
    tap_on(h, q, f"rf:renew:{lid}")
    for uid_data in getattr(h, "_user_data", {}).values() if isinstance(getattr(h, "_user_data", None), dict) else []:
        uid_data.clear()
    import importlib, sys
    for name in [m for m in list(sys.modules) if m.endswith("choice_lock")]:
        importlib.reload(sys.modules[name])
    tap_on(h, q, f"rf:renew:{lid}")
    assert _refreshes(lid) == 1, "the lock must come from the DB"
