"""GMAP acceptance (Opus, 08/11/2026; rule R21: Codex must not edit this file).

Owner popup 08/11 after the side-by-side pictures: the listing map moves from stored OSM tiles to Google Maps
Static.  Spec: .coord/gmap/spec.md.  Google Terms (rev. 28/10/2026): no caching or re-serving of the image, no use
next to a non-Google map, keep the Google logo and the "Map data" line visible, sign every URL on the server.

Interface the lane must provide (fixed here so the tests can name it):
  map_google.static_url(target, *, lang="vi", dark=False) -> str | None
      target = map_geo.resolve_map_target(...) dict; reads GOOGLE_MAPS_KEY and GOOGLE_MAPS_SIGNING_SECRET from
      os.environ AT CALL TIME; either missing/empty -> None.  Pure: no network.
  map_service.broker_map_payload(row) / public_map_payload(row, lang) ->
      {"url", "url_dark", "level", "label", "maps_url"} or None.  Built from the listing's location every time,
      never from a stored image (parsed["map"] is ignored).

Meaning, not exact sentences (G10).  Browser checks: 390x844 Chromium, Google image requests answered locally.
"""
import _layout  # reorg: topic dirs on sys.path
import base64
import hashlib
import hmac
import html as htmllib
import io
import math
import pathlib
import re
import sys
from urllib.parse import parse_qsl, quote, urlsplit

import pytest


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import Harness, Mini, VIEW  # noqa: E402
import db  # noqa: E402

KEY = "AIzaTEST-key-not-real"
SECRET = base64.urlsafe_b64encode(b"gmap-acceptance-secret-0123456789").decode()
STATIC = "https://maps.googleapis.com/maps/api/staticmap?"
# MAPFIX1 08/11: Nguyễn Văn Thoại has ways 1 083 m apart, so it no longer gets a street ring (owner rule
# "ways > 1 km apart -> no street ring"); Lê Quang Đạo (3 ways, 610 m) keeps one at 16.049,108.246.
STREET = "45 Lê Quang Đạo"
ZOOM = {"building": 17, "street": 16, "ward": 14}
RADIUS = {"building": 200, "street": 300, "ward": 1000}


def need(name):
    import importlib
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"{name} does not exist on main yet ({exc})")


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_KEY", KEY)
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", SECRET)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def listing(uid, **parsed_over):
    parsed = {"district": "Ngũ Hành Sơn", "street": STREET, "bedrooms": 2.0, "bathrooms": 2.0,
              "area_m2": 61.0, "price_vnd": 9_500_000.0, "property_type": "apartment",
              "furnishing": "full", "primary_phone": "0911222333"}
    parsed.update(parsed_over)
    parsed = {k: v for k, v in parsed.items() if v is not None}
    return db.create_listing(uid, status="submitted", photo_file_ids=["ph-gmap"], raw_text="Cho thue",
                             parsed=parsed, missing_fields=[])


def qs(url):
    return parse_qsl(urlsplit(url).query, keep_blank_values=True)


def q1(url, name):
    vals = [v for k, v in qs(url) if k == name]
    assert len(vals) == 1, f"{name}: want exactly one, got {vals} in {url}"
    return vals[0]


def decode_polyline(enc):
    pts, i, lat, lon = [], 0, 0, 0
    while i < len(enc):
        out = []
        for _ in range(2):
            shift = result = 0
            while True:
                b = ord(enc[i]) - 63
                i += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            out.append(~(result >> 1) if result & 1 else result >> 1)
        lat += out[0]
        lon += out[1]
        pts.append((lat / 1e5, lon / 1e5))
    return pts


def dist_m(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = (lo2 - lo1) * math.cos((la1 + la2) / 2)
    return 6371000 * math.hypot(x, la2 - la1)


def target(level):
    return {"level": level, "lat": 16.055, "lon": 108.242, "radius_m": RADIUS[level]}


# ============================================================ A. the signed URL (pure)
@pytest.mark.parametrize("level", ["building", "street", "ward"])
def test_a1_url_has_zoom_size_region_and_language(keys, level):
    mg = need("geo.map_google")
    url = mg.static_url(target(level), lang="vi")
    assert url and url.startswith(STATIC), url
    assert q1(url, "center") == "16.055,108.242"
    assert q1(url, "zoom") == str(ZOOM[level])
    assert q1(url, "size") == "640x320" and q1(url, "scale") == "2"
    assert q1(url, "region").upper() == "VN"
    assert q1(url, "language") == "vi"
    assert q1(url, "key") == KEY
    assert len(url) <= 8192, f"Google refuses URLs over 8192 chars: {len(url)}"


def test_a2_signature_verifies_with_the_secret_and_the_secret_never_leaves(keys):
    mg = need("geo.map_google")
    for dark in (False, True):
        url = mg.static_url(target("street"), lang="vi", dark=dark)
        assert "&signature=" in url and url.rindex("&signature=") > url.index("?")
        body, sig = url.rsplit("&signature=", 1)
        assert "&" not in sig, "signature must be the last parameter"
        parts = urlsplit(body)
        want = base64.urlsafe_b64encode(hmac.new(base64.urlsafe_b64decode(SECRET),
                                                 (parts.path + "?" + parts.query).encode(),
                                                 hashlib.sha1).digest()).decode()
        assert sig == want, "signature does not verify against path+query with the signing secret"
        assert SECRET not in url and SECRET.rstrip("=") not in url


@pytest.mark.parametrize("level", ["building", "street", "ward"])
def test_a3_ring_is_a_filled_path_circle_of_radius_m(keys, level):
    mg = need("geo.map_google")
    url = mg.static_url(target(level), lang="vi")
    path = q1(url, "path")
    assert "fillcolor:" in path and "enc:" in path, path
    pts = decode_polyline(path.split("enc:", 1)[1])
    assert 24 <= len(pts) <= 120, f"{len(pts)} points"
    c = (16.055, 108.242)
    clat = sum(p[0] for p in pts) / len(pts)
    clon = sum(p[1] for p in pts) / len(pts)
    assert dist_m((clat, clon), c) <= 0.03 * RADIUS[level], "polygon not centred on the target"
    for p in pts:
        assert abs(dist_m(p, c) - RADIUS[level]) <= 0.03 * RADIUS[level], f"vertex {p} off the {RADIUS[level]} m circle"


def test_a4_noisy_icons_off_and_dark_is_its_own_style(keys):
    mg = need("geo.map_google")
    light = mg.static_url(target("street"), lang="vi")
    darkurl = mg.static_url(target("street"), lang="vi", dark=True)
    styles = [v for k, v in qs(light) if k == "style"]
    assert any("poi.business" in s and "visibility:off" in s for s in styles), styles
    assert any("transit" in s and "labels.icon" in s and "visibility:off" in s for s in styles), styles
    dstyles = [v for k, v in qs(darkurl) if k == "style"]
    assert darkurl != light and len(dstyles) > len(styles), "dark map needs its own extra style= rules"
    assert set(styles) <= set(dstyles), "dark keeps the icon rules of light"


@pytest.mark.parametrize("missing", ["GOOGLE_MAPS_KEY", "GOOGLE_MAPS_SIGNING_SECRET"])
def test_a5_missing_key_or_secret_gives_no_url(keys, monkeypatch, missing):
    mg = need("geo.map_google")
    monkeypatch.delenv(missing)
    assert mg.static_url(target("street"), lang="vi") is None
    monkeypatch.setenv(missing, "")
    assert mg.static_url(target("street"), lang="vi") is None


def test_a6_map_google_never_downloads():
    p = ROOT / "geo/map_google.py"
    assert p.exists(), "map_google.py does not exist on main yet"
    src = p.read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(requests|httpx|aiohttp|urllib\.request|http\.client|telegram|webapp)",
                         src, re.M), "map_google must only build URLs (No Caching)"


# ============================================================ B. payloads and the detail API
def test_b1_broker_payload_and_api(h, keys):
    ms = need("geo.map_service")
    me = h.broker(9801)
    lid = listing(me)
    p = ms.broker_map_payload(db.get_listing(lid))
    assert p and set(p) == {"url", "url_dark", "level", "label", "maps_url"}, p
    assert p["url"].startswith(STATIC) and p["url_dark"].startswith(STATIC) and p["url"] != p["url_dark"]
    assert p["level"] == "street" and "gần đúng" in p["label"].lower()
    assert q1(p["url"], "language") == "vi"
    # MAPFIX1 08/11: the link searches the street by name (no house number), not the rounded point
    assert p["maps_url"] == ("https://www.google.com/maps/search/?api=1&query="
                             + quote("Đường Lê Quang Đạo, Ngũ Hành Sơn, Đà Nẵng", safe=""))
    code, body = h.web("GET", "/api/listing/" + lid, None, me)
    assert code == 200, body
    assert body["map"] == p and body["map_hint"] is None


def test_b2_stored_osm_map_is_ignored(h, keys):
    ms = need("geo.map_service")
    me = h.broker(9802)
    lid = listing(me)
    parsed = dict(db.get_listing(lid)["parsed"])
    parsed["map"] = {"url": "/media/" + "a" * 32 + ".png", "src_key": "street:16.055:108.242:300",
                     "level": "street", "lat": 16.055, "lon": 108.242, "radius_m": 300}
    db.update_listing(lid, parsed=parsed)
    p = ms.broker_map_payload(db.get_listing(lid))
    assert p and p["url"].startswith(STATIC) and "/media/" not in str(p)


def test_b3_without_keys_no_card_no_error_and_hint_unchanged(h, monkeypatch):
    ms = need("geo.map_service")
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_SIGNING_SECRET", raising=False)
    me = h.broker(9803)
    lid = listing(me)
    assert ms.broker_map_payload(db.get_listing(lid)) is None
    assert ms.public_map_payload(db.get_listing(lid), "vi") is None
    code, body = h.web("GET", "/api/listing/" + lid, None, me)
    assert code == 200 and body["map"] is None
    assert body["map_hint"] is None, "a locatable listing must not be told to add a building just because keys are off"


def test_b4_guessed_or_district_only_gets_no_map_and_keeps_the_hint(h, keys):
    me = h.broker(9804)
    guessed = listing(me, guessed_fields=["district"])
    code, body = h.web("GET", "/api/listing/" + guessed, None, me)
    assert code == 200 and body["map"] is None and body["map_hint"]["kind"] == "confirm_area"
    only_d = listing(me, street=None, district="Hải Châu")
    code, body = h.web("GET", "/api/listing/" + only_d, None, me)
    assert code == 200 and body["map"] is None and body["map_hint"]["kind"] == "add_building"


def test_b5_map_is_not_a_photo_and_changes_no_score(h, keys, monkeypatch):
    me = h.broker(9805)
    lid = listing(me)
    code, on = h.web("GET", "/api/listing/" + lid, None, me)
    monkeypatch.delenv("GOOGLE_MAPS_KEY")
    code2, off = h.web("GET", "/api/listing/" + lid, None, me)
    assert code == code2 == 200 and on["map"] and off["map"] is None
    for k in ("photo_count", "quality_score", "photos", "photo_urls", "quality_rows"):
        assert on.get(k) == off.get(k), k
    assert "googleapis" not in str(on.get("photos")) + str(on.get("photo_urls"))


def test_b6_public_payload_follows_the_page_language(h, keys):
    ms = need("geo.map_service")
    me = h.broker(9806)
    row = db.get_listing(listing(me))
    labels = set()
    for lang in ("vi", "en", "ko", "zh", "ru"):
        p = ms.public_map_payload(row, lang)
        assert p and set(p) == {"url", "url_dark", "level", "label", "maps_url"}, p
        assert q1(p["url"], "language").lower().startswith(lang)
        assert q1(p["url_dark"], "language").lower().startswith(lang)
        labels.add(p["label"])
    assert len(labels) == 5
    assert ms.public_map_payload(row, "en")["label"] == "Approximate location"


# ============================================================ C. /s/ public page
def _page(owner, lid, lang="vi", monkeypatch=None):
    import share
    from ai import translate
    if monkeypatch:
        monkeypatch.setattr(translate, "schedule_listing_translation", lambda *a, **k: None)
    token = db.create_share_page(owner, [lid], lang=lang)
    html, code = share.render_share_page(token)
    assert code == 200
    return html


def test_c1_public_page_uses_google_with_a_dark_source_and_no_osm(h, keys, monkeypatch):
    ms = need("geo.map_service")
    me = h.broker(9807)
    lid = listing(me)
    html = _page(me, lid, "en", monkeypatch)
    flat = htmllib.unescape(html)
    p = ms.public_map_payload(db.get_listing(lid), "en")
    assert "<picture" in html, "/s/ map must be a <picture> so dark mode gets url_dark"
    m = re.search(r'<source[^>]*prefers-color-scheme:\s*dark[^>]*>', flat)
    assert m and p["url_dark"] in m.group(0), "no dark <source> with url_dark"
    assert re.search(r'<img[^>]*src="' + re.escape(p["url"]) + '"', flat), "light <img> must use url"
    assert "openstreetmap" not in html.lower()
    assert not re.search(r'<(img|source)[^>]*/media/[0-9a-f]{32}\.png', html), "no stored map image"
    assert "data-map-ring" not in html and "map-ring" not in html and "map-credit" not in html
    assert "Approximate location" in html and "google.com/maps/search" in flat


def test_c2_public_page_without_keys_has_no_map_block(h, monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_SIGNING_SECRET", raising=False)
    me = h.broker(9808)
    html = _page(me, listing(me), "vi", monkeypatch)
    assert "data-map-level" not in html and "googleapis" not in html


# ============================================================ D. no OSM left, no jobs, Q7 still holds
def _runtime_files():
    for f in _layout.root_py(ROOT, "*.py"):
        yield f
    for pat in ("webapp/**/*.py", "webapp/static/**/*.js", "webapp/static/**/*.css", "webapp/static/**/*.html"):
        yield from ROOT.glob(pat)


def test_d1_no_openstreetmap_anywhere_at_runtime():
    bad = [str(f.relative_to(ROOT)) for f in _runtime_files()
           if "openstreetmap" in f.read_text(encoding="utf-8", errors="ignore").lower()]
    assert not bad, f"No Use With Non-Google Maps: still mentions OpenStreetMap: {bad}"
    assert not (ROOT / "map_render.py").exists(), "tile renderer must be gone"


def test_d2_no_map_jobs_are_registered():
    src = (ROOT / "bot.py").read_text(encoding="utf-8")
    for bad in ("map_tick", "map_nightly", "feat_maps"):
        assert bad not in src, f"bot.py still has {bad}"
    assert not (ROOT / "feat_maps.py").exists()


def test_d3_google_static_url_built_only_in_map_google():
    # CLAUDE.md B.15 (Khanh 08/12 and 10/12): the Google Maps JavaScript API loader (maps.googleapis.com/maps/api/js,
    # webapp/static/v3/gmap-near.js, GMAPPIN) is the one allowed second use; the STATIC image URL stays in map_google.
    hits = [f.relative_to(ROOT).as_posix() for f in _runtime_files()
            if "maps.googleapis.com" in f.read_text(encoding="utf-8", errors="ignore")
            .replace("maps.googleapis.com/maps/api/js", "")]
    assert hits == ["geo/map_google.py"], hits
    js = (ROOT / "webapp/static/v3/gmap-near.js").read_text(encoding="utf-8")
    assert "maps.googleapis.com/maps/api/js" in js and "staticmap" not in js


def test_d4_q7_the_bot_never_sends_a_map():
    own = {"map_geo.py", "map_service.py", "map_google.py"}
    for f in sorted(_layout.root_py(ROOT, "*.py")):
        if f.name in own or f.name.startswith("test"):
            continue
        src = f.read_text(encoding="utf-8", errors="ignore")
        for bad in ("map_google", "static_url", "public_map_payload", "broker_map_payload", "map_service"):
            assert bad not in src, f"{f.name} mentions {bad}: the bot must not use the map (Q7)"


def test_d5_css_has_no_overlay_ring_credit_or_dimming():
    css = (ROOT / "webapp/static/v2/app2.css").read_text(encoding="utf-8")
    js = (ROOT / "webapp/static/v2/pages-listings.js").read_text(encoding="utf-8")
    share_src = (ROOT / "webapp/share.py").read_text(encoding="utf-8")
    for s in (".tn-map__ring", ".tn-map__credit"):
        assert s not in css, s
    assert "tn-map__ring" not in js and "tn-map__credit" not in js and "attribution" not in js
    assert not re.search(r"tn-map[^{}]*\{[^}]*filter\s*:", css), "no filter on the map image"
    assert not re.search(r"map-media[^{}]*\{[^}]*filter\s*:", share_src), "/s/: no filter on the map image"


# ============================================================ E. mini app card (390 px, real Chromium)
def _png():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (1280, 640), (200, 220, 200)).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def card(h, keys):
    pytest.importorskip("playwright.sync_api")
    made = []
    png = _png()

    def make(uid, scheme="light"):
        me = h.broker(uid)
        lid = listing(me)
        m = Mini(h, me)
        made.append(m)
        # Registered after Mini's catch-all (which aborts every non-local URL): Playwright tries the newest route first.
        m.page.route(STATIC + "**", lambda route: route.fulfill(status=200, content_type="image/png", body=png))
        m.page.add_init_script("""(() => { const w = window.Telegram.WebApp; window.__ev = {};
            w.onEvent = (n, f) => { (window.__ev[n] = window.__ev[n] || []).push(f); };
            w.colorScheme = '%s'; })();""" % scheme)
        m.open(f"/listings/{lid}")
        m.wait(".tn-map img", "detail: map card")
        m.page.wait_for_function("() => { const i = document.querySelector('%s .tn-map img');"
                                 " return i && i.complete && i.naturalWidth > 0; }" % VIEW)
        return m, lid
    yield make
    for m in made:
        m.close()


_CARD_JS = """() => {
  const card = document.querySelector('%s .tn-map');
  if (!card) return null;
  const img = card.querySelector('img');
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                     return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const box = e => { const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, w: r.width, h: r.height}; };
  const ib = box(img);
  const over = Array.from(card.querySelectorAll('*')).filter(e => e !== img && vis(e) && !e.contains(img)).map(e => [e.className && e.className.baseVal !== undefined ? 'svg' : e.className, box(e)])
     .filter(([c, b]) => b.bottom > ib.bottom - 30 && b.top < ib.bottom && b.right > ib.left && b.left < ib.right);
  const maps = Array.from(card.querySelectorAll('a')).find(a => /Google Maps/.test(a.textContent));
  return {src: img.currentSrc || img.src, img: ib, filter: getComputedStyle(img).filter, over,
          text: card.textContent, html: card.outerHTML,
          chip: /Vị trí gần đúng/.test(card.textContent), maps: maps ? box(maps) : null};
}""" % VIEW


def _expected(lid):
    return need("geo.map_service").broker_map_payload(db.get_listing(lid))


def test_e1_light_card_is_google_2_to_1_with_nothing_over_the_bottom_corners(card):
    m, lid = card(9811)
    d = m.page.evaluate(_CARD_JS)
    p = _expected(lid)
    assert d["src"] == p["url"], "light scheme must show url"
    assert abs(d["img"]["w"] / d["img"]["h"] - 2) < 0.04, d["img"]
    assert d["filter"] in ("none", "", None), d["filter"]
    assert "openstreetmap" not in d["html"].lower() and "tn-map__ring" not in d["html"] and "data-map-ring" not in d["html"]
    assert d["chip"], "chip 'Vị trí gần đúng' must stay"
    assert not d["over"], f"something covers the Google logo / Map data band (bottom 30 px): {d['over']}"
    assert d["maps"] and d["maps"]["top"] >= d["img"]["bottom"] - 1 and d["maps"]["h"] >= 44


def test_e2_dark_card_uses_url_dark_without_filter(card):
    m, lid = card(9812, "dark")
    d = m.page.evaluate(_CARD_JS)
    assert d["src"] == _expected(lid)["url_dark"], "dark scheme must show url_dark"
    assert d["filter"] in ("none", "", None), d["filter"]


def test_e3_theme_change_swaps_the_image(card):
    m, lid = card(9813, "light")
    m.page.evaluate("""() => { window.Telegram.WebApp.colorScheme = 'dark';
        (window.__ev.themeChanged || []).forEach(f => f()); }""")
    m.page.wait_for_timeout(200)
    d = m.page.evaluate(_CARD_JS)
    assert d["src"] == _expected(lid)["url_dark"], "themeChanged must switch the map to url_dark"
