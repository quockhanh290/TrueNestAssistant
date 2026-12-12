"""DEMOHIDE 12/12: promote_fixup --hide-broker an can 'submitted' cua moi gioi demo khoi khach that.

Dung DB that (p2_seed.build_seeded_db) + them moi gioi/can, goi dung cac ham doc cua san pham:
db.public_stock.kho_copies, renter.renter_stock (_candidate_brokers, kho_cards), db.renter_scan._candidate_rows,
db.near_match (_decoded_listings, _near_items). Them 2 test chay script that promote_staging_db.sh.
"""
import importlib.util
import json
import pathlib
import shutil
import sqlite3
import sys
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "p2"))
import p2_seed as S                                    # noqa: E402
import test_p2_promote_script as PS                    # noqa: E402

DEMO, NORMAL, THIRD = 8214732977, 7001, 7003
FIXUP = S.ROOT / "deploy" / "vps" / "promote_fixup.py"


def _parsed():
    return {"price_vnd": 11_500_000, "bedrooms": 2, "district": "Hai Chau", "furnished": "full",
            "phone": "0900000000", "contact_phone": "0900000000"}


def _photos():
    return [{"id": "ph1", "web_url": "/media/dh.jpg", "telegram_file_id": None}]


def _add(conn, lid, broker, status):
    now = time.time()
    conn.execute("INSERT INTO tg_listings (id, broker_id, raw_text, parsed, photos, photo_urls, status, created_at,"
                 " updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                 (lid, broker, "can " + lid, json.dumps(_parsed()), json.dumps(_photos()),
                  json.dumps(["/media/dh.jpg"]), status, now, now))


@pytest.fixture(scope="module")
def template_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("demohide_tpl") / "broker_bot.db"
    S.build_seeded_db(path)
    conn = sqlite3.connect(str(path))
    for uid in (DEMO, THIRD):
        conn.execute("INSERT INTO brokers (user_id, name, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                     (uid, f"MG {uid}", "approved", S.T0, S.T0))
    for lid, broker, status in [("DH-d1", DEMO, "submitted"), ("DH-d2", DEMO, "submitted"),
                                ("DH-d3", DEMO, "draft"), ("DH-d4", DEMO, "rented"),
                                ("DH-n1", NORMAL, "submitted"), ("DH-n2", NORMAL, "draft"),
                                ("DH-t1", THIRD, "submitted")]:
        _add(conn, lid, broker, status)
    conn.commit()
    conn.close()
    return path


@pytest.fixture(scope="module")
def fixup_mod():
    spec = importlib.util.spec_from_file_location("demohide_promote_fixup", FIXUP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def db(template_db, tmp_path, monkeypatch):
    path = tmp_path / "copy.db"
    shutil.copyfile(template_db, path)
    from core import config
    monkeypatch.setattr(config, "DB_PATH", str(path))
    return str(path)


def _counts(path):
    conn = sqlite3.connect(path)
    try:
        return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in S.tables(conn)}
    finally:
        conn.close()


def _statuses(path):
    conn = sqlite3.connect(path)
    try:
        return dict(conn.execute("SELECT id, status FROM tg_listings WHERE id LIKE 'DH-%'").fetchall())
    finally:
        conn.close()


def _request(path):
    from db import clients, match
    conn = sqlite3.connect(path)
    conn.execute("INSERT OR IGNORE INTO brokers (user_id, name, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                 (7002, "MG 7002", "approved", S.T0, S.T0))
    conn.commit()
    conn.close()
    cid = clients.create_client(7002, name="K", requirements={"budget_max": 11_000_000, "bedrooms": 2}, path=path)
    return match.create_match_request(7002, cid, "can 2PN 11tr", path=path)


def _what_customers_see(path):
    """{duong: tap id/broker ma khach that thay} qua 4 duong doc that."""
    from db import near_match, public_stock, renter_scan
    from renter import renter_stock
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        kho = {listing["id"] for _b, listing in public_stock.kho_copies(conn, path)}
    finally:
        conn.close()
    brokers = set(renter_stock._candidate_brokers())
    cards, _index = renter_stock.kho_cards(path)
    card_ids = {listing["id"] for _entry, members in cards for _b, listing in members}
    mr = _request(path)
    _req, _crit, rows = renter_scan._candidate_rows(mr, path=path)
    scan = {row["id"] for row in rows}
    near = {item["listing"]["id"] for item in near_match._near_items(
        near_match._decoded_listings(path), {"budget_max": 11_000_000, "bedrooms": 2}, time.time())}
    return {"kho_copies": kho, "stock_brokers": brokers, "kho_cards": card_ids, "scan": scan, "near": near}


def _demo_ids(ids):
    return {i for i in ids if str(i).startswith("DH-d")}


def test_before_fixup_demo_listings_are_visible_on_all_customer_paths(db):
    seen = _what_customers_see(db)
    assert {"DH-d1", "DH-d2"} <= seen["kho_copies"]
    assert DEMO in seen["stock_brokers"]
    assert {"DH-d1", "DH-d2"} <= seen["scan"]
    assert {"DH-d1", "DH-d2"} <= seen["near"]
    assert {"DH-n1", "DH-t1"} <= seen["kho_copies"] and {"DH-n1", "DH-t1"} <= seen["scan"]


def test_hide_broker_removes_demo_listings_from_all_customer_paths(db, fixup_mod):
    report = fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    assert report["hidden_broker_listings"] == {DEMO: 2}
    seen = _what_customers_see(db)
    assert _demo_ids(seen["kho_copies"]) == set()
    assert DEMO not in seen["stock_brokers"]
    assert _demo_ids(seen["kho_cards"]) == set()
    assert _demo_ids(seen["scan"]) == set()
    assert _demo_ids(seen["near"]) == set()


def test_hide_broker_leaves_other_brokers_listings_visible(db, fixup_mod):
    fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    after = _what_customers_see(db)
    for path_name in ("kho_copies", "scan", "near"):
        assert {"DH-n1", "DH-t1"} <= after[path_name], path_name
    assert {NORMAL, THIRD} <= after["stock_brokers"]
    st = _statuses(db)
    assert st["DH-n1"] == "submitted" and st["DH-t1"] == "submitted" and st["DH-n2"] == "draft"


def test_hide_broker_turns_only_submitted_demo_listings_into_expired(db, fixup_mod):
    fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    st = _statuses(db)
    assert st["DH-d1"] == "expired" and st["DH-d2"] == "expired"
    assert st["DH-d3"] == "draft" and st["DH-d4"] == "rented"


def test_hide_broker_keeps_every_table_row_count_including_listing_changes(db, fixup_mod):
    before = _counts(db)
    assert before["listing_changes"] > 0
    fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    after = _counts(db)
    for table in before:
        if table in S.CLEARED:
            continue
        assert after[table] == before[table], table


def test_hide_broker_second_run_hides_nothing_more(db, fixup_mod):
    fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    counts = _counts(db)
    again = fixup_mod.fixup(db, now=S.NOW, hide_brokers=[DEMO])
    assert again["hidden_broker_listings"] == {DEMO: 0}
    assert _counts(db) == counts


def test_without_hide_broker_nothing_is_hidden(db, fixup_mod):
    report = fixup_mod.fixup(db, now=S.NOW)
    assert report["hidden_broker_listings"] == {}
    assert _statuses(db)["DH-d1"] == "submitted"


# ---- script that ----------------------------------------------------------------------------------------------

def _run_script(tmp_path, template_db, extra):
    var, tools = PS.make_sandbox(tmp_path, template_db)
    (var / "scratch").mkdir()
    into = var / "scratch" / "promote-test"
    r = PS.run(var, tools, ["--into", PS._fwd(into), *extra], active=PS.SERVICES)
    return r, into / "broker_bot.db", var


@pytest.mark.skipif(PS.BASH is None, reason="can bash")
def test_script_with_hide_broker_hides_demo_listings_in_copy_but_not_in_staging(tmp_path, template_db):
    r, out, var = _run_script(tmp_path, template_db, ["--hide-broker", str(DEMO)])
    assert r.returncode == 0, r.out
    st = _statuses(str(out))
    assert st["DH-d1"] == "expired" and st["DH-d2"] == "expired" and st["DH-d3"] == "draft"
    assert st["DH-n1"] == "submitted" and st["DH-t1"] == "submitted"
    assert _statuses(str(var / "staging" / "broker_bot.db"))["DH-d1"] == "submitted"


@pytest.mark.skipif(PS.BASH is None, reason="can bash")
def test_script_without_hide_broker_still_runs_with_empty_array_under_set_u(tmp_path, template_db):
    r, out, _var = _run_script(tmp_path, template_db, [])
    assert r.returncode == 0, r.out
    assert _statuses(str(out))["DH-d1"] == "submitted"
