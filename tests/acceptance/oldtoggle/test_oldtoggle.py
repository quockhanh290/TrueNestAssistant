"""OLDTOGGLE: the "Hiện cả căn cũ" switch on the two listing pickers.

* API: /api/send/listings?include_stale=0|1 returns different sets, exactly by
  matching.freshness()["stale"] (more than 60 days since the last confirmation).
* UI: real v2 scripts in node (uistates harness driver, patched to record the
  full URL and to take several clicks): switching on/off re-requests with
  include_stale=1/0, keeps the ticked listings, keeps the switch visible when
  the list is empty.
"""
import json
import os
import sqlite3
import subprocess
import time
from contextlib import closing
from pathlib import Path

import pytest

from core import config
import db
from parity_helpers import web_call
from acceptance.uistates import uis_harness as H

BROKER = 7402
DAY = 86400


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    path = os.path.join(str(tmp_path_factory.mktemp("oldtoggle_db")), "oldtoggle.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, f"user{BROKER}", f"User {BROKER}")
        db.set_tier(BROKER, "max")
        ids = {}
        for key, days in (("fresh", 2), ("edge_in", 59), ("old", 75), ("older", 200)):
            lid = db.create_listing(
                BROKER, status="submitted", photo_file_ids=["ph-" + key],
                raw_text="Cho thue " + key, missing_fields=[],
                parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                        "building_name": "OT" + key, "area_m2": 60.0, "furnishing": "full"})
            ts = time.time() - days * DAY
            with closing(sqlite3.connect(path)) as conn:
                conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?",
                             (ts, ts, ts, lid))
                conn.commit()
            ids[key] = lid
        cid = db.create_client(BROKER, name="Khách OT", status="new",
                               requirements_raw="2PN Sơn Trà",
                               requirements={"bedrooms": 2.0, "district": "Sơn Trà"})
        yield {"ids": ids, "cid": cid}
    finally:
        mp.undo()


def _get(qs):
    status, body = web_call("GET", "/api/send/listings" + qs, None, BROKER)
    assert status == 200, body
    return body


def test_api_include_stale_sets_differ_by_the_60_day_definition(world):
    ids = world["ids"]
    every = {x["id"] for x in _get("?include_stale=1")["items"]}
    fresh = {x["id"] for x in _get("?include_stale=0")["items"]}
    assert every == set(ids.values())
    assert fresh == {ids["fresh"], ids["edge_in"]}
    assert every - fresh == {ids["old"], ids["older"]}


def test_api_default_hides_old_listings(world):
    """OLDDEFAULT 10/11 replaces OLDTOGGLE "default unchanged": no parameter -> only fresh listings."""
    assert {x["id"] for x in _get("")["items"]} == {world["ids"]["fresh"], world["ids"]["edge_in"]}
    assert {x["id"] for x in _get("")["items"]} == {x["id"] for x in _get("?include_stale=0")["items"]}


def test_api_flags_old_items_and_counts_them_whatever_the_switch(world):
    for qs in ("?include_stale=1", "?include_stale=0"):
        assert _get(qs)["stale_count"] == 2, qs
    body = _get("?include_stale=1")
    flags = {x["id"]: x["stale"] for x in body["items"]}
    assert flags == {world["ids"]["fresh"]: False, world["ids"]["edge_in"]: False,
                     world["ids"]["old"]: True, world["ids"]["older"]: True}
    assert all(isinstance(x["age_days"], int) for x in body["items"])


def test_api_client_matches_and_suggestions_follow_the_shown_rows(world):
    ids = world["ids"]
    body = _get("?include_stale=0&client_id=" + str(world["cid"]))
    shown = {x["id"] for x in body["items"]}
    assert shown == {ids["fresh"], ids["edge_in"]}
    assert set(body["suggested_ids"]) <= shown
    assert body["matched_count"] == len([x for x in body["items"] if x["matched"]])


# ------------------------------------------------------------------ UI (node)
def _driver():
    d = H.DRIVER
    d = d.replace("const out = { calls: []", "const out = { urls: [], calls: []", 1)
    d = d.replace("  out.calls.push(k);", "  out.calls.push(k); out.urls.push(String(url));", 1)
    old = """    if (a.click) {
      click(a.click[0], a.click[1]);
      await tick(80);
      out.after = snap();
    }"""
    assert old in d
    new = """    out.steps = [];
    for (const c of (a.clicks || [])) {
      click(c[0], c[1]);
      await tick(80);
      out.steps.push(Object.assign(snap(), { lastButtons: out.buttons[out.buttons.length - 1] }));
    }"""
    d = d.replace(old, new)
    # The router's fallback action bar creates real BUTTON elements whose click handler runs
    # onClick whatever was tapped; the stub dispatches to every element, so skip buttons.
    old2 = "const hs = all[i]._h.click || [];"
    assert old2 in d
    old4 = "const node = { getAttribute: n => (n === attr ? value : null), hasAttribute: n => n === attr };"
    assert old4 in d
    d = d.replace(old4, old4[:-3] + ", querySelector: () => el('i') };")
    old3 = "closest: s => (s === '[' + attr + ']' ? node : null)"
    assert old3 in d
    d = d.replace(old3, "closest: s => (s === '[' + attr + ']' || (attr === 'data-id' && s === '.tn-cr') ? node : null)")
    return d.replace(old2, "const hs = all[i].tagName === 'BUTTON' ? [] : (all[i]._h.click || []);")


def _item(i, stale=False, matched=True):
    return {"id": "tg:%012d" % i, "title": "Căn %d" % i, "price_vnd": 9000000, "district": "Sơn Trà",
            "bedrooms": 2, "matched": matched, "score": 80, "match_score": 80, "photo": None,
            "stale": stale, "age_days": 75 if stale else 3, "sent_label_vi": None}


def _payload(items, stale_count, include_stale):
    return {"ok": True, "max_listings": 5, "total": len(items), "matched_count": len(items),
            "empty_state": None if items else "no_sendable",
            "empty_title": None if items else "Chưa có căn nào còn trống để gửi",
            "items": items, "suggested_ids": [], "include_stale": include_stale, "stale_count": stale_count,
            "client": {"id": "cli:1", "name": "Khách OT", "bedrooms": 2}}


def _run(tmp_path, clicks, listing_replies, path="/clients/cli:1/matches", extra=None):
    replies = {"GET /api/send/listings": [[200, json.dumps(r)] for r in listing_replies],
               "GET /api/profile": [200, json.dumps({"tier": "max"})],
               "GET /api/listing-codes": [200, "{}"], "GET /api/area-options": [200, "{}"]}
    spec = {"v2": str(H.V2), "scripts": H.SCRIPTS, "broker": H.BROKER, "path": path,
            "replies": dict(replies, **(extra or {})), "clicks": clicks}
    arg = Path(tmp_path) / "ot.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", _driver(), str(arg)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    res = json.loads(done.stdout.strip().splitlines()[-1])
    assert not res.get("error"), res.get("error")
    return res


FRESH, OLD = _item(1), _item(2, stale=True)
FULL = _payload([FRESH, OLD], 1, True)
ONLY_NEW = _payload([FRESH], 1, False)
HIDDEN_OLD = dict(ONLY_NEW, stale_ids=[OLD["id"]])   # the real server names the hidden old ids so the page can hide their rows


def test_client_picker_switch_requests_include_stale_0_then_1(tmp_path):
    """OLDDEFAULT 10/11: opens hidden (include_stale=0 or absent), then 1 (show), then 0 (hide)."""
    res = _run(tmp_path, [["data-stale", "1"], ["data-stale", "0"]], [ONLY_NEW, FULL, ONLY_NEW])
    urls = [u for u in res["urls"] if "/api/send/listings" in u]
    assert "include_stale=1" not in urls[0], urls
    assert "include_stale=1" in urls[1], urls
    assert "include_stale=1" not in urls[2], urls
    first = res["first"]["html"]
    assert 'role="switch"' in first and 'aria-checked="false"' in first and "Hiện cả căn cũ" in first
    assert "Cũ · 75 ngày" not in first
    shown = res["steps"][0]["html"]
    assert 'aria-checked="true"' in shown and "Cũ · 75 ngày" in shown and "tn-st--stale" in shown
    assert "Cũ · 75 ngày" not in res["steps"][1]["html"]


def test_client_picker_keeps_ticked_listings_across_the_switch(tmp_path):
    res = _run(tmp_path, [["data-stale", "1"], ["data-pick", FRESH["id"]], ["data-stale", "0"], ["data-stale", "1"]],
               [ONLY_NEW, FULL, ONLY_NEW, FULL])
    res["steps"] = res["steps"][1:]   # OLDDEFAULT 10/11: the first click turns the old listings on
    for i in range(3):
        assert "main" in res["steps"][i]["lastButtons"], (i, res["steps"][i]["lastButtons"])
    assert 'aria-pressed="true"' in res["steps"][2]["html"], (res["urls"], res["pushes"], [(x["current"], x["lastButtons"]) for x in res["steps"]])


def test_client_picker_empty_list_still_shows_the_switch(tmp_path):
    res = _run(tmp_path, [], [_payload([], 3, False)])
    html = res["first"]["html"]
    assert "Chưa có căn nào còn trống" in html
    assert "Hiện cả căn cũ" in html and "3 căn quá 60 ngày" in html


# ---- Quản lý căn, chế độ "Chọn để gửi"
def _row(it):
    return {"id": it["id"], "status": "open", "price_vnd": 9000000, "district": "Sơn Trà", "street": "",
            "bedrooms": 2, "bedroom_label": "2PN", "photos": [], "title": it["title"], "amenities": []}


def _listing_page(tmp_path, clicks, sends):
    rows = [_row(FRESH), _row(OLD)]
    extra = {"GET /api/listings": [200, json.dumps({"items": rows, "total": 2, "limit": 100, "offset": 0,
                                                    "filter_groups": [], "status_group_counts": {}})]}
    return _run(tmp_path, clicks, sends, path="/listings", extra=extra)


def test_listings_select_mode_switch_requests_include_stale_and_hides_old(tmp_path):
    """OLDDEFAULT 10/11: Chọn để gửi opens with old listings hidden; the switch shows them, then hides again."""
    res = _listing_page(tmp_path, [["data-select-start", ""], ["data-stale", "1"], ["data-stale", "0"]],
                        [HIDDEN_OLD, FULL, HIDDEN_OLD])
    urls = [u for u in res["urls"] if "/api/send/listings" in u]
    assert "include_stale=1" not in urls[0] and "include_stale=1" in urls[1] and "include_stale=1" not in urls[2], urls
    start, on, off = (res["steps"][i]["html"] for i in range(3))
    assert 'aria-checked="false"' in start and OLD["id"] not in start and FRESH["id"] in start
    assert 'role="switch"' in on and "Cũ · 75 ngày" in on and OLD["title"] in on
    assert 'aria-checked="false"' in off and OLD["id"] not in off and FRESH["id"] in off


def test_listings_select_mode_keeps_ticked_rows_across_the_switch(tmp_path):
    res = _listing_page(tmp_path, [["data-select-start", ""], ["data-stale", "1"], ["data-id", FRESH["id"]], ["data-id", OLD["id"]],
                                   ["data-stale", "0"], ["data-stale", "1"]], [ONLY_NEW, FULL, ONLY_NEW, FULL])
    off, back = (res["steps"][i]["html"] for i in (4, 5))
    assert "main" in res["steps"][3]["lastButtons"]   # two ticked
    assert "data-select-count>1</span>" in off      # old row hidden -> dropped, the new one is kept
    assert "data-select-count>1</span>" in back
