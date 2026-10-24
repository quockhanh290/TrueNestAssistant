"""MATCHFIX B2 acceptance: pet note shown on bot and web (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 20/10 = memory project-match-fix-decisions-20-10:
    - never drop a pet-banned listing; rank it lower and attach a note so the
      broker asks the landlord to negotiate (base: db/matching.py sets
      pet_note = "pet_not_allowed" as a code; bot lines and web items carry
      nothing, measured 23/10).
  The old "missing required field never matches" tests were removed by the
  owner decision of 23/10 (Q1+Q2): see test_mf2_missing_info.py.
  spec = _spec_matchfix_b2.md section 3.3.
"""
import pytest

import db.matching as matching
from mf2_harness import OWNER, Harness, fold, item_text, render_page


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _pet_pair(h):
    allowed = h.listing(pet_policy="allowed", pet_friendly=True)
    banned = h.listing(pet_policy="not_allowed", pet_friendly=False)
    return allowed, banned


def _has_pet_note(text):
    t = fold(text)
    return "thu cung" in t and "chu nha" in t


def _web_items_by_id(items):
    out = {}
    for it in items or []:
        lid = it.get("id") or (it.get("listing") or {}).get("id")
        out[lid] = it
    return out


# ---------------------------------------------------------------- pet note
def test_pet_note_on_bot_match_list_only_for_banned_listing(h):
    allowed, banned = _pet_pair(h)
    cid = h.client(bedrooms=2, district="Sơn Trà", pets="có mèo")
    out = h.tap(OWNER, f"client:match:{cid}")
    text = h.texts(out)
    sends = [b[1] for b in h.buttons(out) if b[1].startswith("client:send:")]
    assert any(allowed in s for s in sends) and any(banned in s for s in sends), sends
    # feat_clients.py:1587-1648 prints the same line for both listings today.
    assert _has_pet_note(text), text
    assert fold(text).count("thu cung") == 1, text


def test_no_pet_note_when_client_has_no_pet(h):
    _pet_pair(h)
    cid = h.client(bedrooms=2, district="Sơn Trà")
    text = h.texts(h.tap(OWNER, f"client:match:{cid}"))
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    assert len(body.get("items") or []) == 2, body
    assert not any(_has_pet_note(item_text(i)) for i in body["items"])
    assert not _has_pet_note(text), text
    # paired must-read: the same listings with a pet client do get the note
    pet = h.client(name="Meo", bedrooms=2, district="Sơn Trà", pets="có chó")
    assert _has_pet_note(h.texts(h.tap(OWNER, f"client:match:{pet}")))


def test_pet_note_on_bot_listing_clients_screen(h):
    allowed, banned = _pet_pair(h)
    h.client(name="Meo", bedrooms=2, district="Sơn Trà", pets="có mèo")
    banned_text = h.texts(h.tap(OWNER, f"lclients:{banned}"))
    allowed_text = h.texts(h.tap(OWNER, f"lclients:{allowed}"))
    assert "Meo" in banned_text and "Meo" in allowed_text
    # feat_clients.py:1925-1976 has no pet line.
    assert _has_pet_note(banned_text), banned_text
    assert not _has_pet_note(allowed_text), allowed_text


def test_pet_note_in_web_matches_and_listing_clients_and_page(h, tmp_path):
    allowed, banned = _pet_pair(h)
    cid = h.client(name="Meo", bedrooms=2, district="Sơn Trà", pets="có mèo")
    status, body = h.web("GET", f"/api/client/{cid}/matches")
    assert status == 200, body
    items = _web_items_by_id(body.get("items"))
    assert set(items) == {allowed, banned}, list(items)
    # webapp/api.py:324-353 builds items without pet_note.
    assert _has_pet_note(item_text(items[banned])), items[banned]
    assert not _has_pet_note(item_text(items[allowed]))
    ids = [i.get("id") for i in body["items"]]
    assert ids.index(allowed) < ids.index(banned)        # ranked lower, not dropped
    st2, lc = h.web("GET", f"/api/listing/{banned}/clients")
    assert st2 == 200, lc
    assert any(_has_pet_note(item_text(i)) for i in lc.get("items", [])), lc
    _, client_body = h.web("GET", f"/api/client/{cid}")
    page = render_page(tmp_path, "/clients/:id/matches", {"id": cid},
                       {"clientMatches": body, "client": client_body})
    assert not page.get("error"), page.get("error")
    assert _has_pet_note(page["html"]), page["html"][:800]
    # gate r2: the spec note says "chủ nhà" twice; count the whole note once, as printed
    # (no zero-width character or other markup inside the sentence).
    assert fold(page["html"]).count(fold(matching.PET_NOT_ALLOWED_NOTE)) == 1


def test_pet_note_text_same_on_bot_and_web(h):
    _, banned = _pet_pair(h)
    cid = h.client(name="Meo", bedrooms=2, district="Sơn Trà", pets="có mèo")
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    web_item = _web_items_by_id(body.get("items"))[banned]
    notes = [s for s in item_text(web_item).split("\n") if _has_pet_note(s)]
    assert notes, web_item
    bot_text = h.texts(h.tap(OWNER, f"client:match:{cid}"))
    assert notes[0] in bot_text, (notes[0], bot_text)

