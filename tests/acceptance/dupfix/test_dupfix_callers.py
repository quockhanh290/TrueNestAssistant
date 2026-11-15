"""DUPFIX acceptance: every place that asks "is this an old home?" follows the same rule (Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec.md section 2. Places: the after-save question on "Cần xem" (review_queue.notice_duplicate),
the save question shared by web and bot (write_core.submit_listing, duplicate_action="ask"), the bot's own question
before saving (feat_intake._try_final_submit, today db.find_potential_duplicates) and the web 409 (POST /api/listings).
Reuses the CANXEM harness (real HTTP server on port 0, fresh temporary SQLite per test, never broker_bot.db).
Behaviour only: was a question raised, about which listing. test_control_* are green on main 597c8a8.
"""
import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
from media import photos  # noqa: E402
from intake import review_queue  # noqa: E402
from listings import write_core  # noqa: E402
from cx_harness import FULL_PARSED, OWNER, FakeChat, FakeMessage, FakeUpdate, FakeUser, Harness  # noqa: E402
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
    db.update_listing(lid, raw_text=f"Tin DUPFIX {lid} " + "y" * 50)
    for i, code in enumerate(codes):
        db.add_photo_hash(lid, f"https://example.com/dupfix/{lid}/{i}.jpg", code)
    return lid


# ---------------------------------------------------------------- the four places, one question each
def _notice(h, new):
    hold = review_queue.notice_duplicate(OWNER, new)
    return set((hold or {}).get("old_ids") or [])


def _submit(h, new):
    result = write_core.submit_listing(OWNER, new, source="webapp", duplicate_action="ask", check_missing=True)
    if result.get("kind") != "possible_duplicate":
        return set()
    dup = result.get("duplicate") or {}
    return {dup.get("id")} | {c.get("id") for c in dup.get("candidates") or []}


def _bot(h, new, monkeypatch):
    asked = []

    async def record(_say, _ctx, draft_id, old, *_a, **_k):
        asked.append(old.get("id"))
    monkeypatch.setattr(feat_intake, "_ask_duplicate_confirm", record)
    monkeypatch.setattr(feat_intake.write_core, "submit_listing",
                        lambda *_a, **_k: {"ok": True, "kind": "submitted", "submitted": True})
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="x")

    async def go():
        await feat_intake._try_final_submit(FakeUpdate(message=msg), h.ctx(OWNER), OWNER, new, OWNER, "anh", False)
    asyncio.run(go())
    monkeypatch.setattr(feat_intake.write_core, "submit_listing", write_core.submit_listing)
    return set(asked)


# ---------------------------------------------------------------- photos differ, fields identical
def test_notice_photos_differ_no_question(h):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [H["c"], H["d"]], status="pending_info")
    assert old not in _notice(h, new), "spec L1: Cần xem must not ask when both have photos and none is near"


def test_submit_photos_differ_no_question(h):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [H["c"], H["d"]], status="draft")
    assert old not in _submit(h, new), "spec L1: the save question (web + bot) must not ask"


def test_bot_before_save_photos_differ_no_question(h, monkeypatch):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [H["c"], H["d"]], status="draft")
    assert old not in _bot(h, new, monkeypatch), ("spec section 2: the bot's own question (feat_intake.py:2549, "
                                                  "today find_potential_duplicates) must follow the one rule")


def test_control_notice_shared_photos_asks(h):
    old = _home(h, [H["a"], H["b"]])
    new = _home(h, [H["a"], H["b"], H["e"]], status="pending_info")
    assert old in _notice(h, new)


# ---------------------------------------------------------------- bot = web, case by case
CASES = {
    # name: (old codes, new codes, new field overrides, expected: asked about old?)
    "photos_differ_fields_same": ([H["a"], H["b"]], [H["c"], H["d"]], {}, False),
    "shared_photos_new_price": ([H["a"], H["b"]], [H["a"], H["b"], H["e"]], {"price_vnd": 15_000_000}, True),
    "no_codes_fields_same": ([H["a"]], [], {}, True),
    "no_codes_no_street": ([H["a"]], [], {"street": None}, False),
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_bot_equals_web_equals_canxem(h, monkeypatch, case):
    old_codes, new_codes, over, expected = CASES[case]
    seen = {}
    for place in ("web", "bot", "canxem"):
        old = _home(h, old_codes)
        new = _home(h, new_codes, status="pending_info" if place == "canxem" else "draft", **over)
        names = {"web": lambda: _submit(h, new), "bot": lambda: _bot(h, new, monkeypatch),
                 "canxem": lambda: _notice(h, new)}[place]()
        seen[place] = old in names
        h.sql("UPDATE tg_listings SET status='deleted' WHERE id IN (?, ?)", (old, new))
    assert seen == {"web": expected, "bot": expected, "canxem": expected}, (
        f"spec section 2: one rule for every place; case {case}: expected asked={expected}", seen)


# ---------------------------------------------------------------- web 409 (real HTTP)
def _post(h, **over):
    fields = {k: v for k, v in FULL_PARSED.items()}
    fields.update(over)
    fields = {k: v for k, v in fields.items() if v is not None}
    fields["photo_add_urls"] = ["https://example.com/dupfix-web.jpg"]
    return h.web("POST", "/api/listings", {"fields": fields}, uid=OWNER)


def test_web_409_needs_the_street_when_the_new_post_has_no_photo_codes(h):
    _home(h, [H["a"]])
    status, body = _post(h)                       # same district, PN, price; no street, no building
    assert status != 409, ("spec L2: district + PN + price without street or building is not a duplicate", status, body)


def test_control_web_409_same_street_same_fields(h):
    old = _home(h, [H["a"]])
    status, body = _post(h, street=STREET)
    assert status == 409, (status, body)
    assert str(old) in [str(c.get("id")) for c in body.get("candidates") or []], body
