"""CLIENTREAD2 C (Khanh 28/11): the client keeps other contacts, preferred buildings and refused buildings;
the v3 detail shows them and the v3 form edits them; the bot paste saves them too."""
import sqlite3
from pathlib import Path

import pytest

from core import config
import db
from broker_clients.feat_clients import parse_client_freetext
from webapp import api_clients_deals as api

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (Path(__file__).parent / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8")
BROKER = 7282
SHORT = ("Cần thuê căn 2PN, ngân sách 15-17tr. Liên hệ Telegram: @VallisaYoung.\n"
         "Các tòa ưu tiên: Sun Ponte, The Filmore.\n"
         "Không quan tâm đến: Sam Towers, Hiyori.")


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    path = str(tmp_path / "clientread3.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "cr3", "Clientread3")
    return path


def test_bot_paste_saves_contacts_and_preferred(fresh_db):
    req = parse_client_freetext(SAMPLE)["requirements"]
    cid = db.create_client(BROKER, name="Vallisa", requirements=req)
    c = db.get_client(cid)
    assert c["contacts"] == ["Telegram @VallisaYoung", "Facebook Messenger"]
    assert c["preferred_buildings"][:3] == ["Panoma", "Sun Ponte", "Masteri Rivera"]


def test_detail_returns_the_three_lists(fresh_db):
    req = parse_client_freetext(SAMPLE)["requirements"]
    cid = db.create_client(BROKER, name="Vallisa", requirements=req)
    out, status = api.get_client_api(BROKER, cid)
    assert status == 200
    assert out["contacts"] == ["Telegram @VallisaYoung", "Facebook Messenger"]
    assert "Monarchy" in out["preferred_buildings"]
    assert out["excluded_buildings"] == ["Sam Towers", "Hiyori"]


def test_form_create_uses_what_the_broker_kept(fresh_db):
    out, status = api.create_client_api(BROKER, {
        "name": "Vallisa", "requirements_raw": SHORT, "contacts": "Telegram @VallisaYoung",
        "preferred_buildings": "Sun Ponte\nThe Filmore", "excluded_buildings": ""})
    assert status == 201, out
    c = out["client"]
    assert c["contacts"] == ["Telegram @VallisaYoung"]
    assert c["preferred_buildings"] == ["Sun Ponte", "The Filmore"]
    assert c["excluded_buildings"] == []           # cleared by the broker: not read again from the paste


def test_form_create_without_the_fields_reads_the_paste(fresh_db):
    out, status = api.create_client_api(BROKER, {"name": "Vallisa", "requirements_raw": SHORT})
    assert status == 201, out
    assert out["client"]["excluded_buildings"] == ["Sam Towers", "Hiyori"]
    assert out["client"]["contacts"] == ["Telegram @VallisaYoung"]
    assert out["client"]["preferred_buildings"] == ["Sun Ponte", "The Filmore"]


def test_edit_buildings_keeps_area_exclusions(fresh_db):
    cid = db.create_client(BROKER, name="Lan", requirements={
        "max_price": 10_000_000, "excluded_areas": [{"district": "Liên Chiểu"}, {"building": "Hiyori"}]})
    out, status = api.update_client_api(BROKER, cid, {"excluded_buildings": "Sam Towers\nHiyori Aqua",
                                                      "contacts": "Zalo 0905123456"})
    assert status == 200, out
    c = db.get_client(cid)
    assert c["excluded_areas"] == [{"district": "Liên Chiểu"}, {"building": "Sam Towers"},
                                   {"building": "Hiyori Aqua"}]
    assert c["contacts"] == ["Zalo 0905123456"]
    assert set(out["updated"]) == {"excluded_areas", "contacts"}


def test_edit_clears_lists(fresh_db):
    cid = db.create_client(BROKER, name="Lan", requirements={"contacts": ["Zalo 1"], "preferred_buildings": ["A"],
                                                             "excluded_areas": [{"building": "B"}]})
    out, status = api.update_client_api(BROKER, cid, {"contacts": "", "preferred_buildings": "",
                                                      "excluded_buildings": ""})
    assert status == 200, out
    c = db.get_client(cid)
    assert (c["contacts"], c["preferred_buildings"], c["excluded_areas"]) == ([], [], [])


def test_too_long_item_is_a_field_error(fresh_db):
    cid = db.create_client(BROKER, name="Lan", requirements={})
    out, status = api.update_client_api(BROKER, cid, {"preferred_buildings": "x" * 81})
    assert status == 400 and "preferred_buildings" in str(out)


def test_old_database_gets_the_columns(tmp_path, monkeypatch):
    path = str(tmp_path / "old.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    with sqlite3.connect(path) as conn:
        conn.execute("ALTER TABLE clients DROP COLUMN contacts")
        conn.execute("ALTER TABLE clients DROP COLUMN preferred_buildings")
    db.init_db()
    with sqlite3.connect(path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
    assert {"contacts", "preferred_buildings"} <= cols


def test_v3_form_and_detail_name_the_fields():
    form = (ROOT / "webapp/static/v3/pages-forms-client.js").read_text(encoding="utf-8")
    detail = (ROOT / "webapp/static/v3/pages-clients.js").read_text(encoding="utf-8")
    for name in ("contacts", "preferred_buildings", "excluded_buildings"):
        assert "name: '%s'" % name in form
    for label in ("Liên hệ khác", "Tòa ưu tiên", "Không nhận"):
        assert label in detail
    assert "bạn" not in form.lower() + detail.lower()
