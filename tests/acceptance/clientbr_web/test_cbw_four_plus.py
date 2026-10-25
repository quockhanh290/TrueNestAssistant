"""CLIENTBR-WEB acceptance: the "4PN+" choice means 4 bedrooms or more (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10 (popup, Q2): the "4PN+" chip means FOUR OR MORE bedrooms, the label
prints "4PN+", and the matcher must take 4, 5, 6... bedroom listings for that
client everywhere it is used: the client's matches, "which clients fit this
listing", and the cross-broker inventory.  Spec _spec_clientbr_web.md
section 3.7.

Owner 23/10 (popup, Q6): a count of 4 or more typed on the bot also means
"that many or more": "4PN", "4PN+", "4 phòng ngủ", "4 phòng ngủ trở lên" are
stored "4+", "5PN" is stored "5+" (spec default, same spirit); 1PN, 2PN, 3PN
stay exact.  Q8: old rows stored exactly 4 keep exactly 4 (no migration).

Measured on b4c2be1 (23/10): every bedroom comparison goes through
db/matching._accepts_bedroom (list, now with the MATCHFIX B2 studio branch)
or the exact scalar test in _passes_hard/raw_score, all exact; a client
stored [4] or bedrooms 4 matches only 4-bedroom listings in client_matches,
listing_clients and responder_candidates.  The bot paste reads "4PN",
"4PN+", "từ 4PN", "4 phòng ngủ", "4 phòng ngủ trở lên" as bedrooms 4 with an
empty list, "5PN" and "5PN+" as 5; the bot requirement edit stores [4] for
"cần 4PN" and [5] for "cần 5PN".  Today (db/today.py) does not match
bedrooms at all, so it has no test here.

Stored form (spec 3.7): the "or more" choice is the string "n+" inside
accepted_bedrooms; a plain 4 stays exactly four (old rows only).
"""
import pytest

import db
from db import match as xmatch
from db import matching
from cbw_harness import (CHIP_LABELS, FORM_GROUP, NEW_ROUTE, OTHER, OWNER, SAVE_EDIT,
                         SAVE_NEW, Harness, bedroom_columns, chip_group, last_request,
                         tile_value)

# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.

FOUR_PLUS = "4PN+"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _chip(label):
    return {"chip": label, "group": FORM_GROUP}


def _callbacks(msgs, prefix):
    out = []
    for m in msgs:
        markup = m.get("markup")
        for row in (getattr(markup, "inline_keyboard", None) or []):
            for button in row:
                data = getattr(button, "callback_data", None) or ""
                if data.startswith(prefix):
                    out.append(data)
    return out


def _web_match_ids(h, cid):
    status, body = h.web("GET", f"/api/client/{cid}/matches")
    assert status == 200, (status, body)
    return {item["id"]: item["match_score"] for item in body["items"]}, body["client"]


def _bot_match_ids(h, cid):
    msgs = h.tap(OWNER, f"client:match:{cid}")
    prefix = f"client:send:{cid}:"         # ids hold ":" (cli:..., tg:...)
    return {data[len(prefix):] for data in _callbacks(msgs, prefix)}


def _flats(h, uid=OWNER):
    return {n: h.listing(uid=uid, property_type="apartment", bedrooms=n, district="Hải Châu")
            for n in (3, 4, 5, 6)}


def test_4pn_plus_chip_saves_four_or_more_and_prints_4pn_plus(h):
    before = {c["id"] for c in db.list_clients(OWNER, limit=100)}
    res = h.run_page(NEW_ROUTE, {}, [
        {"type": {"name": "name", "value": "Anh Lớn"}}, _chip(FOUR_PLUS), {"click": SAVE_NEW}])
    post = last_request(res, "POST", "/api/clients")
    assert post is not None, res["requests"]
    # spec 3.7: the chip value is "4+", not 4 (4 stays "exactly four")
    assert post["body"].get("accepted_bedrooms") == ["4+"], post
    new = [c for c in db.list_clients(OWNER, limit=100) if c["id"] not in before]
    assert len(new) == 1, new
    row = db.get_client(new[0]["id"])
    assert row["accepted_bedrooms"] == ["4+"], row
    assert row["bedrooms"] == 4, row          # legacy single number: the smallest count
    body = h.get_client(row["id"])
    assert body.get("accepted_bedrooms") == ["4+"], body
    assert body.get("bedroom_label") == FOUR_PLUS, body
    assert body.get("bedroom_choice_labels") == [FOUR_PLUS], body
    assert tile_value(h.client_page(row["id"])["snapshots"][-1]["html"]) == [FOUR_PLUS]
    chips = chip_group(h.edit_form(row["id"], [])["snapshots"][-1]["html"])
    assert chips == {"Studio": False, "1PN": False, "2PN": False, "3PN": False, FOUR_PLUS: True}, chips
    # labels with other choices: Studio first, then counts, "4PN+" after 4
    two = h.client(name="Chị Hai", accepted_bedrooms=["4+", 2])
    assert h.get_client(two).get("bedroom_label") == "2PN hoặc 4PN+"
    three = h.client(name="Chị Ba", accepted_bedrooms=["4+", "studio", 3])
    assert h.get_client(three).get("bedroom_label") == "Studio, 3PN, 4PN+"


def test_put_accepts_four_plus_and_refuses_bad_or_more_values(h):
    cid = h.client(district="Hải Châu", bedrooms=2)
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": ["4+"]}})
    assert status == 200, (status, body)
    assert db.get_client(cid)["accepted_bedrooms"] == ["4+"]
    for bad, reason in ((["11+"], "out_of_range"), (["0+"], "out_of_range"), (["+"], "not_a_number"),
                        (["4++"], "not_a_number")):
        status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"accepted_bedrooms": bad}})
        assert status == 400, (bad, status, body)
        assert {"field": "accepted_bedrooms", "reason": reason} in (body.get("fields") or []), (bad, body)
    assert db.get_client(cid)["accepted_bedrooms"] == ["4+"]


def test_old_exact_four_client_keeps_exact_four_on_the_form(h):
    # saved before this lane by the bot "4PN" button (clients:fixval:bedrooms:4)
    # or a typed "4PN": exactly four, never widened silently (owner Q8)
    cid = h.client(name="Anh Bốn", district="Hải Châu", bedrooms=4)
    body = h.get_client(cid)
    assert body.get("accepted_bedrooms") == [4] and body.get("bedroom_label") == "4PN", body
    chips = chip_group(h.edit_form(cid, [])["snapshots"][-1]["html"])
    # spec 3.7: a stored value no standard chip expresses shows as one more
    # chip, pressed, after the five standard ones
    assert list(chips) == CHIP_LABELS + ["4PN"], chips
    assert chips["4PN"] is True and chips[FOUR_PLUS] is False, chips
    h.edit_form(cid, [_chip("1PN"), {"click": SAVE_EDIT}])
    assert db.get_client(cid)["accepted_bedrooms"] == [1, 4]


def test_four_plus_matches_4_5_6_on_bot_and_web_in_every_direction(h):
    flats = _flats(h)
    studio = h.listing(property_type="studio", bedrooms=0, district="Hải Châu")
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Rộng", "district": "Hải Châu", "accepted_bedrooms": ["4+"]})
    assert status == 201, (status, body)
    wide = body["id"]
    exact = h.client(name="Anh Đúng", district="Hải Châu", bedrooms=4)

    # 1. the client's matches: web /matches and the bot "Gợi ý tin" list
    web, header = _web_match_ids(h, wide)
    assert set(web) == {flats[4], flats[5], flats[6]}, (web, flats)
    assert studio not in web
    # 4, 5 and 6 bedrooms get the same bedroom points (db/matching.py:331-333)
    assert web[flats[4]] == web[flats[5]] == web[flats[6]], web
    assert _bot_match_ids(h, wide) == set(web)
    # the matches header carries the list and its labels (spec 3.2, 3.7)
    assert header.get("accepted_bedrooms") == ["4+"], header
    assert header.get("bedroom_choice_labels") == [FOUR_PLUS], header
    # an exact-four client still takes only the 4-bedroom flat
    web_exact, _ = _web_match_ids(h, exact)
    assert set(web_exact) == {flats[4]}, web_exact
    assert _bot_match_ids(h, exact) == {flats[4]}

    # 2. "which clients fit this listing": web and the bot lclients screen
    for n, lid in flats.items():
        status, body = h.web("GET", f"/api/listing/{lid}/clients")
        assert status == 200, (status, body)
        web_ids = {item["id"] for item in body["items"]}
        bot_ids = {data[len("client:send:"):-len(":" + lid)]
                   for data in _callbacks(h.tap(OWNER, f"lclients:{lid}"), "client:send:")
                   if data.endswith(":" + lid)}
        assert (wide in web_ids) == (n >= 4), (n, web_ids)
        assert web_ids == bot_ids, (n, web_ids, bot_ids)

    # 3. cross-broker inventory (db/match.py:42, 856; feat_match.py:227, 660)
    theirs = _flats(h, OTHER)
    got = {item["listing"]["id"] for item in matching.responder_candidates(OTHER, db.get_client(wide))["items"]}
    assert got == {theirs[4], theirs[5], theirs[6]}, (got, theirs)
    # the cross-broker summary prints the same label and does not crash on "4+"
    assert xmatch.request_summary_line({"client_id": wide}).startswith(FOUR_PLUS)


def test_bot_4pn_plus_and_web_chip_leave_the_same_row(h):
    bot_row = h.bot_paste_client(OWNER, "Anh Bot cần 4PN+ Hải Châu")
    assert bot_row is not None, h.outbox[-3:]
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Web", "district": "Hải Châu", "accepted_bedrooms": ["4+"]})
    assert status == 201, (status, body)
    web_cols = bedroom_columns(db.get_client(body["id"]))
    bot_cols = bedroom_columns(bot_row)
    assert web_cols["accepted_bedrooms"] == bot_cols["accepted_bedrooms"] == ["4+"], (web_cols, bot_cols)
    assert web_cols["bedrooms"] == bot_cols["bedrooms"] == 4, (web_cols, bot_cols)
    text = h.bot_detail_text(OWNER, bot_row["id"])
    line = next((l for l in text.splitlines() if "Nhu cầu:" in l), "")
    assert line.split("Nhu cầu:", 1)[-1].strip().startswith(FOUR_PLUS), text


def test_bot_or_more_phrases_read_as_four_plus(h):
    # spec 3.7: these phrases say "or more" in words
    for text in ("Anh Một cần 4 phòng ngủ trở lên Hải Châu",
                 "Anh Hai cần từ 4PN Hải Châu",
                 "Anh Ba cần ít nhất 4PN Hải Châu"):
        row = h.bot_paste_client(OWNER, text)
        assert row is not None, (text, h.outbox[-3:])
        assert row["accepted_bedrooms"] == ["4+"] and row["bedrooms"] == 4, (text, bedroom_columns(row))


def test_bot_typed_count_from_4_reads_or_more_and_1_to_3_stay_exact(h):
    # owner Q6: a plain "4PN" or "4 phòng ngủ" means four or more; spec default
    # for "5PN" is five or more ("5+", label "5PN+"); 1PN-3PN stay exact
    for text, want, label in (("Anh Bốn cần 4PN Hải Châu", ["4+"], "4PN+"),
                              ("Anh Năm cần 4 phòng ngủ Hải Châu", ["4+"], "4PN+"),
                              ("Anh Sáu cần 5PN Hải Châu", ["5+"], "5PN+"),
                              ("Chị Ba cần 3PN Hải Châu", [3], "3PN"),
                              ("Chị Một cần 1PN Hải Châu", [1], "1PN")):
        row = h.bot_paste_client(OWNER, text)
        assert row is not None, (text, h.outbox[-3:])
        got = h.get_client(row["id"])
        assert got.get("accepted_bedrooms") == want, (text, got)
        assert got.get("bedroom_label") == label, (text, got)
    # the bot requirement edit reads the same way (one shared reader)
    cid = h.client(name="Chị Sửa", district="Hải Châu", accepted_bedrooms=[2])
    assert h.bot_edit_requirements(OWNER, cid, "cần 4PN")["accepted_bedrooms"] == ["4+"]
    assert h.bot_edit_requirements(OWNER, cid, "cần 5PN")["accepted_bedrooms"] == ["5+"]
    assert h.bot_edit_requirements(OWNER, cid, "cần 2PN")["accepted_bedrooms"] == [2]
    # a typed "5PN" client takes 5 and 6 bedrooms, not 4, on the web and the bot
    flats = _flats(h)
    five = h.bot_paste_client(OWNER, "Anh Bảy cần 5PN Hải Châu")
    web, _ = _web_match_ids(h, five["id"])
    assert set(web) == {flats[5], flats[6]}, (web, flats)
    assert _bot_match_ids(h, five["id"]) == set(web)


def test_matches_page_prints_4pn_plus_in_the_need_chips(h):
    h.listing(property_type="apartment", bedrooms=5, district="Hải Châu")
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Rộng", "district": "Hải Châu", "accepted_bedrooms": ["4+"]})
    assert status == 201, (status, body)
    html = h.run_page("/clients/:id/matches", {"id": body["id"]}, [])["snapshots"][-1]["html"]
    # pages-more.js:61-67 needTags prints one chip per choice; "4+" must read
    # "4PN+" (server label, spec 3.2), never bedLabel's "4+PN"
    assert FOUR_PLUS in html, html[-1500:]
    assert "4+PN" not in html, html[-1500:]