"""HOIAN acceptance, owner decisions 23/10/2026, mini app and bot = web.

Written by the gate (round 0b, base f01dfb2). Codex must not edit this file (R21).
All web calls go through the real HTTP server (parity_helpers.web_call).
The note may arrive in the parse response or the create response, under any
key: the tests read every string the mini app received (decided_harness.web_notes).
Q7: the area sentence is one shared sentence, the same on bot and web.
"""
import pytest

from decided_harness import (bot_paste_decided, decided_text, note_lines, plain,
                             set_pronoun, uses_pronoun, web_notes, web_paste_decided)
from hoian_harness import UID, fold, fresh_db
from parity_helpers import web_call

WEB = UID + 300


@pytest.mark.parametrize("place", ["Hội An", "Điện Bàn"])
def test_hoian_q1_web_paste_saves_without_area_and_tells(place, fresh_db):
    text = decided_text(place)
    parsed, status, created = web_paste_decided(WEB, text)
    assert status == 201, created  # PINNED: red on f01dfb2 (400 bad_field ward)
    client = created["client"]
    assert (client.get("district"), client.get("ward")) == (None, None), client
    notes = web_notes([parsed, created], place, text)
    assert notes, (parsed, created)
    assert any(uses_pronoun(n) for n in notes), notes


def test_hoian_q1_web_direct_ward_is_saved_without_area_and_told(fresh_db):
    set_pronoun(WEB)
    status, body = web_call("POST", "/api/clients", {"name": "Minh", "ward": "Hội An"}, WEB)
    assert status == 201, body  # PINNED: red on f01dfb2 (400 not_in_catalog)
    assert (body["client"].get("district"), body["client"].get("ward")) == (None, None), body
    notes = web_notes([body], "Hội An", "")
    assert any(uses_pronoun(n) for n in notes), body
    # Same rule on the edit route (PUT /api/client/{id}, webapp/server.py:357-359).
    cid = body["id"]
    status, body = web_call("PUT", f"/api/client/{cid}", {"fields": {"ward": "Hội An"}}, WEB)
    assert status == 200, body
    status, read = web_call("GET", f"/api/client/{cid}", None, WEB)
    client = read.get("client", read)
    assert (client.get("district"), client.get("ward")) == (None, None), read
    assert any(uses_pronoun(n) for n in web_notes([body], "Hội An", "")), body


def test_hoian_guard_web_junk_area_still_refused(fresh_db):
    # R17 guard, green on f01dfb2: free words are not an area (tests/test_write_routes_more.py:115).
    set_pronoun(WEB)  # SEC1 decision 12: creates the brokers row a web write now needs
    status, body = web_call("POST", "/api/clients", {"name": "Minh", "ward": "zzz"}, WEB)
    assert status == 400 and body.get("field") == "ward", body


@pytest.mark.parametrize("place", ["Hội An", "Điện Bàn"])
def test_hoian_q7_bot_and_web_show_the_same_area_sentence(place, fresh_db, monkeypatch):
    text = decided_text(place)
    confirm, reply, _errors, _rows = bot_paste_decided(UID, text, monkeypatch)
    parsed, _status, created = web_paste_decided(WEB, text)
    bot_lines = note_lines(confirm + "\n" + reply, place)
    notes = [plain(n) for n in web_notes([parsed, created], place, text)]
    # Today the bot never names the place and the web names it only as a field value.
    assert any(n and n in line for n in notes for line in bot_lines), (bot_lines, notes)  # PINNED: red on f01dfb2


def test_hoian_q2_web_hoian_or_danang_is_saved_as_all_danang(fresh_db):
    _parsed, status, created = web_paste_decided(WEB, decided_text("Hội An hoặc Đà Nẵng"))
    assert status == 201, created  # PINNED: red on f01dfb2
    client = created["client"]
    assert (client.get("district"), client.get("ward")) == (None, None), client


@pytest.mark.parametrize("place, district", [
    ("An Thượng", "Ngũ Hành Sơn"), ("Bạch Đằng", "Hải Châu"), ("Phước Mỹ", "Sơn Trà"),
    ("Phước Ninh", "Hải Châu"), ("Hoàng Sa", "Sơn Trà")])
def test_hoian_q4_q5_web_named_area_is_saved_under_its_district(place, district, fresh_db):
    """Cập nhật 17/11 theo V6.5 981e8846: An Thượng / Bạch Đằng đứng riêng -> các phường trong 5 km, không quận (bot = web,
    cùng tập với test_hoian_decided_bot.LANDMARK_5KM). Harness web nay gửi accepted_areas như form."""
    from decided_harness import LANDMARK_5KM
    _parsed, status, created = web_paste_decided(WEB, decided_text(place))
    if place in LANDMARK_5KM:
        client = created["client"]
        assert status == 201 and client.get("district") is None and client.get("ward") is None, created
        assert set(client.get("accepted_areas") or []) == set(LANDMARK_5KM[place]), created
        return
    assert status == 201 and created["client"].get("district") == district, created  # PINNED
    assert fold(created["client"].get("ward")) != "hoang sa", created
