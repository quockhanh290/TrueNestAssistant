"""B7 AUD1 acceptance (owner decisions 29/10): the bot and the mini app give the same answer.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip
or xfail these tests. Make them pass by changing product code only.

Eight differences measured on main 52859c8 (file:line on that commit):
 1. "what is still missing" hint: bot feat_listings.py:405 -> utils.py:157 completeness_score
    (old weights); web webapp/api.py:219 master_schema.quality_score(p) without the status.
 2. pets: utils.py:708 listing_line reads only pet_friendly; db/listings.py:788 and
    webapp/api.py:341 filter on pet_friendly; the web create writes only pet_policy.
 3. studio filter: utils.py:346 (br=0 -> bedrooms 0) vs webapp/api.py:288 (property_type studio).
 4. price text: utils.py:679, webapp/api.py:49, db/send_message.py:170, webapp/static/v2/ui2.js:24.
 5. webapp/api.py:1051 `_fmt_price(...) or "Lien he..."` never reaches the fallback (returns a dash).
 6. client need summary: feat_clients.py:145 vs webapp/api_clients_deals.py:108.
 7. empty client name/phone: feat_clients.py:167 vs webapp/api_clients_deals.py:117.
 8. move-in date: feat_clients.py:341 client_rules.move_in_text vs raw ISO in the API.
Spec: _task_b7aud1.md. Per G10 the tests compare MEANING (the two paths agree, order, keys, tokens
like 12,5tr), not whole sentences. They never open broker_bot.db: Harness uses a temp file.
"""
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

# --- find the repo root whether this file sits in .coord/b7aud1 or tests/acceptance/b7aud1
_HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in [_HERE, *_HERE.parents] if (p / "bot.py").exists() and (p / "schema.py").exists())
if not os.environ.get("BOT_DB_PATH"):          # tests/conftest.py sets it in the real suite
    os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="b7aud1_"), "t.db")
for extra in (str(ROOT), str(ROOT / "webapp"), str(ROOT / "tests" / "acceptance" / "groupb")):
    if extra not in sys.path:
        sys.path.insert(0, extra)

import db  # noqa: E402
import schema  # noqa: E402
from gb_harness import OWNER, Harness, buttons, to_user  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


BASE = {"price_vnd": 9_500_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "area_m2": 40.0, "property_type": "apartment"}


def mk(h, parsed=None, status="submitted", photos=3, raw="Cho thuê căn hộ " + "x" * 60, **over):
    """A listing made straight in the temp DB. Keys given as None are left out."""
    p = dict(BASE)
    p.update(parsed or {})
    p.update(over)
    p = {k: v for k, v in p.items() if v is not None}
    return db.create_listing(OWNER, status=status, parsed=p, raw_text=raw,
                             photo_file_ids=[f"b7-{i}" for i in range(photos)], missing_fields=[])


def bot_detail(lid):
    import feat_listings
    text, _kb = feat_listings._detail_content(db.get_listing(lid), 0, "s:a")
    return html.unescape(text)


def bot_bullets(text):
    """The '   * x' hint lines of the bot detail (feat_listings.py:408-411)."""
    return [ln.strip()[1:].strip() for ln in text.splitlines() if ln.startswith("   • ")]


def web_detail(lid):
    import api
    return api.listing_detail(db.get_listing(lid))


def oracle_missing(lid):
    """The one rule (listing_rules.listing_quality -> schema.quality_score), status carried in."""
    from db import listing_rules
    row = db.get_listing(lid)
    parsed = dict(row["parsed"])
    parsed.setdefault("status", row.get("status"))
    return schema.quality_score(parsed, listing_rules.listing_photo_count(row))[1]


# =========================================================== 1. completeness hint

@pytest.mark.parametrize("status", ["submitted", "rented"])
def test_missing_hint_bot_equals_schema(h, status):
    """Same list, same order, from the one score rule (bot uses the old weights, utils.py:150-158)."""
    lid = mk(h, {"available_from": "2099-01-01"}, status=status, photos=1, raw="short")
    want = oracle_missing(lid)
    assert want, "setup: the listing must still miss something"
    assert bot_bullets(bot_detail(lid)) == want


@pytest.mark.parametrize("status", ["submitted", "rented"])
def test_missing_hint_web_equals_schema(h, status):
    """'rented' makes the date row differ when a path forgets the status (web detail passes the
    parsed dict without it, api.py:219); 'submitted' is green on main."""
    lid = mk(h, {"available_from": "2099-01-01"}, status=status, photos=1, raw="short")
    assert web_detail(lid)["quality_missing"] == oracle_missing(lid)


def test_missing_hint_with_most_rows_filled(h):
    lid = mk(h, {"furnishing": "full", "pet_policy": "allowed", "available_from": "2099-01-01"}, photos=2)
    assert bot_bullets(bot_detail(lid)) == oracle_missing(lid)
    assert web_detail(lid)["quality_missing"] == oracle_missing(lid)


def test_missing_hint_score_line_still_matches_web_score(h):
    """Control (green on main): the percent already comes from listing_quality on both sides."""
    lid = mk(h, photos=1)
    m = re.search(r"Độ đầy đủ: (\d+(?:[.,]\d+)?)%", bot_detail(lid))
    assert m, bot_detail(lid)
    assert float(m.group(1).replace(",", ".")) == web_detail(lid)["quality_score"]


# =========================================================== 2. pets

def _pets(h):
    return {
        "allowed": mk(h, {"pet_policy": "allowed"}),
        "small": mk(h, {"pet_policy": "small_only"}),
        "no": mk(h, {"pet_policy": "not_allowed"}),
        "ask": mk(h, {"pet_policy": "ask"}),
        "legacy_yes": mk(h, {"pet_friendly": True}),
        "legacy_no": mk(h, {"pet_friendly": False}),
        "unknown": mk(h),                              # no pet answer at all: matches neither filter
    }


def test_listing_line_reads_pet_policy(h):
    import utils
    a = utils.listing_line(db.get_listing(mk(h, {"pet_policy": "allowed"})))
    n = utils.listing_line(db.get_listing(mk(h, {"pet_policy": "not_allowed"})))
    s = utils.listing_line(db.get_listing(mk(h, {"pet_policy": "small_only"})))
    assert "🐾" in a and "🐾" in n and "🐾" in s    # spec 2: allowed, small_only and not_allowed all draw it
    assert a.splitlines()[1] != n.splitlines()[1]


def test_listing_line_legacy_pet_friendly_still_reads(h):
    """Control (green on main): rows made before pet_policy keep their paw."""
    import utils
    assert "🐾" in utils.listing_line(db.get_listing(mk(h, {"pet_friendly": True})))


def test_listing_line_unknown_pet_policy_has_no_paw(h):
    """'ask' is not an answer; main draws nothing for it and so must the fix (green on main)."""
    import utils
    assert "🐾" not in utils.listing_line(db.get_listing(mk(h, {"pet_policy": "ask"})))


def test_pet_filter_yes_means_allowed_or_small_only_on_every_path(h):
    import api
    ids = _pets(h)
    want_yes = {ids["allowed"], ids["small"], ids["legacy_yes"]}
    got_db = {r["id"] for r in db.search_listings(OWNER, {"pet_friendly": True}, limit=100)}
    assert got_db == want_yes
    assert db.count_search(OWNER, {"pet_friendly": True}) == len(want_yes)
    items, status = api.get_listings(OWNER, pet_friendly=True, limit=100)
    assert status == 200
    assert {i["id"] for i in items["items"]} == want_yes


def test_pet_filter_no_means_not_allowed_on_every_path(h):
    import api
    ids = _pets(h)
    want_no = {ids["no"], ids["legacy_no"]}
    got_db = {r["id"] for r in db.search_listings(OWNER, {"pet_friendly": False}, limit=100)}
    assert got_db == want_no
    assert db.count_search(OWNER, {"pet_friendly": False}) == len(want_no)
    items, _ = api.get_listings(OWNER, pet_friendly=False, limit=100)
    assert {i["id"] for i in items["items"]} == want_no


def test_bot_has_no_edit_path_for_the_legacy_pet_flag(h):
    """The picker already offers pet_policy (feat_listings.py:880). A stale button for the legacy flag
    must not open a yes/no question that writes pet_friendly (feat_listings.py:1044-1052)."""
    lid = mk(h, {"pet_policy": "ask"})
    out = to_user(h.tap(OWNER, f"editfield:{lid}:pet_friendly:0:s:a"))
    cbs = [getattr(b, "callback_data", "") or "" for e in out for b in buttons(e)]
    assert not any(f"editval:{lid}:pet_friendly:" in c for c in cbs), cbs
    assert (h.ctx(OWNER).user_data.get("editing") or {}).get("field") != "pet_friendly"


def test_bot_pet_policy_edit_is_still_offered(h):
    """Control (green on main)."""
    lid = mk(h, {"pet_policy": "ask"})
    out = to_user(h.tap(OWNER, f"editfield:{lid}:pet_policy:0:s:a"))
    cbs = [getattr(b, "callback_data", "") or "" for e in out for b in buttons(e)]
    assert any(c.startswith(f"editval:{lid}:pet_policy:allowed") for c in cbs), cbs


# =========================================================== 3. studio filter

def test_studio_is_studio_type_or_zero_bedrooms_on_both_paths(h):
    import api
    import utils
    typed = mk(h, {"property_type": "studio", "bedrooms": None})
    zero = mk(h, {"property_type": "apartment", "bedrooms": 0})
    both = mk(h, {"property_type": "studio", "bedrooms": 0})
    mk(h, {"bedrooms": 2})
    mk(h, {"bedrooms": 1})
    want = {typed, zero, both}
    bot_rows = db.search_listings(OWNER, utils._filters_to_search({"br": "0"}), limit=100)
    assert {r["id"] for r in bot_rows} == want
    items, _ = api.get_listings(OWNER, bedrooms="studio", limit=100)
    assert {i["id"] for i in items["items"]} == want


def test_studio_count_matches_the_list(h):
    import utils
    mk(h, {"property_type": "studio", "bedrooms": None})
    mk(h, {"bedrooms": 0})
    mk(h, {"bedrooms": 2})
    sf = utils._filters_to_search({"br": "0"})
    assert db.count_search(OWNER, sf) == len(db.search_listings(OWNER, sf, limit=100)) == 2


def test_numbered_bedroom_filters_are_unchanged(h):
    """Control (green on main): 1PN does not pick up studios."""
    import api
    import utils
    one = mk(h, {"bedrooms": 1})
    mk(h, {"bedrooms": 2})
    mk(h, {"property_type": "studio", "bedrooms": None})
    assert {r["id"] for r in db.search_listings(OWNER, utils._filters_to_search({"br": "1"}), limit=100)} == {one}
    items, _ = api.get_listings(OWNER, bedrooms="1", limit=100)
    assert {i["id"] for i in items["items"]} == {one}


# =========================================================== 4. price text

PRICES = [(12_500_000, "12,5tr"), (7_000_000, "7tr"), (1_000_000, "1tr"), (12_345_678, "12,3tr"),
          (500_000, "500k"), (750_000, "750k")]


@pytest.mark.parametrize("vnd,want", PRICES)
def test_python_price_text_is_one_format(h, vnd, want):
    import api
    import utils
    from db import send_message
    assert utils.fmt_price(vnd) == want
    assert api._fmt_price(vnd) == want
    vi = send_message._fmt_price_lang(vnd, "vi")
    assert vi.startswith(want) and not vi.startswith(want + "tr")
    assert vi.endswith("/tháng")                  # spec 4: the vi suffix is kept


@pytest.mark.parametrize("bad", [None, 0, -5_000_000, float("nan"), "abc"])
def test_price_text_of_a_missing_or_invalid_amount(h, bad):
    """Spec 4: format_vnd gives an empty string; the bot wrapper keeps its '?' (spec 8c, approved)."""
    import api
    import utils
    assert api._fmt_price(bad) == ""
    assert utils.fmt_price(bad) == "?"


@pytest.mark.parametrize("empty", [None, 0])
def test_python_empty_price_is_an_empty_string_for_the_web(h, empty):
    import api
    assert api._fmt_price(empty) == ""


def test_listing_summary_price_matches_the_bot_line(h):
    import api
    import utils
    for vnd, want in PRICES:
        # 500k is below the validator floor, so the amount is set on the read row.
        row = db.get_listing(mk(h, {"price_vnd": 9_000_000}))
        row["parsed"]["price_vnd"] = vnd
        assert api.listing_summary(row)["price"] == want
        assert want in utils.listing_line(row).splitlines()[0]


def _node_ui(expr):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    src = (ROOT / "webapp" / "static" / "v2" / "ui2.js").as_posix()
    js = ("const fs=require('fs'),vm=require('vm');const root={};vm.createContext(root);"
          f"vm.runInContext('var window=this;'+fs.readFileSync({json.dumps(src)},'utf8'),root);"
          f"const U=root.TrueNestUI;console.log(JSON.stringify({expr}));")
    done = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_mini_app_price_text_matches_python():
    """ui2.js fmtPrice/fmtMoney: same text as the server for amounts above zero; fmtPrice of a
    missing price stays '' (green on main); fmtMoney of 0 may stay a zero amount (totals)."""
    got = _node_ui("[" + ",".join(f"[U.fmtPrice({v}),U.fmtMoney({v})]" for v, _ in PRICES) + "]")
    assert got == [[w, w] for _, w in PRICES]


def test_mini_app_missing_price_stays_empty():
    """Control (green on main)."""
    assert _node_ui("[U.fmtPrice(null),U.fmtPrice(0),U.fmtPrice('')]") == ["", "", ""]


# =========================================================== 5. no price when sharing

def test_share_without_a_price_uses_the_fallback_not_a_dash(h, monkeypatch):
    import api
    import config
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example.test")
    seen = {}

    def fake_telegram(method, payload):          # the network boundary, not the code under test
        seen["result"] = payload["result"]
        return {"id": "prepared-1"}, None

    monkeypatch.setattr(api, "_telegram_api", fake_telegram)
    lid = mk(h, {"price_vnd": None}, photos=1)
    body, status = api.prepare_share(OWNER, [lid])
    assert status == 200, body
    r = seen["result"]
    assert r["description"].strip() not in ("", "—", "?", "-")
    assert "tr" not in r["description"]
    assert r["description"] in r["caption"]
    assert "—" not in r["caption"]


def test_share_with_a_price_shows_it(h, monkeypatch):
    import api
    import config
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example.test")
    seen = {}
    monkeypatch.setattr(api, "_telegram_api",
                        lambda m, p: (seen.update(result=p["result"]) or {"id": "p"}, None))
    lid = mk(h, {"price_vnd": 12_500_000}, photos=1)
    api.prepare_share(OWNER, [lid])
    assert seen["result"]["description"] == "12,5tr"


# =========================================================== 6-8. client lines

def _client(h, name="Khách Hợp", phone="0905111222", req=None, **kw):
    return db.create_client(OWNER, name=name, phone=phone, requirements=dict(req or {}), **kw)


def bot_client_line(cid):
    import feat_clients
    return html.unescape(feat_clients._client_line(db.get_client(cid)))


def bot_need_text(cid):
    """Third line of the bot client line: need text then ' | status' (feat_clients.py:167-169)."""
    line = bot_client_line(cid).splitlines()[2]
    return line.split("💰", 1)[1].rsplit("|", 1)[0].strip()


def web_client_item(h, cid):
    status, body = h.web("GET", "/api/clients")
    assert status == 200, body
    return next(i for i in body["clients"] if i["id"] == cid)


def fmt_money_tr(vnd):
    s = f"{vnd / 1_000_000:.1f}".replace(".", ",")
    return (s[:-2] if s.endswith(",0") else s) + "tr"


NEEDS = [
    {"bedrooms": 2, "district": "Sơn Trà", "min_price": 5_000_000},                       # budget_min only
    {"bedrooms": 1, "district": "Hải Châu", "min_price": 8_000_000, "max_price": 12_500_000,
     "property_type": "studio"},
    {"bedrooms": 2, "district": "Ngũ Hành Sơn", "max_price": 15_000_000},
]


@pytest.mark.parametrize("need", NEEDS)
def test_client_need_summary_is_the_same_text_on_bot_and_web(h, need):
    cid = _client(h, req=need)
    web = web_client_item(h, cid)["req_summary"]
    assert web == bot_need_text(cid)
    if need.get("min_price"):
        assert f"{need['min_price'] // 1_000_000}tr" in web          # budget_min is not dropped
    if need.get("property_type"):
        assert need["property_type"] in web                          # property_type is not dropped
    if need.get("max_price"):
        assert fmt_money_tr(need["max_price"]) in web                # budget_max is not dropped


def test_client_without_needs_keeps_a_fallback_on_both_sides(h):
    """Control (green on main): both paths still say something when nothing is known."""
    cid = _client(h, name="Trống", req={})
    assert bot_need_text(cid)
    assert web_client_item(h, cid)["req_summary"]


def test_blank_client_name_and_phone_read_alike(h):
    cid = _client(h, name="", phone="", req={"bedrooms": 2})
    lines = bot_client_line(cid).splitlines()
    item = web_client_item(h, cid)
    assert item["name"] in lines[0]
    assert item["name"].strip() not in ("", "—")
    assert item["phone_text"].strip()                               # an empty text would match any line
    assert item["phone_text"] in lines[1]                           # new key (spec): display text
    assert item["phone"] == ""                                      # the raw value stays raw for tel: links


def test_filled_client_name_and_phone_are_untouched(h):
    """Control (green on main)."""
    cid = _client(h, name="Anh Nam", phone="0905123123", req={"bedrooms": 2})
    item = web_client_item(h, cid)
    line = bot_client_line(cid)
    assert item["name"] == "Anh Nam" and item["phone"] == "0905123123"
    assert "Anh Nam" in line and "0905123123" in line


def test_client_detail_api_gives_a_formatted_move_in_date(h):
    from db import client_rules
    cid = _client(h, req={"bedrooms": 2, "move_in_date": "2026-11-05"})
    status, body = h.web("GET", f"/api/client/{cid}")
    assert status == 200, body
    assert body["move_in_date"] == "2026-11-05"                      # the raw ISO stays
    assert body.get("move_in_text") == client_rules.move_in_text("2026-11-05")
    assert "05/11/2026" in body["move_in_text"] and "2026-11-05" not in body["move_in_text"]


def test_client_detail_api_move_in_text_is_empty_without_a_date(h):
    cid = _client(h, req={"bedrooms": 2})
    status, body = h.web("GET", f"/api/client/{cid}")
    assert status == 200 and body.get("move_in_text", "missing") == ""


def test_client_page_shows_the_formatted_move_in_date(h):
    cid = _client(h, req={"bedrooms": 2, "move_in_date": "2026-11-05"})
    res = h.run_page("/clients/:id", {"id": cid}, [{"click": "no such button"}])
    page = res["snapshots"][-1]["html"]
    assert "05/11/2026" in page and "2026-11-05" not in page
