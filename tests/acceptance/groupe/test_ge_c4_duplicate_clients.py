"""GROUPE item C4: adding a client whose phone matches existing open clients asks at once and
lists EVERY duplicate as its own openable row, with "Vẫn tạo mới" one tap away; bot and
mini app follow the same rule.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), two open clients with the same phone:
  - mini app / web: POST /api/clients -> 409 duplicate_client with candidates[{id, name,
    phone, status, status_vi}] for BOTH (webapp/api_clients_deals.py:294-304); the form has
    the "Vẫn tạo mới" step (pages-forms.js:532);
  - bot, guided flow (feat_clients._finish_add_client :672-685) and bot paste (:824-833): one
    generic sentence and two buttons, "Dùng khách cũ" and "Vẫn tạo mới". Neither names a
    client. "Dùng khách cũ" opens duplicates[0] only (:675, :752), so with two duplicates
    the broker cannot choose, and cannot even see who they are.
Tests check buttons and data (the client ids reached through the callbacks), not sentences.
"""
import pytest

import db
from ge_harness import OWNER, XF, GCHarness, buttons, labels, to_user

PHONE = "0911222333"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    harness.a = db.create_client(OWNER, name="Ông Cũ A", phone=PHONE, requirements={"bedrooms": 2})
    harness.b = db.create_client(OWNER, name="Bà Cũ B", phone=PHONE, requirements={"bedrooms": 3})
    yield harness
    harness.close()


def _guided_to_duplicate_screen(h):
    h.tap(OWNER, "clients:addmode:guided")
    h.text(OWNER, "Anh Bình")
    h.text(OWNER, PHONE)
    h.text(OWNER, "2PN Hải Châu dưới 10tr")
    return to_user(h.tap(OWNER, "clientadd:urg:normal"))[-1]


def _paste_to_duplicate_screen(h):
    h.tap(OWNER, "clients:addmode:paste")
    h.text(OWNER, f"Chị Mai {PHONE} cần 2PN Sơn Trà dưới 12tr")
    return to_user(h.tap(OWNER, "clients:pasteok"))[-1]


def _reach(screen, client_id):
    return [b for b in buttons(screen) if client_id in (getattr(b, "callback_data", "") or "")]


def _new_button(screen):
    return next((b for b in buttons(screen) if "tạo mới" in (b.text or "").lower()), None)


@pytest.mark.parametrize("route", [_guided_to_duplicate_screen, _paste_to_duplicate_screen])
def test_every_duplicate_has_its_own_row(h, route):
    screen = route(h)
    for cid in (h.a, h.b):
        assert _reach(screen, cid), f"no row for duplicate {cid}: {labels(screen)}"
    assert len(buttons(screen)) <= 6, labels(screen)


def test_each_duplicate_row_opens_that_client_and_creates_nothing(h):
    screen = _guided_to_duplicate_screen(h)
    before = len(db.list_clients(OWNER, limit=50))
    for cid, name in ((h.b, "Bà Cũ B"), (h.a, "Ông Cũ A")):
        rows = _reach(screen, cid)
        assert rows, labels(screen)
        shown = to_user(h.tap(OWNER, rows[0].callback_data))
        assert shown and name in shown[-1]["text"], [e["text"] for e in shown]
        assert len(db.list_clients(OWNER, limit=50)) == before
        screen = _guided_to_duplicate_screen(h) if cid == h.b else screen


def test_no_button_silently_picks_the_first_duplicate(h):
    """Every button other than 'tạo mới' and Hủy names a duplicate (carries its id)."""
    screen = _guided_to_duplicate_screen(h)
    for b in buttons(screen):
        data = getattr(b, "callback_data", "") or ""
        if b is _new_button(screen) or "hủy" in (b.text or "").lower():
            continue
        assert h.a in data or h.b in data, f"unnamed choice {b.text!r} {data!r}"


def test_new_client_is_one_tap_away_and_saves(h):
    """Control (green on main): 'Vẫn tạo mới' is a single tap and creates the client."""
    screen = _guided_to_duplicate_screen(h)
    new = _new_button(screen)
    assert new is not None, labels(screen)
    h.tap(OWNER, new.callback_data)
    names = [c["name"] for c in db.list_clients(OWNER, limit=50)]
    assert "Anh Bình" in names and len(names) == 3, names


def test_web_lists_both_duplicates(h):
    """Control (green): the mini app answer the bot must match."""
    status, body = h.web("POST", "/api/clients", {"name": "Anh Bình", "phone": PHONE})
    assert status == 409 and body["error"] == "duplicate_client", body
    assert {c["id"] for c in body["candidates"]} == {h.a, h.b}, body


def test_bot_rows_equal_the_web_candidates(h):
    """Bot = mini app: the clients reachable on the bot screen are the web candidates."""
    _status, body = h.web("POST", "/api/clients", {"name": "Anh Bình", "phone": PHONE})
    web_ids = {c["id"] for c in body["candidates"]}
    screen = _guided_to_duplicate_screen(h)
    bot_ids = {cid for cid in web_ids if _reach(screen, cid)}
    assert bot_ids == web_ids, (bot_ids, web_ids, labels(screen))
