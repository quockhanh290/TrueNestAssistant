"""HOIAN acceptance, gate round 2 (24/10/2026): owner rulings of 24/10 that had no
test yet. Codex must not edit this file (R21). Synthetic texts only.

R1 (ruling 24/10): a district the client names wins over the street Hoàng Sa;
   Hoàng Sa gives Sơn Trà only when no district is named.
R2 (ruling 24/10): the area sentence is shown on the confirm screen before the
   save, so it never says the client was already saved ("đã lưu").
R3 (ruling 24/10, bot = mini app): the mini app Add-client save shows the
   shared sentence the server returns. The real mini app files run in node
   (tests/err1_site_driver.py); the fetch reply is the real POST /api/clients
   answer of the server for the same broker.
"""
import pytest

import db
import db.matching as matching
import err1_site_driver as drv
from decided_harness import bot_paste_decided, decided_text, set_pronoun, web_paste_decided
from hoian_harness import PHONE, UID, bot_paste, fold, fresh_db
from parity_helpers import web_call

WEB = UID + 900
DISTRICTS = ("Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Thanh Khê")


@pytest.fixture
def stock(fresh_db):
    out = {}
    for uid in (UID, WEB):
        set_pronoun(uid)
        db.set_tier(uid, "pro")
        out[uid] = {d: db.create_listing(uid, status="submitted", photo_file_ids=["p1"],
                                         parsed={"price_vnd": 8_000_000, "bedrooms": 2,
                                                 "district": d})
                    for d in DISTRICTS}
    return out


def _bot_got(text, monkeypatch, stock):
    _c, reply, errors, rows = bot_paste(UID, text, monkeypatch)
    assert rows, (reply, errors)
    ids = {i["listing"]["id"] for i in matching.client_matches(UID, rows[0])["items"]}
    return {d for d, lid in stock[UID].items() if lid in ids}


def _web_got(text, stock):
    _parsed, status, created = web_paste_decided(WEB, text)
    assert status == 201, created
    code, body = web_call("GET", f"/api/client/{created['id']}/matches", None, WEB)
    assert code == 200, body
    ids = {i["id"] for i in body["items"]}
    return {d for d, lid in stock[WEB].items() if lid in ids}


R1_CASES = [("Hải Châu, gần đường Hoàng Sa", {"Hải Châu"}),
            ("Ngũ Hành Sơn, đường Hoàng Sa", {"Ngũ Hành Sơn"})]


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("place, wanted", R1_CASES, ids=["hai_chau", "ngu_hanh_son"])
def test_hoian_r1_named_district_wins_over_hoang_sa(place, wanted, path, stock, monkeypatch):
    text = f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr"
    got = _bot_got(text, monkeypatch, stock) if path == "bot" else _web_got(text, stock)
    assert got == wanted, (place, sorted(got))  # PINNED: red on 0db6ccc


def test_hoian_r1_guard_bare_hoang_sa_is_son_tra(stock, monkeypatch):
    # R17 guard: no district named -> Sơn Trà (Q5).
    got = _bot_got(f"Chị Lan {PHONE} cần thuê 2PN gần đường Hoàng Sa dưới 10tr", monkeypatch, stock)
    assert got == {"Sơn Trà"}, sorted(got)


def test_hoian_r2_confirm_and_parse_sentence_not_already_saved(stock, monkeypatch):
    confirm, _reply, _e, _rows = bot_paste_decided(UID, decided_text("Hội An"), monkeypatch)
    confirm_lines = [l for l in confirm.splitlines() if "hoi an" in fold(l) and "khu vuc:" not in fold(l)]
    parsed, _s, _c = web_paste_decided(WEB, decided_text("Hội An"))
    parse_notes = [v for v in parsed.values() if isinstance(v, str) and "hoi an" in fold(v)]
    assert confirm_lines and parse_notes, (confirm, parsed)
    assert not [l for l in confirm_lines + parse_notes if "da luu" in fold(l)], (confirm_lines, parse_notes)  # PINNED


def test_hoian_r3_miniapp_add_client_shows_shared_sentence(stock):
    status, body = web_call("POST", "/api/clients",
                            {"name": "Minh", "ward": "Hội An", "bedrooms": 2,
                             "budget_max": 10_000_000}, WEB)
    assert status == 201, body
    notes = [v for v in body.values() if isinstance(v, str) and "hoi an" in fold(v)]
    assert notes, body  # the server sends the shared sentence (decided_web q1)
    script = """
h.mount('/clients/new'); await h.settle();
h.type('input[name="name"]', 'Minh'); h.main(); await h.settle();
return h.text('body');"""
    res = drv.run_cases([{"id": "r3", "replies": {"POST /api/clients": [201, body]}, "script": script}],
                        chunks=1)["r3"]
    assert not res.get("error"), res.get("error")
    page = " ".join(str(res.get(k) or "") for k in ("where", "text", "toast"))
    assert notes[0] in page, page[:800]  # PINNED: red on 0db6ccc
