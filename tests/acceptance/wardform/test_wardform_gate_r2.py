"""WARDFORM gate round 2: regressions of the round 2 NEW 1 fix (rule G1, NEW).

The round 2 re-read (db/client_rules.client_area, after the clash rule drops a
ward) accepts any ward the second read finds. Measured on the RentInDanang
leads and posts (read only): it stores the clash name itself as the ward when
an old ward name (Mỹ An, Khuê Mỹ) is read into it, stores a bare clash
name of another district as the ward, and when the inner-city name is scrubbed a
street named after a former Quảng Nam unit (Đông Giang, Núi Thành) becomes an
outside place and the district is lost. Expected values are the round 1 and
main readings (HOIAN owner ruling 24/10: a clash name stores the ward only after
"phường").
An old ward that merged into a ward with its own name is still kept: "2PN Sơn
Trà Phước Mỹ" stores An Hải, as "2PN Phước Mỹ" already does (round 1 NEW 1).

Real path only (rule R7): the bot guided add through bot.on_text / on_callback.
"""
import pytest

import db

from wf_harness import BOT_BROKER, Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _row(cid):
    c = db.get_client(cid)
    return {k: c.get(k) for k in ("district", "ward", "bedrooms")}


def _bot_guided_add(h, uid, name, req_text):
    state = {"adding_client": {"step": "req", "name": name, "phone": ""}}
    h.bot(uid, text=req_text, user_data=state)
    h.bot(uid, callback="clientadd:urg:normal", user_data=state)
    clients = [c for c in db.list_clients(uid, limit=1000) if c.get("name") == name]
    assert len(clients) == 1, "bot guided add did not save one client"
    return clients[0]["id"]


# 51 leads and 1,836 posts: the clash name comes back as the ward.
@pytest.mark.parametrize("text,district", [
    ("2PN Mỹ An", "Ngũ Hành Sơn"),
    ("2PN Ngũ Hành Sơn Mỹ An", "Ngũ Hành Sơn"),
    ("2PN quận Ngũ Hành Sơn, khu Mỹ An", "Ngũ Hành Sơn"),
    ("2PN Sơn Trà, Khuê Mỹ", None),
])
def test_old_ward_name_never_stores_a_clash_name_as_the_ward(h, text, district):
    """Cập nhật 17/11 theo V6.1 8e5e6d7a + quyết định Khanh 17/11 (AREAFIX 1): "Sơn Trà, Khuê Mỹ"
    nêu một phường (cũ) của quận KHÁC (Khuê Mỹ thuộc Ngũ Hành Sơn) nên là liệt kê: lưu cả hai khu
    (Sơn Trà, Ngũ Hành Sơn), không quận, không phường. Ý gốc giữ: phường không là tên trùng."""
    cid = _bot_guided_add(h, BOT_BROKER, "Chị Ngọc", text)
    assert _row(cid) == {"district": district, "ward": None, "bedrooms": 2}
    if district is None:
        assert set(db.get_client(cid).get("accepted_areas") or []) == {"Sơn Trà", "Ngũ Hành Sơn"}


# 64 leads and 72 posts: a bare clash name of another district becomes the ward.
@pytest.mark.parametrize("text,district", [   # district: cột cũ, nay không dùng trong assert (V6.1)
    ("2PN Mỹ An hoặc Sơn Trà", "Sơn Trà"),
    ("2PN Ngũ Hành Sơn hoặc Sơn Trà", "Ngũ Hành Sơn"),
])
def test_bare_clash_name_of_another_district_is_not_stored_as_the_ward(h, text, district):
    """Cập nhật 17/11 theo V6.1 8e5e6d7a: "A hoặc B" lưu CẢ HAI khu (accepted_areas), không quận,
    không phường; tên trùng vẫn không thành phường (ý gốc). Mỹ An (cũ) thuộc Ngũ Hành Sơn."""
    cid = _bot_guided_add(h, BOT_BROKER, "Chị Ngọc", text)
    assert _row(cid) == {"district": None, "ward": None, "bedrooms": 2}
    assert set(db.get_client(cid).get("accepted_areas") or []) == {"Sơn Trà", "Ngũ Hành Sơn"}


# 41 posts: the district stored on main and round 1 is lost.
@pytest.mark.parametrize("text,district", [
    ("2PN Sơn Trà, gần cầu Rồng, Đông Giang", "Sơn Trà"),
    ("2PN Hải Châu, 206 Núi Thành street", "Hải Châu"),
    ("2PN Hải Châu Núi Thành", "Hải Châu"),
])
def test_re_read_never_drops_the_district_the_first_read_found(h, text, district):
    cid = _bot_guided_add(h, BOT_BROKER, "Chị Ngọc", text)
    assert _row(cid) == {"district": district, "ward": None, "bedrooms": 2}


def test_requirement_edit_keeps_the_district_for_a_street_named_after_an_outside_unit(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Phúc", "district": "Sơn Trà", "ward": "An Hải", "bedrooms": 1},
                         uid=BOT_BROKER)
    assert status in (200, 201), body
    cid = body["id"]
    h.bot(BOT_BROKER, text="2PN Hải Châu Núi Thành",
          user_data={"editing_client": {"client_id": cid, "field": "requirements"}})
    assert _row(cid) == {"district": "Hải Châu", "ward": None, "bedrooms": 2}


# Round 2 forms.js refreshField: its fallback placeholder is written double-encoded
# ("Chọn…" saved as Latin-1 read UTF-8). Unreached today (the ward field has its
# own placeholder) but any select refreshed without one would show the broken
# text. Byte check because the text is the defect (encoding, not logic).
def test_forms_js_has_no_double_encoded_vietnamese():
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2" / "forms.js").read_text(encoding="utf-8")
    assert "Chọn…" in src
    broken = [m for m in ("\u00e1\u00bb", "\u00e2\u20ac") if m in src]
    assert not broken, broken



# ---------------------------------------------------------------- form loading
# Coordinator ruling 2c: a 401 from GET /api/area-options gives the session state;
# any other failure must not block the form. Round 2 code meets it, but no test
# pinned it: gate mutations N5 (add form waits for the list) and N6 (edit form
# waits for the list before fetching the client) survived every test. A list
# that arrives after the first paint (gate mutation N10) cannot be seen in the
# node driver (its querySelector finds no select); it was checked in Chromium.
from wf_harness import run_form, select_options

@pytest.mark.parametrize("status", [500, 404, 0])
def test_add_form_opens_when_the_area_list_fails(h, tmp_path, status):
    api = {"listingCodes": h.listing_codes(), "areaOptions": {"reject": {"status": status, "code": "x"}}}
    res = run_form(tmp_path, "/clients/new", "/clients/new", api, [{"snap": "s"}])
    assert not res["errors"], res["errors"]
    assert "areaOptions" in res["calls"], res["calls"]
    html = res["snaps"]["s"]["html"]
    assert 'name="name"' in html and 'name="district"' in html, html[:400]
    assert res["snaps"]["s"]["main"]["text"] == "Lưu khách", res["snaps"]["s"]["main"]


def test_edit_form_shows_not_found_when_the_area_list_also_fails(h, tmp_path):
    api = {"listingCodes": h.listing_codes(), "areaOptions": {"reject": {"status": 500, "code": "x"}},
           "client": {"reject": {"status": 404, "code": "not_found"}}}
    res = run_form(tmp_path, "/clients/:id/edit", "/clients/cli:000000000000/edit", api,
                   [{"snap": "s"}], params={"id": "cli:000000000000"})
    assert not res["errors"], res["errors"]
    assert "client" in res["calls"], res["calls"]
    html = res["snaps"]["s"]["html"]
    assert "Không tìm thấy khách này" in html, html[:400]


def test_edit_form_with_a_failed_area_list_still_shows_the_saved_ward(h, tmp_path):
    status, body = h.web("POST", "/api/clients", {"name": "Chị Hà", "district": "Sơn Trà", "ward": "An Hải"})
    assert status in (200, 201), body
    client = h.web_client(body["id"])
    api = {"listingCodes": h.listing_codes(), "areaOptions": {"reject": {"status": 500, "code": "x"}},
           "client": client}
    res = run_form(tmp_path, "/clients/:id/edit", f"/clients/{body['id']}/edit", api,
                   [{"snap": "s"}], params={"id": body["id"]})
    assert not res["errors"], res["errors"]
    _, selected = select_options(res["snaps"]["s"]["html"], "ward")
    assert selected == "An Hải", res["snaps"]["s"]["html"][:400]

