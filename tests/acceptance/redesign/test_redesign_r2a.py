"""REDESIGN R2a acceptance, round 0 (Claude Opus, 05/11; rule R21: Codex must not edit this file
or render_v2.js). Spec: .coord/redesign/spec-r2a.md. Base main c117020 (R1 merged).
Scope: outline items 1 (match_count), 1b (open_clients, open_clients_total, needs_callback) and
4 (market in the listing detail). Items 2, 3, 5, 6b are NOT in this round.

Real paths: domain functions by module path (db.matching, db.today, market; db/__init__.py is not
touched in R2), webapp/api.py in process AND the real HTTP server (mt_harness Harness.web, demo auth),
temp DB only. Front: the real v2 files (ui2.js + pages-hub.js / pages-listings.js) rendered in Node
by render_v2.js from the real API JSON; no browser.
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

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="redesign_r2a_"), "t.db"))
import pytest  # noqa: E402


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
from mt_harness import Harness  # noqa: E402

import db  # noqa: E402
from db import send_rules, today as today_db  # noqa: E402
from db.clients import CLOSED_CLIENT_STATUSES  # noqa: E402

DAY = 86400
API_OPEN_CLIENTS_CAP = 10          # spec-r2a.md section 2.3


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


# ------------------------------------------------------------------ helpers
def need(module, name):
    """The R2 domain function, or a clean AssertionError naming what is missing (not an import crash)."""
    mod = importlib.import_module(module)
    fn = getattr(mod, name, None)
    assert callable(fn), f"R2a: {module}.{name} does not exist yet (spec-r2a.md)"
    return fn


def sql(h, query, args=()):
    conn = sqlite3.connect(h.db_path)
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


def client(h, uid, name, *, district="Sơn Trà", bedrooms=2.0, max_price=15_000_000.0,
           contact_days_ago=1.0, urgency="normal", status="new", noshow=False):
    cid = db.create_client(uid, name=name, phone="0901111111", urgency=urgency,
                           requirements_raw=f"{int(bedrooms)}PN {district}",
                           requirements={"bedrooms": bedrooms, "district": district, "max_price": max_price})
    stamp = time.time() - contact_days_ago * DAY
    sql(h, "UPDATE clients SET last_contact_at = ?, created_at = ? WHERE id = ?", (stamp, stamp - DAY, cid))
    if noshow:
        sql(h, "UPDATE clients SET noshow_at = ? WHERE id = ?", (time.time() - 2 * 3600, cid))
    if status != "new":
        sql(h, "UPDATE clients SET status = ? WHERE id = ?", (status, cid))   # closed states set directly (setup only)
    return cid


def get_client(uid, cid):
    return db.get_client(cid, broker_id=uid)


def http_json(h, path, uid):
    code, body = h.web("GET", path, None, uid)
    assert code == 200, (path, code, body)
    assert isinstance(body, dict), body
    return body


def header_count(uid, cid):
    """The 'N căn hợp' header of the matches screen: matched items of GET /api/send/listings?client_id."""
    opts = send_rules.send_listing_options(uid, cid)
    assert opts.get("ok"), opts
    flagged = sum(1 for it in opts["items"] if it.get("matched") is True)
    assert flagged == opts["matched_count"], (flagged, opts["matched_count"])   # what pages-more.js prints
    return opts["matched_count"]


def inventory(h, me):
    """Listings for the 2PN / Sơn Trà / <= 15tr client: 3 fresh matches, 1 stale match (counts on the
    matches screen, include_stale=True), and 4 that never count (no photo, other district, draft, over budget)."""
    ids = {"fresh": [h.listing(me, f"MC{i}", price=9_000_000.0 + i * 500_000) for i in range(3)]}
    stale = h.listing(me, "MCSTALE", price=10_500_000.0)
    sql(h, "UPDATE tg_listings SET confirmed_at = ?, updated_at = ?, created_at = ? WHERE id = ?",
        (time.time() - 70 * DAY,) * 3 + (stale,))
    ids["stale"] = stale
    ids["never"] = [h.listing(me, "MCNOPH", photos=False),
                    h.listing(me, "MCHC", district="Hải Châu"),
                    h.listing(me, "MCDRAFT", status="draft"),
                    h.listing(me, "MCOVER", price=40_000_000.0)]
    return ids


def node_render(page, route, api, params=None):
    node = shutil.which("node")
    assert node, "Node.js is required to render the v2 front without a browser (render_v2.js)"
    run = subprocess.run([node, str(HERE / "render_v2.js")],
                         input=json.dumps({"page": page, "route": route, "params": params or {}, "api": api}),
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    out = json.loads(run.stdout)
    assert "error" not in out, out
    return out


def hub_clients_html(today_json):
    out = node_render("pages-hub.js", "/", {"profile": {"name": "Test Broker", "tier": "premium"}, "today": today_json})
    return out["html"].get("[data-clients]", "")


def hub_rows(html):
    """[(client_id, row_html)] of the 'Khách cần căn' group, in screen order."""
    return [(m.group(1), m.group(2)) for m in
            re.finditer(r'<a\b[^>]*?/clients/([^/"]+)/matches[^>]*>(.*?)</a>', html, flags=re.S)]


def class_texts(html, cls):
    """Flattened text of every element whose class list has `cls`, nested tags of any kind included (G12 S6)."""
    out = []
    for m in re.finditer(r'<([a-zA-Z][\w-]*)\b[^>]*\bclass="[^"]*\b%s\b[^"]*"[^>]*>' % re.escape(cls), html):
        tag, pos, depth = m.group(1), m.end(), 1
        tok = re.compile(r"<(/?)%s\b[^>]*?(/?)>" % tag)
        while depth:
            t = tok.search(html, pos)
            assert t, f"unclosed <{tag} class={cls}>"
            depth += -1 if t.group(1) else (0 if t.group(2) else 1)
            pos = t.end()
        inner = html[m.end():t.start()]
        out.append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner)).strip())
    return out


def sec_title(html):
    """Text of the first span of the group's .tn-sec header (spec-r2a.md 2.3: the total lives there)."""
    m = re.search(r'class="[^"]*\btn-sec\b[^"]*"[^>]*>\s*<span[^>]*>(.*?)</span>', html, flags=re.S)
    assert m, "no .tn-sec header with a title span in the clients group"
    return re.sub(r"<[^>]+>", " ", m.group(1))


def exhaust_free_sends(h, uid):
    """Free broker with many past sends (share_pages rows)."""
    now = time.time()
    for i in range(10):
        sql(h, "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, created_at, expires_at)"
               " VALUES (?, ?, NULL, '[]', ?, ?)", (f"q{uid}x{i}", uid, now - 60, now + 30 * DAY))


def client_summary_rule(row):
    """The shared summary rule the followups items already use (webapp/api.py get_today)."""
    import api_clients_deals as api2
    return today_db.NO_SHOW_TEXT if row.get("noshow_at") is not None else api2._client_summary(row)["req_summary"]


BADGE = re.compile(r'class="[^"]*\btn-bd\b[^"]*"[^>]*>\s*(\d+)\s*căn hợp', re.S)


# ============================================================ item 1: match_count
def test_client_match_count_equals_matches_header(h):
    """Domain: the hub number and the matches-screen header are one count (old listings and unsendable never)."""
    count = need("db.matching", "client_match_count")
    me = h.broker(9401)
    inventory(h, me)
    cid = client(h, me, "Lan")
    header = header_count(me, cid)
    # OLDDEFAULT 10/11: the number counts the default list, which hides old listings (3 fresh, not 3 + 1 stale)
    assert header == 3, f"setup: 3 fresh sendable matches expected on the matches screen, got {header}"
    assert count(me, get_client(me, cid)) == header
    none = client(h, me, "Minh", district="Hải Châu", bedrooms=3.0)
    assert count(me, get_client(me, none)) == 0 == header_count(me, none)


def test_api_today_match_count_on_followups_and_open_clients(h):
    """Web: every followups item and every open_clients item carries match_count == header (int, 0 kept)."""
    me = h.broker(9402)
    inventory(h, me)
    lan = client(h, me, "Lan", contact_days_ago=5)        # call-back (silent > 3 days)
    hoa = client(h, me, "Hoa", district="Hải Châu", bedrooms=3.0, contact_days_ago=6)   # 0 matches
    body = http_json(h, "/api/today", me)
    fu = {str(c["id"]): c for c in body["followups"]}
    assert {str(lan), str(hoa)} <= set(fu), list(fu)
    oc = {str(c["id"]): c for c in body.get("open_clients") or []}
    assert {str(lan), str(hoa)} <= set(oc), f"open_clients missing or incomplete: {list(oc)}"
    for cid in (lan, hoa):
        want = header_count(me, cid)
        for where, item in (("followups", fu[str(cid)]), ("open_clients", oc[str(cid)])):
            assert isinstance(item.get("match_count"), int) and not isinstance(item.get("match_count"), bool), (where, item)
            assert item["match_count"] == want, (where, cid, item["match_count"], want)
    assert oc[str(lan)]["match_count"] == 3 and oc[str(hoa)]["match_count"] == 0


def test_hub_badge_equals_header_and_zero_shows_nothing(h):
    """Front: the hub row prints '<N> căn hợp' (span.tn-bd) with N == header; 0 matches -> no badge at all."""
    me = h.broker(9403)
    inventory(h, me)
    lan = client(h, me, "Lan", contact_days_ago=5)
    hoa = client(h, me, "Hoa", district="Hải Châu", bedrooms=3.0, contact_days_ago=6)
    rows = dict(hub_rows(hub_clients_html(http_json(h, "/api/today", me))))
    assert {str(lan), str(hoa)} <= set(rows), f"hub rows: {list(rows)}"
    badge = BADGE.findall(rows[str(lan)])
    assert badge == [str(header_count(me, lan))], f"Lan badge {badge}, header {header_count(me, lan)}"
    assert "tn-bd" not in rows[str(hoa)] and "căn hợp" not in rows[str(hoa)], rows[str(hoa)]


def test_free_broker_out_of_sends_still_gets_real_match_count(h):
    """Owner 05/11 (Q6): a Free broker with many past sends still sees the real count (domain and API)."""
    count = need("db.matching", "client_match_count")
    me = h.broker(9404, tier="free")
    inventory(h, me)
    lan = client(h, me, "Lan", contact_days_ago=5)
    exhaust_free_sends(h, me)
    refused = send_rules.send_listing_options(me, lan)
    assert refused.get("ok") and not refused.get("refusal"), refused   # setup check: sending is never refused for Free
    assert count(me, get_client(me, lan)) == 3   # OLDDEFAULT 10/11: old listings not counted
    body = http_json(h, "/api/today", me)
    fu = {str(c["id"]): c for c in body["followups"]}
    oc = {str(c["id"]): c for c in body.get("open_clients") or []}
    assert str(lan) in oc, list(oc)
    assert fu[str(lan)].get("match_count") == 3 and oc[str(lan)].get("match_count") == 3, (fu[str(lan)], oc[str(lan)])


def test_api_today_reads_the_domain_functions_by_module(h, monkeypatch):
    """R24, spy-able (spec 0): api.get_today calls db.today.open_clients_for and db.matching.client_match_count
    through the module, so marker values planted there come back in the JSON."""
    need("db.today", "open_clients_for")
    need("db.matching", "client_match_count")
    import db.matching as matching_mod
    me = h.broker(9405)
    real = client(h, me, "Real", contact_days_ago=5)
    row = get_client(me, real)
    marker = dict(row, id="spy-marker-1", name="SpyMarker", needs_callback=True)
    monkeypatch.setattr(today_db, "open_clients_for", lambda broker_id, **kw: [marker])
    monkeypatch.setattr(matching_mod, "client_match_count", lambda broker_id, client, **kw: 777)
    body = http_json(h, "/api/today", me)
    oc = body.get("open_clients") or []
    assert [c.get("id") for c in oc] == ["spy-marker-1"], oc
    assert oc[0].get("name") == "SpyMarker" and oc[0].get("match_count") == 777 and oc[0].get("needs_callback") is True
    fu = {str(c["id"]): c for c in body["followups"]}
    assert fu[str(real)].get("match_count") == 777, fu[str(real)]


# ============================================================ item 1b: open clients, call-backs first
def _mixed_clients(h, me):
    """4 call-backs, 2 recent clients, 3 closed (one per closed status), 1 client of another broker."""
    ids = {
        "urgent": client(h, me, "Urgent", urgency="urgent", contact_days_ago=1),
        "noshow": client(h, me, "NoShow", contact_days_ago=1, noshow=True),
        "silent10": client(h, me, "Silent10", contact_days_ago=10),
        "silent5": client(h, me, "Silent5", contact_days_ago=5),
        "yesterday": client(h, me, "Yesterday", contact_days_ago=1),
        "twodays": client(h, me, "TwoDays", contact_days_ago=2),
    }
    ids["closed"] = [client(h, me, f"Closed{s}", status=s, contact_days_ago=9) for s in CLOSED_CLIENT_STATUSES]
    other = h.broker(9499)
    ids["foreign"] = client(h, other, "Foreign", contact_days_ago=9)
    return ids


def test_open_clients_for_callbacks_first_then_rest_never_closed(h):
    """Domain: every open client once; the call-back block is exactly followup_clients_for (same order) and leads."""
    open_for = need("db.today", "open_clients_for")
    me = h.broker(9411)
    ids = _mixed_clients(h, me)
    got = open_for(me)
    got_ids = [c["id"] for c in got]
    want_open = [ids[k] for k in ("urgent", "noshow", "silent10", "silent5", "yesterday", "twodays")]
    assert sorted(got_ids) == sorted(want_open), got_ids              # closed and foreign never, no duplicate
    callbacks = [c["id"] for c in today_db.followup_clients_for(me, limit=None)]
    assert callbacks == [ids["urgent"], ids["noshow"], ids["silent10"], ids["silent5"]], callbacks   # setup check
    assert got_ids[:len(callbacks)] == callbacks, (got_ids, callbacks)
    assert [c.get("needs_callback") for c in got] == [True] * 4 + [False] * 2, [c.get("needs_callback") for c in got]
    assert got_ids.index(ids["yesterday"]) > max(got_ids.index(c) for c in callbacks)
    # limit cuts the same ordered list (G12 S3)
    assert [c["id"] for c in open_for(me, limit=2)] == got_ids[:2]
    # now= moves the clock of the call-back rule: 3 days later the recent clients are silent > 3 days too
    later = open_for(me, now=time.time() + 3 * DAY)
    flags = {c["id"]: c.get("needs_callback") for c in later}
    assert flags[ids["yesterday"]] is True and flags[ids["twodays"]] is True, flags
    later_cb = [c["id"] for c in today_db.followup_clients_for(me, limit=None, now=time.time() + 3 * DAY)]
    assert [c["id"] for c in later][:len(later_cb)] == later_cb and all(flags.values())


def test_api_today_open_clients_contract_and_total(h):
    """Web == domain: same ids in the same order, needs_callback from the server, total = real open count."""
    open_for = need("db.today", "open_clients_for")
    me = h.broker(9412)
    ids = _mixed_clients(h, me)
    body = http_json(h, "/api/today", me)
    items = body.get("open_clients")
    assert isinstance(items, list), f"open_clients missing: {sorted(body)}"
    domain = open_for(me)
    assert [str(c["id"]) for c in items] == [str(c["id"]) for c in domain][:API_OPEN_CLIENTS_CAP]
    for it in items:
        assert {"id", "name", "summary", "days_since_update", "needs_callback", "match_count"} <= set(it), it
        assert isinstance(it["needs_callback"], bool), it
    flags = {str(it["id"]): it["needs_callback"] for it in items}
    callbacks = {str(c["id"]) for c in today_db.followup_clients_for(me, limit=None)}
    assert {k for k, v in flags.items() if v} == callbacks, flags
    closed_or_foreign = {str(c) for c in ids["closed"]} | {str(ids["foreign"])}
    assert not closed_or_foreign & set(flags), "a closed or foreign client reached open_clients"
    conn = sqlite3.connect(h.db_path)
    try:
        real_open = conn.execute(
            "SELECT COUNT(*) FROM clients WHERE broker_id = ? AND status NOT IN (%s)"
            % ",".join("?" * len(CLOSED_CLIENT_STATUSES)), (me, *CLOSED_CLIENT_STATUSES)).fetchone()[0]
    finally:
        conn.close()
    assert real_open == 6
    assert body.get("open_clients_total") == real_open == len(domain), body.get("open_clients_total")
    # summary and days follow the followups rule for EVERY open client, call-back or not (G12 S1)
    fu = {str(c["id"]): c for c in body["followups"]}
    by_id = {str(it["id"]): it for it in items}
    want_days = {"urgent": 1, "noshow": 1, "silent10": 10, "silent5": 5, "yesterday": 1, "twodays": 2}
    for key, days in want_days.items():
        it = by_id[str(ids[key])]
        assert it["days_since_update"] == days, (key, it)
        want_summary = client_summary_rule(get_client(me, ids[key]))
        assert want_summary and it["summary"] == want_summary, (key, it["summary"], want_summary)
        if str(ids[key]) in fu:
            assert (it["summary"], it["days_since_update"]) == (fu[str(ids[key])]["summary"], fu[str(ids[key])]["days_since_update"])


def test_api_today_open_clients_cap_keeps_real_total(h):
    """More open clients than the API list carries: the list is capped, open_clients_total is not, and the cap
    never drops a call-back client (G12 S3). Two urgent clients were contacted most recently, so a plain
    'oldest contact first' order would push them past the cap; one silent client is the oldest of all."""
    me = h.broker(9413)
    rest = [client(h, me, f"K{i:02d}", contact_days_ago=1.5 + i * 0.1) for i in range(API_OPEN_CLIENTS_CAP + 1)]
    urgent = [client(h, me, f"U{i}", urgency="urgent", contact_days_ago=0.2) for i in range(2)]
    silent = client(h, me, "Silent", contact_days_ago=8)
    client(h, me, "Gone", status="cancelled")
    callbacks = {str(c["id"]) for c in today_db.followup_clients_for(me, limit=None)}
    assert callbacks == {str(c) for c in urgent + [silent]}, callbacks                    # setup check
    body = http_json(h, "/api/today", me)
    items = body.get("open_clients") or []
    assert len(items) == API_OPEN_CLIENTS_CAP, len(items)
    assert callbacks <= {str(it["id"]) for it in items}, "a call-back client fell past the API cap"
    assert [it.get("needs_callback") for it in items[:3]] == [True] * 3, items[:3]
    assert body.get("open_clients_total") == len(rest) + len(urgent) + 1 == API_OPEN_CLIENTS_CAP + 4


def test_followups_unchanged_for_dashboard(h):
    """GUARD (green on c117020 on purpose): R2 keeps 'followups' as R1 had it, apart from the added match_count."""
    me = h.broker(9414)
    ids = _mixed_clients(h, me)
    body = http_json(h, "/api/today", me)
    got = [str(c["id"]) for c in body["followups"]]
    assert got == [str(c["id"]) for c in today_db.followup_clients_for(me)], got
    assert str(ids["yesterday"]) not in got and str(ids["twodays"]) not in got
    for c in body["followups"]:
        assert {"id", "name", "summary", "urgency", "days_since_update"} <= set(c), c


def test_hub_lists_open_clients_callbacks_first_with_server_flag(h):
    """Front: the group reads open_clients (not followups), at most 3 rows, call-backs first, total in the
    section header, tn-late only where needs_callback is true; closed clients never drawn."""
    me = h.broker(9415)
    lan = client(h, me, "ChiLan", contact_days_ago=2)          # mock: Chị Lan, 2 ngày, not a call-back
    urgent = client(h, me, "AnhMinh", urgency="urgent", contact_days_ago=1)
    client(h, me, "Huy", status="rented", contact_days_ago=8)
    data = http_json(h, "/api/today", me)
    assert data.get("open_clients_total") == 2, data.get("open_clients_total")
    html = hub_clients_html(data)
    rows = hub_rows(html)
    assert [r[0] for r in rows] == [str(urgent), str(lan)], rows        # call-back first, then Chị Lan
    assert "Huy" not in html
    late = {cid: "tn-late" in row for cid, row in rows}
    assert late == {str(urgent): True, str(lan): False}, late            # urgent, 1 day: server flag, not >= 4 days
    assert re.search(r"\b2\b", sec_title(html)), "total missing in the group title"
    # the old display threshold is gone: 6 days but needs_callback false -> not late; followups empty -> group still drawn
    fake = dict(data, followups=[], open_clients=[dict(data["open_clients"][1], days_since_update=6, needs_callback=False)],
                open_clients_total=1)
    rows2 = hub_rows(hub_clients_html(fake))
    assert [r[0] for r in rows2] == [str(lan)] and "tn-late" not in rows2[0][1], rows2
    # total != rows (G12 S2): 5 rows in the payload, 9 open clients -> 3 rows drawn, title prints 9, not 5 or 3
    many = dict(data, open_clients=[dict(data["open_clients"][0], id=f"x{i}", name=f"N{i}") for i in range(5)],
                open_clients_total=9)
    many_html = hub_clients_html(many)
    assert len(hub_rows(many_html)) == 3
    title = sec_title(many_html)
    assert re.search(r"\b9\b", title) and not re.search(r"\b[35]\b", title), title


# ============================================================ item 4: market in the listing detail
def _comparables(h, n, *, uid=9490, district="Sơn Trà"):
    h.broker(uid)
    return [h.listing(uid, f"CMP{uid}{i}", district=district, price=8_000_000.0 + i * 1_000_000,
                       property_type="apartment") for i in range(n)]


def test_detail_market_null_when_insufficient(h):
    """Too few comparables: the key exists and is null (domain says insufficient_data); the front draws no .tn-mk."""
    import api
    from geo import market
    me = h.broker(9421)
    lid = h.listing(me, "MKLOW", price=9_000_000.0, property_type="apartment")
    _comparables(h, 2)
    row = db.get_listing(lid)
    assert market.get_market_insight(row["parsed"], exclude_id=lid).get("insufficient_data")
    body, code = api.get_listing(me, lid)
    assert code == 200
    assert "market" in body, "listing detail has no 'market' key (spec-r2a.md section 3)"
    assert body["market"] is None, body["market"]
    out = node_render("pages-listings.js", "/listings/:id", {"listing": body, "profile": {"tier": "premium"}}, {"id": str(lid)})
    assert "tn-mk" not in out["html"].get("#d-body", ""), "market line drawn without data"


def test_detail_market_equals_get_market_insight(h):
    """Enough comparables: domain helper == API (in process and over HTTP) == get_market_insight + insight_badge_text
    for the same listing, the listing itself excluded; the front draws one .tn-mk line with that percentage."""
    import api
    from geo import market
    summary = need("geo.market", "listing_market_summary")
    me = h.broker(9422)
    lid = h.listing(me, "MKOK", price=9_000_000.0, property_type="apartment")
    _comparables(h, 6)                                   # 8..13 tr, median 10.5 tr
    row = db.get_listing(lid)
    insight = market.get_market_insight(row["parsed"], exclude_id=lid)
    assert not insight.get("insufficient_data") and insight["count"] == 6, insight      # own row not counted
    want = {"vs_median_pct": insight["vs_median_pct"], "count": insight["count"],
            "label_vi": market.insight_badge_text(insight), "source": "truenest"}
    got = summary(row)
    assert got is not None and {k: got.get(k) for k in want} == want, got
    # owner 05/11 (Q3): the source is named; server text, it says the comparison is with TrueNest listings
    assert isinstance(got.get("source_label_vi"), str) and "truenest" in got["source_label_vi"].lower(), got
    body, code = api.get_listing(me, lid)
    assert code == 200 and body.get("market") == got, body.get("market")
    assert http_json(h, f"/api/listing/{lid}", me).get("market") == got
    out = node_render("pages-listings.js", "/listings/:id", {"listing": body, "profile": {"tier": "premium"}}, {"id": str(lid)})
    mk = class_texts(out["html"].get("#d-body", ""), "tn-mk")
    assert len(mk) == 1, f"want one .tn-mk block, got {mk}"
    pct = "%d" % round(abs(insight["vs_median_pct"]))
    assert re.search(r"\b%s\s*%%" % pct, mk[0]), (pct, mk[0])
    assert "truenest" in mk[0].lower(), f"source text missing in the .tn-mk block: {mk[0]}"


def test_class_texts_reads_nested_spans():
    """The .tn-mk reader survives nested spans and icons (G12 S6); it can also fail."""
    html = '<div class="tn-dh"><span class="tn-mk tn-mk--good"><svg><path d="x"/></svg><span>Thấp hơn <b>14%</b></span>' \
           '<span class="tn-mk__src">so với căn trên TrueNest</span></span><span class="x">after</span></div>'
    assert class_texts(html, "tn-mk") == ["Thấp hơn 14% so với căn trên TrueNest"]
    assert class_texts('<p class="tn-da">a</p>', "tn-mk") == []


def test_market_key_on_every_listing_detail_response(h):
    """G12 S4: every API response that returns listing_detail carries the same 'market' (the front re-renders
    from them): PUT /api/listing/<id> (update_listing) and DELETE .../photo/<entry> (delete_listing_photo)."""
    import api
    summary = need("geo.market", "listing_market_summary")
    me = h.broker(9423)
    lid = h.listing(me, "MKMUT", price=9_000_000.0, property_type="apartment")
    _comparables(h, 6)
    body, code = api.update_listing(me, lid, {"area_m2": 61})
    assert code == 200 and isinstance(body.get("listing"), dict), (code, body)
    assert "market" in body["listing"], "update_listing response: listing has no 'market' key"
    assert body["listing"]["market"] == summary(db.get_listing(lid)) and body["listing"]["market"] is not None
    detail, _ = api.get_listing(me, lid)
    entry = (detail.get("photos") or [None])[0]
    entry_id = entry.get("id") if isinstance(entry, dict) else entry
    assert entry_id, detail.get("photos")                                      # setup check
    body, code = api.delete_listing_photo(me, lid, entry_id)
    assert code == 200 and isinstance(body.get("listing"), dict), (code, body)
    assert "market" in body["listing"], "delete_listing_photo response: listing has no 'market' key"
    assert body["listing"]["market"] == summary(db.get_listing(lid))
