"""ERR1-CLEAN acceptance: the client note sheet shows the server's own sentence
(item 6 of the ERR1 round 4 gate list, finding 5b).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Sources (rule R8):
  pages-forms.js:104-109 noteError: a bad_field / notes / out_of_range error
    returns the fixed front-end sentence BEFORE UI.errorText looks at error_vi.
  webapp/api_clients_deals.py add_client_note_api -> _client_errors ->
    _client_field_error: the 400 body always carries error_vi from
    db/client_rules.py:70-90 client_error_text.
  ui2.js:261-276 errorText: a usable error_vi is shown as is (ERR1 rule:
    the server's own Vietnamese sentence, commit 593e2c9).
Path (rule R7): the real server answers POST /api/client/<id>/notes through
tests/parity_helpers.web_call; that exact status and body are replayed as the
fetch reply to the real api2.js + ui2.js + forms.js + pages-forms.js running in
node, and the sheet's Save button is pressed.
"""
import os

import pytest

from core import config
import db
import e1c_harness as H
from parity_helpers import web_call

BROKER = 7401


@pytest.fixture
def client_id(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "e1c_note.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "u7401", "User 7401")
    db.set_tier(BROKER, "pro")
    return db.create_client(BROKER, name="Lan", requirements={"bedrooms": 2})


def test_note_too_long_shows_the_server_sentence(client_id, tmp_path):
    status, body = web_call("POST", f"/api/client/{client_id}/notes", {"note": "x" * 4001}, BROKER)
    # guard: the server refuses with its own sentence (api_clients_deals.py _client_field_error)
    assert status == 400 and body.get("error") == "bad_field", (status, body)
    assert body.get("field") == "notes" and body.get("reason") == "out_of_range", body
    server_vi = body.get("error_vi") or ""
    assert server_vi.startswith("Ghi chú"), body
    page = H.note_sheet(tmp_path, status, body)
    assert not page.get("error"), page.get("error")
    assert page.get("calls") and page["calls"][0]["method"] == "POST", page   # the sheet really called the API
    assert page.get("hidden") is False, page
    assert page.get("err") == server_vi, (page.get("err"), server_vi)          # pages-forms.js:105-106


def test_note_error_keeps_the_fallback_only_without_a_server_sentence(client_id, tmp_path):
    status, body = web_call("POST", f"/api/client/{client_id}/notes", {"note": "x" * 4001}, BROKER)
    assert status == 400 and body.get("error_vi"), (status, body)
    # with the server sentence: shown as is
    page = H.note_sheet(tmp_path, status, body)
    assert page.get("err") == body["error_vi"], page                         # pages-forms.js:105-106
    # without error_vi (older server, proxy): the 4.000 fallback, never the raw code
    bare = {k: v for k, v in body.items() if k != "error_vi"}
    page2 = H.note_sheet(tmp_path, status, bare)
    assert not page2.get("error"), page2.get("error")
    assert "4.000" in (page2.get("err") or ""), page2
    assert "bad_field" not in page2["err"] and "out_of_range" not in page2["err"], page2
