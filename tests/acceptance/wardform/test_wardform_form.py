"""WARDFORM acceptance, mini app form: the client add and edit forms get an
optional ward choice after the district choice, filtered by the chosen old
district, fed by the server list, and the client page shows the shared area
label (gate round 0, rule G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

The pages run in node with the real ui2.js, forms.js and pages-forms.js (or
pages-lists.js) and a small fake DOM (no jsdom), like
tests/test_required_listing_specs.py:384 and tests/acceptance/r2web. Every
payload the page reads is the one the real server returned in the same test.

Sources (rule R8):
  owner 23/10 (todo item 6): the client form has only a district field
    (webapp/static/v2/pages-forms.js:404); default = the 7 old districts,
    the ward is optional, filtered by the district.
  repo CLAUDE.md section A/B: one primary action, four states (loading,
    empty, network error, 401), no hex, no fetch in the page.
  spec = _spec_wardform.md sections 4.5, 4.6.
"""
from contextlib import closing
import re

import pytest

import db
from wf_harness import (NEW_WARDS, WEB_BROKER, Harness, field_row, render_detail,
                        run_form, select_options, sent_body, wards_for)



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _api(h, **extra):
    api = {"listingCodes": h.listing_codes(), "areaOptions": h.area_options()}
    api.update(extra)
    return api


def test_add_form_has_an_optional_ward_choice_right_after_district(h, tmp_path):
    res = run_form(tmp_path, "/clients/new", "/clients/new", _api(h), [{"snap": "first"}])
    assert not res["errors"], res["errors"]
    html = res["snaps"]["first"]["html"]
    assert 'name="district"' in html and 'name="ward"' in html, html[:400]
    assert html.index('data-row="district"') < html.index('data-row="ward"')
    row = field_row(html, "ward")
    assert row and "Phường" in row and "không bắt buộc" in row, row
    # The district list stays the 7 old districts.
    districts, _ = select_options(html, "district")
    assert districts == ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn",
                         "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]
    # No district yet: every ward of the server list is offered.
    wards, selected = select_options(html, "ward")
    assert sorted(wards) == sorted(NEW_WARDS) and selected == ""
    assert "areaOptions" in res["calls"]


@pytest.mark.parametrize("district", ["Sơn Trà", "Liên Chiểu", "Hải Châu"])
def test_ward_choices_follow_the_chosen_district(h, tmp_path, district):
    res = run_form(tmp_path, "/clients/new", "/clients/new", _api(h),
                   [{"change": ["district", district]}, {"snap": "after"}])
    assert not res["errors"], res["errors"]
    wards, _ = select_options(res["snaps"]["after"]["html"], "ward")
    assert wards is not None and set(wards) == wards_for(district), wards


def test_ward_choices_come_from_the_server_list_not_a_copy_in_the_page(h, tmp_path):
    api = _api(h)
    api["areaOptions"]["wards"].append({"name": "Phường Thử", "districts": ["Sơn Trà"]})
    res = run_form(tmp_path, "/clients/new", "/clients/new", api,
                   [{"change": ["district", "Sơn Trà"]}, {"snap": "after"}])
    wards, _ = select_options(res["snaps"]["after"]["html"], "ward")
    assert wards is not None and "Phường Thử" in wards, wards


def test_changing_district_clears_a_ward_of_another_district(h, tmp_path):
    res = run_form(tmp_path, "/clients/new", "/clients/new",
                   _api(h, createClient={"id": "c1", "client": {"name": "Chị Lan"}}), [
        {"change": ["name", "Chị Lan"]},
        {"change": ["district", "Sơn Trà"]}, {"change": ["ward", "An Hải"]},
        {"change": ["district", "Hải Châu"]}, {"snap": "moved"}, {"submit": True},
    ])
    assert not res["errors"], res["errors"]
    wards, selected = select_options(res["snaps"]["moved"]["html"], "ward")
    assert wards is not None and set(wards) == wards_for("Hải Châu") and selected == ""
    body = sent_body(res, "createClient")
    assert body.get("district") == "Hải Châu" and not body.get("ward"), body


def test_add_form_sends_the_ward_and_the_server_stores_what_was_chosen(h, tmp_path):
    res = run_form(tmp_path, "/clients/new", "/clients/new",
                   _api(h, createClient={"id": "c1", "client": {"name": "Chị Lan"}}), [
        {"change": ["name", "Chị Lan"]}, {"change": ["district", "Sơn Trà"]},
        {"change": ["ward", "An Hải"]}, {"submit": True},
    ])
    body = sent_body(res, "createClient")
    assert body.get("district") == "Sơn Trà" and body.get("ward") == "An Hải", body
    status, saved = h.web("POST", "/api/clients", body)
    assert status in (200, 201), saved
    row = db.get_client(saved["id"])
    assert (row["district"], row["ward"]) == ("Sơn Trà", "An Hải")


def test_edit_form_shows_the_saved_ward_and_sends_an_empty_ward_when_cleared(h, tmp_path):
    cid = db.create_client(WEB_BROKER, name="Anh Minh",
                           requirements={"district": "Sơn Trà", "ward": "An Hải"})
    client = h.web_client(cid)
    res = run_form(tmp_path, "/clients/:id/edit", f"/clients/{cid}/edit",
                   _api(h, client=client, updateClient={"updated": ["ward"], "client": client}),
                   [{"snap": "loaded"}, {"change": ["ward", ""]}, {"submit": True}],
                   params={"id": cid})
    assert not res["errors"], res["errors"]
    wards, selected = select_options(res["snaps"]["loaded"]["html"], "ward")
    assert selected == "An Hải" and set(wards) == wards_for("Sơn Trà"), (wards, selected)
    body = sent_body(res, "updateClient")
    assert body == {"ward": ""}, body
    status, out = h.web("PUT", f"/api/client/{cid}", {"fields": body})
    assert status == 200, out
    assert not db.get_client(cid).get("ward")


def test_edit_form_keeps_a_stored_ward_missing_from_the_list(h, tmp_path):
    # A row saved before the catalog (old ward name, written straight into the
    # table) must still show as chosen, so opening the form never drops it.
    import sqlite3
    cid = db.create_client(WEB_BROKER, name="Chị Hằng",
                           requirements={"district": "Sơn Trà"})
    with closing(sqlite3.connect(h.db_path)) as conn, conn:
        conn.execute("UPDATE clients SET ward = ? WHERE id = ?", ("Phước Mỹ", cid))
    client = h.web_client(cid)
    assert client.get("ward") == "Phước Mỹ"
    res = run_form(tmp_path, "/clients/:id/edit", f"/clients/{cid}/edit",
                   _api(h, client=client, updateClient={"updated": ["lease_months"], "client": client}),
                   # CLIENTBR-WEB gate r2 (G2, fixture residue): the client form has no
                   # single "bedrooms" select any more (multi-choice chips), so "another
                   # field" is now the lease length; the ward rule under test is unchanged.
                   [{"snap": "loaded"}, {"change": ["lease_months", "9"]}, {"submit": True}],
                   params={"id": cid})
    wards, selected = select_options(res["snaps"]["loaded"]["html"], "ward")
    assert wards is not None and selected == "Phước Mỹ", (wards, selected)
    # Saving another field does not send the ward at all.
    assert sent_body(res, "updateClient") == {"lease_months": 9}


def test_area_options_401_puts_the_form_in_the_session_state(h, tmp_path):
    api = _api(h)
    api["areaOptions"] = {"reject": {"status": 401, "code": "unauthorized"}}
    res = run_form(tmp_path, "/clients/new", "/clients/new", api, [{"snap": "s"}])
    assert "areaOptions" in res["calls"], res["calls"]
    snap = res["snaps"]["s"]
    assert 'name="ward"' not in snap["html"] and 'name="name"' not in snap["html"]
    assert "Phiên đã hết hạn" in snap["html"], snap["html"][:300]
    assert snap["main"] == {"text": None, "disabled": False}


def test_client_page_shows_the_area_label(h, tmp_path):
    cid = db.create_client(WEB_BROKER, name="Chị Vy",
                           requirements={"district": "Sơn Trà", "ward": "An Hải"})
    client = h.web_client(cid)
    # Only the area chip and the Khu vực row may carry the label here: the
    # list line (req_summary, Q7) is printed in another block of this page.
    client.pop("req_summary", None)
    client.pop("requirements_raw", None)
    out = render_detail(tmp_path, "pages-lists.js", "/clients/:id", {"id": cid},
                        {"client": client})
    assert not out.get("error"), out.get("error")
    html = out["html"]
    assert "Sơn Trà · P. An Hải" in html, html[:600]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", html)
