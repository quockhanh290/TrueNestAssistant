"""OLDDEFAULT acceptance (Opus round 0, 10/11/2026). Rule R21: Codex must not edit this file.

Owner decision 10/11/2026: an old listing (matching.freshness()["stale"]: more than
matching.STALE_AFTER_DAYS = 60 days since the last confirmation) is HIDDEN BY DEFAULT in every place
that picks or suggests listings: Căn phù hợp với khách (pages-more.js), Chọn để gửi in Quản lý căn
(pages-listings.js), the bot send picker (feat_sendclient.py), bot "Gợi ý tin" (feat_clients.py) and
GET /api/client/{id}/matches. The switch "Hiện cả căn cũ (N)" shows them.

Measured on main 35c8855 (rule R8):
  - webapp/server.py:429 /api/send/listings include_stale = (param != "0") -> default shows old;
  - feat_sendclient.py:246,283 the bot send picker starts with include_stale True ("Ẩn căn cũ (N)");
  - pages-more.js:192 and pages-listings.js:113 start with includeStale = true; pages-listings.js:304
    shows the switch only when an old item was SEEN (staleIds), never from stale_count;
  - feat_clients.py:1757,1826,2192 and server.py:481 (/matches) already hide old by default; the bot
    button reads "🕰 Hiện cả căn cũ" without the count.
Spec: .coord/olddefault/spec.md (not committed). Meaning, not sentences (G10).
Bot = web: every state of the switch is compared between bot and API.
"""
import asyncio
import json
import os
import re
import sqlite3
import subprocess
import time
from contextlib import closing
from pathlib import Path

import pytest

import bot
from core import config
import db
from db import send_rules
from parity_helpers import bot_call, web_call
from acceptance.uistates import uis_harness as H

XF = "OLDDEFAULT pre-code"
BROKER = 7421          # fresh + old listings
BROKER2 = 7422         # only old listings
DAY = 86400
SHOW = "Hiện cả căn cũ"


def _listing(path, broker, key, days, status="submitted"):
    lid = db.create_listing(
        broker, status=status, photo_file_ids=["ph-" + key],
        raw_text="Cho thue " + key, missing_fields=[],
        parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                "building_name": "OD" + key, "area_m2": 60.0, "furnishing": "full"})
    ts = time.time() - days * DAY
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?",
                     (ts, ts, ts, lid))
        conn.commit()
    return lid


def _client(broker, name):
    return db.create_client(broker, name=name, status="new", requirements_raw="2PN Sơn Trà",
                            requirements={"bedrooms": 2.0, "district": "Sơn Trà"})


@pytest.fixture()
def world(tmp_path):
    mp = pytest.MonkeyPatch()
    path = str(tmp_path / "olddefault.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    try:
        db.init_db()
        for b in (BROKER, BROKER2):
            db.get_or_create_broker(b, f"user{b}", f"User {b}")
            db.set_tier(b, "max")
        ids = {k: _listing(path, BROKER, k, d) for k, d in
               (("fresh", 2), ("edge_in", 59), ("old", 75), ("older", 200))}
        # old but not sendable: never counted in N, never shown
        ids["old_rented"] = _listing(path, BROKER, "old_rented", 90, status="rented")
        ids2 = {k: _listing(path, BROKER2, k, d) for k, d in (("old", 75), ("older", 200))}
        yield {"ids": ids, "cid": _client(BROKER, "Khách OD"),
               "ids2": ids2, "cid2": _client(BROKER2, "Khách Cũ")}
    finally:
        mp.undo()


def fresh_set(w):
    return {w["ids"]["fresh"], w["ids"]["edge_in"]}


def every_set(w):
    return fresh_set(w) | {w["ids"]["old"], w["ids"]["older"]}


# ---------------------------------------------------------------- web API
def _send(broker, qs):
    status, body = web_call("GET", "/api/send/listings" + qs, None, broker)
    assert status == 200, body
    return body


def _ids(body):
    return {x["id"] for x in body["items"]}


@pytest.mark.parametrize("qs", ["?client_id={cid}", ""], ids=["client-picker", "select-to-send"])
def test_api_send_listings_default_hides_old(world, qs):
    body = _send(BROKER, qs.format(cid=world["cid"]))
    assert _ids(body) == fresh_set(world), body["items"]
    assert body.get("stale_count") == 2 and body.get("include_stale") is False, body


def test_api_send_listings_explicit_switch_and_count(world):
    """Control (green on main): =1 all sendable, =0 fresh only, N = old SENDABLE listings (rented excluded)."""
    q = f"?client_id={world['cid']}"
    on, off = _send(BROKER, q + "&include_stale=1"), _send(BROKER, q + "&include_stale=0")
    assert _ids(on) == every_set(world) and _ids(off) == fresh_set(world)
    assert on["stale_count"] == off["stale_count"] == 2


def test_api_client_matches_default_hides_old(world):
    """Control (green on main): /api/client/{id}/matches already hides old by default."""
    path = f"/api/client/{world['cid']}/matches"
    status, default = web_call("GET", path, None, BROKER)
    assert status == 200, default
    assert {x["id"] for x in default["items"]} == fresh_set(world)
    assert default["hidden_stale_count"] == 2
    status, on = web_call("GET", path + "?include_stale=1", None, BROKER)
    assert {x["id"] for x in on["items"]} == every_set(world)


@pytest.mark.parametrize("qs", ["?client_id={cid2}", ""], ids=["client-picker", "select-to-send"])
def test_api_all_old_gives_empty_state_that_points_to_switch(world, qs):
    body = _send(BROKER2, qs.format(cid2=world["cid2"]))
    assert body["items"] == [] and body.get("stale_count") == 2, body
    assert body.get("empty_state") == "all_stale", body
    assert "Chưa có căn nào còn trống" not in (body.get("empty_title") or ""), body


# ---------------------------------------------------------------- bot send picker
class Session:
    """One bot conversation: shared user_data across callbacks."""
    def __init__(self, broker):
        self.broker = broker
        self.data = {}

    def press(self, cb):
        async def routed(update, ctx):
            ctx.user_data = self.data
            await bot.on_callback(update, ctx)
        return asyncio.run(bot_call(routed, self.broker, callback=cb))


def _buttons(out):
    kb = out[-1]["markup"]
    return [b for row in (kb.inline_keyboard if kb else []) for b in row]


def _toggle_ids(buttons):
    return [b.callback_data.split(":", 2)[2] for b in buttons
            if (b.callback_data or "").startswith("send2client:toggle:")]


def _all_pages(sess, cid, buttons):
    seen = []
    while True:
        seen += _toggle_ids(buttons)
        nxt = [b for b in buttons if (b.callback_data or "").startswith("send2client:page:")
               and "Xem thêm" in b.text]
        if not nxt:
            return set(seen)
        buttons = _buttons(sess.press(nxt[0].callback_data))


def _labelled(buttons, word):
    found = [b for b in buttons if word in (b.text or "")]
    assert len(found) == 1, [b.text for b in buttons]
    return found[0]


def test_bot_send_picker_default_hides_old_and_offers_show_with_count(world):
    sess, cid = Session(BROKER), world["cid"]
    b = _buttons(sess.press(f"send2client:start:{cid}"))
    assert _all_pages(sess, cid, b) == fresh_set(world)
    assert re.search(r"\(2\)", _labelled(b, SHOW).text)


def test_bot_send_picker_switch_equals_web_both_ways_and_keeps_ticks(world):
    sess, cid = Session(BROKER), world["cid"]
    q = f"?client_id={cid}"
    b = _buttons(sess.press(f"send2client:start:{cid}"))
    sess.press(f"send2client:toggle:{world['ids']['fresh']}")
    b = _buttons(sess.press(_labelled(b, SHOW).callback_data))                 # show old
    assert _all_pages(sess, cid, b) == _ids(_send(BROKER, q + "&include_stale=1")) == every_set(world)
    assert world["ids"]["fresh"] in sess.data["send2client"]["selected"]
    b = _buttons(sess.press(f"send2client:page:{cid}:0"))
    b = _buttons(sess.press(_labelled(b, "Ẩn căn cũ").callback_data))          # hide again
    assert _all_pages(sess, cid, b) == _ids(_send(BROKER, q + "&include_stale=0")) == fresh_set(world)
    assert world["ids"]["fresh"] in sess.data["send2client"]["selected"]


def test_bot_default_equals_web_default(world):
    """Control (green on main, e2egap F3 rule): whatever the default is, bot default == web default."""
    sess, cid = Session(BROKER), world["cid"]
    b = _buttons(sess.press(f"send2client:start:{cid}"))
    assert _all_pages(sess, cid, b) == _ids(_send(BROKER, f"?client_id={cid}"))


def test_bot_send_picker_all_old_offers_switch_instead_of_dead_end(world):
    sess, cid2 = Session(BROKER2), world["cid2"]
    out = sess.press(f"send2client:start:{cid2}")
    assert "chưa có tin nào đang trống" not in (out[-1].get("text") or "")
    b = _buttons(out)
    switch = _labelled(b, SHOW)
    assert re.search(r"\(2\)", switch.text)
    b = _buttons(sess.press(switch.callback_data))
    assert _all_pages(sess, cid2, b) == set(world["ids2"].values())


# ---------------------------------------------------------------- bot "Gợi ý tin" (client:match)
def _match_ids(out, cid):
    prefix = f"client:send:{cid}:"
    cbs = [b.callback_data for m in out if m.get("markup") is not None
           for row in m["markup"].inline_keyboard for b in row if b.callback_data]
    return {cb[len(prefix):] for cb in cbs if cb.startswith(prefix)}


def _match_buttons(out):
    return [b for m in out if m.get("markup") is not None
            for row in m["markup"].inline_keyboard for b in row]


def _match_all_pages(sess, cid, out):
    """UXFLOW A4 ff6f7f92: Gợi ý tin shows 3 homes a page plus "➡️ Thêm N tin"
    (client:match:<cid>[:old]:p:<n>). Follow it to the last page, like _all_pages does for the send picker."""
    seen, pages = set(_match_ids(out, cid)), 0
    while True:
        nxt = [b for b in _match_buttons(out) if (b.callback_data or "").startswith(f"client:match:{cid}")
               and ":p:" in b.callback_data and "Thêm" in (b.text or "")]
        if not nxt:
            return seen
        pages += 1
        assert pages < 20, "Thêm tin never ends"
        out = sess.press(nxt[0].callback_data)
        seen |= _match_ids(out, cid)


def test_bot_suggestions_hide_old_and_equal_web_both_ways(world):
    """Control (green on main): Gợi ý tin = /matches in both switch states (every page of the bot list)."""
    sess, cid = Session(BROKER), world["cid"]
    out = sess.press(f"client:match:{cid}")
    status, web0 = web_call("GET", f"/api/client/{cid}/matches", None, BROKER)
    show = [b for b in _match_buttons(out) if SHOW in (b.text or "")]
    assert len(show) == 1
    assert _match_all_pages(sess, cid, out) == {x["id"] for x in web0["items"]} == fresh_set(world)
    out = sess.press(show[0].callback_data)
    status, web1 = web_call("GET", f"/api/client/{cid}/matches?include_stale=1", None, BROKER)
    assert _match_all_pages(sess, cid, out) == {x["id"] for x in web1["items"]} == every_set(world)


def test_bot_suggestions_switch_label_carries_count(world):
    out = Session(BROKER).press(f"client:match:{world['cid']}")
    show = [b for b in _match_buttons(out) if SHOW in (b.text or "")]
    assert len(show) == 1 and re.search(r"\(2\)", show[0].text), [b.text for b in _match_buttons(out)]


# ---------------------------------------------------------------- mini app screens (real v2 scripts in node)
def _driver():
    """tests/acceptance/oldtoggle/test_oldtoggle.py::_driver, copied (that file will change in the code turn)."""
    d = H.DRIVER
    d = d.replace("const out = { calls: []", "const out = { urls: [], calls: []", 1)
    d = d.replace("  out.calls.push(k);", "  out.calls.push(k); out.urls.push(String(url));", 1)
    old = """    if (a.click) {
      click(a.click[0], a.click[1]);
      await tick(80);
      out.after = snap();
    }"""
    assert old in d
    d = d.replace(old, """    out.steps = [];
    for (const c of (a.clicks || [])) {
      click(c[0], c[1]);
      await tick(80);
      out.steps.push(Object.assign(snap(), { lastButtons: out.buttons[out.buttons.length - 1] }));
    }""")
    old2 = "const hs = all[i]._h.click || [];"
    assert old2 in d
    old4 = "const node = { getAttribute: n => (n === attr ? value : null), hasAttribute: n => n === attr };"
    assert old4 in d
    d = d.replace(old4, old4[:-3] + ", querySelector: () => el('i') };")
    old3 = "closest: s => (s === '[' + attr + ']' ? node : null)"
    assert old3 in d
    d = d.replace(old3, "closest: s => (s === '[' + attr + ']' || (attr === 'data-id' && s === '.tn-cr') ? node : null)")
    return d.replace(old2, "const hs = all[i].tagName === 'BUTTON' ? [] : (all[i]._h.click || []);")


def _item(i, stale=False):
    return {"id": "tg:%012d" % i, "title": "Căn %d" % i, "price_vnd": 9000000, "district": "Sơn Trà",
            "bedrooms": 2, "matched": True, "score": 80, "match_score": 80, "photo": None,
            "stale": stale, "age_days": 75 if stale else 3, "sent_label_vi": None}


def _payload(items, stale_count, include_stale, empty_state=None, empty_title=None):
    return {"ok": True, "max_listings": 5, "total": len(items), "matched_count": len(items),
            "empty_state": empty_state if not items else None,
            "empty_title": empty_title if not items else None,
            "items": items, "suggested_ids": [], "include_stale": include_stale, "stale_count": stale_count,
            "client": {"id": "cli:1", "name": "Khách OD", "bedrooms": 2}}


def _run(tmp_path, clicks, listing_replies, path="/clients/cli:1/matches", extra=None):
    if not __import__("shutil").which("node"):
        pytest.skip("node is not installed")
    replies = {"GET /api/send/listings": [[200, json.dumps(r)] for r in listing_replies],
               "GET /api/profile": [200, json.dumps({"tier": "max"})],
               "GET /api/listing-codes": [200, "{}"], "GET /api/area-options": [200, "{}"]}
    spec = {"v2": str(H.V2), "scripts": H.SCRIPTS, "broker": H.BROKER, "path": path,
            "replies": dict(replies, **(extra or {})), "clicks": clicks}
    arg = Path(tmp_path) / "od.json"
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", _driver(), str(arg)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    res = json.loads(done.stdout.strip().splitlines()[-1])
    assert not res.get("error"), res.get("error")
    return res


FRESH, OLD = _item(1), _item(2, stale=True)
FULL = _payload([FRESH, OLD], 1, True)
ONLY_NEW = _payload([FRESH], 1, False)
ALL_OLD_EMPTY = _payload([], 2, False, "all_stale", "Mọi căn hợp đều quá 60 ngày")
ALL_OLD_FULL = _payload([_item(3, stale=True), _item(4, stale=True)], 2, True)


def _send_urls(res):
    return [u for u in res["urls"] if "/api/send/listings" in u]


def _switch_off(html, n):
    return ('role="switch"' in html and 'aria-checked="false"' in html and SHOW in html
            and f"{n} căn quá 60 ngày" in html)


def _listing_rows(items):
    return [{"id": it["id"], "status": "open", "price_vnd": 9000000, "district": "Sơn Trà", "street": "",
             "bedrooms": 2, "bedroom_label": "2PN", "photos": [], "title": it["title"], "amenities": []}
            for it in items]


def _listing_page(tmp_path, clicks, sends, rows):
    extra = {"GET /api/listings": [200, json.dumps({"items": _listing_rows(rows), "total": len(rows),
                                                    "limit": 100, "offset": 0, "filter_groups": [],
                                                    "status_group_counts": {}})]}
    return _run(tmp_path, clicks, sends, path="/listings", extra=extra)


def test_client_picker_starts_hidden_then_switch_shows_old(tmp_path):
    res = _run(tmp_path, [["data-stale", "1"]], [ONLY_NEW, FULL])
    urls = _send_urls(res)
    assert "include_stale=1" not in urls[0] and "include_stale=1" in urls[1], urls
    first = res["first"]["html"]
    assert _switch_off(first, 1) and OLD["id"] not in first and FRESH["id"] in first
    assert OLD["id"] in res["steps"][0]["html"] and "Cũ · 75 ngày" in res["steps"][0]["html"]


def test_client_picker_all_old_empty_state_points_to_switch(tmp_path):
    res = _run(tmp_path, [["data-stale", "1"]], [ALL_OLD_EMPTY, ALL_OLD_FULL])
    first = res["first"]["html"]
    assert "include_stale=1" not in _send_urls(res)[0]
    assert _switch_off(first, 2) and "Chưa có căn nào còn trống" not in first
    assert _item(3)["id"] in res["steps"][0]["html"]


def test_select_to_send_starts_hidden_with_count_from_server(tmp_path):
    """Quản lý căn -> Chọn để gửi: the switch shows from stale_count even before an old item was seen."""
    res = _listing_page(tmp_path, [["data-select-start", ""], ["data-stale", "1"]],
                        [ONLY_NEW, FULL], [FRESH, OLD])
    urls = _send_urls(res)
    assert "include_stale=1" not in urls[0] and "include_stale=1" in urls[-1], urls
    on_start, shown = res["steps"][0]["html"], res["steps"][1]["html"]
    assert _switch_off(on_start, 1), on_start
    assert OLD["id"] in shown and "Cũ · 75 ngày" in shown


def test_select_to_send_all_old_shows_switch(tmp_path):
    rows = [_item(3, stale=True), _item(4, stale=True)]
    res = _listing_page(tmp_path, [["data-select-start", ""]], [ALL_OLD_EMPTY, ALL_OLD_FULL], rows)
    assert _switch_off(res["steps"][0]["html"], 2), res["steps"][0]["html"]


# ---------------------------------------------------------------- "N căn hợp" counts the default (old-hidden) list
def test_n_matches_counts_default_list_not_old_web(world):
    """OLDDEFAULT 10/11: the number equals the list the screen opens with (2 fresh, not 4 with the old ones)."""
    from db import matching
    cid = world["cid"]
    client = db.get_client(cid, broker_id=BROKER)
    assert matching.client_match_count(BROKER, client) == len(fresh_set(world)) == 2
    default = _send(BROKER, f"?client_id={cid}")
    assert default["matched_count"] == default["total"] == 2
    shown = _send(BROKER, f"?client_id={cid}&include_stale=1")
    assert shown["matched_count"] == len(every_set(world)) == 4


def test_n_matches_counts_default_list_not_old_bot(world):
    """Bot 'Khách cần căn' row prints the same N as the web default list."""
    out = Session(BROKER).press("openclients:0")
    text = " ".join((m.get("text") or "") for m in out)
    buttons = " ".join(b.text for b in _buttons(out))
    assert "2 căn hợp" in text and "4 căn hợp" not in text, text
    assert "2 căn hợp" in buttons and "4 căn hợp" not in buttons, buttons
