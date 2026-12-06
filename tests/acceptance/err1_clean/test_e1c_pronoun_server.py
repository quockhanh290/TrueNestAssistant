"""ERR1-CLEAN acceptance, owner answer Q2 (23/10): other server error sentences
that hardcode "anh" follow the broker's pronoun too.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Owner rule: pronoun chị -> chị, never chosen -> bạn (anh -> anh is already
true today, so it is not tested here: a strict xfail would pass).
One real request per sentence family (rule R7, web_call through the real server):
  profile   db/brokers.py:18          PUT /api/profile bad phone
  client    db/client_rules.py:86     POST /api/clients budget_min > budget_max
  required  db/client_rules.py:80     POST /api/clients without a name
  viewing   write_core.py:159          POST /api/viewings in the past
"""
import pytest

import db
import e1c_pron_harness as P
from parity_helpers import web_call


def _case(kind, uid):
    if kind == "profile":
        return web_call("PUT", "/api/profile", {"fields": {"phone": "abc"}}, uid), ("phone", "bad_phone")
    if kind == "client":
        return (web_call("POST", "/api/clients",
                         {"name": "Hoa", "budget_min": 20_000_000, "budget_max": 10_000_000}, uid),
                ("budget_min", "min_gt_max"))
    if kind == "required":
        return (web_call("POST", "/api/clients",
                         {"fields": {"budget_min": 10_000_000}}, uid), ("name", "required"))
    if kind == "viewing":
        cid = db.create_client(uid, name="Lan", requirements={"bedrooms": 2})
        lid = db.create_listing(uid, parsed={"price_vnd": 8_000_000, "district": "Sơn Trà",
                                             "bedrooms": 2}, photo_file_ids=["p"])
        return (web_call("POST", "/api/viewings",
                         {"client_id": cid, "scheduled_at": 1_600_000_000, "listing_ids": [lid]}, uid),
                ("scheduled_at", "in_the_past"))
    raise AssertionError(kind)


KINDS = ["profile", "client", "required", "viewing"]
PRONOUNS = [("chị", "chị"), (None, "anh/chị")]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("pronoun,word", PRONOUNS, ids=["chi", "unset"])
def test_server_error_sentence_follows_pronoun(monkeypatch, tmp_path, kind, pronoun, word):
    uid = 7620 + KINDS.index(kind) * 2 + (0 if pronoun else 1)
    P.fresh_db(monkeypatch, tmp_path, f"e1c_srv_{uid}.db")
    P.make_broker(uid, pronoun)
    (status, body), (field, reason) = _case(kind, uid)
    assert status == 400 and body.get("field") == field and body.get("reason") == reason, (status, body)
    server_vi = body.get("error_vi") or ""
    assert server_vi, body
    P.assert_pronoun(server_vi, pronoun)
