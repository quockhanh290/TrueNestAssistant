"""DUPFIX2 acceptance: an open duplicate question is checked again when a listing changes (Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec2.md section 2. Owner decision 12/11: when price, bedrooms, district, street, building or
photos of a listing change, every OPEN duplicate question that involves it (as the new listing or as one of the
old ones) is judged again by the one rule; a question the rule no longer supports is closed, one it still supports
stays open. Both directions are tested for every write path: web PUT, bot edit, draft, late photo, DUPUPDATE merge.
A closed question disappears from "Cần xem", cannot be acted on from the web, and an old bot button on it does
nothing and does not claim the broker answered it.

Behaviour only: is the question still open / listed / actionable, and did the listings change. Reuses the CANXEM
harness (real HTTP server, fresh temporary SQLite per test, never broker_bot.db).
ACCEPTANCE FILE (R21): do not edit, skip or xfail; make it pass in product code.
"""
import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import db  # noqa: E402
from listings import feat_listings  # noqa: E402
from media import photos  # noqa: E402
from cx_harness import OWNER, FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness  # noqa: E402
from dupfix_common import H  # noqa: E402

STREET = "Đường Hồ Nghinh"


@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    return Harness(monkeypatch, tmp_path)


def _home(h, codes, status="submitted", **over):
    over.setdefault("street", STREET)
    lid = h.listing(OWNER, status=status, photos=max(1, len(codes)), raw=None, **over)
    db.update_listing(lid, raw_text=f"Tin DUPFIX2 {lid} " + "z" * 50)
    for i, code in enumerate(codes):
        db.add_photo_hash(lid, f"https://example.com/dupfix2/{lid}/{i}.jpg", code)
    return lid


def _question(h, old, new, *, from_bot=False):
    """An open question 'is ``new`` the old home ``old``?' as the bot (chat) or Cần xem (after save) writes it."""
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old], chat_id=OWNER if from_bot else None)
    return hold["token"]


def _open(h, token):
    return (db.get_duplicate_hold(OWNER, token) or {}).get("status") == "open"


def _listed(h, token):
    return any(i.get("kind") == "dup" and str(i.get("id")) == str(token) for i in h.items())


def _web_edit(h, lid, **fields):
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": fields})
    assert status == 200, ("precondition: the web edit itself works", status, body)


def _bot_edit(h, lid, field, text):
    """The bot's edit-a-field answer (feat_listings._handle_edit_answer -> listing_rules.edit_listing_field)."""
    ctx = h.ctx(OWNER)
    editing = {"listing_id": lid, "field": field, "page": 0, "filt": ""}
    ctx.user_data["editing"] = editing
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text=text)

    async def go():
        await feat_listings._handle_edit_answer(FakeUpdate(message=msg), ctx, editing, text)
    asyncio.run(go())


def _edit(h, place, lid, field, value, bot_text):
    if place == "web":
        _web_edit(h, lid, **{field: value})
    else:
        _bot_edit(h, lid, field, bot_text)
    got = (db.get_listing(lid).get("parsed") or {}).get(field)
    assert got == value or str(got) == str(value) or (got is not None and float(got) == float(value)), (
        "precondition: the edit was saved", place, field, got)


# ---------------------------------------------------------------- bot = web: the edit on the new listing
EDITS = {
    # name: (field, value, bot text, question still open afterwards?)
    "bedrooms_now_differ": ("bedrooms", 3, "3", False),        # spec2 L5: same building, other flat
    "price_changed_photos_still_shared": ("price_vnd", 15_000_000, "15tr", True),
}


@pytest.mark.parametrize("place", ["web", "bot"])
@pytest.mark.parametrize("edit", sorted(EDITS))
def test_edit_on_new_listing_bot_equals_web(h, place, edit):
    field, value, text, still = EDITS[edit]
    old = _home(h, [H["a"], H["b"], H["k"]])
    new = _home(h, [H["a"], H["b"], H["m"]])
    token = _question(h, old, new, from_bot=(place == "bot"))
    assert _open(h, token) and _listed(h, token), "precondition: the question is open and on Cần xem"
    _edit(h, place, new, field, value, text)
    assert (_open(h, token), _listed(h, token)) == (still, still), (
        f"spec2 section 2: after {edit} via {place} the question must be "
        + ("kept" if still else "closed and gone from Cần xem"))


@pytest.mark.parametrize("status", ["draft", "pending_info"])
def test_draft_edit_street_makes_fields_question_close(h, status):
    """Nháp (CXDRAFT) asked by the fields rule (new has no photo codes): another street ends the match (L2)."""
    old = _home(h, [H["a"]])
    new = _home(h, [], status=status)
    token = _question(h, old, new)
    _web_edit(h, new, street="Đường Võ Nguyên Giáp")
    assert not _open(h, token) and not _listed(h, token), "spec2: another street = not the same home any more"


def test_control_draft_edit_price_within_ten_percent_keeps_fields_question(h):
    old = _home(h, [H["a"]])
    new = _home(h, [], status="draft")
    token = _question(h, old, new)
    _web_edit(h, new, price_vnd=12_500_000)
    assert _open(h, token) and _listed(h, token)


# ---------------------------------------------------------------- the OLD listing changes
def test_edit_on_old_listing_rechecks_the_question(h):
    old = _home(h, [H["a"]])
    new = _home(h, [])
    token = _question(h, old, new)
    _web_edit(h, old, bedrooms=3)
    assert not _open(h, token), "spec2: the question is judged again when ANY of its listings changes"


def test_control_unrelated_edit_on_old_listing_keeps_question(h):
    old = _home(h, [H["a"]])
    new = _home(h, [])
    token = _question(h, old, new)
    _web_edit(h, old, furnishing="basic")
    assert _open(h, token)


# ---------------------------------------------------------------- late photos (ảnh muộn)
def test_late_photo_far_from_old_photos_closes_fields_question(h):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [])                                  # asked by fields: new had no photo codes yet
    token = _question(h, old, new)
    db.add_photo_hash(new, f"https://example.com/dupfix2/{new}/late.jpg", H["c"])
    assert not _open(h, token) and not _listed(h, token), (
        "spec2 + L1: both now have photo codes and none is near, so the fields question no longer holds")


def test_control_late_photo_near_old_photo_keeps_question(h):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [])
    token = _question(h, old, new)
    db.add_photo_hash(new, f"https://example.com/dupfix2/{new}/late.jpg", H["a"])
    assert _open(h, token) and _listed(h, token)


# ---------------------------------------------------------------- DUPUPDATE merge adds photos to the old listing
@pytest.mark.parametrize("code,still", [("d", False), ("c", True)])
def test_dupupdate_merge_into_old_listing_rechecks(h, code, still):
    old = _home(h, [])                                  # old without codes, new with codes: asked by fields
    new = _home(h, [H["c"]])
    token = _question(h, old, new)
    result = db.update_listing_from_duplicate(OWNER, old, parsed={}, photos=["dupfix2_merge"],
                                              photo_hashes={"dupfix2_merge": H[code]}, source="bot")
    assert result.get("photos_added") == 1, ("precondition: the merge added the photo", result)
    assert _open(h, token) is still, (
        "spec2: a merge that gives the old listing photos is a change; "
        + ("a near photo keeps the question" if still else "photos none near end the fields question"))


# ---------------------------------------------------------------- what a closed question still allows
def _close_by_edit(h, from_bot):
    old = _home(h, [H["a"], H["b"], H["k"]])
    new = _home(h, [H["a"], H["b"], H["m"]])
    token = _question(h, old, new, from_bot=from_bot)
    _web_edit(h, new, bedrooms=3)
    return old, new, token


def test_closed_question_cannot_be_acted_on_from_the_web(h):
    old, new, token = _close_by_edit(h, from_bot=False)
    assert not _open(h, token), "precondition (spec2 section 2): the edit closed the question"
    before = (h.photo_count(old), db.get_listing(old)["parsed"].get("price_vnd"))
    status, body = h.act("dup", token, "update", {"old_id": old})
    assert not (status == 200 and body.get("ok") is True), ("spec2: a closed question does nothing", status, body)
    assert (h.photo_count(old), db.get_listing(old)["parsed"].get("price_vnd")) == before
    assert db.get_listing(new)["status"] != "deleted"


def test_old_bot_button_on_closed_question_does_nothing_and_says_so(h):
    old, new, token = _close_by_edit(h, from_bot=True)
    assert not _open(h, token), "precondition (spec2 section 2): the edit closed the question"
    before = h.photo_count(old)
    out = h.tap(OWNER, f"dup:update:{token}:{old}")
    assert h.photo_count(old) == before and db.get_listing(new)["status"] != "deleted", (
        "spec2: the old button must not merge the listings")
    answers = [e for e in out if e["kind"] == "answer" and e["text"]]
    assert answers, ("spec2 section 3: the tap gets a short popup answer", out)
    assert "đã được trả lời" not in answers[-1]["text"], (
        "spec2 section 3: the broker never answered this question; the popup must say it no longer applies",
        answers[-1]["text"])
