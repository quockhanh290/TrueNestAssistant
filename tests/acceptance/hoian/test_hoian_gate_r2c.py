"""HOIAN acceptance, gate round 2c (24/10/2026). Codex must not edit this file (R21).
Synthetic texts only.

N7 (regression, corpus): a ward the text names inside the district it also names
    keeps the ward, as on main: "Hòa Xuân, Cẩm Lệ" is (Cẩm Lệ, Hòa Xuân) on
    0db6ccc; round 2 client_rules.client_area replaces it with (Cẩm Lệ, None)
    because the client reader returned no district. 43 of the 9,960 RID posts
    read this way lose the ward (and with it the Hòa Vang part of the new ward).
N7 guard (R17, coordinator to confirm): "Liên Chiểu" written as the district is
    not also stored as the new ward of the same name (a homonym), so the client
    does not match the Hòa Vang communes of that new ward. Green on round 2, red
    on 0db6ccc. Keep it green while fixing N5 and N7.
Q9 (coordinator ruling 24/10): one shared function, two wordings: future tense on
    the confirm screen and the parse reply ("em sẽ lưu khách ..."), past tense
    after the save ("em đã lưu khách, không lọc khu ..."), bot = web.
"""
import pytest

import db
from decided_harness import (bot_paste_decided, decided_text, note_lines, set_pronoun,
                             web_notes, web_paste_decided)
from hoian_harness import PHONE, UID, bot_paste, fold, fresh_db

WEB = UID + 1300

N7_TEXTS = ["Hòa Xuân, Cẩm Lệ", "đường Nguyễn Phước Lan, Hòa Xuân, Cẩm Lệ"]


def _stored(path, text, monkeypatch):
    if path == "bot":
        set_pronoun(UID)
        _c, reply, errors, rows = bot_paste(UID, text, monkeypatch)
        assert rows, (reply, errors)
        row = db.get_client(rows[0]["id"])
    else:
        _p, status, created = web_paste_decided(WEB, text)
        assert status == 201, created
        row = db.get_client(created["id"])
    return row.get("district"), row.get("ward")


@pytest.mark.parametrize("path", ["bot", "web"])
@pytest.mark.parametrize("place", N7_TEXTS, ids=["ward_district", "street_ward_district"])
def test_hoian_n7_named_ward_in_named_district_kept(place, path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr", monkeypatch)
    # 0db6ccc (main): (Cẩm Lệ, Hòa Xuân), measured by the gate.
    assert got == ("Cẩm Lệ", "Hòa Xuân"), got  # PINNED: red on the round 2 lane


@pytest.mark.parametrize("path", ["bot", "web"])
def test_hoian_n7_guard_district_homonym_not_stored_as_ward(path, fresh_db, monkeypatch):
    # R17 guard: green on the round 2 lane, red on 0db6ccc (ward "Liên Chiểu").
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN khu vực Liên Chiểu dưới 10tr", monkeypatch)
    assert got == ("Liên Chiểu", None), got


def test_hoian_q9_before_save_future_bot_equals_web(fresh_db, monkeypatch):
    text = decided_text("Hội An")
    confirm, _reply, _e, _rows = bot_paste_decided(UID, text, monkeypatch)
    parsed, _s, _c = web_paste_decided(WEB, text)
    bot_lines = [l for l in note_lines(confirm, "Hội An") if "danh muc" in fold(l)]
    web_lines = [s for s in web_notes([parsed], "Hội An", text) if "danh muc" in fold(s)]
    assert bot_lines and web_lines, (confirm, parsed)
    for line in bot_lines + web_lines:
        assert "se luu" in fold(line) and "da luu" not in fold(line), line
    assert bot_lines[0] == web_lines[0], (bot_lines, web_lines)


def test_hoian_q9_after_save_past_bot_equals_web(fresh_db, monkeypatch):
    text = decided_text("Hội An")
    _confirm, reply, _e, rows = bot_paste_decided(UID, text, monkeypatch)
    assert rows, reply
    _parsed, status, created = web_paste_decided(WEB, text)
    assert status == 201, created
    bot_lines = [l for l in note_lines(reply, "Hội An") if "danh muc" in fold(l)]
    web_lines = [s for s in web_notes([created], "Hội An", text) if "danh muc" in fold(s)]
    assert bot_lines and web_lines, (reply, created)
    for line in bot_lines + web_lines:
        assert "da luu khach" in fold(line) and "se luu" not in fold(line), line  # PINNED
    assert bot_lines[0] == web_lines[0], (bot_lines, web_lines)
