"""TAIL4 bug 3 acceptance (Opus, round 0, 12/11/2026; G1, G10: meaning only).

Spec: .coord/tail4/spec.md section 3. Two pairs of the test account (fixture L176/L167 "Trần Thị Lý 2PN", 6 shared
photos; L245/L169 "Khuê Mỹ Đông 3 1PN", 3 shared photos) were never asked as duplicates although they share photos and
the bedroom count. Real database (copy of 11/11): the duplicate question of L176 was written 0.16 s after the listing,
BEFORE its photo codes landed, and named two other homes by the fields rule; when the photo codes landed,
photo_store._notice_duplicate_after_hashes -> review_queue.notice_duplicate asked nothing, because a listing gets
ONE question in its life (review_queue.py:795 _asked_before open/expired; listing_dupupdate.py:113-128
create_duplicate_hold_once inserts only when no row of any status exists). Since DUPFIX2 the wrong fields question is
closed as 'stale' when the photos land (db/listings.py:1457 recheck_open_duplicate_holds), but the stale row still
blocks the photo question.

Owner question Q2 (spec 5) is open; these tests encode the PROPOSED DEFAULT: when every earlier question of the listing
is closed as stale (its old homes no longer match), the photo event may ask once more, naming only old homes that no
earlier question of that listing named. Answered / kept / expired / open questions still block, as today.

Photo codes and fields are the real ones of L176/L167 from tests/acceptance/dupfix/fixture_rid302.json.
Tests named test_guard_* are green on main 3c8538c and must stay green; the others are strict xfail (red today).
"""
import json
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_DUPFIX = _HERE.parent / "dupfix"
sys.path.insert(0, str(_DUPFIX))
sys.path.insert(0, str(_HERE.parents[2]))

import db  # noqa: E402
from intake import review_queue  # noqa: E402
from db import listing_dupupdate  # noqa: E402
from dupfix_common import BROKER, fresh_db  # noqa: E402


_FIX = json.loads((_DUPFIX / "fixture_rid302.json").read_text(encoding="utf-8"))["listings"]
_BY = {x["id"]: x for x in _FIX}


def _near(a, b):
    return bool(a and b and bin(int(a, 16) ^ int(b, 16)).count("1") <= 5)


def _shared(x, y):
    return sum(1 for p in x["photos"] if any(_near(a, b) for a in p for q in y["photos"] for b in q))


NEW, OLD = _BY["L176"], _BY["L167"]
# a real listing whose photos are far from both (the "other home" the old fields rule named)
OTHER = next(x for x in _FIX if x["photos"] and x["id"] not in ("L176", "L167")
             and _shared(x, NEW) == 0 and _shared(x, OLD) == 0 and _shared(NEW, x) == 0)


def _fields(item, **over):
    f = {k: v for k, v in item["fields"].items() if v is not None}
    f.update(over)
    return f


def _add(item, *, photos=True, **over):
    lid = db.create_listing(BROKER, status="submitted", parsed=_fields(item, **over),
                            raw_text=f"TAIL4 fixture {item['id']} {over} " + "x" * 40,
                            photo_file_ids=[f"t4_{item['id']}_{i}" for i in range(max(1, len(item["photos"])))])
    if photos:
        _photos(lid, item)
    return lid


def _photos(lid, item):
    for i, (dh, ph) in enumerate(item["photos"]):
        db.add_photo_hash(lid, f"https://example.com/tail4/{item['id']}/{lid}/{i}.jpg", dh, ph)


def _holds(lid):
    return listing_dupupdate.list_holds_for_draft(BROKER, lid)


@pytest.fixture
def scene(monkeypatch, tmp_path):
    """old = L167 (45M, photos); other = a real home with far photos but the new home's fields (2PN, 30M, same street);
    new = L176 saved WITHOUT photo codes yet (they land later, as in the real run)."""
    fresh_db(monkeypatch, tmp_path)
    assert _shared(NEW, OLD) == 6
    old = _add(OLD)
    other = _add(OTHER, district=NEW["fields"]["district"], street=NEW["fields"]["street"],
                 bedrooms=NEW["fields"]["bedrooms"], price_vnd=NEW["fields"]["price_vnd"],
                 property_type=NEW["fields"].get("property_type"))
    new = _add(NEW, photos=False)
    return {"old": old, "other": other, "new": new}


def test_guard_save_time_question_names_the_fields_home_then_goes_stale(scene):
    """Green today: reproduces the first two steps of the real run (CXDRAFT save check, then DUPFIX2 re-check)."""
    first = review_queue.notice_duplicate(BROKER, scene["new"])            # write_core.py:100 at save
    assert first and first["old_ids"] == [scene["other"]], first          # fields rule, no photo codes yet
    _photos(scene["new"], NEW)                                             # photo codes land (PHOTOINV)
    assert db.get_duplicate_hold(BROKER, first["token"])["status"] == "stale"


def test_photo_question_after_a_stale_question_names_the_photo_home(scene):
    review_queue.notice_duplicate(BROKER, scene["new"])
    _photos(scene["new"], NEW)
    # photo_store.py:126-133: the photo event runs the same check once more
    second = review_queue.notice_duplicate(BROKER, scene["new"])
    assert second is not None, "the 6 shared photos with L167 (same 2PN) must be asked"
    assert second["old_ids"][0] == scene["old"], second
    assert second["status"] == "open"
    assert [h["status"] for h in _holds(scene["new"])].count("open") == 1


def test_guard_photo_event_asks_nothing_while_a_question_is_open(monkeypatch, tmp_path):
    """Green today (CXDRAFT ask once): photo codes present from the start -> one photo question; the photo event
    and a second check ask nothing more."""
    fresh_db(monkeypatch, tmp_path)
    old = _add(OLD)
    new = _add(NEW)
    first = review_queue.notice_duplicate(BROKER, new)
    assert first and first["old_ids"][0] == old
    assert review_queue.notice_duplicate(BROKER, new) is None
    assert len(_holds(new)) == 1


def test_guard_expired_question_is_never_asked_again(scene):
    """Green today and must stay: a question that ran out of time (review_queue.py:795) blocks every later question."""
    first = review_queue.notice_duplicate(BROKER, scene["new"])
    db.mark_duplicate_hold(BROKER, first["token"], status="expired")
    _photos(scene["new"], NEW)
    assert review_queue.notice_duplicate(BROKER, scene["new"]) is None
    assert len(_holds(scene["new"])) == 1


@pytest.mark.parametrize("status", ["answered", "kept"])
def test_guard_after_a_broker_answer_only_a_different_home_is_asked(scene, status):
    """Green today (PHOTOFIX2 aca2d3b, review_queue.py:797-808): after the broker answered about 'other', the photo
    home L167 is a different home and is asked; 'other' is never named again. Stale must not be stricter than this."""
    first = review_queue.notice_duplicate(BROKER, scene["new"])
    db.mark_duplicate_hold(BROKER, first["token"], status=status)
    _photos(scene["new"], NEW)
    second = review_queue.notice_duplicate(BROKER, scene["new"])
    assert second is not None and second["old_ids"][0] == scene["old"], second
    assert scene["other"] not in second["old_ids"]


def test_after_stale_a_home_already_named_is_not_named_again(scene):
    """Default Q2: the new question names only homes no earlier question of this listing named; here the photo home
    is new, so it asks; asking again right after asks nothing (one open question at a time)."""
    review_queue.notice_duplicate(BROKER, scene["new"])
    _photos(scene["new"], NEW)
    second = review_queue.notice_duplicate(BROKER, scene["new"])
    assert second is not None and scene["other"] not in second["old_ids"], second
    assert review_queue.notice_duplicate(BROKER, scene["new"]) is None


# --- gate round 1 (Opus, 12/11): cases that tell the three rules apart (MUTATIONS.md M3.3-M3.5) ----------------------
# Each case: new = L176 with its photo codes already stored, old = L167 (6 shared photos), so _find_match returns
# exactly [old] by photo. The earlier question is written directly in the state the real flow can leave it in.

@pytest.fixture
def photo_scene(monkeypatch, tmp_path):
    fresh_db(monkeypatch, tmp_path)
    old = _add(OLD)
    other = _add(OTHER)
    new = _add(NEW)                                  # photo codes stored before any question is written
    return {"old": old, "other": other, "new": new}


def test_stale_question_that_named_the_photo_home_is_not_asked_again(photo_scene):
    """Spec 3.1: after stale, only an old home no earlier question named is asked. The stale question already named
    L167 (e.g. it went stale after a price edit), so the photo match L167 asks nothing."""
    s = photo_scene
    hold = listing_dupupdate.create_duplicate_hold(BROKER, s["new"], "listing", [s["old"]])
    db.mark_duplicate_hold(BROKER, hold["token"], status="stale")
    assert review_queue.notice_duplicate(BROKER, s["new"]) is None
    assert len(_holds(s["new"])) == 1


def test_open_question_about_another_home_blocks_the_photo_question(photo_scene):
    """Spec 3.2/3.3 (CXDRAFT): an OPEN question (here about 'other', still open) blocks every new question, even
    when the photos point at a different old home; at most one open question per listing."""
    s = photo_scene
    listing_dupupdate.create_duplicate_hold(BROKER, s["new"], "listing", [s["other"]])
    assert review_queue.notice_duplicate(BROKER, s["new"]) is None
    assert [h["status"] for h in _holds(s["new"])] == ["open"]


def test_answered_question_about_the_photo_home_is_not_asked_again(photo_scene):
    """Spec 3.2 (PHOTOFIX2 aca2d3b, review_queue.py:813-817): the broker already answered about L167, so the photo
    match L167 is not asked again."""
    s = photo_scene
    hold = listing_dupupdate.create_duplicate_hold(BROKER, s["new"], "listing", [s["old"]])
    db.mark_duplicate_hold(BROKER, hold["token"], status="answered")
    assert review_queue.notice_duplicate(BROKER, s["new"]) is None
    assert len(_holds(s["new"])) == 1
