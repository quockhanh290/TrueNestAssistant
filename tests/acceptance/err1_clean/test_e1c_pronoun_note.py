"""ERR1-CLEAN acceptance, owner answer Q2 (23/10): the note-too-long sentence
follows the broker's pronoun, and the client note sheet shows it as the server
sent it.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Owner rule: pronoun chị -> chị, anh -> anh, never chosen -> bạn (owner 23/10).
Sources (rule R8):
  db/client_rules.py:70-90 client_error_text: notes / out_of_range hardcodes "anh".
  webapp/api_clients_deals.py add_client_note_api -> _client_field_error: error_vi.
  pages-forms.js:104-109 noteError: shows a fixed front-end sentence before error_vi.
Path (rule R7): the real server answers POST /api/client/<id>/notes for the
broker (web_call); the answer is replayed to the real note sheet in node.
"""
import pytest

import db
import e1c_harness as H
import e1c_pron_harness as P
from parity_helpers import web_call

CASES = [("chị", "chị", 7611), ("anh", "anh", 7612), (None, "anh/chị", 7613)]


@pytest.mark.parametrize("pronoun,word,uid", CASES, ids=["chi", "anh", "unset"])
def test_note_too_long_sheet_follows_pronoun(monkeypatch, tmp_path, pronoun, word, uid):
    P.fresh_db(monkeypatch, tmp_path, f"e1c_note_{uid}.db")
    P.make_broker(uid, pronoun)
    db.set_tier(uid, "pro")
    cid = db.create_client(uid, name="Lan", requirements={"bedrooms": 2})
    status, body = web_call("POST", f"/api/client/{cid}/notes", {"note": "x" * 4001}, uid)
    assert status == 400 and body.get("field") == "notes" and body.get("reason") == "out_of_range", (status, body)
    server_vi = body.get("error_vi") or ""
    assert server_vi.startswith("Ghi chú") and "4.000" in server_vi, body
    P.assert_pronoun(server_vi, pronoun)                                 # client_rules.py:84
    page = H.note_sheet(tmp_path, status, body)
    assert not page.get("error"), page.get("error")
    assert page.get("hidden") is False, page
    assert page.get("err") == server_vi, (page.get("err"), server_vi)   # pages-forms.js:104-109
