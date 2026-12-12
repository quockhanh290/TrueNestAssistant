"""LISTINGREPORT L2 (11/12/2026): the data the public page /m/<name> writes for the report.
Spec docs/spec/listingreport-2026-12-11.md sections 3.2-3.8, 6.4, 9 (cases 9, 12, 13, 19 and the /m/ parts of 11) and 12 (Q1, Q3, Q4, Q8, Q11).

Worlds come from the BROKERKHO / H7 harness (a temp SQLite file per test, the real webapp.server in a thread); nothing here touches a
real database. A few tests use real Chromium (390 px) because the own-flag, the visitor code and the beacons live in m-data.js / m.js.
"""
import json
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _p in (_ACC / "h7funnel", _ACC / "brokerkho"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from h7_harness import DAY, MIN, NOW, P, Q, app, open_page, world  # noqa: E402,F401

BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1"
BROWSER2 = BROWSER.replace("17_0", "17_1")             # another visitor key (the key is made from the IP and the browser)
FB_APP = BROWSER + " [FBAN/FBIOS;FBAV/430.0]"
VID = "a1b2c3d4e5f60718293a4b5c6d7e8f90"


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


def _rows(world, sql, args=()):
    try:
        return world.rows(sql, args)
    except sqlite3.OperationalError as exc:
        assert "no such table" in str(exc), exc
        return []


def _page(app, homes=("L1", "L2", "L3"), uid=P):
    for lid in homes:
        app.world.add(lid, uid)
    return open_page(app, uid)


def _get(app, path, ua=BROWSER, referer=None):
    headers = {"User-Agent": ua} if ua else {}
    if referer:
        headers["Referer"] = referer
    return app.call("GET", path, headers=headers)


def _post(app, path, body, ua=BROWSER):
    return app.call("POST", path, body=body, headers={"User-Agent": ua} if ua else {})


def _opens(world, broker=P):
    return {r["src"]: r["opens"] for r in _rows(world, "SELECT src, opens FROM mpage_opens WHERE broker_id = ?", (broker,))}


def _events(world, broker=P):
    return {r["kind"]: r["n"] for r in _rows(world, "SELECT kind, n FROM mpage_events WHERE broker_id = ?", (broker,))}


def _funnel_total(world):
    rows = _rows(world, "SELECT COALESCE(SUM(opens),0) AS n FROM funnel_opens")
    return rows[0]["n"] if rows else 0


# ---- 3.3 the list page /m/<name> -----------------------------------------------------------------------------------------
def test_a_visit_of_the_list_page_is_one_open_and_the_same_visitor_is_not_counted_twice(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}")[0] == 200
    assert _get(app, f"/m/{slug}")[0] == 200
    assert _opens(app.world) == {"unknown": 1}
    assert _get(app, f"/m/{slug}", ua=BROWSER2)[0] == 200          # another browser = another visitor
    assert _opens(app.world) == {"unknown": 2}


def test_the_repeat_guard_is_30_minutes_for_the_list_page(world):
    from db import broker_page
    ok = lambda t: broker_page.record_page_open(P, "slugx", "unknown", visitor_key="v1", now=NOW + t * MIN, path=world.path)
    assert ok(0) is True
    assert ok(29) is False         # case 9 for /m/: 29 minutes later is the same open
    assert ok(29 + 31) is True     # 31 minutes after the last counted open: a new one


def test_a_preview_bot_or_no_user_agent_is_not_an_open_and_a_known_bot_is_a_pasted_link(app):
    slug = _page(app)
    for ua in ("facebookexternalhit/1.1", "TelegramBot (like TwitterBot)", "WhatsApp/2.23.20", ""):
        assert _get(app, f"/m/{slug}", ua=ua)[0] == 200
    assert _opens(app.world) == {}
    previews = {(r["kind"], r["token"], r["src"]): r["n"] for r in _rows(app.world, "SELECT kind, token, src, n FROM link_previews")}
    assert previews == {("m", f"m/{slug}", "facebook"): 1, ("m", f"m/{slug}", "telegram"): 1, ("m", f"m/{slug}", "whatsapp"): 1}


def test_the_broker_opening_his_own_page_is_not_an_open(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}?own=1")[0] == 200
    assert _opens(app.world) == {}


def test_a_closed_page_counts_nothing(app):
    _page(app)
    assert _get(app, "/m/khong-co-trang-nay")[0] == 404
    assert _opens(app.world) == {}


def test_the_dashboard_total_is_not_touched_by_list_page_opens(app):
    slug = _page(app)
    _get(app, f"/m/{slug}")
    assert _opens(app.world) == {"unknown": 1}
    assert _funnel_total(app.world) == 0              # funnel_opens keeps its meaning (3.3: not that table)


# ---- 3.2 where the visit came from ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("query, ua, referer, expect", [
    ("src=fb", BROWSER, None, "facebook"),                          # case 19
    ("src=zl", BROWSER, None, "zalo"),
    ("src=tg", BROWSER, None, "telegram"),
    ("src=wa", BROWSER, None, "whatsapp"),
    ("", FB_APP, None, "facebook"),                                 # the in-app browser of Facebook
    ("", BROWSER, "https://l.facebook.com/l.php?u=x", "facebook"),
    ("", BROWSER, "https://www.google.com/", "google"),
    ("", BROWSER, "https://truenest.test/s/abc", "direct"),         # Q3: came from a TrueNest page
    ("src=direct", BROWSER, None, "direct"),
    ("", BROWSER, None, "unknown"),                                 # no trace at all = «Không rõ»
    ("src=nonsense", BROWSER, None, "unknown"),
])
def test_the_source_of_a_list_page_open(app, query, ua, referer, expect):
    slug = _page(app)
    assert _get(app, f"/m/{slug}" + (f"?{query}" if query else ""), ua=ua, referer=referer)[0] == 200
    assert _opens(app.world) == {expect: 1}
    assert _rows(app.world, "SELECT src, opens FROM funnel_open_src WHERE token = ? AND listing_id = ''", (f"m/{slug}",)) == [
        {"src": expect, "opens": 1}]


def test_a_link_only_one_app_previewed_gives_that_app_to_a_visit_with_no_trace(app):
    slug = _page(app)
    _get(app, f"/m/{slug}", ua="facebookexternalhit/1.1")
    _get(app, f"/m/{slug}", ua=BROWSER)
    assert _opens(app.world) == {"facebook": 1}
    other = _page(app, homes=("Q1",), uid=Q)
    _get(app, f"/m/{other}", ua="facebookexternalhit/1.1")
    _get(app, f"/m/{other}", ua="WhatsApp/2.23.20")
    _get(app, f"/m/{other}", ua=BROWSER)
    assert _opens(app.world, Q) == {"unknown": 1}       # two apps previewed: stays unknown


# ---- 3.3 the detail /m/<name>/<home>: one rule with /s/ -------------------------------------------------------------------
def test_case_12_detail_with_no_user_agent_is_not_counted(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}/L1", ua="")[0] == 200
    assert _rows(app.world, "SELECT * FROM broker_page_views") == []
    assert _funnel_total(app.world) == 0


def test_detail_of_a_real_browser_is_one_view_and_keeps_its_source(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}/L1?src=fb")[0] == 200
    assert _rows(app.world, "SELECT views FROM broker_page_views WHERE listing_id = 'L1'") == [{"views": 1}]
    assert _funnel_total(app.world) == 1
    assert _rows(app.world, "SELECT src, opens FROM funnel_open_src WHERE token = ?", (f"m/{slug}/L1",)) == [{"src": "facebook", "opens": 1}]


def test_a_preview_bot_on_the_detail_is_a_pasted_link_not_a_view(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}/L1", ua="TelegramBot (like TwitterBot)")[0] == 200
    assert _funnel_total(app.world) == 0
    assert _rows(app.world, "SELECT kind, token, src, n FROM link_previews") == [
        {"kind": "m", "token": f"m/{slug}/L1", "src": "telegram", "n": 1}]


def test_case_13_the_own_flag_keeps_the_detail_out_of_the_count(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}/L1?own=1")[0] == 200
    assert _rows(app.world, "SELECT * FROM broker_page_views") == []
    assert _funnel_total(app.world) == 0


def test_the_detail_of_the_broker_himself_carries_no_contact_beacon_but_a_visitors_does(app):
    slug = _page(app)
    own = _get(app, f"/m/{slug}/L1?own=1")[2]
    visitor = _get(app, f"/m/{slug}/L1")[2]
    marked = lambda raw: re.search(r'<div class="rt-app"[^>]* data-own[ >]', raw) is not None
    assert marked(own) and not marked(visitor)
    assert 'data-src="unknown"' in visitor


# ---- 3.5 contact taps at the top of the page ------------------------------------------------------------------------------
def _clicks(world):
    return _rows(world, "SELECT token, broker_id, client_id, channel, listing_id, src FROM share_contact_clicks")


def test_a_tap_on_a_channel_of_the_top_sheet_is_one_row_of_the_shared_log(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/contact", {"channel": "zalo", "src": "facebook"})[0] == 200
    assert _clicks(app.world) == [{"token": f"m/{slug}", "broker_id": P, "client_id": None, "channel": "zalo", "listing_id": None,
                                   "src": "facebook"}]


def test_call_is_stored_as_phone_and_every_tap_counts(app):
    slug = _page(app)
    for _ in range(3):
        assert _post(app, f"/m/{slug}/contact", {"channel": "call"})[0] == 200
    assert [c["channel"] for c in _clicks(app.world)] == ["phone"] * 3       # Q11: no repeat guard on taps


def test_a_tap_with_an_unknown_channel_is_a_bad_request_and_writes_nothing(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/contact", {"channel": "fax"})[0] == 400
    assert _post(app, f"/m/{slug}/contact", {})[0] == 400
    assert _clicks(app.world) == []


def test_a_tap_of_a_bot_or_the_broker_himself_is_answered_ok_and_not_written(app):
    slug = _page(app)
    for ua in ("facebookexternalhit/1.1", ""):
        assert _post(app, f"/m/{slug}/contact", {"channel": "zalo"}, ua=ua)[:2] == (200, {"ok": True})
    assert _post(app, f"/m/{slug}/contact", {"channel": "zalo", "own": 1})[:2] == (200, {"ok": True})
    assert _clicks(app.world) == []


def test_a_tap_source_that_is_not_a_known_label_is_worked_out_again(app):
    slug = _page(app)
    _post(app, f"/m/{slug}/contact", {"channel": "zalo", "src": "<script>"}, ua=FB_APP)
    assert [c["src"] for c in _clicks(app.world)] == ["facebook"]


# ---- 3.6 five behaviour events ----------------------------------------------------------------------------------------------
def test_an_event_is_counted_once_per_visitor_and_kind_inside_30_minutes(app):
    slug = _page(app)
    for _ in range(3):
        assert _post(app, f"/m/{slug}/ev", {"kind": "map"})[:2] == (200, {"ok": True})
    _post(app, f"/m/{slug}/ev", {"kind": "filter"})
    _post(app, f"/m/{slug}/ev", {"kind": "map"}, ua=BROWSER2)
    assert _events(app.world) == {"map": 2, "filter": 1}


def test_the_event_repeat_guard_is_30_minutes_at_db_level(world):
    from db import broker_page
    ev = lambda t: broker_page.record_page_event(P, "save", visitor_key="v1", now=NOW + t * MIN, path=world.path)
    assert ev(0) is True and ev(29) is False and ev(60) is True
    assert _events(world) == {"save": 2}


def test_an_unknown_kind_is_a_bad_request_and_compare_cannot_be_sent(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/ev", {"kind": "bogus"})[0] == 400
    assert _post(app, f"/m/{slug}/ev", {"kind": "compare"})[0] == 400       # compare is counted by the server (3.6)
    assert _post(app, f"/m/{slug}/ev", "text")[0] == 400
    assert _events(app.world) == {}


def test_the_share_kind_is_accepted_as_data_only(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/ev", {"kind": "share"})[0] == 200
    assert _events(app.world) == {"share": 1}


def test_a_bot_or_the_broker_himself_sends_events_that_are_not_counted(app):
    slug = _page(app)
    _post(app, f"/m/{slug}/ev", {"kind": "map"}, ua="")
    _post(app, f"/m/{slug}/ev", {"kind": "map"}, ua="TelegramBot")
    _post(app, f"/m/{slug}/ev", {"kind": "map", "own": 1})
    assert _events(app.world) == {}


def test_opening_the_compare_page_is_a_compare_event_written_by_the_server(app):
    slug = _page(app)
    assert _get(app, f"/m/{slug}/so-sanh?ids=L1,L2")[0] == 200
    assert _get(app, f"/m/{slug}/so-sanh?ids=L1,L3")[0] == 200            # same visitor again: one
    assert _events(app.world) == {"compare": 1}
    _get(app, f"/m/{slug}/so-sanh?ids=L1,L2", ua=BROWSER2)
    assert _events(app.world) == {"compare": 2}


def test_compare_is_not_counted_for_a_bot_the_broker_or_a_page_that_does_not_open(app):
    slug = _page(app)
    _get(app, f"/m/{slug}/so-sanh?ids=L1,L2", ua="")
    _get(app, f"/m/{slug}/so-sanh?ids=L1,L2&own=1")
    assert _get(app, f"/m/{slug}/so-sanh?ids=L1")[0] == 404                 # fewer than two homes: the shared 404
    assert _events(app.world) == {}


# ---- 3.8 cards seen for a second ------------------------------------------------------------------------------------------
def _seen_rows(world):
    return {r["listing_id"]: r["n"] for r in _rows(world, "SELECT listing_id, n FROM mpage_impressions")}


def test_a_batch_of_seen_cards_adds_one_per_card_and_the_batch_is_deduped_per_visitor(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/seen", {"ids": ["L1", "L2", "L2"]})[:2] == (200, {"ok": True})
    assert _seen_rows(app.world) == {"L1": 1, "L2": 1}
    _post(app, f"/m/{slug}/seen", {"ids": ["L3"]})                          # same visitor, same page, 30 minutes: dropped
    assert _seen_rows(app.world) == {"L1": 1, "L2": 1}
    _post(app, f"/m/{slug}/seen", {"ids": ["L1"]}, ua=BROWSER2)
    assert _seen_rows(app.world) == {"L1": 2, "L2": 1}


def test_only_homes_on_the_page_count_as_seen_and_the_batch_is_cut_at_50(app):
    slug = _page(app, homes=("L1",))
    app.world.add("QX", Q)                                                  # another broker's home
    _post(app, f"/m/{slug}/seen", {"ids": ["QX", "NOPE", "L1"]})
    assert _seen_rows(app.world) == {"L1": 1}
    from db import broker_page
    ids = [f"X{i}" for i in range(80)]
    assert broker_page.record_impressions(P, ids, visitor_key="vv", now=NOW, path=app.world.path) is True
    assert len(_seen_rows(app.world)) == 1 + 50


def test_seen_needs_a_list_and_ignores_bots_and_the_broker_himself(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug}/seen", {"ids": "L1"})[0] == 400
    assert _post(app, f"/m/{slug}/seen", {})[0] == 400
    _post(app, f"/m/{slug}/seen", {"ids": ["L1"]}, ua="")
    _post(app, f"/m/{slug}/seen", {"ids": ["L1"], "own": 1})
    assert _seen_rows(app.world) == {}


# ---- Q1: the visitor code ---------------------------------------------------------------------------------------------------
def _visitors(world):
    return _rows(world, "SELECT day, broker_id, vkey FROM mpage_visitors")


def test_a_visit_ping_with_a_code_makes_one_hashed_row_per_day_and_page(app):
    slug = _page(app)
    for _ in range(3):
        assert _post(app, f"/m/{slug}/ev", {"kind": "visit", "vid": VID})[:2] == (200, {"ok": True})
    rows = _visitors(app.world)
    assert len(rows) == 1 and rows[0]["broker_id"] == P
    assert VID[:16] != rows[0]["vkey"] and VID not in rows[0]["vkey"] and len(rows[0]["vkey"]) == 16      # hashed, not cut
    _post(app, f"/m/{slug}/ev", {"kind": "visit", "vid": "b" * 32})
    assert len(_visitors(app.world)) == 2
    assert _events(app.world) == {}                                         # a visit ping is not one of the five events


def test_the_same_code_is_a_different_visitor_on_another_page_and_the_salt_is_kept(world):
    from db import broker_page
    assert broker_page.record_visitor(P, VID, now=NOW, path=world.path)
    assert broker_page.record_visitor(Q, VID, now=NOW, path=world.path)
    a, b = [r["vkey"] for r in sorted(_visitors(world), key=lambda r: r["broker_id"])]
    assert a != b
    assert broker_page.record_visitor(P, VID, now=NOW + DAY, path=world.path)
    assert [r["vkey"] for r in _visitors(world) if r["broker_id"] == P] == [a, a]     # the salt does not change with the day


def test_a_bad_code_is_not_stored(app):
    slug = _page(app)
    for bad in ("", "short", "x" * 41, "has space in it 123456", 12345, None, "ä" * 20):
        _post(app, f"/m/{slug}/ev", {"kind": "visit", "vid": bad})
    assert _visitors(app.world) == []


# ---- gates, answers, rate limit -------------------------------------------------------------------------------------------
@pytest.mark.parametrize("path, body", [("contact", {"channel": "zalo"}), ("ev", {"kind": "map"}), ("seen", {"ids": ["L1"]})])
def test_an_unknown_page_and_a_page_whose_premium_ended_answer_404_for_every_beacon(app, path, body):
    slug = _page(app)
    assert _post(app, f"/m/khong-co-trang/{path}", body)[0] == 404
    assert _post(app, f"/m/{slug}/{path}", body)[0] == 200
    app.world.end_premium(P)
    assert _post(app, f"/m/{slug}/{path}", body)[0] == 404


def test_a_page_closed_by_the_group_gate_answers_404_and_writes_nothing(app, monkeypatch):
    import broker_page as bpage
    slug = _page(app)
    monkeypatch.setattr(bpage, "_gate_closed", lambda broker_id: True)
    assert _post(app, f"/m/{slug}/ev", {"kind": "map"})[0] == 404
    assert _post(app, f"/m/{slug}/contact", {"channel": "zalo"})[0] == 404
    assert _events(app.world) == {} and _clicks(app.world) == []


def test_the_beacons_are_rate_limited_like_the_seen_beacon_of_s(app):
    slug = _page(app)
    statuses = [_post(app, f"/m/{slug}/ev", {"kind": "map"})[0] for _ in range(63)]
    assert statuses[:60] == [200] * 60 and statuses[60:] == [429] * 3
    assert _events(app.world) == {"map": 1}


def test_the_name_is_matched_without_case_for_the_beacons(app):
    slug = _page(app)
    assert _post(app, f"/m/{slug.upper()}/ev", {"kind": "map"})[0] == 200
    assert _events(app.world) == {"map": 1}


# ---- Q8: 400 days then gone --------------------------------------------------------------------------------------------------
def test_rows_of_the_new_m_tables_older_than_400_days_are_deleted_once_a_day_but_the_salt_stays(world):
    from db import funnel
    old_day, keep_day = "2025-11-01", "2026-12-01"
    with closing(sqlite3.connect(world.path)) as conn:
        funnel.migrate(conn)
        for day in (old_day, keep_day):
            conn.execute("INSERT INTO mpage_opens(day, broker_id, src, opens, last_at) VALUES (?,?,?,1,0)", (day, P, "zalo"))
            conn.execute("INSERT INTO mpage_events(day, broker_id, kind, n) VALUES (?,?,?,1)", (day, P, "map"))
            conn.execute("INSERT INTO mpage_impressions(day, broker_id, listing_id, n) VALUES (?,?,?,1)", (day, P, "L1"))
            conn.execute("INSERT INTO mpage_visitors(day, broker_id, vkey) VALUES (?,?,?)", (day, P, "k"))
        conn.execute("INSERT INTO mpage_vsalt(broker_id, salt) VALUES (?, 's')", (P,))
        conn.commit()
    funnel.visitor_key("1.2.3.4", "ua", now=NOW, path=world.path)
    for table in ("mpage_opens", "mpage_events", "mpage_impressions", "mpage_visitors"):
        assert [r["day"] for r in world.rows(f"SELECT day FROM {table}")] == [keep_day], table
    assert world.rows("SELECT salt FROM mpage_vsalt") == [{"salt": "s"}]


def test_the_new_tables_are_made_again_without_error(world):
    from db import funnel
    with closing(sqlite3.connect(world.path)) as conn:
        funnel.migrate(conn)
        funnel.migrate(conn)
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"mpage_opens", "mpage_events", "mpage_impressions", "mpage_visitors", "mpage_vsalt"} <= names


def test_an_event_kind_outside_the_five_is_refused_by_the_table_itself(world):
    from db import funnel
    with closing(sqlite3.connect(world.path)) as conn:
        funnel.migrate(conn)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO mpage_events(day, broker_id, kind, n) VALUES ('2026-12-01', 1, 'visit', 1)")


# ---- no personal data ----------------------------------------------------------------------------------------------------------
def test_nothing_that_identifies_a_visitor_is_written(app):
    slug = _page(app)
    _get(app, f"/m/{slug}?src=fb", ua=BROWSER + " SecretAgentMark", referer="https://example.org/secret-path")
    _post(app, f"/m/{slug}/ev", {"kind": "visit", "vid": VID}, ua=BROWSER + " SecretAgentMark")
    _post(app, f"/m/{slug}/seen", {"ids": ["L1"]}, ua=BROWSER + " SecretAgentMark")
    with closing(sqlite3.connect(app.world.path)) as conn:
        dump = "\n".join(str(r) for t in ("mpage_opens", "mpage_events", "mpage_impressions", "mpage_visitors", "mpage_vsalt",
                                          "funnel_open_src", "link_previews", "funnel_recent")
                         for r in conn.execute(f"SELECT * FROM {t}"))
    for secret in ("SecretAgentMark", "secret-path", VID, "127.0.0.1", "example.org"):
        assert secret not in dump


# ---- m-data.js / m.js in a real browser (case 13 and the events) ------------------------------------------------------------
@pytest.fixture(scope="module")
def chromium():
    pw = pytest.importorskip("playwright.sync_api")
    play = pw.sync_playwright().start()
    browser = play.chromium.launch(headless=True)
    yield browser
    browser.close()
    play.stop()


class _Tab:
    def __init__(self, chromium, app):
        self.base = f"http://127.0.0.1:{app.port}"
        self.posts = []
        self.ctx = chromium.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, locale="vi-VN",
                                        user_agent=BROWSER)
        self.page = self.ctx.new_page()
        self.page.set_default_timeout(5000)
        self.page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.base) else r.abort())
        self.page.on("request", lambda rq: self.posts.append((rq.url[len(self.base):], json.loads(rq.post_data or "{}")))
                     if rq.method == "POST" else None)

    def go(self, path):
        self.page.goto(self.base + path)
        self.page.wait_for_timeout(400)

    def beacons(self, tail):
        return [b for u, b in self.posts if u.endswith("/" + tail)]

    def close(self):
        self.ctx.close()


@pytest.fixture
def tab(chromium, app):
    made = []

    def make():
        t = _Tab(chromium, app)
        made.append(t)
        return t
    yield make
    for t in made:
        t.close()


def test_case_13_in_a_browser_the_own_flag_follows_the_visit_and_nothing_is_sent_or_counted(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}?own=1")
    t.page.click(f'a[href^="/m/{slug}/L1"]')
    t.page.wait_for_url(f"**/m/{slug}/L1?own=1")                      # the detail carries the flag too
    t.page.wait_for_timeout(300)
    t.page.click(f'.backbar a[href^="/m/{slug}"]')                    # and the way back
    t.page.wait_for_url(f"**/m/{slug}?own=1")
    assert t.posts == []
    assert _opens(app.world) == {} and _funnel_total(app.world) == 0 and _rows(app.world, "SELECT * FROM broker_page_views") == []
    assert _visitors(app.world) == []


def test_in_a_browser_a_visitor_makes_one_visit_ping_with_a_code_kept_on_the_device(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}")
    t.go(f"/m/{slug}/L1")
    pings = [b for b in t.beacons("ev") if b.get("kind") == "visit"]
    assert len(pings) == 1 and len(pings[0]["vid"]) == 32            # once per session and day, not per page
    code = t.page.evaluate("JSON.parse(localStorage.getItem('tn_m_vid')).v")
    assert code == pings[0]["vid"]
    assert len(_visitors(app.world)) == 1
    other = tab()                                                      # another device: another code
    other.go(f"/m/{slug}")
    assert len(_visitors(app.world)) == 2


def test_in_a_browser_the_code_is_replaced_after_30_days(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}")
    old = t.page.evaluate("JSON.parse(localStorage.getItem('tn_m_vid')).v")
    t.page.evaluate("localStorage.setItem('tn_m_vid', JSON.stringify({v: %s, t: Date.now() - 31 * 86400000})); "
                    "sessionStorage.clear();" % json.dumps(old))
    t.go(f"/m/{slug}")
    assert t.page.evaluate("JSON.parse(localStorage.getItem('tn_m_vid')).v") != old


def test_in_a_browser_the_contact_sheet_filter_and_map_send_one_beacon_each(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}")
    t.page.click("[data-contact-open]")
    t.page.evaluate("document.querySelector('.mf-sh__r[data-ch=\"call\"]').addEventListener('click', e => e.preventDefault());"
                    "document.querySelector('.mf-sh__r[data-ch=\"call\"]').click();")
    t.page.wait_for_timeout(300)
    assert t.beacons("contact") == [{"channel": "call", "src": "unknown"}]
    assert [c["channel"] for c in _clicks(app.world)] == ["phone"]
    t.go(f"/m/{slug}")
    t.page.fill("input[data-search]", "L")
    t.page.fill("input[data-search]", "Lx")
    t.page.click('[data-tab="map"]')
    t.page.click('[data-tab="list"]')
    t.page.click('[data-tab="map"]')
    t.page.wait_for_timeout(300)
    assert [b for b in t.beacons("ev") if b["kind"] in ("filter", "map")] == [{"kind": "filter"}, {"kind": "map"}]


def test_in_a_browser_a_save_on_the_detail_is_one_save_event_and_unsaving_is_none(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}/L1")
    # M-MAUD 11/12: «Lưu căn» is now the heart on the photo (m-save.js toggle); adding it is the save event
    t.page.click(".bk2-bm[data-bm]")
    t.page.click(".bk2-bm[data-bm]")
    t.page.wait_for_timeout(300)
    assert [b for b in t.beacons("ev") if b["kind"] == "save"] == [{"kind": "save"}]
    assert _events(app.world) == {"save": 1}


def _hide(t):
    t.page.evaluate("Object.defineProperty(document, 'visibilityState', {value: 'hidden', configurable: true});"
                    "document.dispatchEvent(new Event('visibilitychange'));")


def test_in_a_browser_cards_on_screen_for_a_second_are_sent_once_when_the_page_hides(tab, app):
    slug = _page(app)
    t = tab()
    t.go(f"/m/{slug}")
    t.page.wait_for_timeout(1500)
    assert t.beacons("seen") == []                                     # nothing is sent while the page is shown
    _hide(t)
    t.page.wait_for_timeout(400)
    sent = t.beacons("seen")
    assert len(sent) == 1 and sent[0]["ids"] and set(sent[0]["ids"]) <= {"L1", "L2", "L3"}      # what was in the first screen
    assert _seen_rows(app.world) == {lid: 1 for lid in sent[0]["ids"]}


def test_in_a_browser_cards_that_left_the_screen_before_a_second_are_not_sent(tab, app):
    slug = _page(app)
    t = tab()
    # the cards are on screen for 300 ms after the page is parsed, then leave (hidden from a timer in the page: the page's
    # load event comes after its images and the booking cards of M-MAUD, later than one second after the cards are shown)
    t.page.add_init_script("document.addEventListener('DOMContentLoaded', function () { setTimeout(function () {"
                           " document.querySelector('[data-list-panel]').hidden = true; }, 300); });")
    t.go(f"/m/{slug}")
    t.page.wait_for_timeout(1500)
    assert t.page.evaluate("document.querySelector('[data-list-panel]').hidden")      # nothing is on screen any more
    _hide(t)
    t.page.wait_for_timeout(300)
    assert t.beacons("seen") == []


def test_the_layer_rule_only_m_data_js_calls_fetch_beacon_or_storage_on_m():
    root = pathlib.Path(__file__).resolve().parents[1] / "webapp" / "static" / "m"
    for name in ("m.js", "m-save.js"):
        text = (root / name).read_text(encoding="utf-8")
        assert not re.search(r"\bfetch\(|sendBeacon|localStorage|sessionStorage|location\.", text), name
    assert re.findall(r"#[0-9a-fA-F]{3,6}\b", (root / "m-data.js").read_text(encoding="utf-8")) == []


def test_the_view_as_visitor_button_adds_the_own_flag():
    text = (pathlib.Path(__file__).resolve().parents[1] / "webapp" / "static" / "v3" / "pages-broker-page.js").read_text(encoding="utf-8")
    assert "'own=1'" in text and "act === 'view'" in text
