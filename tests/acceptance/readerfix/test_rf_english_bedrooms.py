"""READERFIX acceptance, part C2: the broker client reader reads English
bedroom counts ("1 bedroom", "1-bedroom", "2 bedrooms", "2br", "2 bed") the
way the listing reader already does, so a pasted English request "studio or
1 bedroom" keeps both choices and "1-bedroom apartment (not a studio)" is a
1PN client, on the bot paste and the web paste alike (gate round 0, G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Why (measured 23/10, read only): the English "studio or N bedroom" wording is
the most common studio alternative in the RentInDanang renter posts (spec
section 1: 19 of 320 leads, 30 of 85,925 pulse posts), and a broker pastes
such leads as clients. parser.py:788 parse_query reads only "pn|phòng ngủ|
phong ngu", so an English request gets no bedroom count at all, and with
"studio" anywhere it becomes a studio-only client (parser.py:784-786).
parser.py:141 parse_bedrooms (the listing reader) already reads
"bedrooms?|br|bed|bd": one wording, one reading.

Real paths (rule R7): bot paste flow (feat_clients.py:437-848) and POST
/api/clients/parse through a real HTTP server, both via parser.parse_query.
Owner 20/10 item 7: "studio hoặc 1PN" = each choice under its own rule; the
English "or" is the same sentence.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from rf_harness import Harness, bedroom_choices


ENGLISH_ALT = [
    ("Khách Anna 0905111226 looking for a studio or 1 bedroom apartment, Sơn Trà dưới 9tr",
     {"studio", "1"}),
    ("Khách Ben 0905111227 need 1-bedroom or studio near the beach, Sơn Trà dưới 9tr",
     {"studio", "1"}),
]

# must stay studio only (rule R17): numbers that are not bedrooms; pass today
STUDIO_ONLY = [
    "Khách Dan 0905111237 looking for a studio near My Khe, dưới 7tr",
    "Khách Gia 0905111240 studio for 2 people, Sơn Trà dưới 8tr",
    "Khách Finn 0905111239 studio with 2 bathrooms? no, 1 bathroom is fine, dưới 8tr",
    "Khách Hana 0905111241 studio 35m2 on floor 3, Hải Châu dưới 8tr",
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.mark.parametrize("text,want", ENGLISH_ALT, ids=["en_alt1", "en_alt2"])
def test_english_studio_or_one_bedroom_keeps_both_bot_equals_web(h, text, want):
    web = h.web_client(text)
    saved = h.paste_client(7401, text)
    assert saved, "paste saved nothing"
    # parser.py:784-790: {"studio"} only on both sides
    assert bedroom_choices(web) == want, web
    assert bedroom_choices(saved) == want, saved


def test_english_not_a_studio_is_a_one_bedroom_client(h):
    for text in STUDIO_ONLY:
        assert bedroom_choices(h.web_client(text)) == {"studio"}, text
        saved = h.paste_client(7401, text)
        assert bedroom_choices(saved) == {"studio"}, (text, saved)
    text = "Khách Clara 0905111236 need a 1-bedroom apartment (not a studio), Sơn Trà dưới 9tr"
    web = h.web_client(text)
    # parser.py:788 has no English unit: no bedrooms key at all -> set()
    assert bedroom_choices(web) == {"1"}, web
    saved = h.paste_client(7401, text)
    assert bedroom_choices(saved) == {"1"}, saved


def test_english_two_bedrooms_is_a_two_bedroom_client(h):
    text = "Khách Eva 0905111238 looking for 2 bedrooms apartment, Sơn Trà dưới 15tr"
    web = h.web_client(text)
    saved = h.paste_client(7401, text)
    # parser.py:788: no bedrooms key on either side
    assert bedroom_choices(web) == {"2"}, web
    assert bedroom_choices(saved) == {"2"}, saved
