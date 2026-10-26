"""GROUPD item C6: the client's language is stored and read from the paste.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), probe through the real paths:
  - the clients table has no language column (db/core.py:95-122; columns on a
    fresh DB: accepted_areas ... ward, no language);
  - bot paste "English client, 2br near beach, budget 600 usd" (Thêm khách ->
    paste -> clients:pasteok) saves bedrooms 2, budget_max 15,600,000,
    accepted_areas Sơn Trà + Ngũ Hành Sơn, requirements_raw = the text, and no
    language (feat_clients.py:836-840 create_client has no language argument);
  - POST /api/clients/parse returns fields name, phone, requirements,
    area_outside, requirements_raw, urgency: no language
    (db/client_rules.py:300 read_client_requirements);
  - the bot client card (feat_clients.py:1123 _client_detail_text) has no
    language line.
Spec: _spec_groupd.md part 2 (LANG-1). Owner questions Q1 and Q2 of the spec:
the tests follow the proposed answers (A).
"""
import json
import sqlite3
from contextlib import closing

import pytest

import db
from gd_harness import (LANG_COLUMN, OTHER, OWNER, XF, Harness, client_columns,
                        bot_paste_save, language_of, make_client, newest_client,
                        texts)

EN_TEXT = "English client, 2br near beach, budget 600 usd"
EN_TEXT_2 = "Hi, I am looking for a 1 bedroom apartment in Son Tra, budget 400 usd per month"
VI_TEXT = "chị Lan 0905123456 cần 2PN Sơn Trà dưới 12tr"
VI_PLAIN = "can thue can 2pn son tra tam 10tr"
KO_TEXT = "투룸 아파트 찾고 있어요 Son Tra 12tr"
RU_TEXT = "Ищу квартиру с двумя спальнями, бюджет 600 usd"
ZH_TEXT = "我想租两室公寓 预算 600 usd"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    yield harness
    harness.close()


# --------------------------------------------------------------- storage
def test_fresh_database_has_client_language_column(h):
    assert LANG_COLUMN in client_columns(), sorted(client_columns())


def test_migration_adds_language_and_old_clients_are_unknown(h):
    """An existing database (no column) gets it on start; old rows = unknown."""
    with closing(db.connect()) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
        if LANG_COLUMN in cols:
            conn.execute(f"ALTER TABLE clients DROP COLUMN {LANG_COLUMN}")
            conn.commit()
    cid = db.create_client(OWNER, name="Old Client", phone="0905000111", status="new",
                           requirements={"bedrooms": 2.0})
    db.init_db()
    assert LANG_COLUMN in client_columns(), sorted(client_columns())
    assert language_of(cid) is None
    assert db.get_client(cid)["name"] == "Old Client"


# ---------------------------------------------------------------- reader
@pytest.mark.parametrize("text,lang", [
    (EN_TEXT, "en"), (EN_TEXT_2, "en"), (VI_TEXT, "vi"),
    (KO_TEXT, "ko"), (RU_TEXT, "ru"), (ZH_TEXT, "zh"),
])
def test_shared_reader_reads_the_client_language(text, lang):
    from db import client_rules
    assert client_rules.read_client_requirements(text).get("language") == lang


def test_reader_never_calls_vietnamese_without_accents_english():
    from db import client_rules
    got = client_rules.read_client_requirements(VI_PLAIN)
    assert "language" in got, sorted(got)
    assert got["language"] in ("vi", None), got["language"]


def test_control_english_paste_still_reads_bedrooms_and_usd():
    """Control (green on main): READER-EN keeps working."""
    from db import client_rules
    got = client_rules.read_client_requirements(EN_TEXT)
    assert got.get("bedrooms") == 2 and got.get("max_price") == 15_600_000, got


# ---------------------------------------------------------------- bot paste
def test_bot_paste_of_english_lead_saves_english(h):
    cid = bot_paste_save(h, EN_TEXT)
    assert language_of(cid) == "en"
    c = db.get_client(cid)
    assert c.get(LANG_COLUMN) == "en", {k: c.get(k) for k in (LANG_COLUMN, "name")}


def test_bot_paste_of_vietnamese_lead_saves_vietnamese(h):
    cid = bot_paste_save(h, VI_TEXT)
    assert language_of(cid) == "vi"


def test_control_bot_paste_of_english_lead_saves_the_needs(h):
    """Control (green on main): the C6 needs part already passes."""
    cid = bot_paste_save(h, EN_TEXT)
    c = db.get_client(cid)
    assert c["budget_max"] == 15_600_000 and c["bedrooms"] == 2.0, c


# ---------------------------------------------------------------- web
def test_web_parse_returns_the_language(h):
    s, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": EN_TEXT})
    assert s == 200, body
    assert body["fields"].get("language") == "en", body["fields"]


@pytest.mark.parametrize("text", [EN_TEXT, VI_TEXT, KO_TEXT])
def test_bot_paste_and_web_parse_agree_on_language(h, text):
    s, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert s == 200, body
    cid = bot_paste_save(h, text)
    assert language_of(cid) == body["fields"].get("language")
    assert language_of(cid) in ("en", "vi", "ko")


def test_web_create_reads_language_from_the_pasted_needs(h):
    """POST /api/clients without "language": read from requirements_raw (spec 2.3)."""
    s, body = h.web("POST", "/api/clients", {"name": "Web English", "phone": "0905222333",
                                              "requirements_raw": EN_TEXT, "bedrooms": 2})
    assert s in (200, 201), body
    assert language_of(body["id"]) == "en"


def test_web_create_keeps_a_given_language(h):
    s, body = h.web("POST", "/api/clients", {"name": "Web Korean", "phone": "0905222334",
                                              "requirements_raw": "gần biển", "language": "ko"})
    assert s in (200, 201), body
    assert language_of(body["id"]) == "ko"


def test_web_create_refuses_an_unknown_language_with_vietnamese_reason(h):
    before = newest_client()
    s, body = h.web("POST", "/api/clients", {"name": "Web Bad", "phone": "0905222335",
                                              "requirements_raw": "gần biển", "bedrooms": 2,
                                              "language": "xx"})
    assert s == 400, body
    assert body.get("error_vi") and "ngôn ngữ" in body["error_vi"].lower(), body
    assert newest_client() == before


def test_web_client_detail_returns_language(h):
    cid = make_client(language="en")
    s, body = h.web("GET", f"/api/client/{cid}")
    assert s == 200, body
    c = body.get("client", body)
    assert c.get("language") == "en", sorted(c)


def test_mini_app_paste_box_sequence_saves_the_language(h):
    """The calls the Thêm khách paste box makes (pages-forms.js:86-113): parse,
    then POST /api/clients with the filled fields, requirements_raw = the
    pasted text (main: parse returns it whole). The node runner cannot render
    the box (insertAdjacentHTML is a stub), so the screen half of the mini app
    is tested on /send/review and /clients/:id."""
    s, parsed = h.web("POST", "/api/clients/parse", {"kind": "client", "text": EN_TEXT})
    assert s == 200, parsed
    f = parsed["fields"]
    assert f["requirements_raw"] == EN_TEXT, f
    s, body = h.web("POST", "/api/clients", {"name": f["name"], "phone": "0905333444",
                                              "requirements_raw": f["requirements_raw"],
                                              "bedrooms": 2})
    assert s in (200, 201), body
    assert language_of(body["id"]) == "en"


# ---------------------------------------------------------------- shown
def test_bot_client_card_shows_known_language(h):
    cid = make_client(language="en")
    out = texts(h.tap(OWNER, f"client:{cid}:0:a:a"))
    card = out[-1]
    assert "Ngôn ngữ" in card and "English" in card, card


def test_control_bot_client_card_has_no_language_line_when_unknown(h):
    cid = make_client()
    card = texts(h.tap(OWNER, f"client:{cid}:0:a:a"))[-1]
    assert "Ngôn ngữ" not in card, card


def test_mini_app_client_page_shows_known_language(h):
    cid = make_client(language="en")
    res = h.run_page("/clients/:id", {"id": cid}, [])
    html = res["snapshots"][-1]["html"]
    assert "English" in html, html[:2000]


def test_control_other_broker_cannot_read_my_client(h):
    cid = make_client(language=None)
    s, body = h.web("GET", f"/api/client/{cid}", uid=OTHER)
    assert s in (403, 404), body
