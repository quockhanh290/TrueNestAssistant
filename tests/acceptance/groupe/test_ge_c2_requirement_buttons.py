"""GROUPE item C2: the guided "add client" question about the need gets buttons.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Owner answer Q2 = A (26/10): when the bot asks what the client needs (step "req" of
clients:addmode:guided, feat_clients.py:615-619), the message carries ONE row of 5
bedroom-count buttons (Studio, 1PN, 2PN, 3PN, 4PN+) and a "Mở form trong app" button
(web_app), at most 6 buttons in all. One tap on a bedroom button stores that count the
same way the typed answer does, then the bot asks for area and budget as typed text.
The area stays typed (no area buttons).

Measured on main 57668a7 (rule R8): the message has no button at all; the typed answer goes
through db.client_rules.read_client_requirements. Tests find the buttons by label, tap
whatever callback they carry, and compare the saved row with the row a typed answer saves.
"""
import sqlite3
from contextlib import closing

import pytest

import db
from ge_harness import OWNER, XF, GCHarness, buttons, labels, to_user

BEDROOM_KEYS = ["studio", "1pn", "2pn", "3pn", "4pn"]
TYPED = {"studio": "Studio", "1pn": "1PN", "2pn": "2PN", "3pn": "3PN", "4pn": "4PN"}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _to_need_question(h):
    h.tap(OWNER, "clients:addmode:guided")
    h.text(OWNER, "Anh Bình")
    out = to_user(h.text(OWNER, "0905111222"))
    assert out, "no need question"
    return out[-1]


def _bedroom_buttons(buttons_list):
    found = []
    for b in buttons_list:
        low = (b.text or "").lower()
        for key in BEDROOM_KEYS:
            if key in low:
                found.append((key, b))
    return found


def _saved(h):
    with closing(sqlite3.connect(h.db_path)) as conn:
        row = conn.execute("SELECT id FROM clients ORDER BY rowid DESC LIMIT 1").fetchone()
    assert row, "no client saved"
    return db.get_client(row[0])


def _finish(h):
    """Area and budget typed, then the urgency tap the guided flow asks for."""
    h.text(OWNER, "Hải Châu dưới 10tr")
    h.tap(OWNER, "clientadd:urg:normal")


def test_need_question_has_five_bedroom_buttons_in_one_row(h):
    entry = _to_need_question(h)
    rows = entry["markup"].inline_keyboard if entry.get("markup") else []
    bed_rows = [r for r in rows if len(_bedroom_buttons(r)) == 5]
    assert len(bed_rows) == 1, f"no single row of 5 bedroom buttons: {labels(entry)}"
    assert len(bed_rows[0]) == 5, [b.text for b in bed_rows[0]]


def test_need_question_has_an_open_form_in_app_button(h):
    entry = _to_need_question(h)
    app = [b for b in buttons(entry) if getattr(b, "web_app", None) is not None]
    assert app, f"no web_app button: {labels(entry)}"
    assert "/clients" in app[0].web_app.url, app[0].web_app.url


def test_need_question_has_five_bedroom_buttons_plus_the_form_and_no_more(h):
    entry = _to_need_question(h)
    assert len(buttons(entry)) == 6, labels(entry)       # 5 bedrooms + the form button


@pytest.mark.parametrize("key", BEDROOM_KEYS)
def test_one_tap_stores_the_same_bedrooms_as_the_typed_answer(h, key, monkeypatch, tmp_path):
    entry = _to_need_question(h)
    chosen = dict(_bedroom_buttons(buttons(entry))).get(key)
    assert chosen is not None, f"no {key} button: {labels(entry)}"
    h.tap(OWNER, chosen.callback_data)
    _finish(h)
    tapped = _saved(h)

    (tmp_path / "typed").mkdir(exist_ok=True)
    other = GCHarness(monkeypatch, tmp_path / "typed")
    try:
        other.tap(OWNER, "clients:addmode:guided")
        other.text(OWNER, "Anh Bình")
        other.text(OWNER, "0905111222")
        other.text(OWNER, f"{TYPED[key]} Hải Châu dưới 10tr")
        other.tap(OWNER, "clientadd:urg:normal")
        typed = _saved(other)
    finally:
        other.close()
    for field in ("bedrooms", "accepted_bedrooms", "district", "budget_max"):
        assert tapped.get(field) == typed.get(field), (field, tapped, typed)


def test_there_is_no_area_button(h):
    entry = _to_need_question(h)
    assert _bedroom_buttons(buttons(entry)), "bedroom buttons missing"
    assert not [lab for lab in labels(entry)
                if "sơn trà" in lab.lower() or "hải châu" in lab.lower()], labels(entry)


def test_typed_answer_still_works_today(h):
    """Control (green on main): the typed answer stores bedrooms, area and budget."""
    _to_need_question(h)
    h.text(OWNER, "2PN Hải Châu dưới 10tr")
    h.tap(OWNER, "clientadd:urg:normal")
    req = _saved(h)
    assert req.get("bedrooms") == 2 and req.get("district") == "Hải Châu", req
    assert req.get("budget_max") == 10_000_000, req
