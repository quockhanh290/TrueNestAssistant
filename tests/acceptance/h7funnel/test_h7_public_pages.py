"""H7 over the real server: which GET /s/<token> and /m/<name>/<listing> are opens, and what a contact tap records
(spec 1.2, 2.1, 2.2, 4.1, 4.2). Old counter share_pages.view_count keeps its old behaviour (every served page)."""
import sqlite3
import time
from contextlib import closing

import pytest

from h7_harness import (  # noqa: F401
    DAY, P, Q, app, funnel, need, no_market, open_page, world,
)

BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1"
PREVIEW_BOTS = ("TelegramBot (like TwitterBot)", "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
                "WhatsApp/2.23.20.0", "Zalo-LinkPreview Bot/1.0")


@pytest.fixture(autouse=True)
def _fresh_limits(monkeypatch):
    from webapp import share
    with share._rate_lock:
        saved = {k: v.copy() for k, v in share._rate_hits.items()}
        share._rate_hits.clear()
    yield
    with share._rate_lock:
        share._rate_hits.clear()
        share._rate_hits.update(saved)


def _get(app, path, ua=BROWSER):
    status, _data, raw, _h = app.call("GET", path, headers={"User-Agent": ua})
    assert status == 200, f"GET {path} -> {status}: {raw[:300]}"
    return raw


def _funnel_now(world, broker=P):
    now = time.time()
    out = need("db.funnel", "broker_funnel")(broker, now - 2 * DAY, now + 2 * DAY, now=now, path=world.path)
    return out


def _link(world, lids, client_id=None):
    from db import share as share_db
    for lid in lids:
        if not world.rows("SELECT 1 FROM tg_listings WHERE id = ?", (lid,)):
            world.add(lid, P)
    return share_db.create_share_page(P, list(lids), client_id=client_id, path=world.path)


def _view_count(world, token):
    return world.rows("SELECT view_count FROM share_pages WHERE token = ?", (token,))[0]["view_count"]


def test_a_renter_browser_open_is_counted(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}")
    assert _funnel_now(app.world)["opens"] == 1


@pytest.mark.parametrize("ua", PREVIEW_BOTS)
def test_link_preview_fetch_is_not_an_open_but_old_counter_still_moves(app, ua):
    from db import kho_metrics
    assert kho_metrics.BOT_UA.search(ua), f"bộ lọc BOT_UA phải bắt {ua}"
    tok = _link(app.world, ["L1"])
    before = _view_count(app.world, tok)
    _get(app, f"/s/{tok}", ua=ua)
    assert _funnel_now(app.world)["opens"] == 0
    assert _view_count(app.world, tok) == before + 1, "bộ đếm cũ view_count giữ nguyên hành vi"


def test_owner_open_from_the_mini_app_is_not_an_open(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}?own=1")
    assert _funnel_now(app.world)["opens"] == 0
    _get(app, f"/s/{tok}")
    assert _funnel_now(app.world)["opens"] == 1


def test_reload_by_the_same_renter_is_one_open(app):
    tok = _link(app.world, ["L1"])
    for _ in range(3):
        _get(app, f"/s/{tok}")
    assert _funnel_now(app.world)["opens"] == 1


def test_render_share_page_takes_user_agent_and_own(app):
    from webapp import share
    tok = _link(app.world, ["L1"])
    html, status = share.render_share_page(tok, None, client_ip="198.51.100.9", user_agent=PREVIEW_BOTS[0])
    assert status == 200
    html, status = share.render_share_page(tok, None, client_ip="198.51.100.9", user_agent=BROWSER, own=True)
    assert status == 200
    assert _funnel_now(app.world)["opens"] == 0
    html, status = share.render_share_page(tok, None, client_ip="198.51.100.9", user_agent=BROWSER)
    assert status == 200
    assert _funnel_now(app.world)["opens"] == 1


def test_one_listing_link_opens_count_for_that_listing(app, monkeypatch):
    no_market(monkeypatch)
    tok = _link(app.world, ["L1"])
    for i in range(5):
        _get(app, f"/s/{tok}", ua=BROWSER + f" r{i}")
    rows = need("db.funnel", "hot_listings")(P, now=time.time(), path=app.world.path)
    assert rows, "5 khách khác nhau mở link 1 căn: căn đó phải thành «xem nhiều»"
    assert [r["listing_id"] for r in rows] == ["L1"]
    assert rows[0]["opens"] == 5


def test_multi_listing_link_opens_count_only_in_the_total(app, monkeypatch):
    no_market(monkeypatch)
    tok = _link(app.world, ["L1", "L2"])
    for i in range(5):
        _get(app, f"/s/{tok}", ua=BROWSER + f" r{i}")
    assert _funnel_now(app.world)["opens"] == 5
    assert need("db.funnel", "hot_listings")(P, now=time.time(), path=app.world.path) == []


def test_raw_user_agent_is_never_stored(app):
    tok = _link(app.world, ["L1"])
    _get(app, f"/s/{tok}", ua=BROWSER + " H7UniqueAgentMarker")
    assert _funnel_now(app.world)["opens"] == 1
    with closing(sqlite3.connect(app.world.path)) as conn:
        for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            for row in conn.execute(f'SELECT * FROM "{table}"'):
                assert not any("H7UniqueAgentMarker" in str(v) for v in row), f"bảng {table} lưu User-Agent thô: {row}"


# ---- /m/<name>/<listing>: source 'm', broker_page_views kept --------------------------------------------------------
def _page_views(world):
    return sum(r["views"] for r in world.rows("SELECT views FROM broker_page_views WHERE broker_id = ?", (P,)))


def test_stock_page_detail_open_is_counted_once_and_page_views_kept(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    _get(app, f"/m/{slug}/L1")
    assert _funnel_now(app.world)["opens"] == 1, "một lượt mở /m/ = 1 lượt trong phễu (không cộng đôi với broker_page_views)"
    assert _page_views(app.world) == 1


def test_stock_page_preview_bot_is_not_counted(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    _get(app, f"/m/{slug}/L1", ua=PREVIEW_BOTS[0])
    assert _funnel_now(app.world)["opens"] == 0
    assert _page_views(app.world) == 0


# ---- POST /s/<token>/contact {channel, listing_id?} ---------------------------------------------------------------
def _tap(app, tok, **body):
    status, data, raw, _h = app.call("POST", f"/s/{tok}/contact", body=body, headers={"User-Agent": BROWSER})
    assert status == 200, f"POST contact -> {status}: {raw[:300]}"
    return data


def _clicks(world, tok):
    return world.rows("SELECT channel, listing_id FROM share_contact_clicks WHERE token = ? ORDER BY id", (tok,))


def test_tap_on_a_multi_listing_link_records_the_open_listing(app):
    tok = _link(app.world, ["L1", "L2"])
    _tap(app, tok, channel="zalo", listing_id="L2")
    rows = _clicks(app.world, tok)
    assert rows
    assert rows == [{"channel": "zalo", "listing_id": "L2"}]


def test_tap_with_a_listing_not_on_the_link_is_kept_without_listing(app):
    tok = _link(app.world, ["L1", "L2"])
    app.world.add("LQ", Q)
    _tap(app, tok, channel="phone", listing_id="LQ")
    _tap(app, tok, channel="phone", listing_id="nope")
    rows = _clicks(app.world, tok)
    assert len(rows) == 2
    assert all(r["listing_id"] is None for r in rows), rows


def test_tap_on_a_one_listing_link_fills_the_listing(app):
    tok = _link(app.world, ["L1"])
    _tap(app, tok, channel="telegram")
    rows = _clicks(app.world, tok)
    assert rows
    assert rows == [{"channel": "telegram", "listing_id": "L1"}]
    assert _funnel_now(app.world)["contact_taps"] == 1


def test_share_page_script_sends_the_open_listing_with_a_tap(app):
    tok = _link(app.world, ["L1", "L2"])
    raw = _get(app, f"/s/{tok}")
    i = raw.find("/contact")
    assert i > 0, "trang /s/ phải còn gọi /contact"
    window = raw[max(0, i - 1500):i + 200]
    assert "listing_id" in window, "đoạn JS gửi /contact phải kèm listing_id của căn đang mở"
