"""MMAP 10/12/2026 (Khanh chose plan B on 10/12): the Map tab of the public broker page /m/<name>.
One circle per home on a Google Maps JS map (built only when the tab opens), ward level only (KHOREVIEW2 D34), clustered
when zoomed out; a static map with one numbered pin per home when the dynamic map is not allowed or fails.
Covers: the HTML never shows a street / building / house number; the quota route (count, cap, label, rate limit, no key);
the static fallback; the cluster function; the 8-second browser fallback; no hex colour in the new files."""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "acceptance" / "brokerkho"))
from brokerkho_harness import P, app, open_page, world  # noqa: E402,F401

STATIC = ROOT / "webapp" / "static"
NEW_FILES = (STATIC / "m" / "m-map.js", STATIC / "m" / "m-cluster.js", STATIC / "m" / "m.js", STATIC / "m" / "m-data.js",
             STATIC / "m" / "m.css")
FAKE_JS_KEY = "AIzaTEST-js-key-not-real"
FAKE_SECRET = "bW1hcC1hY2NlcHRhbmNlLXNlY3JldC0wMTIzNDU2Nzg5"


def _block(raw, name):
    m = re.search(r'<script type="application/json" data-gmap-data>(.*?)</script>', raw, re.S)
    assert m, "the map block must carry its data as JSON"
    return json.loads(m.group(1))


def _three_homes(w):
    # two homes in ward An Hai, one in Hai Chau; street, building and house number are in the post and must never show
    # no street here: these homes are placed by their ward (radius 1000 m); the street-placed homes are in _street_homes
    w.add("L1", P, district="Sơn Trà", ward="An Hải", street="", building_name="Secret Tower")
    w.add("L2", P, district="Sơn Trà", ward="An Hải", street="", building_name="Secret Tower")
    w.add("L3", P, district="Hải Châu", ward="Hải Châu", street="", building_name="Secret Tower")


def _street_homes(w):
    # three homes on a street the catalogue knows; the street, the building and the house number are in the post
    for lid in ("S1", "S2", "S3"):
        w.add(lid, P, district="Hải Châu", ward="Hải Châu", street="Bạch Đằng", building_name="Secret Tower")


def _street_centre():
    from geo import map_geo
    target = map_geo.resolve_map_target({"district": "Hải Châu", "ward": "Hải Châu", "street": "Bạch Đằng"})
    assert target and target["level"] == "street", target
    return target["lat"], target["lon"]


def _dist_m(a, b):
    import math
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return 6371000.0 * math.hypot(x, math.radians(b[0] - a[0]))


def _map_panel(raw):
    start = raw.index("data-map hidden")
    return raw[start:]


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_KEY", "AIzaTEST-static-key-not-real")
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", FAKE_SECRET)


# ------------------------------------------------------------------ the page: one circle per home, ward level only
@pytest.mark.timeout(120)
def test_map_data_has_one_ward_level_circle_per_home_and_no_street_or_building(app, keys):
    _three_homes(app.world)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    homes = _block(raw, "data")
    assert {h["id"] for h in homes} == {"L1", "L2", "L3"}, "one entry per home"
    assert all(h["r"] == 1000 for h in homes), "radius = ward level (D34), never smaller"
    centres = {"L1": (16.07, 108.236), "L3": (16.059, 108.219)}
    for h in homes:
        lat0, lon0 = centres["L3"] if h["id"] == "L3" else centres["L1"]
        assert abs(h["lat"] - lat0) < 0.0045 and abs(h["lng"] - lon0) < 0.0045, "within the ring (<= 450 m) of the ward centre"
    by_id = {h["id"]: h for h in homes}
    assert (by_id["L1"]["lat"], by_id["L1"]["lng"]) != (by_id["L2"]["lat"], by_id["L2"]["lng"]), "same-ward homes are spread"
    assert (by_id["L3"]["lat"], by_id["L3"]["lng"]) == (16.059, 108.219), "a lone home keeps the rounded ward centre"
    panel = _map_panel(raw)
    for secret in ("Bạch Đằng", "Secret Tower", "12 Bạch", "Bach Dang", "bach dang", "secret tower"):
        assert secret not in raw, "the whole /m/ page must not show %r (Khanh 10/12: no street in data-q either)" % secret
    for secret in ("street", "building"):
        assert secret not in panel, "the map panel must not show %r" % secret
    assert re.search(r'data-q="[^"]*hải châu', raw), "the search text still has the area name"
    for h in homes:
        assert set(h) == {"id", "lat", "lng", "r", "href", "title", "price", "area", "photo"}, h
    assert "maps/api/js" not in raw and "m-map.js" not in raw and "gmap-near.js" not in raw, "no Google JS before the tab is opened"


@pytest.mark.timeout(120)
def test_a_home_with_no_ward_centre_gets_no_circle_and_no_ward_at_all_means_no_map(app, keys):
    w = app.world
    w.add("L1", P, district="Hải Châu", ward="Hải Châu", street="")
    w.add("L2", P, district="Hải Châu", ward="Thạch Thang", street="")      # an old ward name the catalogue does not know
    slug = open_page(app, P)
    homes = _block(app.m(slug)[2], "data")
    assert [h["id"] for h in homes] == ["L1"]
    w.exec("UPDATE tg_listings SET parsed=json_remove(parsed, '$.ward') WHERE id='L1'")
    raw = app.m(slug)[2]
    assert "data-gmap" not in raw, "no ward centre at all -> the map is dropped"
    assert "Chưa có căn nào đủ thông tin khu vực" in raw, "the empty state says why (M8)"
    assert 'data-tab="map"' in raw and 'data-area="Hải Châu"' in raw, "the area list stays"


@pytest.mark.timeout(120)
def test_static_fallback_has_a_numbered_pin_per_home_and_no_area_circles(app, keys):
    _three_homes(app.world)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    tpl = re.search(r"<template data-gmap-static>(.*?)</template>", raw, re.S).group(1)
    pins = re.findall(r'<a class="kb-pin" href="(/m/[^"]+)"[^>]*>(\d+)</a>', tpl)
    assert [n for _h, n in pins] == ["1", "2", "3"] and all(h.startswith("/m/" + slug + "/L") for h, _n in pins)
    assert "maps.googleapis.com/maps/api/staticmap" in tpl and "signature=" in tpl and 'class="kb-dk"' in tpl
    assert "kb-area" not in raw, "the old area circles are gone"
    assert "Mỗi số là một căn" in tpl, "the static note (M2s)"


@pytest.mark.timeout(120)
def test_static_fallback_without_keys_is_the_not_loaded_note(app, monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_SIGNING_SECRET", raising=False)
    _three_homes(app.world)
    slug = open_page(app, P)
    tpl = re.search(r"<template data-gmap-static>(.*?)</template>", app.m(slug)[2], re.S).group(1)
    assert "m-nomap" in tpl and "kb-pin" not in tpl


@pytest.mark.timeout(120)
def test_english_page_uses_the_new_english_sentences(app, keys):
    _three_homes(app.world)
    slug = open_page(app, P)
    raw = app.m(slug, "lang=en")[2]
    assert "Approximate location, based on the listing details." in raw
    assert "Each number is one home" in raw
    assert "Each circle is an area, not a home" not in raw


# ------------------------------------------------------------------ the quota route
@pytest.mark.timeout(120)
def test_mapmode_without_a_key_is_static_and_counts_nothing(app, monkeypatch):
    from renter import near_quota
    monkeypatch.delenv("GOOGLE_MAPS_JS_KEY", raising=False)
    slug = open_page(app, P)
    status, data, _raw, _h = app.call("GET", "/api/m/%s/mapmode" % slug)
    assert (status, data) == (200, {"mode": "static"})
    assert near_quota.used(__import__("time").time()) == 0


@pytest.mark.timeout(120)
def test_mapmode_counts_each_load_with_the_m_page_label_and_stops_at_the_cap(app, monkeypatch):
    import time
    from renter import near_quota
    monkeypatch.setenv("GOOGLE_MAPS_JS_KEY", FAKE_JS_KEY)
    monkeypatch.setenv("NEAR_MAP_MONTHLY_LIMIT", "3")
    slug = open_page(app, P)
    for _ in range(3):
        status, data, _r, _h = app.call("GET", "/api/m/%s/mapmode" % slug)
        assert status == 200 and data == {"mode": "dynamic", "key": FAKE_JS_KEY}
    assert near_quota.used(time.time()) == 3 and near_quota.used_by_source(time.time(), "m_page") == 3
    status, data, _r, _h = app.call("GET", "/api/m/%s/mapmode" % slug)
    assert (status, data) == (200, {"mode": "static"}), "past the monthly cap the answer is static"
    assert near_quota.used(time.time()) == 3, "a refused answer is not counted"


@pytest.mark.timeout(120)
def test_the_label_is_separate_from_the_renter_map_and_shares_the_total(tmp_path, monkeypatch):
    from renter import near_quota
    monkeypatch.setenv("GOOGLE_MAPS_JS_KEY", FAKE_JS_KEY)
    db_path = str(tmp_path / "q.db")
    from db import renter
    renter.connect(db_path).close()
    near_quota.mode(1_800_000_000, db_path)                      # the renter pin box, no label
    near_quota.mode(1_800_000_000, db_path, source="m_page")
    assert near_quota.used(1_800_000_000, db_path) == 2
    assert near_quota.used_by_source(1_800_000_000, "m_page", db_path) == 1


@pytest.mark.timeout(120)
def test_mapmode_is_404_for_a_closed_page_and_spends_nothing(app, monkeypatch):
    import time
    from renter import near_quota
    monkeypatch.setenv("GOOGLE_MAPS_JS_KEY", FAKE_JS_KEY)
    assert app.call("GET", "/api/m/no-such-name/mapmode")[0] == 404
    assert near_quota.used(time.time()) == 0


def test_mapmode_is_limited_to_30_an_hour_per_ip(monkeypatch):
    import public_rate
    assert public_rate.kind_for("GET", "/api/m/hoa-le/mapmode") == "mapmode"
    assert public_rate.kind_for("GET", "/api/m/hoa-le/areas") is None
    monkeypatch.delenv("PUBLIC_RATE_MAPMODE", raising=False)
    public_rate.clear()
    ip = "203.0.113.7"
    try:
        assert all(public_rate.allowed("mapmode", ip, now=1000.0 + i) for i in range(30))
        assert public_rate.allowed("mapmode", ip, now=1100.0) is False, "the 31st call inside the hour is refused"
        assert public_rate.allowed("mapmode", "203.0.113.8", now=1100.0), "another IP has its own budget"
        assert public_rate.allowed("mapmode", ip, now=1000.0 + 3601), "an hour later it is open again"
    finally:
        public_rate.clear()


# ------------------------------------------------------------------ the cluster function (no browser)
def _node(js):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    done = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.mark.timeout(60)
def test_seeds_group_overlapping_circles_and_split_far_homes_only_when_zoomed_in():
    """Khanh 10/12: one kind of mark (a circle); circles that overlap are one circle with a count, at every zoom (homes of one
    ward share the same 1 km area, splitting them only stacks identical circles); homes 3 km apart merge only when zoomed out."""
    src = (STATIC / "m" / "m-cluster.js").read_text(encoding="utf-8")
    js = ("global.window = global; " + src + "; const C = window.MMapCluster;"
          "const pts = [{lat:16.0600,lng:108.2200,r:1000},{lat:16.0610,lng:108.2210,r:1000},{lat:16.0620,lng:108.2195,r:1000},"
          "{lat:16.0600,lng:108.2480,r:500}];"
          "const sizes = z => C.seeds(pts, z).map(c => c.members.length).sort();"
          "process.stdout.write(JSON.stringify({z9: sizes(9), z12: sizes(12), z17: sizes(17), zero: C.seeds([], 10).length,"
          "all: C.seeds(pts, 12).flatMap(c => c.members).sort(), cell: 'cluster' in C}))")
    out = _node(js)
    assert out["z9"] == [4], "zoomed far out, everything near is one circle"
    assert out["z12"] == [1, 3] and out["z17"] == [1, 3], "the same-ward circles stay one group; the home 3 km away is alone"
    assert out["zero"] == 0 and out["all"] == [0, 1, 2, 3], "every home is in exactly one group"
    assert out["cell"] is False, "the grid-cell clustering is gone (it split close homes at random)"


# ------------------------------------------------------------------ colours and layers
def test_no_hex_colour_and_no_direct_telegram_or_location_in_the_new_map_files():
    for p in NEW_FILES:
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), "%s has a hex colour (colours go through tokens.css)" % p.name
    for name in ("m-map.js", "m-cluster.js"):
        text = (STATIC / "m" / name).read_text(encoding="utf-8")
        assert not re.search(r"window\.Telegram|location\.|fetch\(", text), "%s must stay a pure DOM/Google layer" % name


# ------------------------------------------------------------------ the browser: tab flow and the fallbacks
def _browser(app, slug, handler, wait_ms, scheme="light", shots=None, timing=None):
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # browser binary missing
            pytest.skip(str(exc))
        page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
        calls = []
        page.route("**/*", lambda route: handler(route, calls))
        page.goto("http://127.0.0.1:%d/m/%s" % (app.port, slug))
        page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
        t_tab = time.time()
        page.click('[data-tab="map"]')
        page.wait_for_function("document.querySelector('[data-gmap]').getAttribute('data-state') === 'static'", timeout=wait_ms)
        if timing is not None:          # READYFIX 12/12: from the tap on the map tab, not from launching Chromium
            timing["tab_to_static"] = time.time() - t_tab
        info = page.evaluate("({pins: document.querySelectorAll('.kb-pin').length, loadHidden: document.querySelector('[data-gmap-load]').hidden})")
        if shots:
            page.screenshot(path=str(shots), full_page=False)
        browser.close()
    return info, calls


def _png(route, dark=False):
    from io import BytesIO
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (640, 480), (36, 47, 62) if dark else (226, 232, 220))
    d = ImageDraw.Draw(img)
    for i in range(0, 640, 80):
        d.line([(i, 0), (i, 480)], fill=(70, 84, 100) if dark else (200, 208, 196), width=2)
    for j in range(0, 480, 80):
        d.line([(0, j), (640, j)], fill=(70, 84, 100) if dark else (200, 208, 196), width=2)
    buf = BytesIO(); img.save(buf, "PNG")
    route.fulfill(status=200, content_type="image/png", body=buf.getvalue())


def _handler(mode_answer, dark=False, hang_script=False):
    def handle(route, calls):
        url = route.request.url
        if "/mapmode" in url:
            calls.append("mapmode")
            if mode_answer is None:
                route.fulfill(status=429, content_type="application/json", body='{"error":"rate_limited"}')
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(mode_answer))
        elif "maps.googleapis.com/maps/api/staticmap" in url:
            _png(route, dark)
        elif "maps.googleapis.com/maps/api/js" in url:
            calls.append("google_js")
            if hang_script:
                return          # never answered: the 8-second guard must win
            route.abort()
        elif url.startswith("http://127.0.0.1"):
            route.continue_()
        else:
            route.abort()
    return handle


@pytest.mark.timeout(120)
@pytest.mark.parametrize("answer", [{"mode": "static"}, None, {"mode": "dynamic", "key": FAKE_JS_KEY}],
                         ids=["quota-spent", "rate-limited-429", "google-script-fails"])
def test_the_tab_falls_back_to_the_static_pin_map(app, keys, answer):
    _three_homes(app.world)
    slug = open_page(app, P)
    info, calls = _browser(app, slug, _handler(answer), 20000)
    assert info == {"pins": 3, "loadHidden": True}
    assert calls.count("mapmode") == 1, "one question to the server, only when the tab was opened"


@pytest.mark.timeout(120)
def test_no_request_to_google_js_or_the_map_route_before_the_tab_is_opened(app, keys):
    sync = pytest.importorskip("playwright.sync_api")
    _three_homes(app.world)
    slug = open_page(app, P)
    with sync.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:
            pytest.skip(str(exc))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        page.route("**/maps.googleapis.com/**", lambda route: route.abort())
        page.goto("http://127.0.0.1:%d/m/%s" % (app.port, slug), wait_until="networkidle")
        browser.close()
    assert not [u for u in seen if "mapmode" in u or "maps/api/js" in u or "m-map.js" in u], seen


@pytest.mark.timeout(120)
def test_a_script_that_never_answers_gives_the_static_map_after_8_seconds(app, keys):
    _three_homes(app.world)
    slug = open_page(app, P)
    timing = {}
    info, _calls = _browser(app, slug, _handler({"mode": "dynamic", "key": FAKE_JS_KEY}, hang_script=True), 20000, timing=timing)
    waited = timing["tab_to_static"]   # READYFIX 12/12: Chromium launch + page load (6-14 s on a busy Windows box) no longer counted
    assert info["pins"] == 3 and waited < 14, waited



# ------------------------------------------------------------------ the dynamic path against a stub of google.maps
STUB = r"""
(function () {
  var zoom = 12, circles = [], markers = [];
  function Bounds() { this.n = 0; }
  Bounds.prototype.extend = function () { this.n++; return this; };
  Bounds.prototype.union = function () { return this; };
  function Obj(o) { this.o = o || {}; this.l = {}; this.map = null; }
  Obj.prototype.addListener = function (ev, fn) { (this.l[ev] = this.l[ev] || []).push(fn); return { remove: function () {} }; };
  Obj.prototype.fire = function (ev) { (this.l[ev] || []).forEach(function (f) { f(); }); };
  Obj.prototype.setMap = function (m) { this.map = m; };
  Obj.prototype.setOptions = function (o) { for (var k in o) this.o[k] = o[k]; };
  function GMap(el, o) { Obj.call(this, o); zoom = o.zoom; window.__gmap = this; window.__gestures = o.gestureHandling; }
  GMap.prototype = Object.create(Obj.prototype);
  GMap.prototype.getZoom = function () { return zoom; };
  GMap.prototype.setZoom = function (z) { zoom = z; this.fire('zoom_changed'); };
  GMap.prototype.fitBounds = function () {};
  function Circle(o) { Obj.call(this, o); this.map = (o && o.map) || null; circles.push(this); }
  Circle.prototype = Object.create(Obj.prototype);
  Circle.prototype.getBounds = function () { return new Bounds(); };
  function Marker(o) { Obj.call(this, o); this.map = o.map; markers.push(this); }
  Marker.prototype = Object.create(Obj.prototype);
  window.__stub = { circles: circles, markers: markers };
  window.google = { maps: { Map: GMap, Circle: Circle, Marker: Marker, LatLngBounds: Bounds, SymbolPath: { CIRCLE: 0 },
    event: { addListenerOnce: function (m, ev, fn) { setTimeout(fn, 0); } } } };
  window.__tnGmapReady();
})();
"""


@pytest.mark.timeout(120)
def test_dynamic_map_with_a_stub_group_circle_list_below_and_gestures(app, keys):
    sync = pytest.importorskip("playwright.sync_api")
    _three_homes(app.world)
    slug = open_page(app, P)
    with sync.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:
            pytest.skip(str(exc))
        page = browser.new_page(viewport={"width": 390, "height": 844})

        def handle(route):
            url = route.request.url
            if "/mapmode" in url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"mode": "dynamic", "key": FAKE_JS_KEY}))
            elif "maps.googleapis.com/maps/api/js" in url:
                route.fulfill(status=200, content_type="application/javascript", body=STUB)
            elif url.startswith("http://127.0.0.1"):
                route.continue_()
            else:
                route.abort()
        page.route("**/*", handle)
        page.goto("http://127.0.0.1:%d/m/%s" % (app.port, slug))
        page.click('[data-tab="map"]')
        page.wait_for_function("document.querySelector('[data-gmap]').getAttribute('data-state') === 'js'", timeout=15000)
        assert page.evaluate("window.__gestures") == "cooperative", "one finger keeps scrolling the page"
        assert page.evaluate("window.__stub.circles.slice(0, 3).every(c => c.o.radius === 1000)")
        assert page.evaluate("document.querySelectorAll('.kb-pin, .kb-card').length") == 0, "no pins, no floating card"
        page.wait_for_function("window.__stub.markers.some(m => m.map)", timeout=3000)
        # two homes in An Hai share one 1 km circle at every zoom; Hai Chau (about 2.5 km away) joins them only far out
        # Khanh 11/12: every circle carries a number, a lone home shows «1»
        for z, want in ((8, {"m": ["3"], "homes": 0, "group": 1}), (12, {"m": ["1", "2"], "homes": 1, "group": 1}),
                        (16, {"m": ["1", "2"], "homes": 1, "group": 1})):
            page.evaluate("window.__gmap.setZoom(%d)" % z)
            out = page.evaluate("({m: window.__stub.markers.filter(m => m.map).map(m => m.o.label.text).sort(),"
                                " homes: window.__stub.circles.slice(0, 3).filter(c => c.map).length,"
                                " group: window.__stub.circles.slice(3).filter(c => c.map).length})")
            assert out == want, (z, out)
        assert page.evaluate("document.querySelector('.kb-gm__picked').hidden") is True
        page.evaluate("window.__stub.markers.filter(m => m.map && m.o.label.text === '2')[0].fire('click')")
        got = page.evaluate("(() => { const b = document.querySelector('.kb-gm__picked');"
                            " return {hidden: b.hidden, head: b.querySelector('.kb-gm__ph').textContent,"
                            " hrefs: [...b.querySelectorAll('.kb-gm__lst a[href]')].map(a => a.getAttribute('href'))}; })()")
        assert got["hidden"] is False and "2" in got["head"], got
        assert len(got["hrefs"]) == 2 and all(h.startswith("/m/%s/L" % slug) for h in got["hrefs"]), got
        page.evaluate("window.__stub.circles.slice(0, 3).filter(c => c.map)[0].fire('click')")
        one = page.evaluate("document.querySelectorAll('.kb-gm__picked .kb-gm__lst a[href]').length")
        assert one == 1, "a single circle lists its one home below the map"
        page.click(".kb-gm__x")
        assert page.evaluate("document.querySelector('.kb-gm__picked').hidden") is True
        # Khanh 11/12: the map tab has the list's filters (same state); a chip keeps only that area's circles
        assert page.evaluate("document.querySelectorAll('.m-mapbar [data-search], .m-mapbar [data-filter]').length") == 2
        assert page.evaluate("document.querySelectorAll('.m-mapbar [data-view-grid]').length") == 0
        page.click(".m-mapbar .v3-chip[data-area='Hải Châu']")
        out = page.evaluate("({m: window.__stub.markers.filter(m => m.map).map(m => m.o.label.text),"
                            " homes: window.__stub.circles.slice(0, 3).filter(c => c.map).length,"
                            " list: [...document.querySelectorAll('[data-list-panel] .v3-chip.is-on')].map(c => c.dataset.area)})")
        assert out == {"m": ["1"], "homes": 1, "list": ["Hải Châu"]}, out
        assert page.evaluate("document.querySelector('[data-map]').hasAttribute('data-live')"), "live map hides the area list"

        browser.close()


# ------------------------------------------------------------------ 390 px pictures (only when MMAP_SHOTS names a folder)
@pytest.mark.timeout(120)
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_static_map_tab_390px_screenshots(app, keys, scheme):
    import os
    out = os.environ.get("MMAP_SHOTS")
    if not out:
        pytest.skip("set MMAP_SHOTS to a folder to take the pictures")
    w = app.world
    wards = (("Hải Châu", "Hải Châu"), ("Sơn Trà", "An Hải"), ("Sơn Trà", "An Hải"), ("Thanh Khê", "Thanh Khê"),
             ("Ngũ Hành Sơn", "Ngũ Hành Sơn"), ("Cẩm Lệ", "Hòa Xuân"), ("Hải Châu", "Hòa Cường"))
    for i, (district, ward) in enumerate(wards, 1):
        w.add("D%d" % i, P, district=district, ward=ward, price_vnd=8_000_000 + i * 1_500_000)
    slug = open_page(app, P)
    folder = pathlib.Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    info, _calls = _browser(app, slug, _handler({"mode": "static"}, dark=scheme == "dark"), 20000, scheme=scheme,
                            shots=folder / ("m-map-static-390-%s.png" % scheme))
    assert info["pins"] == len(wards)


# ------------------------------------------------------------------ Khanh 10/12: a home with a street is placed by the street
def _street_json(app, slug):
    return {h["id"]: h for h in _block(app.m(slug)[2], "data")}


def _min_dist_to_street(homes):
    centre = _street_centre()
    return min(_dist_m(centre, (h["lat"], h["lng"])) for h in homes.values())


@pytest.mark.timeout(120)
def test_street_homes_are_shifted_150_to_250m_from_the_street_midpoint_with_a_500m_circle(app, keys):
    _street_homes(app.world)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    homes = _street_json(app, slug)
    assert set(homes) == {"S1", "S2", "S3"}
    centre = _street_centre()
    for h in homes.values():
        assert h["r"] == 500, "a home placed by its street gets a 500 m circle"
        d = _dist_m(centre, (h["lat"], h["lng"]))
        assert 150 <= d <= 340, "centre is shifted off the street midpoint (150-250 m, plus the 3-decimal rounding): %.0f m" % d
        for v in (h["lat"], h["lng"]):
            assert round(v, 3) == v, "coordinates leave the server rounded to 3 decimals"
    assert _min_dist_to_street(homes) >= 150, "no circle may be centred on the street midpoint (Khanh 10/12)"
    again = _street_json(app, slug)
    assert {k: (v["lat"], v["lng"]) for k, v in again.items()} == {k: (v["lat"], v["lng"]) for k, v in homes.items()}, \
        "the shift is fixed per home id: a reload never moves a circle"
    for secret in ("Bạch Đằng", "Bach Dang", "bach dang", "Secret Tower", "secret tower", "12 Bạch"):
        assert secret not in raw, "the whole /m/ page must not show %r (street, building)" % secret


@pytest.mark.timeout(120)
def test_the_street_shift_test_has_teeth_a_zero_shift_puts_a_circle_on_the_street(app, keys, monkeypatch):
    import broker_page
    monkeypatch.setattr(broker_page, "STREET_OFFSET_MIN_M", 0)
    monkeypatch.setattr(broker_page, "STREET_OFFSET_SPAN_M", 0)
    _street_homes(app.world)
    slug = open_page(app, P)
    assert _min_dist_to_street(_street_json(app, slug)) < 150, "with no shift the 150 m check above must be the one that fails"


@pytest.mark.timeout(120)
def test_a_street_and_a_ward_only_home_mix_and_the_static_pins_use_the_shifted_points(app, keys, monkeypatch):
    from geo import map_google
    seen = {}
    real = map_google.area_map
    monkeypatch.setattr(map_google, "area_map", lambda points, **kw: seen.setdefault("pts", list(points)) and real(points, **kw))
    w = app.world
    w.add("S1", P, district="Hải Châu", ward="Hải Châu", street="Bạch Đằng")
    w.add("W1", P, district="Sơn Trà", ward="An Hải", street="")
    slug = open_page(app, P)
    homes = _street_json(app, slug)
    assert homes["S1"]["r"] == 500 and homes["W1"]["r"] == 1000
    order = [h for h in _block(app.m(slug)[2], "data")]
    pts = dict(zip([h["id"] for h in order], seen["pts"]))
    assert pts["S1"] == (homes["S1"]["lat"], homes["S1"]["lng"]), "the static pin sits at the shifted point of its circle"
    assert pts["W1"] == (16.07, 108.236), "a ward-placed home keeps the ward centre on the static map"


# ------------------------------------------------------------------ MPROFILE 10/12: the profile header keeps the map tab whole
@pytest.mark.timeout(120)
def test_profile_page_keeps_the_map_tab_and_featured_lives_in_the_list_panel(app, keys):
    """MPROFILE 10/12: «Căn nổi bật» moved under the two tabs, inside the list panel, so the Map tab hides it; the map
    block, the area rows and the no-street rule are unchanged by the new header / floating contact button."""
    _three_homes(app.world)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    panel = raw[raw.index("data-list-panel"):raw.index("data-map hidden")]
    assert 'data-group="featured"' in panel, "featured is part of the list panel (hidden on the Map tab)"
    assert "data-gmap" in _map_panel(raw) and 'data-tab="map"' in raw
    assert "Bạch Đằng" not in raw and "Secret Tower" not in raw