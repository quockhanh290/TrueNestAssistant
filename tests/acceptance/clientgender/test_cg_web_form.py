"""CLIENTGENDER: Nam / Nữ chips on the mini app Thêm khách / Sửa khách forms.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: optional; the web forms (Thêm/Sửa khách, mini app v2)
have Nam / Nữ chips.
Measured on main dce9b81 (rule R8):
  - webapp/static/v2/pages-forms.js:479-483 section "Liên hệ" holds name and
    phone; spec 5.2 adds { name: 'gender', label: 'Giới tính', type: 'chips',
    options: [['male','Nam'],['female','Nữ']], optional: true } after phone.
  - webapp/static/v2/forms.js:111-112 renders a chips field as
    <div class="seg" role="group" aria-label="<label>" data-chips="<name>">,
    so the page runner finds the chip by its text and the group label.
  - pages-forms.js:494 clientBody: edit sends only changed fields; an emptied
    field is sent as '' (the server stores NULL).
Real scripts in node through tests/acceptance/clientbr_web/cbw_page.js.
Known gap (spec 8): the paste box fill (pages-forms.js:98-104) cannot be
driven by the runner (the textarea has no name); the reading itself is tested
through POST /api/clients/parse in test_cg_reader.py.
"""
import pytest

from cg_harness import XF, OWNER, Harness, ensure_gender_column, gender_of, make_client


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    ensure_gender_column()
    yield harness
    harness.close()


def _posts(res, path):
    return [r for r in res["requests"] if r["method"] == "POST" and path in r["url"].split("?")[0]]


def _puts(res, path):
    return [r for r in res["requests"] if r["method"] == "PUT" and path in r["url"].split("?")[0]]


def test_new_client_form_sends_chosen_gender(h):
    res = h.run_page("/clients/new", {},
                     [{"type": {"name": "name", "value": "Chị Lan"}},
                      {"chip": "Nữ", "group": "Giới tính"},
                      {"click": "Lưu khách"}])
    posts = _posts(res, "/api/clients")
    assert posts, f"setup: the form sent no POST ({res['clicked']})"
    assert (posts[-1]["body"] or {}).get("gender") == "female", posts[-1]["body"]


def test_control_new_client_form_without_gender_sends_no_gender_value(h):
    res = h.run_page("/clients/new", {},
                     [{"type": {"name": "name", "value": "Khách Thử"}},
                      {"click": "Lưu khách"}])
    posts = _posts(res, "/api/clients")
    assert posts, f"setup: the form sent no POST ({res['clicked']})"
    assert (posts[-1]["body"] or {}).get("gender") in (None, ""), posts[-1]["body"]


def test_new_client_form_saves_gender_end_to_end(h):
    h.run_page("/clients/new", {},
               [{"type": {"name": "name", "value": "Anh Tuấn"}},
                {"chip": "Nam", "group": "Giới tính"},
                {"click": "Lưu khách"}])
    from cg_harness import newest_client
    cid = newest_client()
    assert cid, "setup: no client saved"
    assert gender_of(cid) == "male"


def test_edit_form_shows_saved_gender_chip_on(h):
    cid = make_client(name="Chị Lan", gender="female")
    res = h.run_page("/clients/:id/edit", {"id": cid}, [])
    html = res["snapshots"][-1]["html"]
    assert 'aria-label="Giới tính"' in html, "no Giới tính chips on the edit form"
    group = html.split('aria-label="Giới tính"', 1)[1].split("</div>", 1)[0]
    assert 'data-v="female"' in group, group
    on = [part for part in group.split("<button")[1:] if 'data-v="female"' in part]
    assert on and ('aria-pressed="true"' in on[0] or "is-on" in on[0] or " on" in on[0]), group


def test_edit_form_changes_gender(h):
    cid = make_client(name="Chị Lan", gender="female")
    res = h.run_page("/clients/:id/edit", {"id": cid},
                     [{"chip": "Nam", "group": "Giới tính"},
                      {"click": "Lưu thay đổi"}])
    puts = _puts(res, f"/api/client/{cid}")
    assert puts, f"setup: the edit form sent no PUT ({res['clicked']})"
    fields = (puts[-1]["body"] or {}).get("fields") or {}
    assert fields.get("gender") == "male", fields
    assert gender_of(cid) == "male"
