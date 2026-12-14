"""RENEWCARD 13/12: thẻ «Lệch gia hạn» trên trang Quản trị (renter báo ở tiếp, môi giới báo không gia hạn).

db.deal_renewal.open_mismatches -> GET /api/admin/renewal-mismatches (chỉ admin) -> thẻ trong /admin (v3) ->
dòng thời gian của cặp có 2 loại sự kiện mới."""
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_renewal, pair_events  # noqa: E402
import test_v3_admin as va  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ADMIN = 777
EP = "/api/admin/renewal-mismatches"


@pytest.fixture
def conn_db(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "r.db"))
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    return config.DB_PATH


def _put(path, deal_id, request_id, broker_id, mismatch_at, renewal_deal_id=None, broker_answer="not_renewing"):
    with closing(sqlite3.connect(path)) as conn:
        deal_renewal._migrate(conn)
        conn.execute(
            "INSERT INTO deal_renewals (deal_id, request_id, broker_id, renter_answer, renter_answered_at, broker_answer,"
            " broker_answered_at, renewal_deal_id, mismatch_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (deal_id, request_id, broker_id, "stay", mismatch_at - 10, broker_answer, mismatch_at, renewal_deal_id,
             mismatch_at))
        conn.commit()


def _seed(path):
    _put(path, "deal:a", "req-a", 11, 100.0)
    _put(path, "deal:b", "req-b", 12, 300.0)
    _put(path, "deal:c", "req-c", 13, 500.0, renewal_deal_id="deal:new")     # later renewed: not open
    with closing(sqlite3.connect(path)) as conn:                              # no mismatch (broker agreed)
        conn.execute("INSERT INTO deal_renewals (deal_id, request_id, broker_id, renter_answer, broker_answer)"
                     " VALUES ('deal:d','req-d',14,'stay','renewed')")
        conn.commit()


# ---- 1. db.open_mismatches ------------------------------------------------------------------------------------

def test_open_mismatches_filters_and_orders(conn_db):
    _seed(conn_db)
    got = deal_renewal.open_mismatches()
    assert [m["deal_id"] for m in got] == ["deal:b", "deal:a"]                # newest first, no renewed, no agreed
    first = got[0]
    assert (first["request_id"], first["broker_id"], first["renter_answer"], first["broker_answer"]) == \
        ("req-b", 12, "stay", "not_renewing")
    assert first["mismatch_at"] == 300.0 and first["renter_answered_at"] == 290.0 and first["broker_answered_at"] == 300.0
    assert deal_renewal.open_mismatches(limit=1)[0]["deal_id"] == "deal:b"


def test_open_mismatches_empty(conn_db):
    assert deal_renewal.open_mismatches() == []


# ---- 2. API -----------------------------------------------------------------------------------------------------

def test_api_admin_only(conn_db):
    from webapp import api_admin
    _seed(conn_db)
    body, st = api_admin.get_renewal_mismatches_api(555)
    assert st == 403 and body["error"] == "not_admin"
    body, st = api_admin.get_renewal_mismatches_api(ADMIN)
    assert st == 200 and [m["deal_id"] for m in body["items"]] == ["deal:b", "deal:a"]
    assert api_admin.get_renewal_mismatches_api(ADMIN, signed=False)[1] == 401


def test_route_and_client_registered():
    server = (ROOT / "webapp" / "server.py").read_text(encoding="utf-8")
    assert re.search(r'Route\("GET", "/api/admin/renewal-mismatches", lambda r: api_admin\.get_renewal_mismatches_api\(',
                     server)
    assert "adminRenewalMismatches" in (ROOT / "webapp/static/v2/api2.js").read_text(encoding="utf-8")


# ---- 3. thẻ trong Quản trị (v3) --------------------------------------------------------------------------------

ITEM = {"deal_id": "deal:a", "request_id": "req-a", "broker_id": 11, "renter_name": "Chị Lan", "broker_name": "Môi giới Hà",
        "home_label": "Toà Mới", "renter_answer": "stay", "broker_answer": "not_renewing", "renter_answered_at": 90,
        "broker_answered_at": 100, "mismatch_at": 1_700_000_000}


@va.needs_node
def test_card_hidden_when_empty(tmp_path):
    r = va.v3(tmp_path, "/admin", replies=va.with_reply(va.ADMIN_ALL, EP, {"items": []}))
    assert "Lệch gia hạn" not in r["html"] and "Cần xem" not in r["html"]
    assert EP in va.get_paths(r)


@va.needs_node
def test_card_shown_with_data_links_to_timeline(tmp_path):
    r = va.v3(tmp_path, "/admin", replies=va.with_reply(va.ADMIN_ALL, EP, {"items": [ITEM]}))
    assert "Lệch gia hạn" in r["html"] and "Chị Lan" in r["html"] and "Môi giới Hà" in r["html"]
    assert 'data-go="/admin/timeline/req-a/11"' in r["html"]


@va.needs_node
def test_card_network_error_is_quiet_not_blocking(tmp_path):
    r = va.v3(tmp_path, "/admin", replies=va.with_reply(va.ADMIN_ALL, EP, {"__network": True}))
    assert "Chưa tải được cảnh báo gia hạn" in r["html"] and "Quản trị" in r["html"]


@va.needs_node
def test_card_401_hides_card_not_page(tmp_path):
    r = va.v3(tmp_path, "/admin", replies=va.with_reply(va.ADMIN_ALL, EP, va.status(401)))
    assert "Lệch gia hạn" not in r["html"] and "Chưa tải được cảnh báo" not in r["html"]


# ---- 4. dòng thời gian + EN ------------------------------------------------------------------------------------

def test_timeline_js_has_two_new_kinds():
    src = (ROOT / "webapp/static/v3/pages-admin-timeline3.js").read_text(encoding="utf-8")
    kind = src[src.index("var KIND = {"):src.index("function tone(")]
    assert re.search(r"renewal_answered:\s*\['\w+',", kind) and re.search(r"renewal_mismatch:\s*\['\w+',", kind)
    assert "renewal_answered" in pair_events.KINDS and "renewal_mismatch" in pair_events.KINDS


@va.needs_node
def test_timeline_renders_new_kinds(tmp_path):
    items = [{"id": i, "kind": k, "label_vi": pair_events.SPEC[k][0], "actor": a, "actor_vi": av, "created_at": 1_700_000_000 + i,
              "detail": {}, "listing_label": "", "source": "live", "listing_id": None, "viewing_id": None}
             for i, (k, a, av) in enumerate([("renewal_answered", "renter", "Khách"), ("renewal_mismatch", "broker", "Môi giới")], 1)]
    rep = va.merged(va.ADMIN_ALL, {"/api/admin/timeline": {"items": items, "summary": {
        "broker_name": "Hà", "renter_name": "Lan", "signal": None, "act": False, "days": 0, "chosen": 0, "views": 0}}})
    r = va.run(tmp_path, va.v3_scripts() + [str(va.V3 / "pages-admin-timeline3.js")], "/admin/timeline/req-a/11", replies=rep)
    assert "Khách trả lời hỏi gia hạn" in r["html"] and "Lệch gia hạn: khách báo ở tiếp" in r["html"]
    assert "tl-ev--sig" in r["html"]


def test_english_sentences_complete():
    from webapp import broker_text
    js = (ROOT / "webapp/static/v3/i18n-en.js").read_text(encoding="utf-8")
    needed = ["Lệch gia hạn", "Khách báo ở tiếp, môi giới báo không gia hạn",
              "Chưa tải được cảnh báo gia hạn. Mở lại trang để thử lại.", "Còn {n} cặp lệch nữa.", "Cần xem",
              pair_events.SPEC["renewal_answered"][0], pair_events.SPEC["renewal_mismatch"][0]]
    for vi in needed:
        assert broker_text.EN.get(vi), vi
        assert vi in js, vi
