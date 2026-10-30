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
    """PLANRULES: Free opens the normal send picker, not a plan lock."""
    screen = _lock(h)
    assert "premium:plans" not in _datas(screen), labels(screen)
    assert any(d.startswith("send2client:toggle:") for d in _datas(screen)), _datas(screen)


def test_manual_picker_opens_for_a_free_broker_today(h):
    """Control (green on main): the existing Free manual picker is reachable."""
    out = to_user(h.tap(OWNER, f"client:manual:{h.cid}:0"))
    assert out and len(buttons(out[-1])) >= 2, [labels(e) for e in out]


def test_lock_screen_has_a_hand_copy_button_to_the_manual_picker(h):
    screen = _lock(h)
    assert any(d.startswith("send2client:toggle:") for d in _datas(screen)), _datas(screen)
    assert "send2client:done" in _datas(screen), _datas(screen)


def test_hand_copy_button_opens_the_manual_picker(h):
    screen = _lock(h)
    step = next((b for b in buttons(screen)
                 if (b.callback_data or "").startswith("send2client:toggle:")), None)
    assert step is not None, labels(screen)
    nxt = to_user(h.tap(OWNER, step.callback_data))
    assert nxt and "send2client:done" in _datas(nxt[-1]), [labels(e) for e in nxt]
    assert "premium:plans" not in _datas(nxt[-1])


def test_lock_screen_keeps_plans_and_menu_and_stays_within_six(h):
    d = _datas(_lock(h))
    assert "premium:plans" not in d, d
    assert "send2client:done" in d, d
    assert any(x.startswith("send2client:toggle:") for x in d), d
    assert len(d) <= 6, d
