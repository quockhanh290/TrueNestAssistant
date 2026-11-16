"""GROUPE item S9: sending again a listing already sent to the client is allowed, but the
pick screens say so ("đã gửi ngày dd/mm"), bot and mini app alike.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or
xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8): clients.sent_listings keeps {"id","sent_at"} per
listing (db/clients.py:611). Neither the bot picker (feat_sendclient.py _render_picker
:235-270), nor the items of GET /api/send/listings (db/send_rules.py _send_listing_item
:29), nor the mini app page carries any sign of it. Sending again is not blocked.
Contract (spec section 3): each item of GET /api/send/listings?client_id= gets "sent_at"
(epoch seconds, null when never sent) and "sent_label_vi" ("đã gửi ngày dd/mm" on the
Vietnam calendar, empty when never sent), built by one shared function. The expected date
is computed from the stored sent_at with the same Vietnam-calendar formatter, so no test
hard-codes a calendar date and none can expire.
"""
import pytest

from ge_harness import (OWNER, XF, GCHarness, buttons, has_sent_label, mark_sent, sent_date_for, to_user)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    harness.sent_listing = harness.listing()
    harness.fresh_listing = harness.listing()
    harness.cid = harness.client()
    harness.sent_at = mark_sent(harness, harness.cid, harness.sent_listing, days_ago=1)
    yield harness
    harness.close()


def _items(h):
    status, body = h.web("GET", f"/api/send/listings?client_id={h.cid}")
    assert status == 200, body
    return {i["id"]: i for i in body["items"]}


def test_api_item_of_a_sent_listing_carries_the_sent_time_and_label(h):
    it = _items(h)[h.sent_listing]
    assert abs(float(it.get("sent_at") or 0) - h.sent_at) < 2, it
    assert has_sent_label(it.get("sent_label_vi"), h.sent_at), it


def test_api_item_never_sent_has_no_label_while_the_sent_one_has_the_key(h):
    items = _items(h)
    assert h.fresh_listing in items, list(items)
    assert not items[h.fresh_listing].get("sent_label_vi")
    assert not items[h.fresh_listing].get("sent_at")
    assert "sent_label_vi" in items[h.sent_listing]


def test_bot_picker_marks_only_the_sent_listing_with_the_shared_label(h):
    """BTNFIT: the sent label lives in the message text (buttons are numbered), never on a button."""
    out = to_user(h.tap(OWNER, f"send2client:start:{h.cid}"))
    picker = [e for e in out
              if any((b.callback_data or "").startswith("send2client:toggle:") for b in buttons(e))]
    assert picker, out
    text = "\n".join(str(e.get("text") or "") for e in picker)
    assert has_sent_label(text, h.sent_at), \
        f"bot picker text does not carry the sent label ({sent_date_for(h.sent_at)}): {text[:600]}"
    for e in picker:
        for b in buttons(e):
            assert "đã gửi" not in (b.text or "").lower(), b.text
    assert text.lower().count("đã gửi") == 1, text[:600]


def test_mini_app_matches_page_shows_the_label_in_node(h):
    res = h.run_page("/clients/:id/matches", {"id": h.cid}, [])
    html = res["snapshots"][-1]["html"]
    assert has_sent_label(html, h.sent_at), html[:600]


def test_sent_listing_is_still_listed_and_previewable(h):
    """Control (green): a sent listing is not hidden or blocked."""
    assert h.sent_listing in _items(h)
    status, body = h.web("POST", "/api/send/preview",
                         {"listing_ids": [h.sent_listing], "client_id": h.cid})
    assert status == 200, body
    out = to_user(h.tap(OWNER, f"send2client:start:{h.cid}"))
    assert any((b.callback_data or "").endswith(h.sent_listing)
               for e in out for b in buttons(e))
