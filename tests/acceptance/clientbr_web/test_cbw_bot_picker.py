"""CLIENTBR-WEB acceptance: the bot bedroom fix buttons are the web choices (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10 (popup, Q7): when the broker fixes a pasted client's bedrooms on
the bot, the buttons are exactly the five web choices (Studio, 1PN, 2PN, 3PN,
4PN+), several can be chosen like the web chips, and the saved row equals the
row the web saves.  Spec _spec_clientbr_web.md section 3.8.

Measured on b4c2be1 (23/10): "Có chỗ chưa đúng" -> "Phòng" opens
feat_clients._paste_choice_page (feat_clients.py:2124-2138): one choice per
row, Studio, 1PN, 2PN, 3PN on page 1 and 4PN, 5PN+, Bỏ chọn on page 2, plus
"Quay lại"; one tap sets the single number (clients:fixval:bedrooms:<n>,
feat_clients.py:1028-1032) and goes straight back to the summary, so only
one choice can be kept, 4PN means exactly 4 and 5PN+ exactly 5.

Tests tap buttons by their label, never by a callback string, so the
callback names are free.  A chosen button shows "✓ " before its label.
"""
import re

import pytest

import db
from cbw_harness import CHIP_LABELS, OWNER, Harness, bedroom_columns, chip_group

# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.

DONE = "✅ Xong"
TICK = "✓ "


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _buttons(msg):
    markup = msg.get("markup")
    return [(b.text, getattr(b, "callback_data", None))
            for row in (getattr(markup, "inline_keyboard", None) or []) for b in row]


def _last_keyboard(h):
    for msg in reversed(h.outbox):
        if _buttons(msg):
            return msg
    raise AssertionError("the bot sent no keyboard")


def _tap_label(h, label):
    msg = _last_keyboard(h)
    for text, data in _buttons(msg):
        if text in (label, TICK + label) and data:
            return h.tap(OWNER, data)
    raise AssertionError((f"no button {label!r} on the last bot message", [t for t, _ in _buttons(msg)],
                          msg.get("text")))


def _plain(text):
    return re.sub(r"<[^>]+>", "", text or "")


def _summary_bedrooms(h):
    for msg in reversed(h.outbox):
        for line in _plain(msg.get("text")).splitlines():
            if "Phòng:" in line:
                return line.split("Phòng:", 1)[1].strip()
    raise AssertionError("no paste summary with a bedroom line")


def _open_picker(h, text):
    h.tap(OWNER, "clients:new")
    h.tap(OWNER, "clients:addmode:paste")
    h.text(OWNER, text)
    _tap_label(h, "✏️ Có chỗ chưa đúng")
    _tap_label(h, "🛏️ Phòng")
    return _picker(h)


def _picker(h):
    """[(label without tick, ticked)] of the last keyboard."""
    msg = _last_keyboard(h)
    return [(t[len(TICK):], True) if t.startswith(TICK) else (t, False) for t, _ in _buttons(msg)]


def _save(h):
    before = {c["id"] for c in db.list_clients(OWNER, limit=1000)}
    _tap_label(h, "✅ Đúng rồi, tìm tin")
    new = [c for c in db.list_clients(OWNER, limit=1000) if c["id"] not in before]
    assert len(new) == 1, (new, h.outbox[-3:])
    return db.get_client(new[0]["id"])


def test_bot_bedroom_fix_shows_the_five_web_choices_and_done(h):
    picker = _open_picker(h, "Chị Lan cần 2PN Hải Châu")
    labels = [label for label, _ in picker]
    # exactly the five web choices, then Xong; no 4PN, no 5PN+, no paging
    assert labels == CHIP_LABELS + [DONE], picker
    assert len(picker) <= 6, picker
    assert {label for label, ticked in picker if ticked} == {"2PN"}, picker
    # the same five labels as the web form chips (bot = web)
    cid = h.client(name="Chị Web", district="Hải Châu", accepted_bedrooms=[2])
    chips = chip_group(h.edit_form(cid, [])["snapshots"][-1]["html"])
    assert list(chips) == labels[:-1], (chips, labels)


def test_bot_picker_keeps_several_choices_and_saves_them_like_the_web(h):
    _open_picker(h, "Chị Lan cần 2PN Hải Châu")
    _tap_label(h, "Studio")
    _tap_label(h, "1PN")
    _tap_label(h, "2PN")                        # tap again: no longer chosen
    picker = _picker(h)
    assert {label for label, ticked in picker if ticked} == {"Studio", "1PN"}, picker
    _tap_label(h, DONE)
    assert _summary_bedrooms(h) == "Studio hoặc 1PN", h.outbox[-1]
    bot_row = _save(h)
    status, body = h.web("POST", "/api/clients", {"name": "Chị Web", "district": "Hải Châu",
                                                  "accepted_bedrooms": ["studio", 1]})
    assert status == 201, (status, body)
    web_cols = bedroom_columns(db.get_client(body["id"]))
    bot_cols = bedroom_columns(bot_row)
    assert bot_cols == web_cols, (bot_cols, web_cols)
    assert bot_cols["accepted_bedrooms"] == ["studio", 1], bot_cols


def test_bot_picker_4pn_plus_saves_four_or_more(h):
    _open_picker(h, "Anh Lớn cần 3PN Hải Châu")
    _tap_label(h, "3PN")
    _tap_label(h, "4PN+")
    _tap_label(h, DONE)
    assert _summary_bedrooms(h) == "4PN+", h.outbox[-1]
    row = _save(h)
    assert row["accepted_bedrooms"] == ["4+"] and row["bedrooms"] == 4, bedroom_columns(row)
    text = h.bot_detail_text(OWNER, row["id"])
    line = next((l for l in text.splitlines() if "Nhu cầu:" in l), "")
    assert line.split("Nhu cầu:", 1)[-1].strip().startswith("4PN+"), text


def test_pasted_studio_or_1pn_opens_the_picker_with_both_chosen(h):
    h.tap(OWNER, "clients:new")
    h.tap(OWNER, "clients:addmode:paste")
    h.text(OWNER, "Chị Lan cần studio hoặc 1PN Hải Châu")
    # the summary shows every choice, not only the first one
    assert _summary_bedrooms(h) == "Studio hoặc 1PN", h.outbox[-1]
    _tap_label(h, "✏️ Có chỗ chưa đúng")
    _tap_label(h, "🛏️ Phòng")
    picker = _picker(h)
    assert {label for label, ticked in picker if ticked} == {"Studio", "1PN"}, picker


def test_unchoosing_every_bedroom_clears_the_need(h):
    _open_picker(h, "Chị Lan cần 2PN Hải Châu")
    _tap_label(h, "2PN")
    picker = _picker(h)
    assert not any(ticked for _, ticked in picker), picker
    assert [label for label, _ in picker] == CHIP_LABELS + [DONE], picker
    _tap_label(h, DONE)
    assert _summary_bedrooms(h) == "(chưa rõ)", h.outbox[-1]
    row = _save(h)
    assert row["accepted_bedrooms"] == [] and row["bedrooms"] is None, bedroom_columns(row)
