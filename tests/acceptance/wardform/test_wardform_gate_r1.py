"""WARDFORM gate round 1: items the round 0 tests did not catch (rule G1, NEW).

Each test names the behaviour it pins. Spec: _spec_wardform.md (sections cited
next to each test). Real paths only (rule R7): bot.on_text / on_callback, the
HTTP server, and the real pages run in node.
"""
import pytest

import db
from db import client_rules

from wf_harness import (BOT_BROKER, WEB_BROKER, Harness, run_form, select_options,
                        sent_body, wards_for)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


ROW_KEYS = ("district", "ward", "bedrooms")


def _row(cid):
    c = db.get_client(cid)
    return {k: c.get(k) for k in ROW_KEYS}


def _bot_guided_add(h, uid, name, req_text):
    state = {"adding_client": {"step": "req", "name": name, "phone": ""}}
    h.bot(uid, text=req_text, user_data=state)
    out = h.bot(uid, callback="clientadd:urg:normal", user_data=state)
    clients = [c for c in db.list_clients(uid, limit=1000) if c.get("name") == name]
    assert len(clients) == 1, "bot guided add did not save one client"
    return clients[0]["id"], out


# ---------------------------------------------------------------- NEW 1
# Spec 4.1: "A typed ward is kept with its old district". Measured round 1:
# when the district written next to the ward is itself a clash name (Sơn Trà,
# Liên Chiểu), the reader picks the clash name as the ward, the HOIAN clash rule
# drops it, and the real ward (An Hải, Hòa Khánh) is lost.
@pytest.mark.parametrize("text,district,ward", [
    ("1PN quận Sơn Trà phường An Hải", "Sơn Trà", "An Hải"),
    ("1PN Sơn Trà An Hải", "Sơn Trà", "An Hải"),
    ("1PN An Hải, Sơn Trà", "Sơn Trà", "An Hải"),
    ("1PN phường Hòa Khánh quận Liên Chiểu", "Liên Chiểu", "Hòa Khánh"),
])
def test_typed_ward_next_to_a_clashing_district_name_is_kept_on_bot_like_web(h, text, district, ward):
    bot_cid, _ = _bot_guided_add(h, BOT_BROKER, "Chị Lan", text)
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Lan", "district": district, "ward": ward, "bedrooms": 1},
                         uid=WEB_BROKER)
    assert status in (200, 201), body
    assert _row(bot_cid) == _row(body["id"]) == {"district": district, "ward": ward, "bedrooms": 1}


def test_requirement_edit_naming_district_and_ward_stores_both(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Phúc", "district": "Hải Châu", "bedrooms": 2}, uid=BOT_BROKER)
    assert status in (200, 201), body
    cid = body["id"]
    h.bot(BOT_BROKER, text="1PN Sơn Trà An Hải",
          user_data={"editing_client": {"client_id": cid, "field": "requirements"}})
    assert _row(cid) == {"district": "Sơn Trà", "ward": "An Hải", "bedrooms": 1}


# Must stay (rule R17): the HOIAN clash ruling is unchanged by the fix above.
@pytest.mark.parametrize("text,district,ward", [
    ("2PN Sơn Trà", "Sơn Trà", None),
    ("2PN Liên Chiểu", "Liên Chiểu", None),
    ("2PN phường Sơn Trà", "Sơn Trà", "Sơn Trà"),
    ("2PN Hòa Cường Hải Châu", "Hải Châu", "Hòa Cường"),
    ("2PN Hòa Khánh", None, "Hòa Khánh"),
])
def test_clash_names_alone_still_store_the_district_only(h, text, district, ward):
    cid, _ = _bot_guided_add(h, BOT_BROKER, "Chị Mai", text)
    assert _row(cid) == {"district": district, "ward": ward, "bedrooms": 2}


# ---------------------------------------------------------------- NEW 2
# Spec 4.5: "Edit form: the saved ward is selected". Q3 keeps a web ward that
# does not cover the district (and the bot reader stores one, e.g. a paste that
# names Hải Châu and An Hải). Measured round 1: the edit form hides it (empty
# choice) while the row still holds it, so the broker sees no ward.
def test_edit_form_selects_a_saved_ward_that_does_not_cover_the_saved_district(h, tmp_path):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Hà", "district": "Hải Châu", "ward": "An Hải"})
    assert status in (200, 201), body
    cid = body["id"]
    assert (db.get_client(cid)["district"], db.get_client(cid)["ward"]) == ("Hải Châu", "An Hải")
    client = h.web_client(cid)
    api = {"listingCodes": h.listing_codes(), "areaOptions": h.area_options(),
           "client": client, "updateClient": {"updated": ["lease_months"], "client": client}}
    # CLIENTBR-WEB gate r2 (G2, fixture residue): the client form has no single
    # "bedrooms" select any more (multi-choice chips); the other field changed
    # before saving is now the lease length, the ward rule under test is unchanged.
    res = run_form(tmp_path, "/clients/:id/edit", f"/clients/{cid}/edit", api,
                   [{"snap": "loaded"}, {"change": ["lease_months", "9"]}, {"submit": True}],
                   params={"id": cid})
    assert not res["errors"], res["errors"]
    wards, selected = select_options(res["snaps"]["loaded"]["html"], "ward")
    assert selected == "An Hải", (wards, selected)
    assert sent_body(res, "updateClient") == {"lease_months": 9}


# ---------------------------------------------------------------- NEW 3
# Rule R24 / G8 and spec 4.1 "one shared area label": the ward option text
# ("P. An Hải" / "X. Bà Nà") is a text-variant rule. Round 1 rebuilds the
# P./X. prefix in pages-forms.js. The server list must carry the label made by
# the shared function, and the page must show that label as given.
def test_ward_option_text_is_the_server_label_from_the_shared_function(h, tmp_path):
    opts = h.area_options()
    assert len(opts["wards"]) == 15, opts
    for w in opts["wards"]:
        assert w.get("label") == client_rules.client_area_label({"ward": w["name"]}), w
    by_name = {w["name"]: w for w in opts["wards"]}
    assert by_name["Bà Nà"]["label"] == "X. Bà Nà" and by_name["An Hải"]["label"] == "P. An Hải"
    by_name["An Hải"]["label"] = "Nhãn máy chủ An Hải"
    api = {"listingCodes": h.listing_codes(), "areaOptions": opts}
    res = run_form(tmp_path, "/clients/new", "/clients/new", api,
                   [{"change": ["district", "Sơn Trà"]}, {"snap": "after"}])
    assert not res["errors"], res["errors"]
    html = res["snaps"]["after"]["html"]
    wards, _ = select_options(html, "ward")
    assert set(wards) == wards_for("Sơn Trà"), wards
    assert "Nhãn máy chủ An Hải" in html, html[:600]


# Q4 = A (spec 4.1): a commune reads "X.", a ward "P."; no round 0 test pinned
# the commune prefix on a real path.
@pytest.mark.parametrize("fields,label", [
    ({"ward": "Bà Nà"}, "Hòa Vang · X. Bà Nà"),  # one old district: the server fills it
    ({"district": "Hòa Vang", "ward": "Hòa Tiến"}, "Hòa Vang · X. Hòa Tiến"),
    ({"ward": "Hòa Khánh"}, "P. Hòa Khánh"),
])
def test_commune_reads_x_and_ward_reads_p_on_web_and_bot(h, fields, label):
    status, body = h.web("POST", "/api/clients", dict(fields, name="Chị Xuân"), uid=BOT_BROKER)
    assert status in (200, 201), body
    cid = body["id"]
    assert h.web_client(cid, uid=BOT_BROKER).get("area_label") == label
    outbox = h.bot(BOT_BROKER, callback=f"client:{cid}:0:a:a")
    text = "\n".join(m.get("text") or "" for m in outbox)
    assert label in text, text


# Spec 4.1: reason not_in_catalog for district or ward "says the name is not in
# the Da Nang list". Round 0 compares the web sentence with the shared function
# only, so a generic "chưa đúng định dạng" sentence on both sides would pass.
# Wording cited from db/client_rules._client_error_text_base (round 1 lane).
@pytest.mark.parametrize("field", ["ward", "district"])
def test_unknown_area_name_is_refused_as_not_in_the_catalog_not_as_a_format_error(h, field):
    status, body = h.web("POST", "/api/clients", {"name": "Chị Lan", field: "zzz"})
    assert status == 400, body
    text = body.get("error_vi") or ""
    label = "Phường/xã" if field == "ward" else "Khu vực"
    assert text.startswith(label) and "chưa có trong danh mục khu vực" in text, text
    assert "định dạng" not in text, text
    assert not [c for c in db.list_clients(WEB_BROKER, limit=100) if c.get("name") == "Chị Lan"]


# ---------------------------------------------------------------- after A+B
# Not this lane's scope (HOIAN Q9 notice on the bot guided add and the bot
# requirement edit; the paste confirm area line). Pinned so they stay visible.
@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="after A+B (HOIAN-CLEAN): guided add of Hội An gives no outside-area notice")
def test_after_ab_bot_guided_add_of_hoi_an_shows_the_saved_notice(h):
    cid, out = _bot_guided_add(h, BOT_BROKER, "Chị Hội", "2PN Hội An dưới 15tr")
    assert _row(cid)["district"] is None and _row(cid)["ward"] is None
    text = "\n".join(m.get("text") or "" for m in out)
    assert "chưa có trong danh mục khu vực" in text, text


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="after A+B (HOIAN-CLEAN): requirement edit to Hội An clears the area with no notice")
def test_after_ab_requirement_edit_to_hoi_an_says_the_area_filter_is_dropped(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Lộc", "district": "Sơn Trà", "ward": "An Hải"}, uid=BOT_BROKER)
    cid = body["id"]
    out = h.bot(BOT_BROKER, text="Hội An",
                user_data={"editing_client": {"client_id": cid, "field": "requirements"}})
    text = "\n".join(m.get("text") or "" for m in out)
    assert "chưa có trong danh mục khu vực" in text, text


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="after A+B: paste confirm area line is built without the shared area label")
def test_after_ab_paste_confirm_shows_the_shared_area_label(h):
    from broker_clients import feat_clients
    parsed = feat_clients.parse_client_freetext("Chị Lan 0905123456 cần 2PN An Hải dưới 15tr")
    assert (parsed["requirements"].get("district"), parsed["requirements"].get("ward")) == ("Sơn Trà", "An Hải")
    text = feat_clients._paste_confirm_text(parsed, "anh")
    assert "Sơn Trà · P. An Hải" in text, text
