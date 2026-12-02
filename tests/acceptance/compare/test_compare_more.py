"""COMPARE: owner decisions of 31/10 (building titles, restricted brokers) and the rules that had no test yet.
Meaning, not whole sentences (G10). Spec: .coord/clientbot/spec-compare.md"""
import json
import sqlite3
from contextlib import closing

import pytest

from compare_harness import (H, L, LANGS, M, MAIN, NAMES, RENTER_TG, ROUTE, SON_TRA, T, app, broker_key, expire,
                             home_keys_of, home_of, key_for, need, order, page_of, phone, post_shortlist, prod, rw, say)

def _dump(*answers):
    return json.dumps(answers, ensure_ascii=False)


def _everything(app, rid, key=None, home=None):
    """The three routes' answers for this request, as one string."""
    page = page_of(app, rid)
    parts = [page]
    home = home or page["homes"][0]["key"]
    parts.append(app.call("GET", ROUTE + rid + "/home/" + home, uid=RENTER_TG)[1])
    keys = [key] if key else page["brokers"][0]["home_keys"]
    parts.append(post_shortlist(app, rid, keys)[1])
    return _dump(*parts), page


def _one(rw, building, uid=L, **parsed):
    lid = rw.home(uid, 11_000_000, building_name=building, area_m2=60, **parsed)
    if building is None:
        rw.set_parsed(lid, building_name=None)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    rw.offer(uid, rw.mr_of(rid), [lid])
    return rid, lid


def _ban_account(rw, uid):
    """spam_strikes.banned = 1: the account lock."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, last_strike_at, muted_until, banned,"
                     " created_at, updated_at) VALUES (?, 4, ?, 0, 1, ?, ?)", (uid, rw.clock.t, rw.clock.t, rw.clock.t))
        conn.commit()


def _cooldown(rw, uid):
    """brokers.refresh_cooldown_until in the future: the 7-day propose penalty."""
    import time
    prod("db.refresh")
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET refresh_cooldown_until=? WHERE user_id=?", (time.time() + 5 * 86400, uid))
        conn.commit()


# ---- owner decision 1: the title -------------------------------------------------------------------------------

def test_a_building_in_the_catalogue_is_shown_by_its_catalogue_name(app, rw):
    entry = prod("geo.buildings").find_building("Monarchy")
    assert entry, "control: the catalogue knows Monarchy"
    rid, _ = _one(rw, "Monarchy")
    page = page_of(app, rid)
    assert page["homes"][0]["title"] == entry["name"]


@pytest.mark.parametrize("name", ["A1502", "B12", "Sơn Thủy Không Có Trong Danh Mục"])
def test_a_name_outside_the_catalogue_is_never_printed(app, rw, name):
    assert not prod("geo.buildings").find_building(name), "control: not a catalogue building"
    rid, _ = _one(rw, name)
    raw, page = _everything(app, rid)
    assert name not in raw and name.lower() not in raw.lower()
    title = page["homes"][0]["title"]
    assert title.strip() and "Sơn Trà" in title, "type and area instead"


def test_junk_next_to_a_catalogue_name_is_dropped(app, rw):
    """find_building matches inside a longer text, so the raw text must never be echoed."""
    assert prod("geo.buildings").find_building("Monarchy A1502")
    rid, _ = _one(rw, "Monarchy A1502")
    raw, page = _everything(app, rid)
    assert "A1502" not in raw
    assert page["homes"][0]["title"] == prod("geo.buildings").find_building("Monarchy")["name"]


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_an_empty_name_gives_type_and_area(app, rw, empty):
    rid, _ = _one(rw, empty)
    title = page_of(app, rid)["homes"][0]["title"]
    assert title.strip() and "Sơn Trà" in title and "2" in title


def test_the_detail_uses_the_same_title_as_the_list(app, rw):
    rid, lid = _one(rw, "A1502")
    page = page_of(app, rid)
    assert "A1502" not in _dump(page)
    status, body = app.call("GET", ROUTE + rid + "/home/" + page["homes"][0]["key"], uid=RENTER_TG)
    assert body["home"]["title"] == page["homes"][0]["title"] and "A1502" not in _dump(body)


# ---- owner decision 2: restricted brokers ------------------------------------------------------------------------

def test_a_locked_account_disappears_with_no_reason_given(app, rw):
    rid, _, ids = rw.scene()
    before = page_of(app, rid)
    tuan, tuan_home = broker_key(before, NAMES[T]), key_for(before, 12_500_000)
    _ban_account(rw, T)
    page = page_of(app, rid)
    assert NAMES[T] not in [b["name"] for b in page["brokers"]] and tuan not in [b["key"] for b in page["brokers"]]
    assert 12_500_000 not in [h["price_vnd"] for h in page["homes"]]
    assert page["summary"] == {"brokers": 3, "homes": 4, "contacted": 0, "skipped": 0, "shown": 4}, "not counted"
    assert tuan_home not in page["best"]["price"] + page["best"]["fit"] + page["best"]["area"]
    low = _dump(page).lower()
    for word in ("banned", "spam", "strike", "locked", "khóa", "khoá", "cấm"):
        assert word not in low, word
    status, body = app.call("GET", ROUTE + rid + "/home/" + tuan_home, uid=RENTER_TG)
    assert status == 404 and body == {"error": "not_found"}


def test_choosing_a_locked_account_is_refused_like_an_unknown_key(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    tuan, linh = home_keys_of(page, NAMES[T]), home_keys_of(page, NAMES[L])
    _ban_account(rw, T)
    s1, b1 = post_shortlist(app, rid, tuan)
    s2, b2 = post_shortlist(app, rid, linh + tuan)
    s3, b3 = post_shortlist(app, rid, ["nosuchkey00"])
    assert s1 == s2 == s3 == 404 and b1 == b2 == b3 == {"error": "not_found"}, "same answer, no reason"
    assert rw.shortlist(rid) == [], "the valid key in the list was not written either"


def test_the_seven_day_penalty_does_not_hide_the_broker(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    tuan = broker_key(page, NAMES[T])
    _cooldown(rw, T)
    after = page_of(app, rid)
    block = next(b for b in after["brokers"] if b["key"] == tuan)
    assert block["selectable"] is True and after["summary"]["brokers"] == 4 and after["summary"]["homes"] == 5
    status, body = post_shortlist(app, rid, block["home_keys"])
    assert status == 200 and body["count"] == 1 and [r["broker_id"] for r in rw.shortlist(rid)] == [T]


# ---- the table of 1.4 ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("status", ["deposited", "expired", "draft", "pending_info"])
def test_every_other_status_is_dim(app, rw, status):
    rid, _, ids = rw.scene()
    key = key_for(page_of(app, rid), 11_000_000)
    rw.set_status(ids["a"], status)
    page = page_of(app, rid)
    home = home_of(page, key)
    assert home["gone"] is True and home["fit"] is None and home["status_text"].strip()
    assert order(page)[-1] == key and page["summary"]["homes"] == 4


@pytest.mark.parametrize("status", ["uncertain", "active"])
def test_uncertain_and_active_with_a_price_are_still_live(app, rw, status):
    rid, _, ids = rw.scene()
    key = key_for(page_of(app, rid), 11_000_000)
    rw.set_status(ids["a"], status)
    home = home_of(page_of(app, rid), key)
    assert home["gone"] is False and home["fit"] is not None


def test_a_home_whose_row_is_gone_from_the_database_is_hidden(app, rw):
    rid, _, ids = rw.scene()
    before = page_of(app, rid)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DELETE FROM tg_listings WHERE id=?", (ids["c"],))
        conn.commit()
    page = page_of(app, rid)
    assert 12_500_000 not in [h["price_vnd"] for h in page["homes"]] and len(page["homes"]) == 4
    assert NAMES[T] not in [b["name"] for b in page["brokers"]] and before["summary"]["brokers"] == 4
    assert page["summary"] == {"brokers": 3, "homes": 4, "contacted": 0, "skipped": 0, "shown": 4}


def test_a_gone_home_is_not_in_the_count_of_its_block(app, rw):
    rid, _, ids = rw.scene()
    rw.set_status(ids["a"], "rented")
    linh = next(b for b in page_of(app, rid)["brokers"] if b["name"] == NAMES[L])
    assert linh["count"] == 1 and len(linh["home_keys"]) == 2, "the dim home is on the screen but not counted"


def test_blocks_that_tie_go_to_who_proposed_first(app, rw):
    a, b = rw.home(L, 12_000_000, area_m2=60), rw.home(T, 12_000_000, area_m2=60)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    mr = rw.mr_of(rid)
    rw.offer(T, mr, [b])
    rw.offer(L, mr, [a])
    assert [x["name"] for x in page_of(app, rid)["brokers"]] == [NAMES[T], NAMES[L]]


def test_every_proposal_of_every_match_request_of_the_request_is_read(app, rw):
    rid, mr, ids = rw.scene()
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.row_factory = sqlite3.Row
        row = dict(conn.execute("SELECT * FROM match_requests WHERE id=?", (mr,)).fetchone())
        row["id"] = "mr-second-" + mr[-6:]
        conn.execute(f"INSERT INTO match_requests ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
        conn.commit()
    rw.renter.add_match_request(rid, row["id"])
    extra = rw.home(5098, 9_500_000, area_m2=50, pet_policy="allowed")
    rw.offer(5098, row["id"], [extra])
    page = page_of(app, rid)
    assert len(page["homes"]) == 6 and 9_500_000 in [h["price_vnd"] for h in page["homes"]]


# ---- the shape of the answers -------------------------------------------------------------------------------------

HOME_KEYS = {"key", "broker_key", "title", "thumb", "price_vnd", "price_text", "fit", "fit_text", "deposit_text",
             "area_m2", "area_text", "rooms_text", "area_label", "furnishing_text", "pet_text", "available_text",
             "gone", "status_text", "cheaper_by_vnd", "cheaper_text", "cheaper_short"}
BROKER_KEYS = {"key", "name", "initial", "color", "home_keys", "count", "from_price_vnd", "meta_text", "best_fit",
               "selectable", "contacted"}
REQUEST_KEYS = {"id", "language", "status", "read_only", "reason", "reason_text", "days_left"}


def test_the_answer_has_every_field_of_the_contract(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    assert REQUEST_KEYS <= set(page["request"]) and {"price", "fit", "area"} == set(page["best"])
    assert all(BROKER_KEYS <= set(b) for b in page["brokers"])
    assert all(HOME_KEYS <= set(h) for h in page["homes"])
    assert page["request"]["days_left"] in (6, 7) and page["request"]["reason"] is None


def test_the_facts_of_a_home_are_filled_and_the_unknown_ones_show_a_dash(app, rw):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["d"], deposit_months=None, available_from=None)
    rw.set_status(ids["b"], "uncertain")
    rw.set_parsed(ids["b"], available_from=None)
    page = page_of(app, rid)
    a, d = home_of(page, key_for(page, 11_000_000)), home_of(page, [h["key"] for h in page["homes"]
                                                                   if h["price_vnd"] == 12_000_000 and h["deposit_text"] == "—"][0])
    assert "2" in a["rooms_text"] and a["area_label"].strip() and a["available_text"].strip()
    assert d["deposit_text"] == "—"
    b = home_of(page, key_for(page, 10_500_000))
    assert len({a["available_text"], d["available_text"], b["available_text"]}) == 3, "dated / now / unknown differ"


def test_detail_carries_the_long_facts_and_a_photo_list(app, rw):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["a"], floor_number=15, management_fee=500_000, electricity_price=3500, bathrooms=2,
                  amenities=["pool"])
    key = key_for(page_of(app, rid), 11_000_000)
    _, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    home = body["home"]
    for field in ("floor_text", "baths_text", "fee_text", "electric_text", "contact_note"):
        assert isinstance(home.get(field), str) and home[field].strip(), field
    assert "15" in home["floor_text"] and "2" in home["baths_text"]
    assert isinstance(home["photos"], list) and isinstance(home["amenities"], list)
    assert {"direction_text", "water_text"} <= set(home)


# ---- POST ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("keys", [[""], ["abc", ""], [f"k{i:03d}" for i in range(51)]])
def test_an_empty_string_or_more_than_fifty_is_a_400(app, rw, keys):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["brokers"]
    status, data = post_shortlist(app, rid, keys)
    assert status == 400 and data["error"] == "bad_field" and rw.shortlist(rid) == []


def test_a_client_id_in_the_body_is_stopped_by_the_ownership_layer(app, rw):
    rid, _, _ = rw.scene()
    key = home_keys_of(page_of(app, rid), NAMES[L])[0]
    status, _ = app.call("POST", ROUTE + rid + "/shortlist", uid=RENTER_TG,
                         body={"keys": [key], "client_id": "c-1"})
    assert status == 404 and rw.shortlist(rid) == []


def test_the_post_route_is_not_idempotent_replayed():
    routes = {(r.method, r.pattern): r for r in prod("webapp.server").ROUTES}
    assert routes[("POST", "/api/renter/offers/{request}/shortlist")].idempotent is False


def test_the_checks_run_in_the_documented_order(app, rw):
    rid, _, ids = rw.scene()
    page = page_of(app, rid)
    tuan, linh = home_keys_of(page, NAMES[T]), home_keys_of(page, NAMES[L])
    rw.set_status(ids["c"], "rented")
    s, b = post_shortlist(app, rid, tuan + ["nosuchkey00"])
    assert s == 404 and b == {"error": "not_found"}, "an unknown key comes before a home that is gone"
    s, b = post_shortlist(app, rid, tuan + linh)
    assert s == 409 and b["error"] == "home_unavailable" and rw.shortlist(rid) == []
    expire(rw, rid)
    s, b = app.call("POST", ROUTE + rid + "/shortlist", uid=RENTER_TG, body={"keys": "abc"})
    assert s == 409 and b["error"] == "read_only", "view-only comes before a bad body"


# ---- privacy of codes ----------------------------------------------------------------------------------------------

def test_unknown_codes_of_furnishing_pets_and_direction_are_dropped(app, rw):
    rid, _, ids = rw.scene()
    rw.set_parsed(ids["a"], furnishing="SECRETFURN", pet_policy="SECRETPET", balcony_direction="SECRETDIR",
                  amenities=["pool", "SECRETAMEN"])
    page = page_of(app, rid)
    _, body = app.call("GET", ROUTE + rid + "/home/" + page["homes"][0]["key"], uid=RENTER_TG)
    assert "SECRET" not in _dump(page, body)


# ---- text ----------------------------------------------------------------------------------------------------------

def test_texts_of_the_page_are_the_screen_kinds_and_keep_the_number_slot(app, rw):
    rid, _, _ = rw.scene()
    texts = page_of(app, rid)["texts"]
    kinds = tuple(need("renter.renter_text", "OFFER_KINDS")) + tuple(need("renter.renter_text", "SCHEDULE_KINDS"))
    assert set(texts) <= set(kinds) and "{n}" in texts["btn_schedule_n"]
    for absent in ("offer_row_negotiate", "offer_cheaper", "offer_cheaper_short"):
        assert absent not in texts, "no value anywhere: the sentence group is not sent"


@pytest.mark.parametrize("lang", LANGS)
def test_each_slot_of_the_new_kinds_carries_its_value(lang):
    text = prod("renter.renter_text")
    need("renter.renter_text", "OFFER_KINDS")
    assert "ZQ7" in text.get("btn_unselect", lang, name="ZQ7")
    rooms = text.get("offer_rooms", lang, beds="71", baths="93")
    assert "71" in rooms and "93" in rooms
    meta = text.get("offer_block_meta", lang, n="71", price="ZQ9")
    assert "71" in meta and "ZQ9" in meta
    assert "71" in text.get("offer_deposit_months", lang, n="71")


# ---- the sale bot --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("which", ["open", "saved"])
def test_the_offers_button_is_alone_on_its_row(rw, which):
    feat = prod("renter.feat_renter")
    # RENTERMSG2 (02/12): the saved message shows Compare offers only once there is an offer, so it uses sample D
    rid = rw.scene()[0] if which == "saved" else rw.request(bridge=False)
    markup = feat._open_view(rw.rr(rid), "vi", mine=True)[1] if which == "open" else feat._saved_view(rid, "vi")[1]
    rows = [r for r in markup.inline_keyboard
            if any(getattr(b, "web_app", None) and "/v3/offers/" in b.web_app.url for b in r)]
    assert len(rows) == 1 and len(rows[0]) == 1


def test_the_old_read_functions_are_byte_for_byte_the_same_as_the_base():
    """R25 against the real base commit df45526: every function that existed there is unchanged."""
    import ast
    import subprocess
    from compare_harness import ROOT
    need("db.match", "offers_for_requests")
    for name in ("db/match.py", "db/listings.py"):
        old = subprocess.run(["git", "-C", str(ROOT), "show", "df45526:" + name], capture_output=True, check=False)
        assert old.returncode == 0, "git show df45526 did not work: " + old.stderr.decode("utf-8", "replace")[:120]
        old_src = old.stdout.decode("utf-8").replace("\r\n", "\n")
        # package move (13/11): the same import line now reads from core; normalise before comparing
        old_src = old_src.replace("import schema as master_schema", "from core import schema as master_schema")
        new_src = (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        if name == "db/match.py":
            # KHO (owner 05/11, kho-spec answered item 2): a stock-page ask is a stored response but not a lead-round
            # slot, so hold_slot and propose_refusal count slots through the shared db.lead_slots.response_count.
            # That call replacing _held_count( is the only change allowed by this exception (coordinator 06/11).
            import re
            assert not re.search(r"\b_held_count\s*=|as\s+_held_count\b", new_src), \
                "do not rebind _held_count; call lead_slots.response_count( at the two call sites"
            new_src = new_src.replace("lead_slots.response_count(", "_held_count(")
        old_fns = {n.name: ast.get_source_segment(old_src, n) for n in ast.parse(old_src).body
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        new_fns = {n.name: ast.get_source_segment(new_src, n) for n in ast.parse(new_src).body
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert len(old_fns) > 20, "control: the base was read"
        # MULTICITY1 (2/11, spec section 6) must change these three to write and follow listings.city.
        # BF2 (2/11, spec task 1) must change _check_parsed_fields to refuse or drop unknown parsed keys.
        # DUPUPDATE (2dcc068, 5/11) must change find_potential_duplicates to also compare rented homes (coordinator 06/11).
        allowed_later = {"db/listings.py": {"create_listing", "update_listing", "update_listing_field",
                                            "_check_parsed_fields", "find_potential_duplicates",
                                            # DUPUPDATE2-L1 350ff185 (16/11): _hamming_hex delegates to db.same_home.hamming_hex
                                            # (same result, one implementation). XBROKER2 2D bb01edc0 (17/11): set_listing_status
                                            # calls the rented hook, refresh_listing passes `source` through. XT3 37a56359
                                            # (18/11): set_listing_status queues late leads when a listing goes live.
                                            # LF2 e43fb75b (20/11, Khanh 21/11 "lam luon LF2-LF5"): add_photo_hash also
                                            # queues the photo for its DINOv2 vector (queue write only, errors swallowed).
                                            "_hamming_hex", "set_listing_status", "refresh_listing", "add_photo_hash",
                                            # GROUPPACK ad461ccf 29/11: xoa dau da gap khi huy nhap (SELECT gone truoc DELETE)
                                            "discard_unsubmitted_draft"},
                         # ADMINCFG 07/11: BROADCAST_* đọc từ settings (spec ADMINCFG), so can_broadcast changes.
                         # OFFERNEW 12/11: save_propose_response ghi mốc vào đề xuất từng căn (listing_added_at), spec _spec_offernew.md
                         # XBROKER2 L1 7ddbdcc5 (17/11): can_broadcast loses the ">= 10 listings" gate.
                         # XBROKER2 2A 4e055755 (18/11, owner: xbroker requests have no 60-minute held slot and no
                         # responder cap): hold_slot, propose_refusal, list_requests_for, release_expired_slots each gain
                         # an is-xbroker branch (checked: every hunk is the xbroker test, ordinary requests unchanged).
                         # XT4 fdcd2818 (19/11): request_summary_line prints the property type by its language label.
                         # BTNLOCK 1 b3bed8ba (24/11, merged 01afd585): set_match_consent gains requester_only_if_unset so
                         # a second tap on mresp:connect does not send the invite twice (default False = old behaviour).
                         # NEARMATCH 8b39249f (25/11, merged 40833329, Khanh keeps "about" budget x1.2): request_matching_listings
                         # adds invited near-match homes behind include_invited_near (default False), inventory_refusal
                         # counts an invited broker's near homes, request_criteria reads a renter's budget_approx.
                         # XBROKER2 3a874da1 (26/11, merged 66a0cf52, Khanh 17/11 drops the 60-minute hold):
                         # sync_requirement_change neither promises nor resets 60 minutes on an xbroker request.
                         # SIMFIX 7108cd7d (Khanh 29/11): mark_requirement_changed counts every edit, the 4th is blocked.
                         # FEEBLOCK (Khanh 01/12): _broker_refusal reads db.broker_terms.is_fee_blocked (overdue > 7 days).
                         "db/match.py": {"_broker_refusal", "mark_requirement_changed", "can_broadcast", "save_propose_response", "hold_slot", "propose_refusal",
                                         "list_requests_for", "release_expired_slots", "request_summary_line",
                                         "set_match_consent", "request_matching_listings", "inventory_refusal",
                                         "request_criteria", "sync_requirement_change"}}
        changed = [k for k, v in old_fns.items()
                   if new_fns.get(k) != v and not (k in allowed_later.get(name, set()) and k in new_fns)]
        # CB3 spec section 11: db/match.py may change `_close_notice_rows` and nothing else (spec 8 and 13b: the notice
        # for a broker who is not chosen waits while the request is chosen; brokers with a viewing are not told).
        if name == "db/match.py":
            assert "_close_notice_rows" in new_fns, "the allowed function must still exist"
            changed = [k for k in changed if k != "_close_notice_rows"]
            # LEADPRIO spec section 5: propose_refusal may gain lines inside its `if renter_request:` branch (the
            # priority window refusal) and nothing else: no old line deleted or edited, no line added outside it.
            if "propose_refusal" in changed and "propose_refusal" in new_fns:
                import difflib
                old_lines = old_fns["propose_refusal"].splitlines()
                new_lines = new_fns["propose_refusal"].splitlines()
                branch = next(i for i, line in enumerate(old_lines) if line.strip() == "if renter_request:")
                ops = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes()
                if all(tag == "equal" or (tag == "insert" and i1 > branch) for tag, i1, i2, j1, j2 in ops):
                    changed = [k for k in changed if k != "propose_refusal"]
        assert not changed, f"{name}: changed or removed: {changed}"


# ---- the page ------------------------------------------------------------------------------------------------------

def _fragments(kind, lang, **slots):
    """The fixed words of a text around a slot."""
    marker = "\x00"
    value = prod("renter.renter_text").get(kind, lang, **{k: marker for k in slots})
    return [p.strip() for p in value.split(marker) if len(p.strip()) >= 2]


def test_the_header_shows_three_pills_and_the_hint(app, rw, phone):
    """MOCKB 15/11: mau B drops the three-pill stat row and the section hint; the header is now an avatar + title +
    a sub line "best first - shown/total". Meaning kept: the head still states how many homes are shown out of how
    many were sent, and that the best come first."""
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    head = p.text("[data-offers-head]")
    page = page_of(app, rid)
    summary, texts = page["summary"], page["texts"]
    # MOCKB2 16/11 (a79aaf0b): the sub line names the broker(s): offer_head_sub_one / _many by how many brokers sent homes.
    names = [b["name"] for b in (page.get("brokers") or []) if b and b.get("name")]
    key = "offer_head_sub_many" if len(names) > 1 else ("offer_head_sub_one" if names else "offer_head_sub")
    sub = (texts[key].replace("{n}", str(summary["shown"])).replace("{total}", str(summary["homes"]))
           .replace("{name}", names[0] if names else "").replace("{more}", str(max(len(names) - 1, 0))))
    assert names, "the scene has brokers, so the head must name them"
    assert sub in head, ("sub line", sub, head)
    assert names[0] in head, ("first broker named", names[0], head)
    title = texts["offer_head_title"]
    assert title.split("[[")[0].strip() in head, ("title", title, head)
    assert f"{summary['shown']}/{summary['homes']}" in head, (summary, head)
    assert p.count(".offers-summary") == 0, "the old three-pill row is gone"


def test_the_table_has_a_row_for_each_criterion(app, rw, phone):
    """Rewritten by meaning in RENTERUI3 round 0 (09/11): mock B moves the area (district) and the broker from rows into
    each card's head. Meaning kept: every criterion is on the compare view - a labelled row for price, fit, size,
    rooms, deposit, furnishing, pets, available, and each home's area label and broker name."""
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    p = phone()
    p.open(rid)
    p.to_view("compare")
    p.wait("[data-compare-table]")
    table = p.text("[data-compare-table]")
    for kind in ("offer_row_price", "offer_row_fit", "offer_row_size", "offer_row_rooms",
                 "offer_row_deposit", "offer_row_furnishing", "offer_row_pets", "offer_row_available"):
        assert prod("renter.renter_text").get(kind, "vi") in table, kind
    for home in page["homes"]:
        assert home["area_label"] in table and home["broker_name"] in table, home["key"]
    assert p.count("[data-row-label]") >= 8


def test_the_detail_page_has_no_bottom_button(app, rw, phone):
    rid, _, _ = rw.scene()
    home = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid, tail="/home/" + home, wait=False)
    p.wait("[data-home-page]")
    # Meaning: the detail is a read-only page with no contact/book/compare action at the bottom. The only bottom
    # control allowed is the single choose-this-home toggle (RENTERUI2 Q1), never a second button.
    label = p.main_button()  # also asserts at most one main button
    assert label is None or "Chọn" in label
    assert len(p.visible(".actionbar[data-chrome] .actionbar__btn")) <= 1


def test_the_sheet_names_the_broker_in_unselect_and_shows_the_cheaper_line(app, rw, phone, monkeypatch):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    home = key_for(page, 11_000_000)
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd",
                        lambda listing, *a, **k: 500_000 if (listing.get("parsed") or {}).get("price_vnd") == 11_000_000
                        else None)
    p = phone()
    p.open(rid)
    p.tick(home)
    p.tap(f'[data-home="{home}"]')
    p.wait("[data-home-sheet]")
    assert p.page.locator("[data-home-sheet] [data-home-unselect]").count() == 1
    assert NAMES[L] in p.text("[data-home-sheet]")
    assert p.page.locator("[data-home-sheet] [data-cheaper]").count() == 1
    assert p.page.locator("[data-home-sheet] [data-home-detail]").count() == 1


def test_the_first_screen_shows_who_proposed_and_the_first_price(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    block = p.page.locator("[data-broker]").first
    assert prod("renter.renter_text").money(11, "vi", short=True) in block.inner_text() and NAMES[L] in block.inner_text()
    first_home = block.locator("[data-home]").first
    assert first_home.evaluate("el => el.getBoundingClientRect().bottom") <= 844
