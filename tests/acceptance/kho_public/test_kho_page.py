"""KHO K3: the public page /kho (shell + static files + the data layer/i18n run in node).
The data layer (kho-data.js) and the UI layer (kho-ui.js) are separate on purpose: these tests guard that split,
the single minimum sample size, the English fallback of every language, and that no phone/street reaches the page."""
import json
import os
import re
import shutil
import subprocess

import pytest

from kho_public_harness import A, B, C, D, HASH, PHONES, add, db, flip  # noqa: F401
from test_api import Web, seed  # noqa: F401  (the same real-server harness as the API tests)

import webapp.server as server  # noqa: E402
import kho_public  # noqa: E402

KHO_STATIC = os.path.join(os.path.dirname(server.__file__), "static", "kho")
FILES = ("kho-i18n.js", "kho-data.js", "kho-ui.js", "kho.css")
NODE = shutil.which("node")


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    kho_public.reset()
    w = Web()
    yield w
    w.close()
    kho_public.reset()


def _read(name):
    with open(os.path.join(KHO_STATIC, name), encoding="utf-8") as fh:
        return fh.read()


def test_the_shell_loads_the_static_files_and_stays_noindex(web, db):
    status, html, headers = web.get("/kho")
    assert status == 200 and 'name="robots" content="noindex' in html
    for name in FILES:
        assert "/static/kho/" + name in html, name
    assert "/static/v3/tokens.css" in html   # KHO-V3 (decision 78, 23/11): was v2
    assert "noindex" in headers.get("x-robots-tag", "") and headers.get("x-frame-options") == "DENY"
    assert "googleapis" not in html and "cdn" not in html.lower()
    assert 'data-id="h2"' in web.get("/kho/h2")[1]


def test_the_static_files_are_served_public(web):
    for name in FILES:
        status, body, _ = web.get("/static/kho/" + name)
        assert status == 200 and len(body) > 500, name


def test_no_colour_codes_outside_tokens():
    for name in FILES:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", _read(name)), name + " has a hex colour: colours come from tokens.css only"
    assert not re.search(r"rgba?\(", _read("kho.css"))


def test_the_ui_layer_never_touches_the_network_the_address_bar_or_storage():
    ui = _read("kho-ui.js")
    for banned in ("fetch(", "XMLHttpRequest", "localStorage", "sessionStorage", "location.", "history.", "window.Telegram"):
        assert banned not in ui, "kho-ui.js must not use " + banned + " (go through KhoData)"
    data = _read("kho-data.js")
    for banned in ("document.", "innerHTML", "querySelector"):
        assert banned not in data, "kho-data.js must not touch the DOM (" + banned + ")"
    assert "googleapis" not in (ui + data)


def test_no_minimum_sample_size_is_hard_coded():
    """The minimum n comes from the server (geo.market.MIN_COMPARABLES) everywhere: table, cell, detail line, texts."""
    src = _read("kho-ui.js") + _read("kho-data.js")
    assert not re.search(r"\bn\s*[<>]=?\s*(5|10)\b|\b(5|10)\s*[<>]=?\s*n\b|MIN_?N\s*=\s*\d", src)
    assert "min_n" in _read("kho-data.js")


def test_ui_has_every_state_and_screen():
    ui = _read("kho-ui.js")
    for state in ("rate_limited", "not_found", "empty", "loading", "error"):
        assert state in ui
    assert "disabled" in ui and "RETRY_AFTER_S" in ui, "429 keeps the retry button disabled for a while"
    for screen in ("function home()", "function list()", "function detail()", "function compare()"):
        assert screen in ui


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_data_layer_and_i18n_in_node():
    res = subprocess.run([NODE, os.path.join(os.path.dirname(__file__), "kho_page_node.js"), KHO_STATIC],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    o = json.loads(res.stdout)
    # every key of English reads non-empty in all 5 languages; missing keys fall back to English
    assert o["empty"] == []
    assert o["missingKo"] == 0 and o["koFallsBack"] is True   # K1 (19/11): ko is complete now; the English fallback stays in KhoI18n.t
    assert o["unknownKey"] == "no.such.key" and o["unknownLang"] is True
    assert o["viKeysCoverEn"] == []
    # one minimum, from the server
    assert o["hardMin"] == [] and o["minPlaceholder"] is True and o["sample"] == "Ô có dưới 5 căn không hiện giá."
    # table: n below the minimum never shows a price, no wider-cell fallback
    assert o["minN"] == 5 and o["cols"] == [0, 1, 2, 3]
    assert o["hc2"] == {"n": 7, "ok": True, "median": "13,5tr"}
    assert o["hc3"] == {"n": 4, "ok": False, "median": None}
    assert o["hc1"] == {"n": 0, "ok": False, "median": None}
    assert o["defaultType"] == "apartment" and o["studioCols"] == [0]
    # detail position
    assert (o["posOk"], o["posCls"], o["posKey"], o["posPct"], o["posN"], o["posMin"]) == (True, "dn", "mk.lv.lo", 14, 6, 5)
    assert o["posScaleOrdered"] is True
    assert (o["lackOk"], o["lackN"], o["lackMin"]) == (False, 3, 5)
    assert o["levels"] == ["dn", "dn", "eq", "up", "vup"]
    # API parameters: ko asks the API in English; filters map to the server's names
    assert o["params"]["lang"] == "en" and o["paramsVi"] == "vi"
    assert o["params"]["district"] == "Hải Châu" and o["params"]["bedrooms"] == "1,2" and o["params"]["property_type"] == "house"
    assert (o["params"]["min_price"], o["params"]["max_price"], o["params"]["sort"], o["params"]["page"]) == (8000000, 15000000, "price_asc", 2)
    assert o["activeCount"] == 5
    assert o["money"][0] == "12,5 tr" and o["money"][1] == "12.5M" and o["money"][4] == "1250万" and "млн" in o["money"][2]
    assert o["date"] == ["01/12/2026", "Dec 1, 2026", "-", "soon"]
    assert o["updToday"] is True and o["updOld"] is False
    assert o["bot"] == [None, None, None, "https://t.me/truenest_sale_bot"]
    assert o["botDeep"] == ["https://t.me/truenest_sale_bot?start=k_0123456789ab", "https://t.me/truenest_sale_bot", "https://t.me/truenest_sale_bot"]
    assert o["route"] == {"view": "list", "district": "Sơn Trà", "beds": ["1", "2"], "price": "8-15", "sort": "desc", "lang": "ru"}
    assert o["detailRoute"] == "abc/1" and o["badPrice"] == "any"
    assert o["url"][0] == "/kho" and o["url"][1] == "/kho/a%20b" and "view=list" in o["url"][2]
    assert o["best"] == [1] and o["tie"] == []


def _market_seed(db):
    """6 apartments of Hải Châu / 2 bedrooms (one cell with n=6), 3 of Sơn Trà / 1 bedroom (n=3: below the minimum)."""
    for i, p in enumerate([9, 10, 11, 12, 13, 14]):
        add(db, "m%d" % i, [A, B, C, D][i % 4], hashes=[(0x0101010101010101 * (i + 1)) % (1 << 64)],
            price_vnd=p * 1_000_000, district="Hải Châu", bedrooms=2)
    for i in range(3):
        add(db, "n%d" % i, [A, B, C][i], hashes=[(0x1234567800000000 * (i + 3) + i) % (1 << 64)],
            price_vnd=(5 + i) * 1_000_000, district="Sơn Trà", bedrooms=1)


def test_market_endpoint(web, db):
    _market_seed(db)
    status, data, headers = web.get("/api/kho/market?lang=ko")
    assert status == 200 and data["lang"] == "ko"
    from geo import market
    assert data["min_n"] == market.MIN_COMPARABLES == 5
    cells = {(c["district"], c["bedrooms"], c["property_type"]): c for c in data["cells"]}
    big = cells[("Hải Châu", 2, "apartment")]
    assert big["n"] == 6 and big["median"] == 11_500_000
    small = cells[("Sơn Trà", 1, "apartment")]
    assert small["n"] == 3 and small["median"] is None, "below the minimum: only the count, never a median"
    assert data["labels"]["property_type"]["apartment"] and data["labels"]["amenities"]["pool"]
    assert data["labels"]["furnishing"]["full"] != data["labels"]["furnishing"]["empty"]
    assert "noindex" in headers.get("x-robots-tag", "") and headers.get("x-frame-options") == "DENY"
    assert data["renter_bot"] == ""


def test_market_endpoint_counts_one_home_once(web, db):
    """Two brokers post one home (same photos): the cell counts it once."""
    add(db, "d1", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000, district="Hải Châu", bedrooms=2)
    add(db, "d2", B, hashes=[HASH[0], flip(HASH[1], 3)], price_vnd=11_000_000, district="Hải Châu", bedrooms=2)
    cell = next(c for c in web.get("/api/kho/market")[1]["cells"] if c["district"] == "Hải Châu")
    assert cell["n"] == 1


def test_nothing_private_reaches_the_page_or_its_json(web, db):
    seed(db)
    _market_seed(db)
    blobs = [json.dumps(web.get(p)[1], ensure_ascii=False) for p in ("/api/kho/market", "/api/kho", "/api/kho/h2")]
    blobs.append(web.get("/kho")[1])
    blobs += [_read(n) for n in FILES]
    for blob in blobs:
        for phone in list(PHONES.values()) + ["0909999999"]:
            assert phone not in blob
        for secret in ("Bach Dang", "Secret Tower", "raw post"):
            assert secret not in blob


def test_market_endpoint_shares_the_rate_limit(web, db):
    seed(db)
    for _ in range(kho_public.PER_MINUTE):
        assert web.get("/api/kho/market")[0] == 200
    assert web.get("/api/kho/market")[0] == 429
    assert web.get("/api/kho")[0] == 429, "one budget per visitor for list, detail and market"


def test_detail_carries_the_minimum_and_the_level(web, db):
    _market_seed(db)
    add(db, "subj", A, hashes=[0x5555555555555555], price_vnd=9_000_000, district="Hải Châu", bedrooms=2)
    status, data, _ = web.get("/api/kho/subj")
    assert status == 200 and data["market"]["min_n"] == 5
    assert data["market"]["level"] in ("very_low", "low", "fair", "high", "very_high")
    status, data, _ = web.get("/api/kho/n0")
    assert data["market"]["insufficient_data"] is True and data["market"]["min_n"] == 5 and data["market"]["count"] == 2


def test_bot_name_comes_from_the_environment(web, db, monkeypatch):
    monkeypatch.setenv("RENTER_BOT_USERNAME", "@truenest_sale_stagingbot")
    assert web.get("/api/kho/market")[1]["renter_bot"] == "truenest_sale_stagingbot"


def test_detail_has_a_start_code_the_bot_can_turn_back(web, db):
    from db import public_stock
    add(db, "tg:0123456789ab", A, hashes=[HASH[0]], price_vnd=9_000_000, district="Hải Châu", bedrooms=2)
    status, data, _ = web.get("/api/kho/tg%3A0123456789ab")
    assert status == 200 and data["start_code"] == "k_0123456789ab"
    assert public_stock.entry_from_start_code("k_0123456789ab", db)["id"] == "tg:0123456789ab"
    assert public_stock.entry_from_start_code(" k_0123456789ab ", db) is not None
    assert public_stock.start_code("tg:0123456789ab") == "k_0123456789ab"
    for bad in ("m0", "tg:xyz", "", None, "tg:0123456789ABCDEF"):
        assert public_stock.start_code(bad) is None
    for bad in ("k_", "k_xyz", "k_0123456789AB", "photos_1", "k_0123456789abc", None, "k_000000000000"):
        assert public_stock.entry_from_start_code(bad, db) is None
