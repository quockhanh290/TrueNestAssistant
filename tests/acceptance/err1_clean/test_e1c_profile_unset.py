"""ERR1-CLEAN acceptance, owner answer Q6 (23/10): a broker who never chose a
form of address sees no pronoun option pre-selected on the mini app profile
form, and saving the form without touching that field does not write anh.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Sources (rule R8):
  webapp/api_clients_deals.py:874 get_profile_api: "pronoun": b.get("pronoun") or "anh".
  pages-forms.js:720 /profile/edit load: pronoun: s(p.pronoun) || 'anh'.
  forms.js:105-108: a chip is aria-pressed when the value equals its code.
Path (rule R7): the real GET /api/profile answer (web_call) feeds the real
/profile/edit page in node; the PUT bodies the page sends are replayed to the
real server and the broker row is read back.
"""
import pytest

import db
import e1c_pron_harness as P
from parity_helpers import web_call


def test_profile_api_does_not_invent_a_pronoun(monkeypatch, tmp_path):
    uid = 7661
    P.fresh_db(monkeypatch, tmp_path, "e1c_prof_api.db")
    P.make_broker(uid, None)
    status, body = web_call("GET", "/api/profile", None, uid)
    assert status == 200 and "pronoun" in body, (status, body)
    assert body["pronoun"] in (None, ""), body["pronoun"]


def test_profile_form_unset_preselects_nothing_and_save_keeps_it_unset(monkeypatch, tmp_path):
    P.fresh_db(monkeypatch, tmp_path, "e1c_prof_form.db")
    # control: a broker who chose chị sees Chị pressed (true today)
    P.make_broker(7662, "chị")
    db.brokers.update_broker_contact(7662, "phone", "0905123456")
    page = P.profile_page(tmp_path, 7662)
    assert not page.get("error"), page.get("error")
    assert P.pronoun_chips(page["html"]) == {"anh": "false", "chị": "true"}, page["html"][:1500]
    # the case under test
    uid = 7663
    P.make_broker(uid, None)
    db.brokers.update_broker_contact(uid, "phone", "0905123456")
    page = P.profile_page(tmp_path, uid, new_name="Lan Mới")
    assert not page.get("error"), page.get("error")
    assert P.pronoun_chips(page["html"]) == {"anh": "false", "chị": "false"}, page["html"][:1500]
    puts = [c for c in page["calls"] if c["key"] == "PUT /api/profile"]
    assert puts, page                                                   # the save really ran
    for c in puts:                                                     # replay to the real server
        import json
        sent = json.loads(c["body"])
        assert "pronoun" not in sent.get("fields", {}), sent
        status, body = web_call("PUT", "/api/profile", sent, uid)
        assert status == 200, (status, body)
    row = db.get_broker(uid)
    assert row.get("display_name") == "Lan Mới" or row.get("name") == "Lan Mới" or "Lan Mới" in str(row), row
    assert not row.get("pronoun"), row
