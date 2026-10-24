"""FURN-UI acceptance tests (gate round 0, rules G1 and G9).

FURN-UI = the mini app listing detail grid prints the raw stored code "empty"
for an unfurnished listing, because its own label table in
webapp/static/v2/pages-listings.js:19 has the keys full / basic / none while
the server stores full / basic / empty (schema.py:52) and sends the code as is
(webapp/api.py:176).  Owner 23/10 (FURN-SEND Q4 and Q5): fix it in this small
lane, broker screens keep the short words "Đầy đủ / Cơ bản / Trống", no other
word changes.  Spec: _spec_furn_ui.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7): every server reply is produced by the real HTTP
server (tests/parity_helpers.web_call) on a fresh temp SQLite file, and the
page is the real v2 code run in node through the UISTATES harness
(tests/acceptance/uistates/uis_harness.py: real api2.js, ui2.js, router.js,
forms.js and pages-*.js; only fetch, the platform layer and a small DOM are
replaced).

FURN-UI tests are strict xfail (raises=AssertionError): red on main 3d84d4a,
green once the lane lands (the gate removes the marks).  GUARD tests are green
on main and must stay green.
"""
import json
import os
import re
import sys
from pathlib import Path

import pytest

import config
import db
from parity_helpers import web_call

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "uistates"))
from uis_harness import V2, render, scan  # noqa: E402

BROKER = 7402
SHORT = {"full": "Đầy đủ", "basic": "Cơ bản", "empty": "Trống"}
CARD = {"full": "Đầy đủ nội thất", "basic": "Nội thất cơ bản", "empty": "Không nội thất"}
SENTINEL = "NHÃN-TỪ-MÁY-CHỦ-FURNUI"

FURN_UI = pytest.mark.xfail(strict=True, raises=AssertionError,
                            reason="FURN-UI: detail grid furnishing label from the server")


def _parsed(code, n):
    p = {"district": "Sơn Trà", "bedrooms": 2.0, "bathrooms": 1.0,
         "price_vnd": 9_000_000.0 + n, "building_name": f"FURNTOA{n}",
         "area_m2": 60.0, "property_type": "house", "pet_policy": "ask"}
    if code is not None:
        p["furnishing"] = code
    return p


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Real server replies for one broker with one listing per furnishing code."""
    mp = pytest.MonkeyPatch()
    tmp = tmp_path_factory.mktemp("furnui_db")
    path = os.path.join(str(tmp), "furnui_acceptance.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        ids = {}
        for n, code in enumerate(["full", "basic", "empty", None]):
            ids[code or "missing"] = db.create_listing(
                BROKER, status="submitted", photo_file_ids=[f"ph-FURN-{n}"],
                raw_text=f"Cho thue nha FURNTOA{n} Son Tra",
                parsed=_parsed(code, n), missing_fields=[])
        base = {}
        for p in ("/api/profile", "/api/listing-codes", "/api/listings"):
            status, body = web_call("GET", p, None, BROKER)
            base["GET " + p] = [status, json.dumps(body, ensure_ascii=False)]
        details = {}
        for key, lid in ids.items():
            status, body = web_call("GET", "/api/listing/" + lid, None, BROKER)
            assert status == 200, body
            details[key] = body
        rows = {key: db.get_listing(lid) for key, lid in ids.items()}
        yield {"ids": ids, "base": base, "details": details, "rows": rows,
               "mp": mp, "path": path}
    finally:
        mp.undo()


def _replies(world, key, detail=None):
    r = dict(world["base"])
    lid = world["ids"][key]
    body = detail if detail is not None else world["details"][key]
    r["GET /api/listing/" + lid] = [200, json.dumps(body, ensure_ascii=False)]
    return r


def _grid_cell(html, field="furnishing"):
    """(label, value) of the detail grid button data-field=<field>, or None."""
    m = re.search(r'<button[^>]*class="tn-spec__it[^"]*"[^>]*data-field="' + field +
                  r'"[^>]*>(.*?)</button>', html, re.S)
    if not m:
        return None
    inner = m.group(1)
    lab = re.search(r"<span>(.*?)</span>", inner, re.S)
    val = re.search(r"<b>(.*?)</b>", inner, re.S)
    return (scan(lab.group(1)).alltext if lab else "", scan(val.group(1)).alltext if val else "")


def _detail_cell(tmp_path, world, key, detail=None):
    res = render(tmp_path, "/listings/" + world["ids"][key], _replies(world, key, detail),
                 name="furn_" + key)
    cell = _grid_cell(res["first"]["html"])
    assert cell is not None, "detail grid has no furnishing cell: " + res["first"]["html"][:600]
    return cell


# --------------------------------------------------------------------------
# FURN-UI (strict xfail on main)
# --------------------------------------------------------------------------
def test_detail_grid_shows_trong_for_an_empty_listing(tmp_path, world):
    label, value = _detail_cell(tmp_path, world, "empty")
    assert label == "Nội thất"
    assert "empty" not in value.lower(), value
    assert value == "Trống", value


@pytest.mark.parametrize("code", ["full", "basic", "empty"])
def test_api_detail_sends_the_short_furnishing_label(world, code):
    body = world["details"][code]
    labels = body.get("labels") or {}
    assert labels.get("furnishing") == SHORT[code], labels.get("furnishing")


def test_api_list_sends_the_short_furnishing_label(world):
    status, body = json.loads(json.dumps(world["base"]["GET /api/listings"]))
    body = json.loads(body)
    items = {i["id"]: i for i in body.get("items") or body.get("listings") or []}
    assert items, body
    for code in ("full", "basic", "empty"):
        item = items[world["ids"][code]]
        assert (item.get("labels") or {}).get("furnishing") == SHORT[code], item.get("labels")


@pytest.mark.parametrize("code,want", [("full", "Đầy đủ"), ("basic", "Cơ bản"),
                                       ("empty", "Trống"), (" Empty ", "Trống")])
def test_domain_label_function_gives_the_short_word(code, want):
    import listing_labels
    out = listing_labels.fields({"furnishing": code})
    assert out.get("furnishing") == want, out.get("furnishing")


def test_domain_label_is_empty_when_no_furnishing():
    import listing_labels
    out = listing_labels.fields({})
    assert "furnishing" in out
    assert out["furnishing"] == ""


def test_page_draws_the_server_label_not_its_own_table(tmp_path, world):
    """The page shows whatever label the server sends (R24: no table in the page)."""
    detail = json.loads(json.dumps(world["details"]["full"]))
    detail.setdefault("labels", {})["furnishing"] = SENTINEL
    _label, value = _detail_cell(tmp_path, world, "full", detail)
    assert value == SENTINEL, value


def test_pages_listings_has_no_furnishing_label_table():
    src = (V2 / "pages-listings.js").read_text(encoding="utf-8")
    assert not re.search(r"\bFURN\s*=", src), "pages-listings.js still defines FURN"
    assert "'Trống'" not in src and '"Trống"' not in src


def test_one_short_table_for_mini_app_and_share_page(world):
    """Change one word in the shared table: the API label and /s/ both follow."""
    import listing_labels
    from webapp import share
    table = getattr(listing_labels, "FURNISHING_SHORT_VI", None)
    assert isinstance(table, dict), "listing_labels.FURNISHING_SHORT_VI missing"
    assert table == SHORT
    mp = pytest.MonkeyPatch()
    try:
        mp.setitem(table, "empty", SENTINEL)
        assert listing_labels.fields({"furnishing": "empty"})["furnishing"] == SENTINEL
        assert share._facts(world["rows"]["empty"], 1)["furnishing"] == SENTINEL
        status, body = web_call("GET", "/api/listing/" + world["ids"]["empty"], None, BROKER)
        assert status == 200
        assert body["labels"]["furnishing"] == SENTINEL
    finally:
        mp.undo()


# --------------------------------------------------------------------------
# GUARD (green on main, must stay green)
# --------------------------------------------------------------------------
@pytest.mark.parametrize("code", ["full", "basic"])
def test_guard_detail_grid_full_and_basic_unchanged(tmp_path, world, code):
    label, value = _detail_cell(tmp_path, world, code)
    assert (label, value) == ("Nội thất", SHORT[code])


def test_guard_detail_grid_missing_furnishing_still_asks(tmp_path, world):
    label, value = _detail_cell(tmp_path, world, "missing")
    # pages-listings.js:429 prints "Chưa rõ" for a missing quality field.
    assert (label, value) == ("Nội thất", "Chưa rõ")


@pytest.mark.parametrize("code", ["full", "basic", "empty"])
def test_guard_api_keeps_the_stored_code(world, code):
    """The edit form preselects its chip from this code (pages-forms.js:379)."""
    assert world["details"][code]["furnishing"] == code


def test_guard_edit_form_preselects_the_empty_chip(tmp_path, world):
    lid = world["ids"]["empty"]
    r = _replies(world, "empty")
    res = render(tmp_path, "/listings/" + lid + "/edit", r, name="furn_edit")
    html = res["first"]["html"]
    group = re.search(r'data-chips="furnishing">(.*?)</div>', html, re.S)
    assert group, html[:800]
    chips = re.findall(r'<button[^>]*data-v="([^"]*)"[^>]*aria-pressed="([^"]*)"[^>]*>(.*?)</button>',
                       group.group(1), re.S)
    assert [(v, t) for v, _p, t in chips] == [("full", "Đầy đủ"), ("basic", "Cơ bản"), ("empty", "Không")]
    assert [v for v, p, _t in chips if p == "true"] == ["empty"]


def test_guard_server_saves_empty_and_refuses_none(world):
    lid = world["ids"]["full"]
    status, body = web_call("PUT", "/api/listing/" + lid, {"fields": {"furnishing": "none"}}, BROKER)
    assert status == 400, body
    assert db.get_listing(lid)["parsed"]["furnishing"] == "full"
    status, body = web_call("PUT", "/api/listing/" + lid, {"fields": {"furnishing": "empty"}}, BROKER)
    assert status == 200, body
    assert db.get_listing(lid)["parsed"]["furnishing"] == "empty"
    status, body = web_call("PUT", "/api/listing/" + lid, {"fields": {"furnishing": "full"}}, BROKER)
    assert status == 200, body
    assert db.get_listing(lid)["parsed"]["furnishing"] == "full"


@pytest.mark.parametrize("code", ["full", "basic", "empty"])
def test_guard_share_page_words_unchanged(world, code):
    from webapp import share
    assert share._facts(world["rows"][code], 1)["furnishing"] == SHORT[code]


def test_guard_listing_card_chip_words_unchanged(tmp_path, world):
    res = render(tmp_path, "/listings", dict(world["base"]), name="furn_list")
    text = scan(res["first"]["html"]).alltext
    for code in ("full", "basic", "empty"):
        assert CARD[code] in text, (code, text[:800])


def test_guard_bot_summary_words_unchanged():
    import utils
    assert utils._FURN_SHORT == {"full": "Full", "basic": "Cơ bản", "empty": "Trống"}
