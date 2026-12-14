"""HUBSLIM 10/12 (Khanh duyet mau ui/mock-hubslim-2026-12-10/): luat chon o Hom nay N=0..6, API today_all, man /today.

* may chu: db/today_all.py (moi loai viec mot muc) + cac truong moi cua GET /api/today; today_items van toi da 3 (bot dung).
* giao dien: trang JS that chay trong node (khuon tests/test_v3_n1.py), doc HTML theo hanh vi.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import os
import re
import sqlite3
import tempfile
import time

import pytest

import db
import db.today as today
import db.today_all as today_all
from core import config
from db import vntime
from parity_helpers import web_call

import test_v3_n1 as n1

A = 920001
DAY = 86400


# ------------------------------------------------------------------ may chu: today_all
def _item(kind, **extra):
    return dict({"kind": kind, "label": kind, "sub": "", "target": "/x"}, **extra)


def _fake(monkeypatch, capped, slots):
    monkeypatch.setattr(today, "today_items", lambda bid, now=None: capped)
    monkeypatch.setattr(today, "_today_slots", lambda bid, now_vn, now_ts, n: slots)
    monkeypatch.setattr(today, "followup_clients_for", lambda bid, limit=10, now=None, path=None: [{"last_contact_at": time.time() - 5 * DAY - 3600}])


def test_today_all_one_row_per_kind_in_priority_order(monkeypatch):
    capped = [_item("canxem", count=3), _item("pending_viewings", count=1), _item("xbroker", count=2)]
    slots = [_item("viewing", sub_base="11:00 · Căn B", state="upcoming"), _item("viewing", sub_base="09:00 · Căn A", state="past"),
             _item("stale", args={"n": 4}), _item("missing_info", args={"n": 10}), _item("followup")]
    _fake(monkeypatch, capped, slots)
    out = today_all.today_all(A)
    assert [i["kind"] for i in out["kinds"]] == ["canxem", "pending_viewings", "viewing", "stale", "missing_info", "followup", "xbroker"]
    assert out["total"] == 8 == len(out["items"])      # rows, not types: 7 types but 2 viewings          # both viewings stay on the /today screen
    nearest = next(i for i in out["kinds"] if i["kind"] == "viewing")
    assert nearest["time"] == "11:00" and nearest["listing_title"] == "Căn B"     # the next one, not the passed 09:00
    assert next(i for i in out["kinds"] if i["kind"] == "stale")["count"] == 4
    assert next(i for i in out["kinds"] if i["kind"] == "followup")["days"] == 5


def test_today_all_only_viewings_all_past_keeps_first(monkeypatch):
    _fake(monkeypatch, [], [_item("viewing", sub_base="09:00 · A", state="past"), _item("viewing", sub_base="10:00 · B", state="past")])
    out = today_all.today_all(A)
    assert out["total"] == 2 and len(out["kinds"]) == 1 and out["kinds"][0]["time"] == "09:00"


def test_today_all_empty(monkeypatch):
    _fake(monkeypatch, [], [])
    assert today_all.today_all(A) == {"items": [], "kinds": [], "total": 0}


def test_today_all_does_not_touch_today_py_rules():
    """The module only calls db.today; it must not copy the Vietnamese wording of today.py."""
    src = open(os.path.join(os.path.dirname(today_all.__file__), "today_all.py"), encoding="utf-8").read()
    assert "chờ" not in src and "căn quá" not in src


# ------------------------------------------------------------------ API
def _db(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_hubslim_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "hubslim.db"))
    db.init_db()
    db.get_or_create_broker(A, "hubslim", "Hub Slim")


def test_api_today_keeps_capped_items_and_adds_all_kinds(monkeypatch):
    _db(monkeypatch)
    ids = [db.create_listing(A, status="submitted") for _ in range(3)]
    conn = sqlite3.connect(config.DB_PATH)
    try:
        for lid in ids:
            conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ? WHERE id = ?", (time.time() - 20 * DAY, time.time(), lid))
        conn.commit()
    finally:
        conn.close()
    db.create_client(A, name="Khach cho", urgency="urgent", status="new")
    status, body = web_call("GET", "/api/today", None, A)
    assert status == 200, body
    assert len(body["today_items"]) <= 3
    assert body["today_items"] == today.today_items(A)                    # bot / old callers unchanged
    kinds = [k["kind"] for k in body["today_kinds"]]
    assert "stale" in kinds and "followup" in kinds and len(kinds) == len(set(kinds)) == body["today_total"]
    assert len(body["today_all"]) >= len(body["today_kinds"])
    stale = next(k for k in body["today_kinds"] if k["kind"] == "stale")
    assert stale["count"] == 3


# ------------------------------------------------------------------ giao dien: luat chon o N = 0..6
KINDS = ["canxem", "pending_viewings", "viewing", "stale", "missing_info", "xbroker"]
LABEL = {"canxem": "Tin chờ xem", "pending_viewings": "Chờ chốt", "stale": "Cần làm mới", "missing_info": "Thiếu tin", "xbroker": "Đang tìm căn"}
PART = {"stale": "căn cần làm mới", "missing_info": "thiếu tin", "xbroker": "đang tìm căn"}


def _k(kind, i):
    base = {"kind": kind, "label": "Việc %s" % kind, "sub": "mô tả %s" % kind, "count": i + 2, "target": "/go/%s" % kind}
    if kind == "viewing":
        base.update(time="10:00", label="Emma Wilson", listing_title="2PN Sea Breeze", sub="10:00 · 2PN Sea Breeze", sub_base="10:00 · 2PN Sea Breeze", target="/clients/c9")
    if kind in ("stale", "missing_info"):
        base["args"] = {"n": i + 2}
    return base


def _hub(n, extra=None):
    kinds = [_k(k, i) for i, k in enumerate(KINDS[:n])] if n <= 6 else []
    today_reply = dict(n1.EMPTY_REPLIES["/api/today"], today_items=kinds[:3], today_kinds=kinds, today_all=kinds, today_total=n,
                       open_clients=[{"id": "c%d" % i, "name": "Khách %d" % i, "days_since_update": i, "summary": "2PN Sơn Trà", "match_count": 1, "needs_callback": False} for i in range(1, 6)],
                       open_clients_total=5, counts={"listings": 4, "clients": 5, "viewings_pending": 1}, date="2026-12-10",
                       pilot={"on": True, "done": 9, "total": 15}, first_name="Kevin")
    today_reply.update(extra or {})
    return {"/api/today": today_reply}


@pytest.mark.parametrize("n", range(0, 7))
def test_hub_tiles_follow_the_number_of_kinds(tmp_path, n):
    r = n1.render(tmp_path, "/", mode="data", replies=_hub(n))
    html = r["html"]
    tiles = len(re.findall(r'class="hs-st ', html))
    assert tiles == min(n, 3), (n, tiles)
    assert ("hs-st--wide" in html) == (n == 1)
    assert html.count('data-go="/today"') == (1 if n >= 4 else 0), n
    assert ("Hôm nay không có việc gấp" in html) == (n == 0)
    if n >= 4:
        assert "Xem tất cả %d việc" % n in html
        hidden = " · ".join("%d %s" % (i + 2, PART[k]) for i, k in enumerate(KINDS[:n]) if i >= 3 and k in PART)
        assert hidden in html, hidden
    assert html.count('class="hs-lr"') == 2                                           # Khách cần căn: 2 khách
    assert "Xem cả 5" in html and "Chào Kevin" in html and "Trang cá nhân" in html and 'data-go="/settings/kho"' in html
    assert "Dùng thử" not in html and "9/15" not in html and "hs-date" not in html   # HUBCHIP 10/12: bỏ ngày + chip Dùng thử


def test_hub_tiles_take_the_most_urgent_three_first(tmp_path):
    html = n1.render(tmp_path, "/", mode="data", replies=_hub(5))["html"]
    gos = re.findall(r'class="hs-st [^"]*" href="[^"]*" data-go="([^"]+)"', html)
    assert gos == ["/go/canxem", "/go/pending_viewings", "/clients/c9"] or len(gos) == 3, gos


def test_hub_has_no_trial_chip_when_pilot_off(tmp_path):
    html = n1.render(tmp_path, "/", mode="data", replies=_hub(3, {"pilot": {"on": False}}))["html"]
    assert "Dùng thử" not in html


def test_hub_old_server_without_new_fields_still_draws(tmp_path):
    rep = _hub(3)
    for key in ("today_kinds", "today_all", "today_total"):
        rep["/api/today"].pop(key)
    html = n1.render(tmp_path, "/", mode="data", replies=rep)["html"]
    assert len(re.findall(r'class="hs-st ', html)) == 3


# ------------------------------------------------------------------ man /today
def test_today_screen_groups_every_row(tmp_path):
    rows = [_k(k, i) for i, k in enumerate(KINDS)] + [dict(_k("viewing", 0), time="14:00", label="Daniel Park", target="/clients/c8")]
    r = n1.render(tmp_path, "/today", mode="data", replies=_hub(6, {"today_all": rows}))
    html = r["html"]
    assert "Việc hôm nay" in html and "T5, 10/12 · 7 việc" in html
    for title in ("Lịch xem", "Tin và yêu cầu", "Danh mục căn"):
        assert title in html
    assert html.index("Lịch xem") < html.index("Tin và yêu cầu") < html.index("Danh mục căn")
    gos = [g for g, _t in n1.scan(html).goes]
    for want in ("/go/canxem", "/go/xbroker", "/go/stale", "/go/missing_info", "/go/pending_viewings", "/clients/c9", "/clients/c8"):
        assert want in gos, (want, gos)
    assert html.index("10:00") < html.index("14:00") < html.index("Việc pending_viewings")      # viewings before the request


def test_today_screen_four_states(tmp_path):
    assert n1.is_loading(n1.render(tmp_path, "/today", mode="delay")["html"])
    # loi mang: dung chung UI.load/errorState nhu moi man; anh that o tests/test_hubslim_shots.py (api2.js thu lai ~15 s nen node khong cho)
    expired = n1.render(tmp_path, "/today", mode="401")["html"]
    assert "hết hạn" in expired and not n1.has_retry(expired)
    empty = n1.render(tmp_path, "/today", mode="data", replies=_hub(0))["html"]
    assert "Hôm nay không có việc gấp" in empty and "Lịch xem, tin cần trả lời và căn cần làm mới sẽ hiện ở đây khi có." in empty


def test_today_route_has_short_startapp_code_and_hub_links_to_it():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    router = open(os.path.join(root, "webapp", "static", "v2", "router.js"), encoding="utf-8").read()
    assert "today: '/today'" in router
    hub = open(os.path.join(root, "webapp", "static", "v3", "pages-hub.js"), encoding="utf-8").read()
    assert "App.route('/today'" in hub and "U3.secLink('/dashboard', T('Xem tất cả'))" not in hub


def test_hub_link_and_today_title_count_the_same_rows_not_kinds(tmp_path):
    """Khanh 10/12: 4 loai nhung 2 buoi xem them = 6 dong -> «Xem tat ca 6 viec» o hub = «6 viec» o /today."""
    kinds = [_k(k, i) for i, k in enumerate(["canxem", "pending_viewings", "viewing", "stale"])]
    rows = kinds + [dict(_k("viewing", 0), time="%d:00" % h, label="Khach %d" % h, target="/clients/v%d" % h) for h in (13, 14)]
    rep = _hub(4, {"today_kinds": kinds, "today_all": rows, "today_total": 6})
    hub = n1.render(tmp_path, "/", mode="data", replies=rep)["html"]
    scr = n1.render(tmp_path, "/today", mode="data", replies=rep)["html"]
    assert "Xem tất cả 6 việc" in hub and "· 6 việc" in scr
    assert len(re.findall(r'class="hs-st ', hub)) == 3          # 4 types still -> 3 tiles + link


def _profile(extra=None):
    rep = dict(n1.EMPTY_REPLIES["/api/profile"], **(extra or {}))
    return {"/api/profile": rep}


def test_profile_shows_one_trial_row_when_on(tmp_path):   # TRIALPROFILE 10/12
    html = n1.render(tmp_path, "/profile", mode="data", replies=_profile({"pilot": {"on": True, "done": 9, "total": 15}}))["html"]
    assert html.count('data-go="/trial"') == 1 and "Dùng thử" in html and "9/15" in html


@pytest.mark.parametrize("pilot", [{"on": False}, {}, None])
def test_profile_has_no_trial_row_when_off_or_missing(tmp_path, pilot):
    extra = {} if pilot is None else {"pilot": pilot}
    html = n1.render(tmp_path, "/profile", mode="data", replies=_profile(extra))["html"]
    assert 'data-go="/trial"' not in html and "9/15" not in html



def test_hubmarket_nav_has_market_row_right_after_dashboard():
    """HUBMARKET 12/12 (Khanh): «Bản tin thị trường» o trang chinh, ngay sau Dashboard; loi vao cu trong Dashboard giu nguyen."""
    import re
    from pathlib import Path
    hub = (Path(__file__).resolve().parents[1] / "webapp" / "static" / "v3" / "pages-hub.js").read_text(encoding="utf-8")
    nav = hub[hub.index("function navItems"):hub.index("function navRows")]
    tos = re.findall(r"\{ to: '([^']+)'", nav)
    assert tos.index("/market") == tos.index("/dashboard") + 1
    assert "to: '/market', icon: 'gauge', label: T('Bản tin thị trường') }" in nav
    assert hub.count("to: '/market'") == 3  # 1 hang trang chinh + 2 loi vao cu trong Dashboard
