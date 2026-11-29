"""DEFAULTS1 acceptance (Opus, 29/11/2026). Spec: docs/specs/defaults1-2026-11-29.md.
The coder must not edit, rename, skip or xfail this file; make it pass in product code.

Owner decision 29/11: at the broker's first save, after "Đúng rồi" and before the missing-field
questions, the bot asks the four default terms (deposit, minimum lease, pets, available date) once,
in one message edited step by step (<= 6 buttons per step). Two ways out only: set defaults, or
"Không dùng mặc định" (then the bot says it will ask those four per listing, and never asks about
defaults again). Defaults fill the current listing at once and every later one; the post wins over a
default; the summary card marks each defaulted field "(mặc định)" on its own line.

Real paths only: feat_intake._process_buffer (the paste flush) and bot.on_callback with fake Telegram
objects (tests/acceptance/groupb/gb_harness.py). Posts: real RID group posts, phones masked, from
.coord/askcount-2026-11-29/result.json (tests/acceptance/defaults1/rid_posts.json). Measured on main
a0b573f1: no defaults question exists; #13 goes straight to "Căn còn thiếu … Mở form bổ sung".
Two tests are controls (green on main): they guard the "do not ask" side of rule 1.
"""
import asyncio
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "groupb"))
from gb_harness import OWNER, Harness, buttons  # noqa: E402

import db  # noqa: E402
from db import listing_defaults as LD  # noqa: E402

POSTS = json.loads((HERE / "defaults1" / "rid_posts.json").read_text(encoding="utf-8"))
DECLINE = "không dùng mặc định"
PER_LISTING = "từng căn"
FOUR = ("cọc", "thuê tối thiểu", "thú cưng", "ngày trống")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


# ---------------------------------------------------------------- helpers
def _photos(key):
    return [f"d1-{key}-{i}" for i in range(min(int(POSTS[key]["images"]), 10))]


def _paste(h, key):
    """Paste flush + "Bỏ qua, tiếp tục": (listing_id, entries). No save tap yet."""
    from intake import feat_intake
    before = {l["id"] for l in db.list_broker_listings(OWNER, limit=1000, statuses=None)}
    cursor = len(h.outbox)
    buf = {"chat_id": OWNER, "texts": [POSTS[key]["text"]], "photos": _photos(key)}

    async def go():
        await feat_intake._process_buffer(OWNER, buf, h.ctx(OWNER))
        await h._drain()
    asyncio.run(go())
    new = [l["id"] for l in db.list_broker_listings(OWNER, limit=1000, statuses=None)
           if l["id"] not in before]
    assert len(new) == 1, f"setup: the paste made {len(new)} listings"
    lid = new[0]
    h.tap(OWNER, f"cfm:hl_done:{lid}")
    return lid, h.outbox[cursor:]


def _save(h, lid):
    """The broker taps "✅ Đúng rồi, lưu tin"."""
    return h.tap(OWNER, f"cfm:save:{lid}")


def _btns(entry):
    return [(getattr(b, "text", "") or "", b) for b in buttons(entry)]


def _all_buttons(entries):
    return [(t, b) for e in entries for t, b in _btns(e)]


def _question(entries):
    """The defaults question: the newest message offering "Không dùng mặc định"."""
    hits = [e for e in entries if any(DECLINE in t.lower() for t, _ in _btns(e))]
    assert hits, ("DEFAULTS1: no defaults question (no 'Không dùng mặc định' button) after "
                  "'Đúng rồi'. Messages: " + repr([e.get("text") for e in entries]))
    return hits[-1]


def _label(field, code):
    return dict(LD.choices(field))[code]


def _tap_label(h, entry, label):
    hits = [b for t, b in _btns(entry) if t.strip() == label]
    assert hits, f"no button {label!r} in {[t for t, _ in _btns(entry)]}"
    return h.tap(OWNER, hits[0].callback_data)


def _step_entry(entries, field):
    """The edited defaults message now showing the choices of ``field``."""
    want = {lab for _v, lab in LD.choices(field)}
    hits = [e for e in entries if want & {t.strip() for t, _ in _btns(e)}]
    assert hits, (f"DEFAULTS1: no step for {field} after the last tap: "
                  + repr([(e.get("kind"), e.get("text")) for e in entries]))
    return hits[-1]


def _set_all(h, entries, picks):
    """Walk the four steps from the question; picks = {field: code or None (= ask per listing)}."""
    entry = _question(entries)
    seen = [entry]
    out = []
    for i, field in enumerate(LD.FIELDS):
        entry = entry if i == 0 else _step_entry(out, field)
        if i:
            assert entry["kind"] == "edit", (
                f"step {field} must edit the same message, got a new {entry['kind']}")
            seen.append(entry)
        code = picks.get(field)
        if code is None:
            hits = [b for t, b in _btns(entry) if PER_LISTING in t.lower()]
            assert hits, f"step {field}: no 'Hỏi từng căn' button"
            out = h.tap(OWNER, hits[0].callback_data)
        else:
            out = _tap_label(h, entry, _label(field, code))
    return seen, out


def _missing_prompt_texts(entries):
    return [e.get("text") or "" for e in entries
            if "còn thiếu" in (e.get("text") or "").lower()
            or (e.get("text") or "").rstrip().endswith("?")]


def _offers_defaults(entries):
    """Any message that asks about defaults (the step question or the per-field M5 offer)."""
    for e in entries:
        text = (e.get("text") or "").lower()
        labels = " ".join(t.lower() for t, _ in _btns(e))
        if "làm mặc định" in text or "mặc định" in labels:
            return e
    return None


def _parsed(lid):
    return db.get_listing(lid).get("parsed") or {}


# ---------------------------------------------------------------- rule 1: when
def test_first_save_asks_defaults_before_missing_questions(h):
    """RID #1 (5 missing: WC + the four terms): question comes right after Đúng rồi, nothing else asked."""
    lid, _ = _paste(h, "rid1")
    after = _save(h, lid)
    q = _question(after)
    assert "khách" in (q.get("text") or "").lower(), "C1 must give the reason (renters ask)"
    late = after[after.index(q) + 1:] + after[:after.index(q)]
    assert not any("mở form" in t.lower() for t, _ in _all_buttons(late)), \
        "the missing-field form must wait for the defaults answer"
    assert not any("phòng tắm" in (e.get("text") or "").lower() for e in after), \
        "the missing-field question must wait for the defaults answer"
    assert db.get_listing(lid)["status"] != "submitted"


def test_each_step_has_at_most_six_buttons_and_decline_only_on_first(h):
    lid, _ = _paste(h, "rid13")
    entry = _question(_save(h, lid))
    assert len(buttons(entry)) <= 6
    out = _tap_label(h, entry, _label("deposit_months", "2"))
    for field in LD.FIELDS[1:]:
        step = _step_entry(out, field)
        assert len(buttons(step)) <= 6, f"{field}: {len(buttons(step))} buttons"
        assert any(PER_LISTING in t.lower() for t, _ in _btns(step))
        code = LD.choices(field)[0][0]
        out = _tap_label(h, step, _label(field, code))


def test_broker_with_a_default_is_not_asked_control(h):
    """Control (green on main): a broker who already has one default is never asked."""
    LD.set_default(OWNER, "deposit_months", "1")
    lid, _ = _paste(h, "rid1")
    assert _offers_defaults(_save(h, lid)) is None


def test_open_bridge_does_not_ask_in_round_1_control(h, monkeypatch):
    """Control (green on main): rule 6 is round 2; with a Zalo/WA bridge open the old flow runs and
    the broker stays 'never asked', so the next Telegram save asks."""
    from db import bridge as bridge_db
    monkeypatch.setattr(bridge_db, "active_channel", lambda uid, *a, **k: "zalo")
    lid, _ = _paste(h, "rid1")
    assert _offers_defaults(_save(h, lid)) is None


def test_asked_once_then_never_again_after_setting(h):
    lid, _ = _paste(h, "rid13")
    _set_all(h, _save(h, lid), {"deposit_months": "2", "min_lease_months": "6",
                                "pet_policy": "not_allowed", "available_from": "now"})
    LD.clear_default(OWNER, "deposit_months")          # even with a gap later, no second question
    LD.clear_default(OWNER, "min_lease_months")
    LD.clear_default(OWNER, "pet_policy")
    LD.clear_default(OWNER, "available_from")
    h.ctxs.clear()                                      # the flag lives in the DB, not user_data
    lid2, _ = _paste(h, "rid1")
    assert _offers_defaults(_save(h, lid2)) is None


# ---------------------------------------------------------------- rule 4: apply now + later, post wins
def test_set_defaults_fill_current_listing_and_save_it(h):
    """RID #13 misses exactly the four terms: after the four taps nothing is missing, it saves."""
    lid, _ = _paste(h, "rid13")
    seen, out = _set_all(h, _save(h, lid), {"deposit_months": "2", "min_lease_months": "6",
                                            "pet_policy": "not_allowed", "available_from": "now"})
    p = _parsed(lid)
    assert p.get("deposit_months") == 2 and p.get("min_lease_months") == 6
    assert p.get("pet_policy") == "not_allowed" and p.get("pet_friendly") is False
    assert p.get("available_from"), p
    assert db.get_listing(lid)["status"] == "submitted", \
        "with the four defaults the listing has nothing missing and must be saved"
    assert LD.get_defaults(OWNER) == {"deposit_months": "2", "min_lease_months": "6",
                                      "pet_policy": "not_allowed", "available_from": "now"}
    done = " ".join((e.get("text") or "") for e in out).lower()
    assert "mặc định" in done and "cài đặt" in done, "C2 must confirm and say where to change it"


def test_after_defaults_only_the_other_missing_field_is_asked(h):
    """RID #1: the four terms come from the defaults, only the bathrooms question is left."""
    lid, _ = _paste(h, "rid1")
    _, out = _set_all(h, _save(h, lid), {"deposit_months": "1", "min_lease_months": "3",
                                         "pet_policy": "allowed", "available_from": "now"})
    asked = " ".join(_missing_prompt_texts(out)).lower()
    assert "phòng tắm" in asked, out
    assert not any(w in asked for w in ("cọc", "thú cưng", "thuê tối thiểu", "ngày trống")), asked
    assert db.get_listing(lid)["status"] != "submitted"


def test_post_value_wins_over_default_on_current_listing(h):
    """RID #12 writes 'Minimum 3 months' and 'Available now'; the default 12 months must not win."""
    lid, _ = _paste(h, "rid12")
    _set_all(h, _save(h, lid), {"deposit_months": "2", "min_lease_months": "12",
                                "pet_policy": "allowed", "available_from": "now"})
    p = _parsed(lid)
    assert p.get("min_lease_months") == 3, p.get("min_lease_months")
    assert p.get("deposit_months") == 2
    assert db.get_listing(lid)["status"] == "submitted"


def test_ask_per_listing_leaves_that_field_asked_and_stops_offers(h):
    lid, _ = _paste(h, "rid13")
    _, out = _set_all(h, _save(h, lid), {"deposit_months": "1", "min_lease_months": "6",
                                         "pet_policy": None, "available_from": "now"})
    assert "pet_policy" not in LD.get_defaults(OWNER)
    assert "thú cưng" in " ".join(_missing_prompt_texts(out)).lower(), "pets still asked for this listing"
    pet = [e for e in out if {t.strip() for t, _ in _btns(e)} & {lab for _v, lab in LD.choices("pet_policy")}]
    assert pet, "pet question with buttons"
    after = _tap_label(h, pet[-1], _label("pet_policy", "allowed"))
    assert _offers_defaults(after) is None, "already asked once: no per-field default offer"


# ---------------------------------------------------------------- rule 3: Không dùng mặc định
def test_decline_says_the_four_fields_and_goes_on_with_missing_questions(h):
    lid, _ = _paste(h, "rid1")
    q = _question(_save(h, lid))
    hit = [b for t, b in _btns(q) if DECLINE in t.lower()]
    out = h.tap(OWNER, hit[0].callback_data)
    said = [e for e in out if "mặc định" in (e.get("text") or "").lower()]
    assert said, out
    text = said[0]["text"].lower()
    for word in FOUR:
        assert word in text, f"C3 must name {word!r}: {text}"
    assert "khách" in text and "cài đặt" in text
    urls = [getattr(getattr(b, "web_app", None), "url", "") or "" for _t, b in _btns(said[0])]
    assert any("settings/defaults" in u for u in urls), urls
    assert LD.get_defaults(OWNER) == {}
    later = out[out.index(said[0]) + 1:]
    assert _missing_prompt_texts(later), "the listing must go on to the missing-field questions"
    assert db.get_listing(lid)["status"] != "submitted"


def test_after_decline_second_listing_is_asked_and_never_offered_defaults(h):
    lid, _ = _paste(h, "rid13")
    q = _question(_save(h, lid))
    h.tap(OWNER, [b for t, b in _btns(q) if DECLINE in t.lower()][0].callback_data)
    h.ctxs.clear()
    lid2, _ = _paste(h, "rid12")                       # misses deposit + pets
    first = _save(h, lid2)
    assert _offers_defaults(first) is None, "no defaults question the second time"
    asked = " ".join(_missing_prompt_texts(first)).lower()
    assert "cọc" in asked, f"the second listing is still asked its deposit: {asked}"
    trail = list(first)
    dep = [e for e in first if {t.strip() for t, _ in _btns(e)} & {lab for _v, lab in LD.choices("deposit_months")}]
    assert dep, "deposit question with buttons"
    trail += _tap_label(h, dep[-1], _label("deposit_months", "1"))
    pet = [e for e in trail if {t.strip() for t, _ in _btns(e)} & {lab for _v, lab in LD.choices("pet_policy")}]
    if pet:
        trail += _tap_label(h, pet[-1], _label("pet_policy", "allowed"))
    assert _offers_defaults(trail[len(first):]) is None, \
        "after 'Không dùng mặc định' no per-field 'làm mặc định' offer either"
    assert LD.get_defaults(OWNER) == {}


# ---------------------------------------------------------------- rule 5: card marks
def _card(entries, lid):
    hits = [e for e in entries if any(getattr(b, "callback_data", "") == f"cfm:save:{lid}"
                                      for _t, b in _btns(e))]
    assert hits, "no summary card"
    return hits[-1]["text"]


def test_card_marks_each_defaulted_field_on_its_line_and_not_the_post_value(h):
    """RID #11 writes 'Cọc 2'; defaults: deposit 1, lease 6, pets not allowed, available now."""
    for f, v in (("deposit_months", "1"), ("min_lease_months", "6"),
                 ("pet_policy", "not_allowed"), ("available_from", "now")):
        LD.set_default(OWNER, f, v)
    lid, entries = _paste(h, "rid11")
    lines = _card(entries, lid).splitlines()
    marked = [l for l in lines if "(mặc định)" in l]
    assert any("thú cưng" in l.lower() for l in marked), lines
    assert any("trống" in l.lower() for l in marked), "available 'now' from a default needs its line"
    deposit = [l for l in lines if "cọc" in l.lower() and "mặc định" not in l.lower()]
    assert deposit and "2" in deposit[0], f"post's 'Cọc 2' shown unmarked: {lines}"
    assert _parsed(lid).get("deposit_months") == 2
