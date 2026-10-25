"""CLIENTBR-WEB acceptance: bot = web for the same bedroom need (gate round 0).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner rule (memory feedback-bot-web-parity, 18/10): the same need given on the
bot and on the mini app leaves the same client row and shows the same text.
Spec _spec_clientbr_web.md sections 3.3 (one write), 3.4 (studio type), 3.5
(one label) and 4 (order: after MATCHFIX B2 and READERFIX).

Re-proof (spec 7): the bot halves of the first two tests need MATCHFIX B2
("studio hoặc 1PN" kept as two choices) and READERFIX ("không cần studio nữa"
drops studio). On d6936a2 every test here is red on the web half first.
"""
import pytest

import db
from cbw_harness import OWNER, Harness, bedroom_columns

# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.

STUDIO_OR_1PN = "Studio hoặc 1PN"   # db/match.py:57-61 wording, spec 3.5


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_studio_or_1pn_bot_paste_and_web_create_store_the_same_choices(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Web", "district": "Hải Châu",
                          "accepted_bedrooms": ["studio", 1]})
    assert status == 201, (status, body)
    web_row = db.get_client(body["id"])
    bot_row = h.bot_paste_client(OWNER, "Chị Bot cần studio hoặc 1PN Hải Châu")
    assert bot_row is not None, h.outbox[-3:]
    web_cols, bot_cols = bedroom_columns(web_row), bedroom_columns(bot_row)
    # the choice list and the single number are the same row values; the
    # property type is not set by the chips (spec 3.3, the form has its own
    # Loại nhà field), so it is not compared here
    assert web_cols["accepted_bedrooms"] == bot_cols["accepted_bedrooms"] == ["studio", 1], (web_cols, bot_cols)
    assert web_cols["bedrooms"] == bot_cols["bedrooms"] == 1, (web_cols, bot_cols)
    assert h.get_client(web_row["id"]).get("bedroom_label") == STUDIO_OR_1PN
    assert h.get_client(bot_row["id"]).get("bedroom_label") == STUDIO_OR_1PN


def test_dropping_studio_on_the_bot_and_on_the_web_leaves_the_same_row(h):
    web_cid = h.studio_or_1pn_client(name="Chị Web")
    bot_cid = h.studio_or_1pn_client(name="Chị Bot")
    status, body = h.web("PUT", f"/api/client/{web_cid}", {"fields": {"accepted_bedrooms": [1]}})
    assert status == 200, (status, body)
    bot_row = h.bot_edit_requirements(OWNER, bot_cid, "không cần studio nữa")
    web_cols, bot_cols = bedroom_columns(db.get_client(web_cid)), bedroom_columns(bot_row)
    # READERFIX 3.5: studio dropped, 1PN kept, studio type cleared; spec 3.4:
    # the web goes through the same rule, so all three columns agree
    assert web_cols == bot_cols == {"accepted_bedrooms": [1], "bedrooms": 1, "property_type": None}, (web_cols, bot_cols)


def test_bot_card_and_web_page_print_the_same_bedroom_label(h):
    cid = h.studio_or_1pn_client()
    web = h.get_client(cid).get("bedroom_label")
    assert web == STUDIO_OR_1PN
    text = h.bot_detail_text(OWNER, cid)
    # feat_clients.py:1073 "💰 Nhu cầu: <summary>"; spec 3.5: the summary
    # starts with the shared label
    line = next((l for l in text.splitlines() if "Nhu cầu:" in l), "")
    assert line.split("Nhu cầu:", 1)[-1].strip().startswith(STUDIO_OR_1PN), text


def test_plain_counts_read_the_same_on_both_sides(h):
    bot_row = h.bot_paste_client(OWNER, "Anh Bot cần 2PN Sơn Trà")
    assert bot_row is not None, h.outbox[-3:]
    status, body = h.web("POST", "/api/clients", {"name": "Anh Web", "accepted_bedrooms": [2]})
    assert status == 201, (status, body)
    for cid in (bot_row["id"], body["id"]):
        got = h.get_client(cid)
        assert got.get("accepted_bedrooms") == [2], got
        assert got.get("bedroom_label") == "2PN", got
        assert db.get_client(cid)["bedrooms"] == 2
    studio_bot = h.bot_paste_client(OWNER, "Chị Studio cần studio Hải Châu")
    assert studio_bot is not None, h.outbox[-3:]
    got = h.get_client(studio_bot["id"])
    assert got.get("accepted_bedrooms") == ["studio"] and got.get("bedroom_label") == "Studio", got
