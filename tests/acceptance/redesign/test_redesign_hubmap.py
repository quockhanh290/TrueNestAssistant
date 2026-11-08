"""REDESIGN HUBMAP acceptance (Opus, 07/11/2026). Owner popups 07/11 evening after the iPhone run:

HUB  Trang chính = mock UI/mock-hub-2026-11-07/hub-b.html ("gọn"). Owner: "dày, không đẹp, icon bị vỡ (nhoè, cắt mép,
     không đều), padding không đều". Measured on main: row icons 23 px in a 24 viewBox (scale 0.958, stroke 1.92 px)
     at x/y ending in .5; chevrons 16 px from a 24 viewBox (stroke 1.33 px); 0 px between the Hôm nay group and the
     "Khách cần căn" heading; a client shown both as a Hôm nay row and in Khách cần căn; avatar centre 9 px off the
     icon column. hub-b: 52 px rows, small grey headings ("Hôm nay · <ngày>", "Khách cần căn · N", "Quản lý"),
     icons 24 px at 1:1 on whole pixels, one stroke width, one spacing scale, "Xem tất cả" only when items are hidden.
MAP  Thẻ bản đồ = layout of mock map-b + colours of map-a, KEEPING the blue ring (owner 07/11 ~20:50 and ~21:00):
     a 2:1 image rendered sharp (1280 px wide from zoom+1 tiles; today 640x400 shown at 358 css px = x1.68 upscale),
     the ring and the OSM credit are no longer burnt into the image: the ring is an overlay in the accent blue, the
     credit shows once, small, on the image corner; the label chip "Vị trí gần đúng" sits on the image; "Mở Google
     Maps" is a row with an icon right under the image; in dark mode the image is only dimmed, never inverted.
     The public page /s/ shows the same image, so it gets the same overlay ring and a single credit.

Checks measure the rendered page (390x844, real Chromium) where layout is the claim. Meaning, not exact sentences.
"""
import io
import json
import math
import pathlib
import sys

import pytest


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import Harness, Mini, VIEW  # noqa: E402
import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    pytest.importorskip("playwright.sync_api")
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def dark(m):
    m.page.add_init_script("window.Telegram && window.Telegram.WebApp && (window.Telegram.WebApp.colorScheme = 'dark');")


def listing(uid, tag, photos=True):
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"] if photos else [],
                             raw_text=f"Cho thue {tag}",
                             parsed={"district": "Ngũ Hành Sơn", "street": "Trương Quang Được", "bedrooms": 2.0,
                                     "bathrooms": 2.0, "area_m2": 61.0, "price_vnd": 9_500_000.0,
                                     "building_name": tag, "furnishing": "full", "primary_phone": "0911222333"},
                             missing_fields=[])


def client(uid, name, urgent=False):
    cid = db.create_client(uid, name=name, phone="0901111222", status="new", requirements_raw="2PN 10-15tr",
                           requirements={"bedrooms": 2.0, "district": "Ngũ Hành Sơn", "min_price": 10_000_000.0,
                                         "max_price": 15_000_000.0})
    if urgent:
        db.update_client(cid, broker_id=uid, urgency="urgent")
    return cid


# ======================================================================= HUB
_HUB_JS = """() => {
  const v = document.querySelector('%s');
  const page = v.querySelector('.tn-page--hub');
  if (!page) return null;
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);   // > 2 px: skips .sr-only
                     return r.width > 2 && r.height > 2 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const box = e => { const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, w: r.width, h: r.height}; };
  const heads = Array.from(page.querySelectorAll('.tn-sec')).filter(vis).map(s => {
    const t = Array.from(s.querySelectorAll('*')).concat([s]).find(e => e.childNodes.length && Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) || s;
    const cs = getComputedStyle(t);
    let next = s.nextElementSibling; while (next && !vis(next)) next = next.nextElementSibling;
    let prev = s.previousElementSibling; while (prev && !vis(prev)) prev = prev.previousElementSibling;
    if (!prev) { let p = s.parentElement; while (p && p !== page && !prev) { let q = p.previousElementSibling; while (q && !vis(q)) q = q.previousElementSibling; prev = q; p = p.parentElement; } }
    return {text: s.textContent.replace(/\\s+/g, ' ').trim(), size: parseFloat(cs.fontSize), color: cs.color,
            textBox: box(t), box: box(s), next: next ? box(next) : null, prev: prev ? box(prev) : null,
            links: Array.from(s.querySelectorAll('a,button')).filter(vis).map(a => a.textContent.trim())};
  });
  const rows = Array.from(page.querySelectorAll('.tn-row, .tn-cr')).filter(vis).map(r => {
    const svg = Array.from(r.querySelectorAll('svg')).filter(vis);
    const av = r.querySelector('.tn-av, [class*="avatar"]');
    const lead = av && vis(av) ? av : (svg[0] || null);
    return {text: r.textContent.replace(/\\s+/g, ' ').trim(), box: box(r), lead: lead ? box(lead) : null,
            avatar: !!(av && vis(av)), go: r.getAttribute('data-go') || r.getAttribute('href') || ''};
  });
  const svgs = Array.from(page.querySelectorAll('.tn-row svg, .tn-cr svg')).filter(vis).map(s => {
    const vb = (s.getAttribute('viewBox') || '0 0 24 24').split(/[ ,]+/).map(Number);
    const shape = s.querySelector('path,circle,rect,line,polyline,polygon') || s;
    const sw = parseFloat(getComputedStyle(shape).strokeWidth) || 0;
    const r = s.getBoundingClientRect();
    return {w: r.width, h: r.height, x: r.left, y: r.top, vbw: vb[2], stroke: sw * r.width / vb[2],
            stroked: getComputedStyle(shape).stroke !== 'none'};
  });
  const probe = document.createElement('span'); probe.style.color = 'var(--c-muted)'; page.appendChild(probe);
  const muted = getComputedStyle(probe).color; probe.remove();
  const probe2 = document.createElement('span'); probe2.style.color = 'var(--c-text)'; page.appendChild(probe2);
  const text = getComputedStyle(probe2).color; probe2.remove();
  return {heads, rows, svgs, muted, text};
}""" % VIEW


def hub(m):
    m.open("/")
    m.wait(".tn-page--hub .tn-row", "hub: rows")
    m.page.wait_for_timeout(150)
    data = m.page.evaluate(_HUB_JS)
    assert data, "hub: no .tn-page--hub"
    return data


def _seed_hub(h):
    me = h.broker(9901)
    for i in range(2):
        listing(me, f"HUB{i}")
    client(me, "Kevin Do", urgent=True)
    return me


def _head(data, word):
    return next((x for x in data["heads"] if word in x["text"]), None)


def test_hub_headings_are_small_grey_section_labels(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    texts = [x["text"] for x in data["heads"]]
    today, clients, nav = _head(data, "Hôm nay"), _head(data, "Khách cần căn"), _head(data, "Quản lý")
    assert today and clients and nav, f"hub headings: want Hôm nay, Khách cần căn, Quản lý; got {texts}"
    assert today["box"]["top"] < clients["box"]["top"] < nav["box"]["top"], texts
    for x in (today, clients, nav):
        assert x["size"] <= 14, f"heading {x['text']!r}: {x['size']} px, want a small label (<= 14)"
        assert x["color"] == data["muted"] and x["color"] != data["text"], f"heading {x['text']!r} colour {x['color']}"
    assert any(ch.isdigit() for ch in today["text"]), f"Hôm nay heading carries the date: {today['text']!r}"


def test_hub_rows_share_one_height(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    heights = [round(r["box"]["h"]) for r in data["rows"]]
    assert len(heights) >= 7, f"hub: want today + client + 5 nav rows, got {len(heights)}"
    assert max(heights) - min(heights) <= 1, f"hub row heights differ: {heights}"
    assert 50 <= heights[0] <= 54, f"hub rows {heights[0]} px, mock hub-b uses 52"


def test_hub_icons_are_sharp_and_even(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    stroked = [s for s in data["svgs"] if s["stroked"] and s["stroke"] > 0]
    assert len(stroked) >= 7, f"hub: too few stroked icons measured: {stroked}"
    lead = [s for s in stroked if s["w"] >= 20]
    for s in lead:
        assert abs(s["w"] - s["vbw"]) < 0.01 and abs(s["w"] - 24) < 0.01, f"row icon {s['w']} px for viewBox {s['vbw']}: want 24 at 1:1"
    for s in stroked:
        assert abs(s["x"] - round(s["x"])) < 0.01 and abs(s["y"] - round(s["y"])) < 0.01, f"icon at half pixel {s}"
    widths = sorted({round(s["stroke"], 2) for s in stroked})
    assert widths[-1] - widths[0] <= 0.15, f"icon strokes differ on screen: {widths} px (chevron vs icon)"


def test_hub_lead_column_is_one_column(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    centres = [(r["lead"]["left"] + r["lead"]["right"]) / 2 for r in data["rows"] if r["lead"]]
    assert any(r["avatar"] for r in data["rows"]), "hub: the client row keeps its avatar"
    assert max(centres) - min(centres) <= 1, f"icon/avatar centres differ: {sorted(set(round(c, 1) for c in centres))}"
    av = [r["lead"] for r in data["rows"] if r["avatar"]]
    assert all(a["w"] <= 40 for a in av), f"avatar wider than the 40 px lead column: {av}"


def test_hub_spacing_uses_one_rhythm(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    above = [x["textBox"]["top"] - x["prev"]["bottom"] for x in data["heads"] if x["prev"]]
    below = [x["next"]["top"] - x["textBox"]["bottom"] for x in data["heads"] if x["next"]]
    assert len(above) >= 2 and len(below) >= 3, data["heads"]
    assert min(above) >= 16, f"a heading sits {min(above):.0f} px under the group above (want >= 16): {above}"
    assert max(above) - min(above) <= 2, f"gaps above headings differ: {[round(a) for a in above]}"
    assert max(below) - min(below) <= 2 and max(below) <= 12, f"heading-to-group gaps: {[round(b) for b in below]}"


def test_hub_client_not_repeated_in_today(h, mini):
    m = mini(_seed_hub(h))
    data = hub(m)
    clients, nav = _head(data, "Khách cần căn"), _head(data, "Quản lý")
    assert clients and nav
    in_today = [r for r in data["rows"] if r["box"]["top"] < clients["box"]["top"]]
    in_clients = [r for r in data["rows"] if clients["box"]["top"] < r["box"]["top"] < nav["box"]["top"]]
    assert any("Kevin Do" in r["text"] for r in in_clients), f"Kevin Do must be in Khách cần căn: {in_clients}"
    assert not any("Kevin Do" in r["text"] for r in in_today), f"Kevin Do repeated in Hôm nay: {[r['text'] for r in in_today]}"


def test_hub_see_all_only_when_items_are_hidden(h, mini):
    me = _seed_hub(h)
    m = mini(me)
    data = hub(m)
    for x in data["heads"]:
        assert not any("Xem tất cả" in t for t in x["links"]), f"{x['text']!r}: nothing hidden, no 'Xem tất cả'"
    for i in range(3):
        client(me, f"Khách {i}")
    data = hub(m)
    clients = _head(data, "Khách cần căn")
    assert clients and any("Xem tất cả" in t for t in clients["links"]), f"4 open clients, 3 shown: {clients}"


def test_hub_full_day_still_fits_one_screen(h, mini):
    me = h.broker(9902)
    for i in range(4):
        client(me, f"Khách {i}")

    def hook(route):
        if not route.request.url.split("?")[0].endswith("/api/today"):
            return False
        resp = route.fetch()
        body = resp.json()
        body["today_items"] = [
            {"kind": "viewing", "time": "09:30", "label": "Xem căn với Lan", "sub": "Fiori Tower", "target": "/viewings"},
            {"kind": "stale", "label": "Tin cần làm mới", "sub": "13 căn quá 14 ngày", "target": "/listings"},
            {"kind": "missing_info", "label": "13 căn thiếu thông tin", "sub": "", "target": "/listings"}]
        route.fulfill(response=resp, body=json.dumps(body), headers={**resp.headers, "content-type": "application/json"})
        return True
    m = mini(me, route_hook=hook)
    data = hub(m)
    last = max(r["box"]["bottom"] for r in data["rows"])
    assert len(data["rows"]) >= 11, f"want 3 today + 3 clients + 5 nav rows, got {len(data['rows'])}"
    assert last <= 800, f"full day: last hub row ends at {last:.0f} px (844 px screen, keep room for the header)"


# ======================================================================= MAP (render)
class _Net:
    def __init__(self):
        self.calls = []

    def __call__(self, url, headers, timeout):
        from PIL import Image
        self.calls.append(url)
        buf = io.BytesIO()
        Image.new("RGB", (256, 256), (200, 220, 200)).save(buf, "PNG")
        return buf.getvalue()


@pytest.fixture
def net(monkeypatch, tmp_path):
    import map_render
    import photos
    monkeypatch.setattr(photos, "get_photo_dir", lambda: str(tmp_path))
    n = _Net()
    monkeypatch.setattr(map_render, "http_get", n)
    monkeypatch.setattr(map_render, "_sleep", lambda s: None)
    return n


T = {"level": "street", "lat": 16.055, "lon": 108.241, "radius_m": 300}


def test_map_image_is_sharp_2_to_1_without_burnt_in_ring_or_credit(net):
    import map_render
    from PIL import Image
    img = Image.open(io.BytesIO(map_render.render_map_image(dict(T)))).convert("RGB")
    w, hh = img.size
    assert w >= 1280 and abs(w / hh - 2) < 0.02, f"map image {w}x{hh}: want >= 1280 px wide at 2:1"
    colours = set(img.getdata())
    assert colours == {(200, 220, 200)}, f"ring/credit must not be drawn into the image: {len(colours)} colours"
    zooms = {int(u.split("/")[3]) for u in net.calls}
    assert zooms == {map_render.ZOOM["street"] + 1}, f"tiles from zoom {zooms}, want street zoom + 1"


def test_old_stored_map_is_rendered_again(h, net, monkeypatch):
    """A listing whose stored map came from the old renderer (key 'street:lat:lon:radius', 640x400 with the ring
    burnt in) must be re-rendered, not kept as 'unchanged'."""
    import map_service
    import map_geo
    import photos
    from PIL import Image
    me = h.broker(9903)
    lid = listing(me, "OLDMAP")
    monkeypatch.setattr(map_geo, "resolve_map_target", lambda parsed, catalog=None: dict(T))
    lat, lon = map_geo.round_center(T["lat"], T["lon"])
    old_key = f'street:{lat}:{lon}:300'
    buf = io.BytesIO()
    Image.new("RGB", (640, 400), (1, 2, 3)).save(buf, "PNG")
    stored = photos.store_photo_bytes(buf.getvalue(), "image/png")
    db.set_listing_map(lid, dict(T, url=stored[0], src_key=old_key))
    res = map_service.refresh_listing_map(lid)
    assert res.get("status") != "unchanged", f"old 640x400 map kept: {res}"
    pay = map_service.broker_map_payload(db.get_listing(lid))
    assert pay and pay["url"] != stored[0], f"payload still points at the old image: {pay}"


# ======================================================================= MAP (detail card)
def _png_url(w=1280, hh=640):
    import photos
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, hh), (200, 220, 200)).save(buf, "PNG")
    return photos.store_photo_bytes(buf.getvalue(), "image/png")[0]


def _fake_fresh(monkeypatch, url):
    import map_service
    target = dict(T)
    monkeypatch.setattr(map_service, "_fresh", lambda row, catalog=None: (target, {"url": url, "src_key": "x"}))
    return target


_MAP_JS = """() => {
  const v = document.querySelector('%s');
  const card = v.querySelector('.tn-map');
  if (!card) return null;
  const img = card.querySelector('img');
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                     return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0; };
  const box = e => { const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, w: r.width, h: r.height}; };
  const leaf = re => Array.from(card.querySelectorAll('*')).filter(e => vis(e) && re.test(e.textContent) && !Array.from(e.children).some(c => re.test(c.textContent)));
  const ring = Array.from(card.querySelectorAll('circle, [data-map-ring]')).filter(vis)[0] || null;
  let ringColour = null;
  if (ring) { const s = getComputedStyle(ring); ringColour = ring.tagName.toLowerCase() === 'circle' ? s.stroke : s.borderTopColor; }
  const probe = document.createElement('span'); probe.style.color = 'var(--acc-blue)'; card.appendChild(probe);
  const blue = getComputedStyle(probe).color; probe.remove();
  const maps = Array.from(card.querySelectorAll('a')).find(a => /Google Maps/.test(a.textContent));
  return {img: img ? box(img) : null, filter: img ? getComputedStyle(img).filter : null,
          ring: ring ? box(ring) : null, ringColour, blue,
          label: leaf(/Vị trí gần đúng/).map(box), credit: leaf(/OpenStreetMap/).map(box),
          creditText: card.textContent.split('OpenStreetMap').length - 1,
          maps: maps ? {box: box(maps), svg: maps.querySelectorAll('svg').length} : null};
}""" % VIEW


def _detail_map(h, mini, monkeypatch, scheme="light"):
    me = h.broker(9904 if scheme == "light" else 9905)
    lid = listing(me, "MAPCARD")
    _fake_fresh(monkeypatch, _png_url())
    m = mini(me)
    if scheme == "dark":
        dark(m)
    m.open(f"/listings/{lid}")
    m.wait(".tn-map img", "detail: map card")
    m.page.wait_for_function("() => { const i = document.querySelector('%s .tn-map img'); return i && i.complete && i.naturalWidth > 0; }" % VIEW)
    data = m.page.evaluate(_MAP_JS)
    assert data and data["img"], "detail: no map image"
    return data


def test_map_card_layout(h, mini, monkeypatch):
    d = _detail_map(h, mini, monkeypatch)
    img = d["img"]
    assert abs(img["w"] / img["h"] - 2) < 0.04, f"map image box {img['w']:.0f}x{img['h']:.0f}: want 2:1"
    assert d["label"], "card: no 'Vị trí gần đúng' label"
    lb = d["label"][0]
    assert img["top"] <= lb["top"] and lb["bottom"] <= img["bottom"] and img["left"] <= lb["left"] and lb["right"] <= img["right"], \
        f"label chip must sit on the image: label {lb}, image {img}"
    assert d["creditText"] == 1, f"'OpenStreetMap' must appear once in the card, got {d['creditText']}"
    cr = d["credit"][0]
    assert img["top"] <= cr["top"] and cr["bottom"] <= img["bottom"], f"credit must sit on the image corner: {cr} vs {img}"
    assert d["maps"] and d["maps"]["svg"] >= 1, f"'Mở Google Maps' must be a row with an icon: {d['maps']}"
    mb = d["maps"]["box"]
    assert mb["top"] >= img["bottom"] - 1 and mb["top"] - img["bottom"] <= 16 and mb["h"] >= 44, f"maps row {mb} vs image {img}"


def test_map_card_keeps_a_blue_ring_centred_on_the_image(h, mini, monkeypatch):
    d = _detail_map(h, mini, monkeypatch)
    img, ring = d["img"], d["ring"]
    assert ring, "card: the blue ring overlay is missing (owner 07/11: keep the blue ring)"
    cx, cy = (ring["left"] + ring["right"]) / 2, (ring["top"] + ring["bottom"]) / 2
    assert abs(cx - (img["left"] + img["right"]) / 2) <= 2 and abs(cy - (img["top"] + img["bottom"]) / 2) <= 2, f"ring {ring} not centred on {img}"
    assert d["ringColour"] == d["blue"], f"ring colour {d['ringColour']} is not the accent blue {d['blue']}"
    # Size: radius_m at zoom+1 on a 1280 px image, scaled to the shown width.
    import map_render
    zoom = map_render.ZOOM["street"] + 1
    mpp = 156543.03392 * math.cos(math.radians(T["lat"])) / 2 ** zoom
    want = 2 * T["radius_m"] / mpp / 1280 * img["w"]
    assert abs(ring["w"] - want) <= max(4, 0.06 * want), f"ring {ring['w']:.0f} px wide, want ~{want:.0f}"


def test_map_card_light_mode_has_no_filter(h, mini, monkeypatch):
    light = _detail_map(h, mini, monkeypatch, "light")
    assert light["filter"] in ("none", None, ""), f"light mode: no filter on the map, got {light['filter']}"


def test_map_card_dark_mode_dims_but_never_inverts(h, mini, monkeypatch):
    # One browser per test (two sync_playwright instances in one test are refused).
    d = _detail_map(h, mini, monkeypatch, "dark")
    f = d["filter"] or ""
    assert "invert" not in f and "hue-rotate" not in f, f"dark mode must not invert the map: {f}"
    assert "brightness" in f, f"dark mode dims the map image: {f}"


# ======================================================================= MAP (/s/ public page)
def test_public_page_map_has_the_ring_overlay_and_one_credit(h, monkeypatch):
    import share
    me = h.broker(9906)
    lid = listing(me, "PUBMAP")
    _fake_fresh(monkeypatch, _png_url())
    f = share._facts(db.get_listing(lid), 1, "vi")
    assert f.get("map"), "public facts: no map"
    html = share._detail(f, 1, "vi")
    block = html[html.find('map-block'):]
    block = block[:block.find('</section>')]
    assert "<circle" in block or "data-map-ring" in block, f"/s/ map: no ring overlay: {block[:400]}"
    assert block.count("OpenStreetMap") == 1, f"/s/ map: credit must show once: {block[:400]}"
