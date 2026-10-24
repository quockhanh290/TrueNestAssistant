"""WARDFORM acceptance, summary lines: the client list line on the web and on
the bot, and the cross-broker request summary, print the shared area label
(district first, ward after) (gate round 0, rule G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 23/10, WARDFORM Q7 = B: the client list summary uses the shared area
    label with the ward, on web and bot list views.
  owner 23/10, WARDFORM Q8 = A: db/match.py request_summary_line goes through
    the same label in this lane.
  owner 21/10 (memory project-xbroker-v1-decisions-21-10): district first,
    ward after.
  measured on 2d7f582:
    webapp/api_clients_deals.py:109-110 _client_summary adds the district only;
    feat_clients.py:147-148 _client_req_summary (used by _client_line, the bot
      list) adds the district only;
    db/match.py:62-66 request_summary_line prints "P. <ward>" and drops the
      district when a ward is set.
  spec = _spec_wardform.md sections 4.7, 4.8.
"""
import pytest

import db
from wf_harness import BOT_BROKER, WEB_BROKER, Harness



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _two_clients(uid):
    both = db.create_client(uid, name="Chị Lan", requirements={
        "district": "Sơn Trà", "ward": "An Hải", "bedrooms": 2, "max_price": 15_000_000})
    ward_only = db.create_client(uid, name="Anh Tú", requirements={
        "ward": "Hòa Khánh", "bedrooms": 1})
    return both, ward_only


def test_web_client_list_line_uses_the_area_label(h):
    both, ward_only = _two_clients(WEB_BROKER)
    status, body = h.web("GET", "/api/clients")
    assert status == 200, body
    lines = {c["id"]: c.get("req_summary") or "" for c in body.get("clients", [])}
    assert "Sơn Trà · P. An Hải" in lines[both], lines[both]
    assert "P. Hòa Khánh" in lines[ward_only], lines[ward_only]


def test_bot_client_list_line_uses_the_same_area_label(h):
    both, ward_only = _two_clients(BOT_BROKER)
    label = h.web_client(both, uid=BOT_BROKER).get("area_label")
    assert label == "Sơn Trà · P. An Hải"
    outbox = h.bot(BOT_BROKER, callback="clients:list:0:a:a")
    text = "\n".join(m.get("text") or "" for m in outbox)
    assert label in text, text
    assert "P. Hòa Khánh" in text, text


def test_cross_broker_request_summary_reads_district_then_ward(h):
    from db.match import get_match_request, request_summary_line
    both, ward_only = _two_clients(BOT_BROKER)
    line = request_summary_line(get_match_request(db.create_match_request(BOT_BROKER, both, "x")))
    assert "Sơn Trà · P. An Hải" in line, line
    assert "Chị Lan" not in line
    line = request_summary_line(get_match_request(db.create_match_request(BOT_BROKER, ward_only, "y")))
    assert "P. Hòa Khánh" in line, line
    # Area choices keep their own list, unchanged by this lane.
    multi = db.create_client(BOT_BROKER, name="Chị Hà", requirements={
        "accepted_areas": ["Hải Châu", "Sơn Trà"], "bedrooms": 2})
    line = request_summary_line(get_match_request(db.create_match_request(BOT_BROKER, multi, "z")))
    assert "Hải Châu, Sơn Trà" in line, line
