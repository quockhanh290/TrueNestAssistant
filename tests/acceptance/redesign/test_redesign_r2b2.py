"""REDESIGN R2b-2 acceptance, round 0 (Claude Opus, 05/11; rule R21: Codex must not edit this file or the
render helpers). Spec: .coord/redesign/spec-r2b2.md. Base main 77b9089 (R1 + R2a merged).
Scope: outline item 5a (status counts on the Quản lý căn chips), 5b (send items carry the listing summary
fields; matches rows and the bot picker use them), 5c (listing activity "Đã gửi N lần · N lượt xem trang ·
N lịch hẹn"), and the bot list of open clients with match counts (R2a Q5, owner: after R2a).

This module runs by default and skips only when R2B_ROUND=1 (the Codex R2b-1 lane sets it; the flag means
nothing once R2b-2 is merged).

Real paths: domain functions by module path, webapp/api.py in process AND the real HTTP server
(mt_harness Harness.web, demo auth), the real bot handlers (bot.on_callback with fake Telegram objects),
temp DB only. Front: the real v2 files rendered in Node (render_v2.js) from the real API JSON; no browser.
Meaning, not whole sentences (G10): ids, order, numbers, class names, key presence.
"""
import importlib
import json
import os
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

import pytest

if os.environ.get("R2B_ROUND") == "1":
    pytest.skip("R2b-2 acceptance is skipped in the R2b-1 lane (R2B_ROUND=1, spec-r2b2.md section 0)",
                allow_module_level=True)

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="redesign_r2b2_"), "t.db"))


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import Harness, buttons  # noqa: E402

import db  # noqa: E402
from db import listing_rules, send_rules, today as today_db  # noqa: E402

DAY = 86400
BOT_BUTTON_LIMIT = 6                     # owner 18/10 bot UX: at most 6 buttons per message
API_OPEN_CLIENTS_CAP = 10                # spec-r2a.md 2.2


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


# ------------------------------------------------------------------ helpers
def need(module, name):
    mod = importlib.import_module(module)
    fn = getattr(mod, name, None)
    assert callable(fn), f"R2b-2: {module}.{name} does not exist yet (spec-r2b2.md)"
    return fn


def sql(h, query, args=()):
    conn = sqlite3.connect(h.db_path)
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


def http_json(h, path, uid):
    code, body = h.web("GET", path, None, uid)
    assert code == 200, (path, code, body)
    assert isinstance(body, dict), body
    return body


def tap(h, uid, data):
    try:
        return h.tap(uid, data)
    except Exception as exc:  # noqa: BLE001 - a handler crash is a failed expectation here
        raise AssertionError(f"bot callback {data!r} crashed: {type(exc).__name__}: {exc}") from exc


def node_render(page, route, api, params=None):
    exe = shutil.which("node")
    assert exe, "Node.js is required to render the v2 front without a browser (render_v2.js)"
    run = subprocess.run([exe, str(HERE / "render_v2.js")],
                         input=json.dumps({"page": page, "route": route, "params": params or {}, "api": api}),
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    out = json.loads(run.stdout)
    assert "error" not in out, out
    return out


def has_num(text, n):
    """The number n stands alone in text (no digit glued to it): '3WC' and '61m²' match 3 and 61, '613' does not."""
    return re.search(r"(?<![\d.,])%s(?![\d.,]*\d)" % re.escape(str(n)), text or "") is not None


def class_texts(html, cls):
    """Flattened text of every element whose class list has `cls` (nested tags included)."""
    out = []
    for m in re.finditer(r'<([a-zA-Z][\w-]*)\b[^>]*\bclass="[^"]*\b%s\b[^"]*"[^>]*>' % re.escape(cls), html):
        tag, pos, depth = m.group(1), m.end(), 1
        tok = re.compile(r"<(/?)%s\b[^>]*?(/?)>" % tag)
        while depth:
            t = tok.search(html, pos)
            assert t, f"unclosed <{tag} class={cls}>"
            depth += -1 if t.group(1) else (0 if t.group(2) else 1)
            pos = t.end()
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html[m.end():t.start()])).strip())
    return out


def client(h, uid, name, *, district="Sơn Trà", bedrooms=2.0, max_price=15_000_000.0,
           contact_days_ago=1.0, urgency="normal", status="new"):
    cid = db.create_client(uid, name=name, phone="0901111111", urgency=urgency,
                           requirements_raw=f"{int(bedrooms)}PN {district}",
                           requirements={"bedrooms": bedrooms, "district": district, "max_price": max_price})
    stamp = time.time() - contact_days_ago * DAY
    sql(h, "UPDATE clients SET last_contact_at = ?, created_at = ? WHERE id = ?", (stamp, stamp - DAY, cid))
    if status != "new":
        sql(h, "UPDATE clients SET status = ? WHERE id = ?", (status, cid))
    return cid


def header_count(uid, cid):
    opts = send_rules.send_listing_options(uid, cid)
    assert opts.get("ok"), opts
    return opts["matched_count"]


def rich_listing(h, uid, tag, *, bathrooms=3.0, area=61.0, street="12 Hà Bổng", ward="Phước Mỹ",
                 price=9_000_000.0, photo_url=None):
    lid = db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"], raw_text=f"Cho thue {tag}",
                            parsed={"district": "Sơn Trà", "ward": ward, "street": street, "bedrooms": 2.0,
                                    "bathrooms": bathrooms, "price_vnd": price, "building_name": tag,
                                    "area_m2": area, "furnishing": "full", "primary_phone": "0911222333"},
                            missing_fields=[])
    if photo_url:
        sql(h, "UPDATE tg_listings SET photos = ? WHERE id = ?",
            (json.dumps([{"id": "p_" + tag.lower(), "telegram_file_id": f"ph-{tag}", "web_url": photo_url}]), lid))
    return lid


# ============================================================ 5a: per-chip status counts
def _chip_inventory(h, me):
    ids = {
        "a1": h.listing(me, "ALPHA1", bedrooms=2.0),
        "a2": h.listing(me, "ALPHA2", bedrooms=3.0),
        "a3": h.listing(me, "ALPHA3"),
        "adel": h.listing(me, "ALPHADEL"),
        "adraft": h.listing(me, "ALPHADRAFT", status="draft"),
        "b1": h.listing(me, "BETA1"),
        "b2": h.listing(me, "BETA2"),
        "b3": h.listing(me, "BETA3"),
    }
    for key, tag, status in (("aneg", "ALPHANEG", "negotiating"), ("adep", "ALPHADEP", "deposited"),
                             ("apend", "ALPHAPEND", "pending_info")):
        ids[key] = h.listing(me, tag)
        sql(h, "UPDATE tg_listings SET status = ? WHERE id = ?", (status, ids[key]))
    h.set_status(ids["a3"], "rented")
    h.set_status(ids["b3"], "rented")
    sql(h, "UPDATE tg_listings SET status = 'deleted' WHERE id = ?", (ids["adel"],))
    return ids


ALPHA_COUNTS = {"submitted": 2, "rented": 1, "draft": 1, "negotiating": 1, "deposited": 1, "pending_info": 1}
ALPHA_GROUPS = {"active": 2, "waiting": 2, "inactive": 3, "rented": 1}


def test_status_counts_follow_the_search_without_the_status_filter(h):
    """Web: status_counts counts the listings of the current search (q and the other filters) with the status
    filter dropped; status_group_counts[g] equals the total the list would show for status=g."""
    import api
    me = h.broker(9601)
    _chip_inventory(h, me)
    body, code = api.get_listings(me, q="alpha")
    assert code == 200
    assert body.get("status_counts") == ALPHA_COUNTS, body.get("status_counts")
    # the status filter does not change the counts (the chips keep their numbers when one is picked)
    rented, _ = api.get_listings(me, q="alpha", status="rented")
    assert rented["total"] == 1 and rented.get("status_counts") == body["status_counts"], rented.get("status_counts")
    # other filters do apply (the chip number is what the broker gets by tapping it)
    three, _ = api.get_listings(me, q="alpha", bedrooms="3")
    assert three.get("status_counts") == {"submitted": 1}, three.get("status_counts")
    everything, _ = api.get_listings(me)
    assert everything.get("status_counts") == dict(ALPHA_COUNTS, submitted=4, rented=2), everything.get("status_counts")
    groups = body.get("status_group_counts")
    assert isinstance(groups, dict), f"status_group_counts missing: {sorted(body)}"
    for g in ("active", "waiting", "inactive", "rented"):
        want = api.get_listings(me, q="alpha", status=g)[0]["total"]
        assert groups.get(g) == want, (g, groups.get(g), want)
    assert {g: groups.get(g) for g in ALPHA_GROUPS} == ALPHA_GROUPS, groups
    over_http = http_json(h, "/api/listings?q=alpha&status=rented", me)
    assert over_http.get("status_counts") == body["status_counts"] and over_http.get("status_group_counts") == groups


def test_status_counts_reuse_the_domain_count_by_module(h, monkeypatch):
    """R24 spy: api.get_listings asks db.listing_status_counts at call time and derives the group numbers
    from it through one domain rule (no second count in api.py)."""
    import api
    me = h.broker(9602)
    _chip_inventory(h, me)
    marker = {"submitted": 41, "uncertain": 1, "rented": 7, "negotiating": 2, "deposited": 3, "draft": 4,
              "pending_info": 5}
    monkeypatch.setattr(db, "listing_status_counts", lambda broker_id, *a, **kw: dict(marker))
    body, _ = api.get_listings(me, q="alpha")
    assert body.get("status_counts") == marker, body.get("status_counts")
    groups = body.get("status_group_counts") or {}
    assert {g: groups.get(g) for g in ("active", "waiting", "inactive", "rented")} == \
        {"active": 42, "waiting": 9, "inactive": 12, "rented": 7}, groups
    # the group rule is the domain one, read by module at call time
    monkeypatch.setattr(listing_rules, "status_group_counts",
                        lambda counts, **kw: {"active": 901, "waiting": 902, "inactive": 903, "rented": 904})
    assert api.get_listings(me, q="alpha")[0].get("status_group_counts", {}).get("active") == 901


def test_listing_chips_print_the_group_counts(h):
    """Front: the quick chips 'Còn trống' (status active) and 'Đã thuê' (status rented) print their numbers
    from status_group_counts (tn-chip__hint), not counted in the browser."""
    me = h.broker(9603)
    _chip_inventory(h, me)
    data = http_json(h, "/api/listings?q=alpha", me)
    fake = dict(data, status_group_counts=dict(data.get("status_group_counts") or {}, active=17, rented=5))
    out = node_render("pages-listings.js", "/listings", {"listings": fake, "sendListings": {"items": []},
                                                          "profile": {"tier": "premium"}})
    chips = out["html"].get("#chips", "")
    got = {m.group(1): re.sub(r"<[^>]+>", " ", m.group(2)) for m in
           re.finditer(r'<button\b[^>]*\bdata-v="([^"]+)"[^>]*>(.*?)</button>', chips, flags=re.S)}
    assert "active" in got and "rented" in got, chips[:400]
    assert has_num(got["active"], 17) and has_num(got["rented"], 5), got


# ============================================================ 5b: send items carry the summary fields
SUMMARY_KEYS = ("bathrooms", "area_m2", "status", "availability", "street", "ward", "photos")


def test_send_items_carry_the_listing_summary_fields(h):
    """Domain + web: every send item has bathrooms, area_m2, status, availability, street, ward and photos
    (with thumbnail) equal to api.listing_summary of the same row; 'photo' is the first browser URL."""
    import api
    me = h.broker(9611)
    lid = rich_listing(h, me, "RICH1", photo_url="https://cdn.example.test/rich1.jpg")
    rich_listing(h, me, "RICH2", bathrooms=1.0, area=45.0, street="", ward="An Hải Bắc")
    cid = client(h, me, "Lan")
    opts = send_rules.send_listing_options(me, cid)
    assert opts.get("ok") and len(opts["items"]) == 2, opts
    for item in opts["items"]:
        want = api.listing_summary(db.get_listing(item["id"]))
        for key in SUMMARY_KEYS:
            assert key in item, f"send item lacks {key!r}: {sorted(item)}"
            assert item[key] == want[key], (item["id"], key, item[key], want[key])
    rich = next(i for i in opts["items"] if i["id"] == lid)
    assert (rich["bathrooms"], rich["area_m2"]) == (3.0, 61.0) and rich["ward"], rich
    assert rich.get("photo") == "https://cdn.example.test/rich1.jpg", rich.get("photo")
    web = http_json(h, f"/api/send/listings?client_id={cid}", me)
    by_id = {i["id"]: i for i in web["items"]}
    assert {k: by_id[lid].get(k) for k in SUMMARY_KEYS} == {k: rich[k] for k in SUMMARY_KEYS}


def test_summary_fields_come_from_one_domain_function(h, monkeypatch):
    """R24 spy (spec-r2b2.md 2): api.listing_summary and the send items both read
    db.listing_rules.listing_summary_fields at call time."""
    import api
    need("db.listing_rules", "listing_summary_fields")
    me = h.broker(9614)
    lid = rich_listing(h, me, "SUMSPY")
    cid = client(h, me, "Lan")
    mark = {"bathrooms": 7.0, "area_m2": 777.0, "status": "submitted", "availability": {"label": "SPY"},
            "street": "SPY STREET", "ward": "SPY WARD", "photos": []}
    monkeypatch.setattr(listing_rules, "listing_summary_fields", lambda row, **kw: dict(mark))
    summary = api.listing_summary(db.get_listing(lid))
    item = next(i for i in send_rules.send_listing_options(me, cid)["items"] if i["id"] == lid)
    for key in ("bathrooms", "area_m2", "street", "ward"):
        assert summary.get(key) == mark[key] and item.get(key) == mark[key], (key, summary.get(key), item.get(key))


def test_db_package_never_imports_the_webapp():
    """GUARD (green on 77b9089): domain code under db/ does not import webapp modules or put webapp/ on the path."""
    bad = []
    for path in sorted((ROOT / "db").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        for n, line in enumerate(text.splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"^\s*(import|from)\s+(api|api_\w+|server|webapp)\b", code) or \
                    re.search(r"(join|sys\.path).*['\"]webapp['\"]", code) or \
                    re.search(r"__import__\(\s*['\"](api|server|webapp)", code):
                bad.append(f"{path.name}:{n}: {line.strip()}")
    assert not bad, bad


def test_matches_rows_show_specs_and_photo(h):
    """Front (Căn hợp với khách): a matched row shows bathrooms and area next to the bedrooms and the photo."""
    me = h.broker(9612)
    lid = rich_listing(h, me, "MROW", photo_url="https://cdn.example.test/mrow.jpg")
    cid = client(h, me, "Lan")
    data = http_json(h, f"/api/send/listings?client_id={cid}", me)
    out = node_render("pages-more.js", "/clients/:id/matches", {"sendListings": data, "profile": {"tier": "premium"}},
                      {"id": str(cid)})
    html = out["html"].get("[data-body]", "")
    m = re.search(r'<div\b[^>]*\bclass="[^"]*\btn-cr\b[^"]*"[^>]*\bdata-id="%s"' % re.escape(lid), html)
    assert m, f"no matched row for {lid}"
    row = html[m.start():m.start() + 6000]
    row = row[:row.find('data-id="', 40)] if row.find('data-id="', 40) > 0 else row
    specs = class_texts(row, "tn-sp")
    assert len(specs) >= 3, f"want bedrooms, bathrooms and area specs, got {specs}"
    assert any(has_num(s, 3) for s in specs[1:]) and any(has_num(s, 61) for s in specs), specs
    assert re.search(r'<img\b[^>]*\bclass="[^"]*\btn-th\b[^"]*"[^>]*\bsrc="https://cdn\.example\.test/mrow\.jpg"', row) or \
        re.search(r'<img\b[^>]*\bsrc="https://cdn\.example\.test/mrow\.jpg"[^>]*\bclass="[^"]*\btn-th\b', row), row[:600]


def test_bot_picker_uses_the_same_send_items(h, monkeypatch):
    """Bot = web: the bot picker lists the same ids in the same order as GET /api/send/listings and prints, for
    each visible listing, the specs line made by send_rules.send_item_specs_vi from the same send item."""
    specs_of = need("db.send_rules", "send_item_specs_vi")
    me = h.broker(9613)
    a = rich_listing(h, me, "PICKA", bathrooms=3.0, area=61.0)
    b = rich_listing(h, me, "PICKB", bathrooms=1.0, area=47.0, price=10_000_000.0)
    rich_listing(h, me, "PICKC", bathrooms=2.0, area=52.0, price=11_000_000.0)
    cid = client(h, me, "Lan")
    web_items = send_rules.send_listing_options(me, cid)["items"]
    real = {i["id"]: specs_of(i) for i in web_items}
    assert has_num(real[a], 61) and has_num(real[a], 3), real[a]
    assert has_num(real[b], 47) and has_num(real[b], 1), real[b]
    ids, counts = h.bot_candidates(me, cid)
    assert ids == [i["id"] for i in web_items], (ids, [i["id"] for i in web_items])
    assert counts and all(n <= BOT_BUTTON_LIMIT for n in counts), counts
    # spy: the bot reads the formatter at call time, with the send item of each visible listing
    monkeypatch.setattr(send_rules, "send_item_specs_vi", lambda item, **kw: f"SPECMARK-{item['id']}-{item.get('area_m2')}")
    since = tap(h, me, f"send2client:start:{cid}")
    shown = [m for m in h.to(me, since) if m.get("markup") is not None]
    assert shown, "bot picker: no message"
    assert len(buttons(shown[-1])) <= BOT_BUTTON_LIMIT, buttons(shown[-1])
    text = (shown[-1].get("text") or "") + "\n" + "\n".join(t for t, _d in buttons(shown[-1]))
    visible = [d[len("send2client:toggle:"):] for _t, d in buttons(shown[-1]) if d.startswith("send2client:toggle:")]
    assert visible, "bot picker shows no listing"
    by_id = {i["id"]: i for i in web_items}
    for lid in visible:
        assert f"SPECMARK-{lid}-{by_id[lid]['area_m2']}" in text, (lid, text[:500])


# ============================================================ 5c: listing activity on the detail
def _activity_setup(h, me):
    lid = h.listing(me, "ACT")
    other = h.listing(me, "ACTOTHER")
    now = time.time()
    pages = [  # (token, listing ids, views, expires_at)
        ("actp1", [lid], 2, now + 20 * DAY),
        ("actp2", [lid, other], 4, now + 20 * DAY),
        ("actp3", [lid], 1, now - 2 * DAY),           # expired: still a send that happened
        ("actp4", [other], 9, now + 20 * DAY),        # another listing: not counted
        ("actp5", [lid], 3, now + 20 * DAY),          # cancelled below: the send still happened
        ("actp6", [lid], 0, now + 20 * DAY),          # never opened (view_count is NOT NULL in the schema)
    ]
    for token, ids, views, exp in pages:
        sql(h, "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, created_at, expires_at, view_count)"
               " VALUES (?, ?, NULL, ?, ?, ?, ?)", (token, me, json.dumps(ids), now - 3 * DAY, exp, views))
    sql(h, "UPDATE share_pages SET cancelled_at = ? WHERE token = 'actp5'", (now - DAY,))
    h.broker(9698)
    sql(h, "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, created_at, expires_at, view_count)"
           " VALUES (?, ?, NULL, ?, ?, ?, ?)", ("actforeign", 9698, json.dumps([lid]), now, now + DAY, 50))
    viewings = [  # (id, listing_id, listing_ids, status)
        ("v1", lid, [], "scheduled"),
        ("v2", None, [other, lid], "done"),
        ("v3", lid, [], "cancelled"),                 # cancelled: not counted
        ("v4", other, [], "scheduled"),
        ("v5", lid, [lid], "pending"),                # both fields name it: one viewing, counted once
    ]
    for vid, single, many, status in viewings:
        sql(h, "INSERT INTO viewings (id, broker_id, client_id, client_name, listing_id, listing_ids, scheduled_at,"
               " status, created_at, updated_at) VALUES (?, ?, NULL, 'K', ?, ?, ?, ?, ?, ?)",
            (vid, me, single, json.dumps(many), now + DAY, status, now, now))
    return lid, other


def test_listing_activity_counts_sends_page_views_and_viewings(h):
    """Domain: one function counts, for one listing of this broker, the sends (share pages that carried it,
    expired ones included), the views of those pages, and the viewings that are not cancelled."""
    activity = need("db.listing_rules", "listing_activity")
    me = h.broker(9621)
    lid, other = _activity_setup(h, me)
    assert activity(me, lid) == {"sent_count": 5, "page_views": 10, "viewing_count": 3}, activity(me, lid)
    assert activity(me, other) == {"sent_count": 2, "page_views": 13, "viewing_count": 2}, activity(me, other)
    fresh = h.listing(me, "ACTNONE")
    assert activity(me, fresh) == {"sent_count": 0, "page_views": 0, "viewing_count": 0}
    assert activity(9698, lid) == {"sent_count": 0, "page_views": 0, "viewing_count": 0}   # not this broker's listing


def test_detail_activity_comes_from_the_domain_function(h, monkeypatch):
    """API: listing_detail carries 'activity' equal to the domain result (in process and HTTP); api reads
    listing_rules.listing_activity at call time (spy)."""
    import api
    activity = need("db.listing_rules", "listing_activity")
    me = h.broker(9622)
    lid, _ = _activity_setup(h, me)
    body, code = api.get_listing(me, lid)
    assert code == 200 and body.get("activity") == activity(me, lid), body.get("activity")
    assert http_json(h, f"/api/listing/{lid}", me).get("activity") == activity(me, lid)
    monkeypatch.setattr(listing_rules, "listing_activity",
                        lambda broker_id, listing_id, **kw: {"sent_count": 31, "page_views": 32, "viewing_count": 33})
    assert api.get_listing(me, lid)[0].get("activity") == {"sent_count": 31, "page_views": 32, "viewing_count": 33}


def test_detail_activity_row_prints_the_three_numbers_in_order(h):
    """Front (mock 'Hoạt động'): one .tn-activity block with sends, page views and viewings, in that order."""
    import api
    me = h.broker(9623)
    lid, _ = _activity_setup(h, me)
    body, _ = api.get_listing(me, lid)
    body = dict(body, activity={"sent_count": 3, "page_views": 7, "viewing_count": 2})
    out = node_render("pages-listings.js", "/listings/:id", {"listing": body, "profile": {"tier": "premium"}}, {"id": str(lid)})
    blocks = class_texts(out["html"].get("#d-body", ""), "tn-activity")
    assert len(blocks) == 1, blocks
    nums = [int(x) for x in re.findall(r"\d+", blocks[0])]
    assert nums == [3, 7, 2], (nums, blocks[0])


# ============================================================ R2a Q5: bot list of open clients
def _bot_open_clients(h, uid, max_pages=10):
    """Walk the bot open-clients screen (openclients:0 and its own 'Xem thêm'). Returns (client ids in order,
    {client id: the text lines that name it}, every message)."""
    since = tap(h, uid, "openclients:0")
    ids, msgs_seen = [], []
    for page in range(max_pages):
        msgs = [m for m in h.to(uid, since) if m.get("markup") is not None]
        assert msgs, "bot open clients: no message with buttons"
        msg = msgs[-1]
        msgs_seen.append(msg)
        kb = buttons(msg)
        assert len(kb) <= BOT_BUTTON_LIMIT, f"bot message with {len(kb)} buttons: {kb}"
        on_page = [m.group(1) for m in (re.match(r"^send2client:start:(.+)$", d) for _t, d in kb) if m]
        assert len(on_page) <= 3, f"page {page}: {len(on_page)} client buttons"
        ids += [c for c in on_page if c not in ids]
        nxt = [d for t, d in kb if d.startswith("openclients:") and "Xem thêm" in t]
        if not nxt:
            break
        assert nxt == [f"openclients:{page + 1}"], nxt
        since = tap(h, uid, nxt[0])
    return ids, msgs_seen


def _count_for(msgs, name):
    """'<N> căn hợp' on the line (text or button) that names the client, or None when that line has none."""
    lines = []
    for msg in msgs:
        lines += (msg.get("text") or "").splitlines() + [t for t, _d in buttons(msg)]
    named = [ln for ln in lines if re.search(r"\b%s\b" % re.escape(name), re.sub(r"<[^>]+>", "", ln))]
    assert named, f"client {name} not shown"
    nums = [int(m.group(1)) for ln in named for m in re.finditer(r"(\d+)\s*căn hợp", ln)]
    return nums[0] if nums else None


def test_bot_open_clients_equal_web_order_and_counts(h):
    """Bot = web: the bot list has every open client in open_clients_for order (call-backs first), the first 10
    equal /api/today open_clients, each count equals the matches header; 0 matches prints no count."""
    me = h.broker(9631)
    for i in range(3):
        rich_listing(h, me, f"OCL{i}", price=9_000_000.0 + i * 500_000)
    ids = {
        "urgent": client(h, me, "Urgent", urgency="urgent", contact_days_ago=1),
        "silent": client(h, me, "Silent", contact_days_ago=9),
        "recent": client(h, me, "Recent", contact_days_ago=1),
        "nomatch": client(h, me, "Nomatch", district="Hải Châu", bedrooms=3.0, contact_days_ago=2),
    }
    for i in range(8):
        ids[f"k{i}"] = client(h, me, f"Kh{i}", contact_days_ago=1.2 + i * 0.1)
    client(h, me, "Gone", status="cancelled")
    domain = [str(c["id"]) for c in today_db.open_clients_for(me)]
    assert len(domain) == 12 and domain[:2] == [str(ids["urgent"]), str(ids["silent"])], domain   # setup check
    got, msgs = _bot_open_clients(h, me)
    assert [str(x) for x in got] == domain, (got, domain)
    web = http_json(h, "/api/today", me)
    assert [str(c["id"]) for c in web["open_clients"]] == domain[:API_OPEN_CLIENTS_CAP]
    assert has_num(msgs[0].get("text") or "", 12), "total of open clients missing in the header"
    for key in ("urgent", "silent", "recent"):
        name = {"urgent": "Urgent", "silent": "Silent", "recent": "Recent"}[key]
        assert _count_for(msgs, name) == header_count(me, ids[key]) == 3, (name, _count_for(msgs, name))
    assert header_count(me, ids["nomatch"]) == 0 and _count_for(msgs, "Nomatch") is None
    assert "Gone" not in " ".join((m.get("text") or "") + " ".join(t for t, _d in buttons(m)) for m in msgs)


def test_bot_open_clients_read_the_domain_functions_by_module(h, monkeypatch):
    """R24 spy: the bot list calls db.today.open_clients_for and db.matching.client_match_count at call time."""
    import db.matching as matching_mod
    me = h.broker(9632)
    real = client(h, me, "Real", contact_days_ago=5)
    row = db.get_client(real, broker_id=me)
    marker = dict(row, id="spy-oc-1", name="SpyMarker", needs_callback=True)
    monkeypatch.setattr(today_db, "open_clients_for", lambda broker_id, **kw: [marker])
    monkeypatch.setattr(matching_mod, "client_match_count", lambda broker_id, client, **kw: 777)
    got, msgs = _bot_open_clients(h, me)
    assert got == ["spy-oc-1"], got
    assert _count_for(msgs, "SpyMarker") == 777


def test_bot_clients_menu_opens_the_open_clients_list(h):
    """<= 2 taps: the bot 'Quản lý khách' menu has a button to the open-clients list."""
    from account import feat_menu
    kb = [(b.text, b.callback_data or "") for row in feat_menu.clients_menu_keyboard().inline_keyboard for b in row]
    assert any(d == "openclients:0" for _t, d in kb), kb
    assert len(kb) <= BOT_BUTTON_LIMIT, kb


# ============================================================ 5d: three spec slots on every row (owner 06/11)
HEX = re.compile(r"#[0-9a-fA-F]{3,6}\b")


def _row_html(html, lid):
    """The listingRow markup of one listing (from its data-id to the next row)."""
    m = re.search(r'<(a|div)\b[^>]*\bclass="[^"]*\btn-cr\b[^"]*"[^>]*\bdata-id="%s"' % re.escape(str(lid)), html)
    assert m, f"no tn-cr row for {lid}"
    rest = html[m.start():]
    nxt = re.search(r'<(a|div)\b[^>]*\bclass="[^"]*\btn-cr\b', rest[10:])
    return rest[:nxt.start() + 10] if nxt else rest


def _spec_slots(row):
    """[(class tokens, inner html)] of every element whose class list holds the token tn-sp."""
    out = []
    for m in re.finditer(r'<span\b[^>]*\bclass="([^"]*)"[^>]*>', row):
        classes = m.group(1).split()
        if "tn-sp" not in classes:
            continue
        depth, pos = 1, m.end()
        tok = re.compile(r"<(/?)span\b[^>]*>")
        while depth:
            t = tok.search(row, pos)
            assert t, "unclosed tn-sp span"
            depth += -1 if t.group(1) else 1
            pos = t.end()
        out.append((classes, row[m.end():t.start()]))
    return out


def _text(inner):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner)).strip()


def _assert_three_slots(row, want, where):
    """want: three entries, a list of numbers that must stand in the slot, or None for a missing field."""
    slots = _spec_slots(row)
    assert len(slots) == 3, f"{where}: want exactly 3 tn-sp (bedrooms, WC, area), got {[_text(s[1]) for s in slots]}"
    for i, ((classes, inner), exp) in enumerate(zip(slots, want)):
        assert "<svg" in inner, f"{where}: slot {i} has no icon: {inner[:200]}"
        txt = _text(inner)
        if exp is None:
            assert "tn-sp--none" in classes and txt == "?", f"{where}: slot {i} missing -> tn-sp--none + '?', got {classes} {txt!r}"
        else:
            assert "tn-sp--none" not in classes and "?" not in txt, f"{where}: slot {i} has data, got {classes} {txt!r}"
            assert all(has_num(txt, n) for n in exp), f"{where}: slot {i} want {exp}, got {txt!r}"
    assert "WC" in _text(slots[1][1]) or slots[1][0].count("tn-sp--none"), f"{where}: slot 1 is the WC slot"
    assert "m²" in _text(slots[2][1]) or "tn-sp--none" in slots[2][0], f"{where}: slot 2 is the area slot"
    assert not HEX.search(row), f"{where}: hex colour in the row: {HEX.search(row).group(0)}"


def _no_bedroom_listing(uid, tag):
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"], raw_text=f"Cho thue {tag}",
                             parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "street": "12 Hà Bổng",
                                     "price_vnd": 9_000_000.0, "building_name": tag, "area_m2": 52.0,
                                     "primary_phone": "0911222333"}, missing_fields=[])


def test_listing_rows_always_show_three_spec_slots_on_quan_ly_can(h):
    """Owner 06/11 (spec-r2b2.md 5d): Quản lý căn rows always carry bedrooms, WC, area in that order; a missing
    field keeps its icon, gets class tn-sp--none and the text '?'; a present field shows as before."""
    me = h.broker(9620)
    full = rich_listing(h, me, "SPFULL", bathrooms=3.0, area=61.0)
    gap = rich_listing(h, me, "SPGAP", bathrooms=None, area=None)
    nobed = _no_bedroom_listing(me, "SPNOBED")
    data = http_json(h, "/api/listings", me)
    out = node_render("pages-listings.js", "/listings", {"listings": data, "sendListings": {"items": []},
                                                          "profile": {"tier": "premium"}})
    html = "".join(v for v in out["html"].values() if isinstance(v, str))
    _assert_three_slots(_row_html(html, full), [[2], [3], [61]], "Quản lý căn full")
    _assert_three_slots(_row_html(html, gap), [[2], None, None], "Quản lý căn no WC/area")
    _assert_three_slots(_row_html(html, nobed), [None, None, [52]], "Quản lý căn no bedrooms")


def test_matches_rows_always_show_three_spec_slots(h):
    """Owner 06/11 (spec-r2b2.md 5d): the same three slots on Căn hợp với khách rows."""
    me = h.broker(9621)
    full = rich_listing(h, me, "MSFULL", bathrooms=3.0, area=61.0)
    gap = rich_listing(h, me, "MSGAP", bathrooms=None, area=None)
    cid = client(h, me, "Lan")
    data = http_json(h, f"/api/send/listings?client_id={cid}", me)
    out = node_render("pages-more.js", "/clients/:id/matches", {"sendListings": data, "profile": {"tier": "premium"}},
                      {"id": str(cid)})
    html = out["html"].get("[data-body]", "")
    _assert_three_slots(_row_html(html, full), [[2], [3], [61]], "Căn hợp full")
    _assert_three_slots(_row_html(html, gap), [[2], None, None], "Căn hợp no WC/area")


def test_missing_spec_slot_is_dimmed_by_a_token():
    """Owner 06/11: .tn-sp--none is dimmed with the muted colour token, no hex in the rule."""
    css = (ROOT / "webapp" / "static" / "v2" / "app2.css").read_text(encoding="utf-8")
    rules = re.findall(r"([^{}]*\.tn-sp--none[^{}]*)\{([^}]*)\}", css)
    assert rules, "no CSS rule for .tn-sp--none"
    body = " ".join(r[1] for r in rules)
    assert "var(--c-muted)" in body or "var(--c-dim)" in body, body
    assert not HEX.search(body), body
