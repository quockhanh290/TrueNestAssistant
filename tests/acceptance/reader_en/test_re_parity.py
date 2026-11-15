"""READER-EN acceptance, part C: one text gives one budget everywhere - the
bot paste, the mini app paste (POST /api/clients/parse), the bot budget fix,
the bot requirement edit and the renter reader (gate round 0, rules G1/G9;
owner rule "bot = mini app", memory feedback-bot-web-parity).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Why (measured 23/10 on 0f503be): the broker reader and the renter reader
disagree on 431 of the 979 leads' budgets (spec section 1); on the bot budget
fix an English answer gets "Em chưa hiểu ngân sách" (feat_clients.py:527-531).
These tests do not depend on Q1 (no USD text here).
"""
import pytest

from re_harness import TR, Harness, req_budget, row_budget, same


# (text, expected (min, max)); the last four must read no budget (rule R17)
TEXTS = [
    ("Khách Pia 0905111401 looking for 2PN Sơn Trà, budget 12 mil", (None, 12 * TR)),
    ("Khách Quy 0905111402 cần 2PN Sơn Trà 15tr", (None, 15 * TR)),
    ("Khách Rex 0905111403 2PN Sơn Trà, around 9 million VND per month", (None, 9 * TR)),
    ("Khách Sam 0905111404 2PN Sơn Trà, between 10 and 12 million", (10 * TR, 12 * TR)),
    ("Khách Tia 0905111405 2PN Sơn Trà, budget from 8 million", (8 * TR, None)),
    ("Khách Uma 0905111406 2PN Sơn Trà, up to 9 million", (None, 9 * TR)),
    ("Khách Van 0905111407 2PN Sơn Trà, 2 people, stay 3 months", (None, None)),
    ("Khách Wes 0905111408 2PN Sơn Trà, 50m2, 10 min to the beach", (None, None)),
    ("Khách Xia 0905111409 2PN Sơn Trà, 1 million per night", (None, None)),
    ("Khách Yen 0905111410 2PN Sơn Trà, call 0905 111 411 after 5pm", (None, None)),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_bot_paste_and_web_parse_give_the_same_budget(h):
    assert len(TEXTS) == 10
    for text, expected in TEXTS:
        web = req_budget(h.web_requirements(text))
        saved = h.paste_client(text)
        assert saved is not None, text
        assert same(row_budget(saved), web), (text, row_budget(saved), web)
        assert same(web, expected), (text, web, expected)


def test_renter_reader_reads_the_same_budget_as_the_broker_reader(h):
    """client_request.parse_client_request and POST /api/clients/parse agree on
    every text (one budget reader, spec section 3.1)."""
    from broker_clients import client_request
    for text, expected in TEXTS:
        renter = req_budget(client_request.parse_client_request(text))
        web = req_budget(h.web_requirements(text))
        assert same(renter, web), (text, renter, web)
        assert same(renter, expected), (text, renter, expected)


def test_bot_budget_fix_accepts_an_english_answer(h):
    """Paste without a budget, then Sửa -> Ngân sách -> Tự gõ -> "12 million"
    (feat_clients.py:519-531 parse_query on the typed answer)."""
    reply, saved = h.paste_then_fix_budget(
        "Khách Zoe 0905111420 cần 2PN Sơn Trà", "12 million")
    # feat_clients.py:529 the refusal text
    assert "chưa hiểu ngân sách" not in reply, reply
    assert saved is not None
    assert same(row_budget(saved), (None, 12 * TR)), row_budget(saved)
    # must-stay-empty partner: a non-money answer is still refused
    reply2, _ = h.paste_then_fix_budget(
        "Khách Abe 0905111421 cần 2PN Sơn Trà", "3 months")
    assert "chưa hiểu ngân sách" in reply2, reply2


def test_bot_requirement_edit_reads_an_english_budget(h):
    """client:editfield:<id>:requirements -> db/client_rules.py:143-158
    merge_requirements -> parse_query."""
    saved = h.paste_client("Khách Bea 0905111430 cần 2PN Sơn Trà dưới 15tr")
    assert saved is not None and same(row_budget(saved), (None, 15 * TR)), row_budget(saved)
    edited = h.edit_requirements(saved["id"], "2PN Sơn Trà, budget around 9 million")
    assert same(row_budget(edited), (None, 9 * TR)), row_budget(edited)
    # must-stay-empty partner: an edit with no money keeps the budget
    kept = h.edit_requirements(saved["id"], "2PN Sơn Trà, stay 6 months, 2 people")
    assert same(row_budget(kept), (None, 9 * TR)), row_budget(kept)
