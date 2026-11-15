"""READER-EN2 gate round 4 (last round): R25 guards (rules G1 NEW, G5, R21, R25).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests; make them pass in product code only.

The port onto main f677b20 came from _en2_lane.patch, a diff of 1206258 against
a lane tree that did not hold CLIENTBR-WEB (1206258). Every CLIENTBR-WEB line
was therefore a removal in the patch and the port carried some of them over.
The gate prep caught the bot bedroom picker; these four are the rest. Each test
is green on main f677b20 and red by AssertionError on the lane (strict xfail).
Fix = put main's lines back (keep main's line, add the lane's beside it, R25);
then the gate or the coordinator removes the marks. Cleanup lane: READER-EN2-R25.

Texts are written for these tests; the phone is a made-up 0905 222 9xx number.
"""
import datetime as dt

import pytest

from en2_harness import Harness

R25 = ("READER-EN2-R25: main 1206258 line dropped by the port of _en2_lane.patch; "
       "restore main's line (R25)")


@pytest.fixture
def h(monkeypatch, tmp_path):
    hh = Harness(monkeypatch, tmp_path)
    hh.freeze_today(dt.date(2026, 10, 23))
    return hh


# main db/client_rules.py read_client_requirements: "turns a scalar into a one-item
# list only for 0 to 10" (CLIENTBR-WEB 1206258). The lane removed those four lines.
def test_r25_read_client_requirements_keeps_the_one_item_bedroom_list(h):
    from db import client_rules
    assert client_rules.read_client_requirements("cần 2PN Sơn Trà").get("accepted_bedrooms") == [2]
    assert "accepted_bedrooms" not in client_rules.read_client_requirements("cần căn 12PN Hải Châu")


# main feat_clients.parse_client_freetext reads through client_rules.read_client_requirements,
# so the bot paste, the bot requirement edit and the mini app paste share one reader
# (CLIENTBR-WEB 1206258). The lane went back to listing_parser.parse_query plus its own steps.
def test_r25_bot_paste_reads_through_the_shared_requirement_reader(h, monkeypatch):
    from broker_clients import feat_clients
    from db import client_rules
    seen = []
    real = client_rules.read_client_requirements

    def spy(text, *a, **kw):
        seen.append(text)
        return real(text, *a, **kw)

    monkeypatch.setattr(client_rules, "read_client_requirements", spy)
    text = "Khách Lan 0905222941 cần 2PN Hải Châu 10tr, move in 15/11"
    feat_clients.parse_client_freetext(text)
    assert seen == [text]


# The saved bot paste row: main stores accepted_bedrooms [2] for "2PN"; the lane stores [].
def test_r25_bot_paste_row_keeps_main_bedroom_choice(h):
    row = h.paste_client("Khách Lan 0905222942 cần 2PN Hải Châu 10tr")
    assert row is not None
    assert list(row.get("accepted_bedrooms") or []) == [2]


# main db/client_rules.bedroom_choices_label sorts through bedroom_choice_labels
# (exact count before "n+" of the same number); the lane's own sort drops that key.
def test_r25_bedroom_choices_label_order_matches_main(h):
    from db import client_rules
    assert client_rules.bedroom_choices_label(["4+", 4]) == "4PN hoặc 4PN+"
    assert client_rules.bedroom_choices_label(["4+", 4]) == " hoặc ".join(
        client_rules.bedroom_choice_labels(["4+", 4]))


# GUARD (no mark, green on the lane): spec 3.1 "PUT accepted_areas sets the list" and
# "PUT without district, ward or accepted_areas keeps them". Kills gate r4 mutation M25b
# (accepted_areas dropped from the PUT allowed set), which survived every earlier test.
def test_guard_web_put_sets_and_keeps_the_two_districts(h):
    row = h.paste_client("Khách Hoa 0905222943: need a 2PN near Dragon Bridge")
    assert row is not None
    cid = row["id"]
    status, body = h.web("PUT", f"/api/client/{cid}",
                         {"fields": {"accepted_areas": ["Sơn Trà", "Ngũ Hành Sơn"]}})
    assert status == 200, body
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"name": "Khách Hoa B"}})
    assert status == 200, body
    status, got = h.web("GET", f"/api/client/{cid}")
    assert status == 200, got
    client = got.get("client") or got
    assert (client.get("district"), client.get("ward")) == (None, None)
    assert client.get("accepted_areas") == ["Sơn Trà", "Ngũ Hành Sơn"]
    assert client.get("area_label") == "Sơn Trà, Ngũ Hành Sơn"
