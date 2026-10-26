"""GROUPE item C1: pasting a client description reads and shows everything that was typed
(pets, move-in date, lease length, the real name), and saves it; bot = mini app.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), real paths, fresh temp DB:
  - POST /api/clients/parse and the bot paste (clients:addmode:paste) share one reader,
    db.client_rules.read_client_requirements. For "... dọn vào 15/11, có nuôi mèo, thuê 12
    tháng" it returns bedrooms, max_price, district, move_in_date and NOTHING for pets and
    lease_months; the bot confirm screen (feat_clients._paste_confirm_text :360-381) has
    lines for Tên, SĐT, Phòng, Ngân sách, Khu vực, Dọn vào, Độ gấp and none for pets or
    lease; after "✅ Đúng rồi" the client row has pets "" and lease_months None.
  - db.client_rules.parse_client_extras (:493-509) reads pets and lease_months and has
    no caller in the paste path (docs/reviews/bot-ux-review-2026-10-24.md 4.1).
  - names: "Khách Hàn tên Kim ..." -> "Khách Hàn Tên"; "Khách Nga 2 người ..." ->
    "Khách Nga Người".
Tests check data fields and keywords, never whole sentences. Dates come from the text
(a 15/11 move-in is the next 15 November; the test reads the year back from the parse).
"""
import pytest

from ge_harness import OWNER, XF, GCHarness, to_user

POST = ("Khách Hàn tên Kim 0905111222 cần 2PN dưới 15tr ở Sơn Trà, dọn vào 15/11, "
        "có nuôi mèo, thuê 12 tháng, gấp")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _parse(h, text):
    status, body = h.web("POST", "/api/clients/parse", {"text": text})
    assert status == 200, body
    fields = body["fields"]
    merged = dict(fields.get("requirements") or {})
    merged.update({k: v for k, v in fields.items() if k != "requirements"})
    return fields, merged


def _paste(h, text):
    h.tap(OWNER, "clients:addmode:paste")
    return to_user(h.text(OWNER, text))


def test_parse_reads_pets_and_lease_months(h):
    _fields, m = _parse(h, POST)
    assert "mèo" in str(m.get("pets") or "").lower(), m
    assert m.get("lease_months") == 12, m


def test_bot_confirm_summary_shows_pets_and_lease(h):
    out = _paste(h, POST)
    text = out[-1]["text"]
    assert "mèo" in text.lower(), text
    # the phone (0905111222) holds "12" too: strip it so only a lease line can match
    assert "12" in text.replace("0905111222", ""), text


def test_one_tap_saves_pets_lease_and_move_in_like_the_parse(h):
    _fields, parsed = _parse(h, POST)
    _paste(h, POST)
    h.tap(OWNER, "clients:pasteok")
    import db
    rows = db.list_clients(OWNER, limit=10)
    assert len(rows) == 1, rows
    row = rows[0]
    assert "mèo" in str(row.get("pets") or "").lower(), row
    assert row.get("lease_months") == 12 == parsed.get("lease_months"), row
    assert row.get("move_in_date") == parsed.get("move_in_date"), (row, parsed)


def test_real_name_after_the_word_ten(h):
    fields, _ = _parse(h, POST)
    assert fields["name"].strip() == "Kim", fields["name"]
    out = _paste(h, POST)
    assert "Kim" in out[-1]["text"] and "Hàn Tên" not in out[-1]["text"], out[-1]["text"]


def test_people_count_is_not_part_of_the_name(h):
    fields, _ = _parse(h, "Khách Nga 2 người 0905111333 cần 1PN dưới 10tr Hải Châu")
    assert "người" not in fields["name"].lower(), fields["name"]
    assert fields["name"].strip(), fields


@pytest.mark.parametrize("text", [
    "Chị Lan 0901234567 cần 2PN dưới 15tr ở Sơn Trà, không nuôi mèo",
    "Chị Lan 0901234567 cần 2PN dưới 15tr ở Sơn Trà, không có chó",
    "Chị Lan 0901234567 cần 2PN dưới 15tr ở Sơn Trà, nhà không cho nuôi mèo",
])
def test_a_negated_pet_is_never_stored_as_a_pet(h, text):
    """Must-stay-empty probes (R17): green on main because nothing is read; they stay green
    after the lane, so reading pets cannot turn 'không nuôi mèo' into a cat."""
    _fields, m = _parse(h, text)
    assert not m.get("pets"), m


def test_move_in_date_of_the_paste_is_already_read(h):
    """Control (green on main): the move-in date reaches parse, confirm screen and row."""
    _fields, m = _parse(h, POST)
    assert m.get("move_in_date"), m
    out = _paste(h, POST)
    assert "15/11" in out[-1]["text"], out[-1]["text"]
