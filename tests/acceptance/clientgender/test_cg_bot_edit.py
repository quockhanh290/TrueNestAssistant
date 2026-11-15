"""CLIENTGENDER: the broker sets or changes a tenant's gender in the bot.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: optional; the bot has Nam / Nữ chips.
Measured on main dce9b81 (rule R8):
  - feat_clients.py:52-59 CLIENT_EDIT_FIELDS (name, phone, requirements,
    urgency, move_in_date, pets, lease_months), 3 per page
    (feat_clients.py:1341 per_page = 3), callback client:editfield:<id>:<field>.
  - feat_clients.py:1366-1377 the urgency picker -> client:seturg:<id>:<u>,
    routed in bot.py:1415.  Spec 4.3: the gender picker copies that shape,
    callback client:setgender:<id>:male|female|none.
  - feat_clients.py:1123 _client_detail_text has no gender line.
Rule R11: tap twice, old message, after reload, another broker's button.
Rule R16: the fields reachable on main keep their page (gender is appended).
"""
import importlib

import pytest

import db
from cg_harness import XF, OWNER, Harness, buttons, ensure_gender_column, find_button, gender_of, make_client, texts


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    ensure_gender_column()
    yield harness
    harness.close()


def _all_buttons(out):
    return [b for e in out for b in buttons(e)]


def _edit_pages(h, cid):
    """callback_data of every field button, page by page."""
    pages, page = [], 0
    while page < 6:
        out = h.tap(OWNER, f"client:edit:{cid}" + (f":p:{page}" if page else ""))
        datas = [b.callback_data for b in _all_buttons(out)
                 if (b.callback_data or "").startswith(f"client:editfield:{cid}:")]
        if not datas:
            break
        pages.append(datas)
        if not any((b.callback_data or "") == f"client:edit:{cid}:p:{page + 1}"
                   for b in _all_buttons(out)):
            break
        page += 1
    return pages


def test_edit_picker_offers_gender(h):
    cid = make_client(name="Lan")
    flat = [d for p in _edit_pages(h, cid) for d in p]
    assert f"client:editfield:{cid}:gender" in flat, flat


def test_control_edit_picker_keeps_main_fields_on_their_pages(h):
    cid = make_client(name="Lan")
    pages = _edit_pages(h, cid)
    names = [[d.rsplit(":", 1)[1] for d in p] for p in pages]
    # feat_clients.py:52-59 order, 3 per page
    assert names[0] == ["name", "phone", "requirements"], names
    assert names[1] == ["urgency", "move_in_date", "pets"], names
    assert names[2][0] == "lease_months", names


def test_gender_picker_has_nam_nu_and_unknown(h):
    cid = make_client(name="Lan")
    out = h.tap(OWNER, f"client:editfield:{cid}:gender")
    datas = {b.text: b.callback_data for b in _all_buttons(out)}
    assert datas.get("Nam") == f"client:setgender:{cid}:male", datas
    assert datas.get("Nữ") == f"client:setgender:{cid}:female", datas
    assert datas.get("Chưa rõ") == f"client:setgender:{cid}:none", datas


def test_set_gender_saves_and_shows_on_detail(h):
    cid = make_client(name="Lan")
    out = h.tap(OWNER, f"client:setgender:{cid}:female")
    assert gender_of(cid) == "female"
    # spec 4.3: "Đã đổi giới tính ✓" + detail with "🚻 Giới tính: Nữ"
    assert any(t.startswith("Đã đổi giới tính ✓") and "🚻 Giới tính: Nữ" in t
               for t in texts(out)), texts(out)


def test_set_gender_none_clears_and_detail_has_no_line(h):
    cid = make_client(name="Chị Lan", gender="female")
    out = h.tap(OWNER, f"client:setgender:{cid}:none")
    assert gender_of(cid) is None
    shown = [t for t in texts(out) if t.startswith("Đã đổi giới tính ✓")]
    assert shown and "Giới tính:" not in shown[-1], texts(out)


def test_set_gender_twice_and_after_reload_is_stable(h):
    cid = make_client(name="Lan")
    h.tap(OWNER, f"client:setgender:{cid}:male")
    h.tap(OWNER, f"client:setgender:{cid}:male")
    from broker_clients import feat_clients
    importlib.reload(feat_clients)
    h.tap(OWNER, f"client:setgender:{cid}:male")
    assert gender_of(cid) == "male"


def test_control_set_gender_bad_value_writes_nothing(h):
    cid = make_client(name="Chị Lan", gender="female")
    out = h.tap(OWNER, f"client:setgender:{cid}:xyz")
    assert gender_of(cid) == "female"
    assert texts(out) or (h.last_query and h.last_query.answers), "the tap got no answer at all"


def test_control_other_broker_cannot_set_gender(h):
    other = h.broker(7603)
    cid = make_client(uid=other, name="Chị Mai", gender="female")
    h.tap(OWNER, f"client:setgender:{cid}:male")
    assert gender_of(cid) == "female"


def test_detail_shows_known_gender(h):
    cid = make_client(name="Lan", gender="male")
    out = h.tap(OWNER, f"client:{cid}:0:a:a")
    assert any("🚻 Giới tính: Nam" in t for t in texts(out)), texts(out)
