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
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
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
        # UIROW c4bc4a4 (owner-approved): one section-title style, 16 px / weight 600
        assert x["size"] == 16, f"heading {x['text']!r}: {x['size']} px, want the shared section-title size (16)"
        assert x["color"] == data["text"], f"heading {x['text']!r} colour {x['color']}"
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


# MAP sections (stored 1280x640 OSM image, CSS ring overlay, OSM credit, dark brightness filter) were removed by
# GMAP 08/11/2026: the card now shows Google Maps Static with the ring drawn by Google and a separate dark style
# (tests/acceptance/gmap/test_gmap.py, owner popup 08/11).
