"""LISTINGREPORT L1 (11/12/2026): the data the /s/ page writes for the per-home report.
Spec docs/spec/listingreport-2026-12-11.md sections 3.1, 3.2, 3.7, 9 (cases 9, 10, 11, 14, 15, 16, 17, 18) and 12 (Q1, Q3, Q8, Q11).

Worlds come from the BROKERKHO / H7 harness (a temp SQLite file per test, the real webapp.server in a thread); nothing here
touches a real database. One browser test (real Chromium, 390 px) checks the beacon of show() and the own-open guard.
"""
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _p in (_ACC / "h7funnel", _ACC / "brokerkho"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from h7_harness import DAY, MIN, NOW, P, Q, app, open_page, world  # noqa: E402,F401

BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1"
FB_APP = BROWSER + " [FBAN/FBIOS;FBAV/430.0]"


@pytest.fixture(autouse=True)
def _fresh_limits():
    from webapp import share
    with share._rate_lock:
        saved = {k: v.copy() for k, v in share._rate_hits.items()}
        share._rate_hits.clear()
    yield
    with share._rate_lock:
        share._rate_hits.clear()
        share._rate_hits.update(saved)


def _link(world, lids, client_id=None, origin=None):
    from db import share as share_db
    for lid in lids:
        if not world.rows("SELECT 1 FROM tg_listings WHERE id = ?", (lid,)):
            world.add(lid, P)
    return share_db.create_share_page(P, list(lids), client_id=client_id, path=world.path, origin=origin)


def _get(app, path, ua=BROWSER, referer=None):
    headers = {"User-Agent": ua}
    if referer:
        headers["Referer"] = referer
    status, _data, raw, _h = app.call("GET", path, headers=headers)
    assert status == 200, f"GET {path} -> {status}: {raw[:300]}"
    return raw


def _seen(app, tok, ua=BROWSER, **body):
    status, data, raw, _h = app.call("POST", f"/s/{tok}/seen", body=body, headers={"User-Agent": ua})
    return status, data


def _rows_or_none(world, sql, args=()):
    """Rows, or [] when the table is not made yet (the counters create their tables on the first write)."""
    try:
        return world.rows(sql, args)
    except sqlite3.OperationalError as exc:
        assert "no such table" in str(exc), exc
        return []


def _home_rows(world, tok):
    return {r["listing_id"]: r["opens"] for r in _rows_or_none(
        world, "SELECT listing_id, opens FROM funnel_listing_opens WHERE token = ?", (tok,))}


def _src_rows(world, tok):
    return {(r["listing_id"], r["src"]): r["opens"] for r in _rows_or_none(
        world, "SELECT listing_id, src, opens FROM funnel_open_src WHERE token = ?", (tok,))}


def _dashboard_opens(world):
    from db import funnel
    now = time.time()
    return funnel.broker_funnel(P, now - 2 * DAY, now + 2 * DAY, now=now, path=world.path)["opens"]


# ---- 3.2: the road that made the link --------------------------------------------------------------------------------
def _make(world, road):
    """The token of ONE link made through the real function of that road (a fresh world per road: a no-client page is reused
    by the later roads, and a reused page keeps the origin it was made with)."""
    from broker_clients import feat_inline
    from db import broker_page, copylink, guest_reply, prepared_share, send_rules
    world.add("L1", P)
    p = world.path
    if road == "client":
        return send_rules.prepare_send(P, ["L1"], None, path=p)["token"]
    if road == "tg_send":
        return prepared_share.prepare_send(P, ["L1"], None, path=p)["token"]
    if road == "copy":
        return copylink.listing_link(P, "L1", path=p)["token"]
    if road == "inline":
        cards = feat_inline.build_cards(P, feat_inline._own_sendable(P))
        return cards[0]["id"][len(feat_inline.RESULT_PREFIX):]
    if road == "guest":
        row = {"id": "L1", "parsed": {"district": "Hải Châu", "price_vnd": 12_000_000}}
        return guest_reply.share_page_for(P, "chat-1", [row], path=p)
    if road == "m_stock":
        return broker_page.stock_share_token(P, "L1", path=p)
    return broker_page.create_ask_page(P, ["L1"], path=p)


@pytest.mark.parametrize("road", ["client", "tg_send", "inline", "copy", "guest", "m_stock", "m_ask"])
def test_every_road_that_makes_a_link_writes_its_origin(world, road):
    tok = _make(world, road)
    rows = world.rows("SELECT origin FROM share_pages WHERE token = ?", (tok,))
    assert rows == [{"origin": road}]      # spec 3.2 «Ghi»: send_rules→client, prepared_share→tg_send, feat_inline→inline, ...


def test_an_unknown_origin_is_stored_as_null_and_old_rows_have_none(world):
    from db import share as share_db
    world.add("L1", P)
    tok = share_db.create_share_page(P, ["L1"], path=world.path, origin="whatever")
    assert world.rows("SELECT origin FROM share_pages WHERE token = ?", (tok,)) == [{"origin": None}]
    tok2 = share_db.create_share_page(P, ["L1"], path=world.path)
    assert world.rows("SELECT origin FROM share_pages WHERE token = ?", (tok2,)) == [{"origin": None}]


def test_telegram_prepare_of_an_existing_page_marks_it_tg_send(world):
    from db import prepared_share, send_rules
    world.add("L1", P)
    first = send_rules.prepare_send(P, ["L1"], None, path=world.path)["token"]
    assert world.rows("SELECT origin FROM share_pages WHERE token=?", (first,)) == [{"origin": "client"}]
    again = prepared_share.prepare_send(P, ["L1"], None, existing_token=first, path=world.path)["token"]
    assert again != first        # a page already sent is not turned into a prepared one: a new page is made
    assert world.rows("SELECT origin FROM share_pages WHERE token=?", (again,)) == [{"origin": "tg_send"}]


def test_share_pages_origin_migration_is_idempotent(world):
    import db
    db.init_db(world.path)
    db.init_db(world.path)
    cols = [r["name"] for r in world.rows("PRAGMA table_info(share_pages)")]
    assert cols.count("origin") == 1


# ---- 3.2: classify_visit (case 17) and the preview apps (case 10) ---------------------------------------------------
@pytest.mark.parametrize("ua,referer,query,origin,want", [
    (FB_APP, None, None, None, "facebook"),                                    # UA FBAN
    (BROWSER, "https://l.facebook.com/l.php?u=x", None, None, "facebook"),     # Referer l.facebook.com
    (BROWSER, None, None, "inline", "telegram"),                               # origin inline
    (BROWSER, None, None, "tg_send", "telegram"),
    (BROWSER, None, None, "copy", "unknown"),                                  # copy points nowhere
    (BROWSER, None, None, "guest", "unknown"),
    (BROWSER, None, None, "client", "unknown"),
    (BROWSER, None, None, "m_stock", "m"),
    (BROWSER, None, {"src": "fb"}, None, "facebook"),                          # ?src= on a /m/ link
    (BROWSER, None, {"src": "direct"}, None, "direct"),
    (BROWSER, "https://truenest.test/s/abc", None, None, "direct"),            # Q3: from a TrueNest page
    (BROWSER, None, None, None, "unknown"),                                    # Q3: no trace = unknown, not direct
    (BROWSER + " Zalo", None, None, None, "zalo"),
    (BROWSER, "https://www.google.com.vn/", None, None, "google"),
    (BROWSER, None, {"utm_source": "zalo"}, None, "zalo"),
    (FB_APP, None, None, "inline", "telegram"),                                # the code put on the link wins over the UA
])
def test_classify_visit(monkeypatch, ua, referer, query, origin, want):
    from core import config
    from db import kho_metrics
    monkeypatch.setattr(config, "WEBAPP_URL", "https://truenest.test", raising=False)
    assert kho_metrics.classify_visit(ua, referer, query, origin) == want


def test_classify_source_of_the_kho_page_is_unchanged():
    from db import kho_metrics
    assert kho_metrics.classify_source("https://l.facebook.com/x", {}) == "facebook"
    assert kho_metrics.classify_source(None, {}) == "direct"


@pytest.mark.parametrize("ua,want", [
    ("facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)", "facebook"),
    ("TelegramBot (like TwitterBot)", "telegram"),
    ("WhatsApp/2.23.20.0", "whatsapp"),
    ("Zalo-LinkPreview Bot/1.0", "zalo"),
    ("Googlebot/2.1", None),
    ("", None),
    (BROWSER, None),
])
def test_preview_app(ua, want):
    from db import kho_metrics
    assert kho_metrics.preview_app(ua) == want


# ---- case 10 / 18: preview bots become «lượt dán», and give an unmarked open its app -------------------------------------
@pytest.mark.parametrize("ua,app_name", [
    ("facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)", "facebook"),
    ("TelegramBot (like TwitterBot)", "telegram"),
    ("WhatsApp/2.23.20.0", "whatsapp"),
])
def test_a_preview_bot_is_a_paste_not_an_open(app, ua, app_name):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}", ua=ua)
    assert _dashboard_opens(app.world) == 0
    rows = app.world.rows("SELECT kind, src, n FROM link_previews WHERE token = ?", (tok,))
    assert rows == [{"kind": "s", "src": app_name, "n": 1}]


def test_an_empty_user_agent_is_neither_an_open_nor_a_paste(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}", ua="")
    assert _dashboard_opens(app.world) == 0
    assert _rows_or_none(app.world, "SELECT * FROM link_previews") == []


def test_an_unmarked_open_of_a_link_previewed_by_one_app_is_that_apps(app):
    tok = _link(app.world, ["L1"])            # origin NULL: no hint from the link
    _get(app, f"/s/{tok}", ua="WhatsApp/2.23.20.0")
    _get(app, f"/s/{tok}")                     # a plain browser, no referrer
    assert _src_rows(app.world, tok) == {("L1", "whatsapp"): 1}


def test_a_link_previewed_by_two_apps_keeps_unknown(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}", ua="WhatsApp/2.23.20.0")
    _get(app, f"/s/{tok}", ua="TelegramBot (like TwitterBot)")
    _get(app, f"/s/{tok}")
    assert _src_rows(app.world, tok) == {("L1", "unknown"): 1}


def test_the_open_source_is_written_with_the_open(app):
    tok = _link(app.world, ["L1"], origin="inline")
    _get(app, f"/s/{tok}")
    assert _src_rows(app.world, tok) == {("L1", "telegram"): 1}
    tok2 = _link(app.world, ["L1"])
    _get(app, f"/s/{tok2}", ua=FB_APP)
    assert _src_rows(app.world, tok2) == {("L1", "facebook"): 1}


# ---- cases 14, 15: one beacon per home of a several-home link ------------------------------------------------------------
def test_opening_one_home_of_a_three_home_link_counts_that_home_only(app):
    tok = _link(app.world, ["L1", "L2", "L3"])
    _get(app, f"/s/{tok}")
    assert _seen(app, tok, listing_id="L2") == (200, {"ok": True})
    assert _home_rows(app.world, tok) == {"L2": 1}
    assert _dashboard_opens(app.world) == 1       # Dashboard «Khách xem căn» is still the one open of the link (spec 2.5)
    assert _src_rows(app.world, tok)[("L2", "unknown")] == 1


def test_a_home_that_is_not_on_the_link_is_dropped_with_200(app):
    tok = _link(app.world, ["L1", "L2"])
    app.world.add("LQ", Q)
    for lid in ("LQ", "nope", ""):
        assert _seen(app, tok, listing_id=lid) == (200, {"ok": True})
    assert _home_rows(app.world, tok) == {}


def test_an_unknown_link_gets_404_and_bad_bodies_are_not_500(app):
    assert _seen(app, "does-not-exist", listing_id="L1")[0] == 404
    tok = _link(app.world, ["L1", "L2"])
    status, _ = _seen(app, tok, listing_id=["L2"])
    assert status == 200
    assert _home_rows(app.world, tok) == {}


def test_a_link_with_one_home_does_not_count_the_beacon(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}")
    _seen(app, tok, listing_id="L1")
    assert _home_rows(app.world, tok) == {}
    assert _dashboard_opens(app.world) == 1


def test_a_preview_bot_beacon_is_dropped(app):
    tok = _link(app.world, ["L1", "L2"])
    _seen(app, tok, ua="WhatsApp/2.23.20.0", listing_id="L2")
    _seen(app, tok, ua="", listing_id="L2")
    assert _home_rows(app.world, tok) == {}


def test_the_same_visitor_opening_the_same_home_twice_in_a_row_is_one(app):
    tok = _link(app.world, ["L1", "L2"])
    _seen(app, tok, listing_id="L2")
    _seen(app, tok, listing_id="L2")
    _seen(app, tok, listing_id="L1")
    assert _home_rows(app.world, tok) == {"L2": 1, "L1": 1}


def test_the_beacon_does_not_use_the_three_per_ten_minutes_tap_limit(app):
    tok = _link(app.world, ["L1", "L2", "L3", "L4", "L5"])
    for lid in ("L1", "L2", "L3", "L4", "L5"):
        assert _seen(app, tok, listing_id=lid)[0] == 200
    assert sorted(_home_rows(app.world, tok)) == ["L1", "L2", "L3", "L4", "L5"]


def test_a_client_link_counts_an_earlier_home_but_not_its_own_single_home(app):
    """A client link keeps the homes sent earlier (share.earlier_listing_ids): opening one of those is a home open; the link's
    own single home was already counted when the page was served."""
    w = app.world
    w.exec("INSERT INTO clients (id, broker_id, name, phone, created_at, updated_at) VALUES ('C1', ?, 'Lan', '0900000000', ?, ?)",
           (P, NOW, NOW))
    first = _link(w, ["L1"], client_id="C1")
    second = _link(w, ["L2"], client_id="C1")
    _get(app, f"/s/{second}")
    _seen(app, second, listing_id="L2")
    assert _home_rows(w, second) == {}
    _seen(app, second, listing_id="L1")
    assert _home_rows(w, second) == {"L1": 1}
    assert first != second


# ---- case 9 at the db level: the 30-minute window per home ----------------------------------------------------------------
def test_the_same_visitor_and_home_is_one_open_inside_30_minutes(world):
    from db import funnel
    t0 = NOW
    rec = lambda at: funnel.record_listing_open("tokX", P, "L2", visitor_key="v1", src="zalo", now=at, path=world.path)
    assert rec(t0) is True
    assert rec(t0 + 29 * MIN) is False
    assert rec(t0 + 31 * MIN) is True                   # the window runs from the counted open, not from the repeat at 29 min
    assert world.rows("SELECT opens FROM funnel_listing_opens WHERE token='tokX'") == [{"opens": 2}]


def test_the_window_is_31_minutes_after_the_counted_open(world):
    from db import funnel
    assert funnel.record_listing_open("tokY", P, "L2", visitor_key="v1", now=NOW, path=world.path) is True
    assert funnel.record_listing_open("tokY", P, "L2", visitor_key="v1", now=NOW + 31 * MIN, path=world.path) is True
    assert funnel.record_listing_open("tokY", P, "L3", visitor_key="v1", now=NOW + 31 * MIN, path=world.path) is True
    assert funnel.record_listing_open("tokY", P, "L2", visitor_key="v2", now=NOW + 32 * MIN, path=world.path) is True


def test_home_open_lands_on_the_vietnam_day(world):
    from db import funnel
    funnel.record_listing_open("tokZ", P, "L2", visitor_key="a", now=NOW - 12 * 3600 - 30 * MIN, path=world.path)
    funnel.record_listing_open("tokZ", P, "L2", visitor_key="b", now=NOW, path=world.path)
    days = [r["day"] for r in world.rows("SELECT day FROM funnel_listing_opens WHERE token='tokZ' ORDER BY day")]
    assert days == ["2026-12-06", "2026-12-07"]       # 23:30 VN on the 6th, 12:00 VN on the 7th


def test_the_listing_open_table_is_not_the_dashboard_table(world):
    from db import funnel
    funnel.record_listing_open("tokW", P, "L2", visitor_key="a", now=NOW, path=world.path)
    assert world.rows("SELECT COUNT(*) AS n FROM funnel_opens") == [{"n": 0}]


# ---- Q8: 400 days then gone --------------------------------------------------------------------------------------------
def test_rows_of_the_new_tables_older_than_400_days_are_deleted_once_a_day(world):
    from db import funnel
    old_day, keep_day = "2025-11-01", "2026-12-01"          # 2026-12-07 minus 400 days = 2025-11-02
    with closing(sqlite3.connect(world.path)) as conn:
        funnel.migrate(conn)
        for day in (old_day, keep_day):
            conn.execute("INSERT INTO funnel_listing_opens(day, token, broker_id, listing_id, opens, last_at) VALUES (?,?,?,?,1,0)",
                         (day, "t", P, "L1"))
            conn.execute("INSERT INTO funnel_open_src(day, token, listing_id, src, opens) VALUES (?,?,?,?,1)", (day, "t", "L1", "zalo"))
            conn.execute("INSERT INTO link_previews(day, kind, token, src, n) VALUES (?,?,?,?,1)", (day, "s", "t", "zalo"))
        conn.commit()
    funnel.visitor_key("1.2.3.4", "ua", now=NOW, path=world.path)      # the first call of the day makes the salt, and prunes
    for table in ("funnel_listing_opens", "funnel_open_src", "link_previews"):
        assert [r["day"] for r in world.rows(f"SELECT day FROM {table}")] == [keep_day], table


def test_the_old_tables_are_not_pruned(world):
    from db import funnel
    with closing(sqlite3.connect(world.path)) as conn:
        funnel.migrate(conn)
        conn.execute("INSERT INTO funnel_opens(day, token, broker_id, listing_id, source, opens, last_at) VALUES ('2024-01-01','t',?,'L1','s',3,0)", (P,))
        conn.commit()
    funnel.visitor_key("1.2.3.4", "ua", now=NOW, path=world.path)
    assert world.rows("SELECT opens FROM funnel_opens") == [{"opens": 3}]


# ---- case 16 + 3.2: contact taps -------------------------------------------------------------------------------------
def _tap(app, tok, ua=BROWSER, **body):
    status, data, raw, _h = app.call("POST", f"/s/{tok}/contact", body=body, headers={"User-Agent": ua})
    assert status == 200, f"POST contact -> {status}: {raw[:300]}"


def test_a_tap_while_home_2_is_open_is_home_2s_and_keeps_its_source(app):
    tok = _link(app.world, ["L1", "L2", "L3"], origin="inline")
    _tap(app, tok, channel="zalo", listing_id="L2")
    rows = app.world.rows("SELECT channel, listing_id, src FROM share_contact_clicks WHERE token = ?", (tok,))
    assert rows == [{"channel": "zalo", "listing_id": "L2", "src": "telegram"}]


def test_the_tap_takes_the_source_the_page_was_served_with(app):
    tok = _link(app.world, ["L1", "L2"])
    _tap(app, tok, channel="phone", listing_id="L1", src="facebook")
    _tap(app, tok, channel="phone", listing_id="L1", src="not-a-label")
    srcs = [r["src"] for r in app.world.rows("SELECT src FROM share_contact_clicks WHERE token=? ORDER BY id", (tok,))]
    assert srcs == ["facebook", "unknown"]


def test_old_click_rows_have_no_source_and_still_read(world):
    from db import broker_contacts
    broker_contacts.log_click("tokOld", P, "zalo", path=world.path)
    broker_contacts.log_click("tokOld", P, "zalo", path=world.path, src="bogus")
    assert [r["src"] for r in world.rows("SELECT src FROM share_contact_clicks ORDER BY id")] == [None, None]
    assert broker_contacts.click_counts(P, path=world.path) == {"zalo": 2}


def test_every_tap_counts_even_from_a_link_with_no_client(app):
    """Q11: every tap is counted (only the broker's own tap is left out, by the page not sending it)."""
    tok = _link(app.world, ["L1"], origin="copy")
    _tap(app, tok, channel="zalo")
    assert app.world.rows("SELECT client_id, listing_id FROM share_contact_clicks WHERE token=?", (tok,)) == [
        {"client_id": None, "listing_id": "L1"}]


# ---- case 11: the broker's own open ------------------------------------------------------------------------------------
def test_an_own_open_is_not_counted_and_the_page_says_so(app):
    tok = _link(app.world, ["L1", "L2"])
    html = _get(app, f"/s/{tok}?own=1")
    assert "data-own" in html.split('class="rt-app"', 1)[1].split(">", 1)[0]
    assert _dashboard_opens(app.world) == 0
    assert _rows_or_none(app.world, "SELECT * FROM funnel_open_src") == []
    html = _get(app, f"/s/{tok}")
    assert "data-own" not in html.split('class="rt-app"', 1)[1].split(">", 1)[0]
    assert _dashboard_opens(app.world) == 1


def test_an_own_preview_bot_is_not_a_paste_either(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}?own=1", ua="WhatsApp/2.23.20.0")
    assert _rows_or_none(app.world, "SELECT * FROM link_previews") == []


# ---- case 11 and 14 in a real browser -------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def chromium():
    pw = pytest.importorskip("playwright.sync_api")
    play = pw.sync_playwright().start()
    browser = play.chromium.launch(headless=True)
    yield browser
    browser.close()
    play.stop()


def _browser_requests(chromium, app, tok, query="", hash_="", click_contact=False):
    """(method, path, body) of every POST the page of tok makes while it opens, optionally with one contact tap."""
    base = f"http://127.0.0.1:{app.port}"
    seen = []
    ctx = chromium.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, locale="vi-VN",
                               user_agent=BROWSER)
    try:
        page = ctx.new_page()
        page.set_default_timeout(5000)
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page.on("request", lambda rq: seen.append((rq.method, rq.url[len(base):], rq.post_data)) if rq.method == "POST" else None)
        page.goto(f"{base}/s/{tok}{query}{hash_}")
        page.wait_for_timeout(500)
        if click_contact:
            page.evaluate("""() => { var a=document.createElement('a'); a.setAttribute('data-contact','zalo'); a.href='#';
                a.textContent='z'; var v=document.querySelector('.view:not([hidden])'); v.appendChild(a); a.click(); }""")
            page.wait_for_timeout(500)
    finally:
        ctx.close()
    return seen


def test_browser_sends_one_beacon_for_the_home_screen_and_none_for_the_list(chromium, app):
    import json
    tok = _link(app.world, ["L1", "L2", "L3"])
    posts = _browser_requests(chromium, app, tok, hash_="#can-2")
    seen = [(u, json.loads(b)) for m, u, b in posts if u.endswith("/seen")]
    assert [u for u, _ in seen] == [f"/s/{tok}/seen"]
    assert seen[0][1]["listing_id"] == "L2"
    assert _home_rows(app.world, tok) == {"L2": 1}
    assert [u for m, u, b in _browser_requests(chromium, app, tok) if u.endswith("/seen")] == []     # the list screen: nothing


def test_browser_sends_no_beacon_when_the_broker_opens_his_own_link(chromium, app):
    tok = _link(app.world, ["L1", "L2", "L3"])
    own = _browser_requests(chromium, app, tok, query="?own=1", hash_="#can-3", click_contact=True)
    assert [u for m, u, b in own if u.endswith("/seen") or u.endswith("/contact")] == []
    assert _home_rows(app.world, tok) == {}


def test_browser_sends_the_contact_tap_of_a_visitor(chromium, app):
    tok = _link(app.world, ["L1", "L2", "L3"])
    tap = _browser_requests(chromium, app, tok, hash_="#can-1", click_contact=True)
    assert [u for m, u, b in tap if u.endswith("/contact")] == [f"/s/{tok}/contact"]
