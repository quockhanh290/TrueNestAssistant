"""GROUPE item S6: the Pro lock screen of "send to client" gets a hand-copy way out.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Owner answer Q1 = A (26/10): with the trial off and a Free broker, send2client:start shows
the lock screen. It keeps its sentence and its "Xem các gói" button (premium:plans) and
gains a "Sao chép tay" button whose callback opens the existing Free manual picker
(feat_clients.client_manual_page, callback client:manual:<client_id>:<page>). At most 6 buttons.

Measured on main 57668a7 (rule R8): the lock screen has two buttons, "Xem các gói"
(premium:plans) and "Menu" (menu:back); the Free manual picker works from
client:manual:<id>:0 (control below).
Tests check callback data and button count, not sentences.
"""
import pytest

import db
from ge_harness import OWNER, XF, GCHarness, buttons, labels, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    harness.listing()
    harness.cid = harness.client(name="Khách Khoá Pro")
    db.set_tier(OWNER, "free")              # trial is off on a fresh database
    yield harness
    harness.close()


def _datas(entry):
    return [getattr(b, "callback_data", "") or "" for b in buttons(entry)]


def _lock(h):
    out = to_user(h.tap(OWNER, f"send2client:start:{h.cid}"))
    assert out, "no screen for send2client:start"
    return out[-1]


def test_lock_screen_keeps_plans_button_today(h):
    """Control (green on main): the plans button stays."""
    assert "premium:plans" in _datas(_lock(h)), labels(_lock(h))


def test_manual_picker_opens_for_a_free_broker_today(h):
    """Control (green on main): the existing Free manual picker is reachable."""
    out = to_user(h.tap(OWNER, f"client:manual:{h.cid}:0"))
    assert out and len(buttons(out[-1])) >= 2, [labels(e) for e in out]


def test_lock_screen_has_a_hand_copy_button_to_the_manual_picker(h):
    screen = _lock(h)
    manual = [d for d in _datas(screen) if d.startswith(f"client:manual:{h.cid}:")]
    assert manual, f"no hand-copy button: {labels(screen)} {_datas(screen)}"
    assert any("sao chép" in lab.lower() for lab in labels(screen)), labels(screen)


def test_hand_copy_button_opens_the_manual_picker(h):
    screen = _lock(h)
    step = next((b for b in buttons(screen)
                 if (b.callback_data or "").startswith(f"client:manual:{h.cid}:")), None)
    assert step is not None, labels(screen)
    nxt = to_user(h.tap(OWNER, step.callback_data))
    assert nxt and len(buttons(nxt[-1])) >= 2, [labels(e) for e in nxt]
    assert "premium:plans" not in _datas(nxt[-1])        # the picker, not the lock again


def test_lock_screen_keeps_plans_and_menu_and_stays_within_six(h):
    d = _datas(_lock(h))
    assert "premium:plans" in d and "menu:back" in d, d      # kept
    assert any(x.startswith("client:manual:") for x in d), d  # added
    assert len(d) <= 6, d
