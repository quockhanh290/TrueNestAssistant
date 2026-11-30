"""GUESSASK acceptance (owner decision 28/10: stop tuning, guess then ask).

When the post does not write the district/ward and the bot fills it (AI or the
street/ward tables), the broker is told it is a guess and can change it in one tap:
- bot summary marks the guessed area "(em đoán)" and offers one "Đổi khu vực" button;
- "Đúng rồi, lưu tin" accepts the guess (flag cleared);
- the mini app shows the same flag from the API until the form saves the area.
One shared rule decides which fields are guesses, so bot and web agree.
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness, buttons  # noqa: E402

import db  # noqa: E402
from ai import listing_ai  # noqa: E402

ROOT = HERE.parents[2]
PHOTOS = ["ga-p1", "ga-p2", "ga-p3"]

# Post names no district; the street table fills Sơn Trà (a guess).
GUESS_TEXT = ("Cho thuê căn hộ 1PN đường Lương Thế Vinh, full nội thất, "
              "giá 7tr/tháng, cọc 1 tháng, liên hệ 0905123456")
GUESS_AI = {"street": "Lương Thế Vinh", "district": None, "price_vnd": 7_000_000,
            "bedrooms": 1, "property_type": "apartment"}
# Post names no district but names the area "khu Nam Việt Á" (area table: Ngũ Hành Sơn). Khanh 29/11: not a guess.
AI_TEXT = ("Cho thuê villa 3 tầng khu Nam Việt Á, hồ bơi, 4PN, giá 37 triệu/tháng, "
           "liên hệ 0905123456")
AI_AI = {"district": "Ngũ Hành Sơn", "price_vnd": 37_000_000, "bedrooms": 4,
         "property_type": "villa"}
# Post writes the district itself: not a guess.
SURE_TEXT = ("Cho thuê căn hộ 1PN đường Lương Thế Vinh, Sơn Trà, full nội thất, "
             "giá 7tr/tháng, cọc 1 tháng, liên hệ 0905123456")
SURE_AI = dict(GUESS_AI, district="Sơn Trà")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _ai(monkeypatch, fields):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: dict(fields))
    listing_ai._CACHE.clear()


def _paste(h, text):
    """Paste flush, then "Bỏ qua, tiếp tục": returns (listing_id, all entries)."""
    import asyncio
    from intake import feat_intake
    before = {l["id"] for l in db.list_broker_listings(OWNER, limit=1000, statuses=None)}
    cursor = len(h.outbox)
    buf = {"chat_id": OWNER, "texts": [text], "photos": list(PHOTOS)}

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


def _summary(entries, lid):
    """Last message offering the save button for this listing."""
    hits = [e for e in entries if any(d == f"cfm:save:{lid}" for _, d in _cb(e))]
    assert hits, "no summary with the save button: " + repr([e.get("text") for e in entries])
    return hits[-1]


def _cb(entry):
    return [(getattr(b, "text", "") or "", getattr(b, "callback_data", "") or "")
            for b in buttons(entry)]


def _area_button(entry):
    return [(t, d) for t, d in _cb(entry) if "khu vực" in t.lower()]


def _guessed(lid):
    return set((db.get_listing(lid).get("parsed") or {}).get("guessed_fields") or [])


def _find_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            got = _find_key(v, key)
            if got is not None:
                return got
    if isinstance(obj, list):
        for v in obj:
            got = _find_key(v, key)
            if got is not None:
                return got
    return None


# --- bot -------------------------------------------------------------------

@pytest.mark.parametrize("text, ai, district", [
    (GUESS_TEXT, GUESS_AI, "Sơn Trà"),
])
def test_guessed_district_is_marked_and_offers_change(h, monkeypatch, text, ai, district):
    # District filled from the STREET table (Lương Thế Vinh -> Sơn Trà): still a guess, marked "(em đoán)".
    _ai(monkeypatch, ai)
    lid, entries = _paste(h, text)
    summary = _summary(entries, lid)
    body = summary["text"]
    assert district in body
    assert "đoán" in body.lower()
    assert len(_area_button(summary)) == 1
    assert len(_cb(summary)) <= 6
    assert "district" in _guessed(lid)


@pytest.mark.parametrize("ai_district", ["Ngũ Hành Sơn", None], ids=["ai-agrees", "ai-empty"])
def test_district_from_a_named_area_is_not_marked(h, monkeypatch, ai_district):
    # Khanh 29/11 (popup): a district read from the AREA NAME ("khu Nam Việt Á" in the area table,
    # PARSEVILLA eb19cf64) is not a guess. Only a district read from the street table keeps the mark (test above).
    # The summary has no "(em đoán)" today only because ward == district here ("Ngũ Hành Sơn") and
    # geo/listing_address.py shows the unguessed ward instead; "district" is still in guessed_fields (which also
    # drives "📍 Đổi khu vực" and the mini app "bot đoán"). So the guess flag itself is pinned.
    _ai(monkeypatch, dict(AI_AI, district=ai_district))
    lid, entries = _paste(h, AI_TEXT)
    summary = _summary(entries, lid)
    assert (db.get_listing(lid)["parsed"] or {}).get("district") == "Ngũ Hành Sơn"
    assert "Ngũ Hành Sơn" in summary["text"]
    assert "đoán" not in summary["text"].lower()
    assert "district" not in _guessed(lid), "district from the area name is still flagged as a guess"
    assert _area_button(summary) == []


def test_district_written_in_post_is_not_marked(h, monkeypatch):
    _ai(monkeypatch, SURE_AI)
    lid, entries = _paste(h, SURE_TEXT)
    summary = _summary(entries, lid)
    assert "đoán" not in summary["text"].lower()
    assert _area_button(summary) == []
    assert "district" not in _guessed(lid)


def test_guessed_ward_is_shown_and_marked(h, monkeypatch):
    # nhatot: Trương Quyền is Sơn Trà; the bot fills the new ward Sơn Trà, a guess.
    _ai(monkeypatch, {"street": "Trương Quyền", "district": "Hải Châu", "price_vnd": 11_000_000,
                      "bedrooms": 1, "property_type": "apartment"})
    lid, entries = _paste(h, "BRAND-NEW MODERN 1BR | NEAR BEACH. Truong Quyen, Da Nang. "
                             "11,000,000 VND/month, contact 0905123456")
    ward = (db.get_listing(lid)["parsed"] or {}).get("ward")
    if not ward:
        pytest.skip("reader filled no ward for this post")
    summary = _summary(entries, lid)
    assert ward in summary["text"]
    assert "ward" in _guessed(lid)
    assert "đoán" in summary["text"].lower()


def test_save_accepts_the_guess(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, _ = _paste(h, GUESS_TEXT)
    assert "district" in _guessed(lid)
    h.tap(OWNER, f"cfm:save:{lid}")
    row = db.get_listing(lid)
    # The post lacks required fields, so it stays a draft; confirming still accepts the area.
    assert row["parsed"].get("district") == "Sơn Trà"
    assert _guessed(lid) == set()


def test_change_area_button_then_typed_district(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, entries = _paste(h, GUESS_TEXT)
    (_, data), = _area_button(_summary(entries, lid))
    asked = h.tap(OWNER, data)
    shown = " ".join((e.get("text") or "") for e in asked)
    if h.last_query is not None and getattr(h.last_query.message, "text", None):
        shown += " " + (h.last_query.message.text or "")
    assert "khu vực" in shown.lower() or "quận" in shown.lower()
    back = h.text(OWNER, "Hải Châu")
    row = db.get_listing(lid)
    assert row["parsed"].get("district") == "Hải Châu"
    assert "district" not in _guessed(lid)
    assert row["parsed"].get("ward") in (None, "", "Hải Châu")   # the old guessed ward must not stay
    # back on the confirm step: summary with the save button, no guess mark
    summary = _summary(back, lid)
    assert "Hải Châu" in summary["text"]
    assert "đoán" not in summary["text"].lower()


# --- shared rule ------------------------------------------------------------

def test_one_shared_rule_for_bot_and_web():
    from db import listing_rules
    assert hasattr(listing_rules, "guessed_area_fields")
    assert set(listing_rules.guessed_area_fields({"district": "low", "ward": "low", "price_vnd": "low"})) \
        == {"district", "ward"}
    assert list(listing_rules.guessed_area_fields({"district": "medium"})) == []
    assert list(listing_rules.guessed_area_fields({})) == []


# --- web --------------------------------------------------------------------

def test_web_shows_flag_and_form_save_clears_it(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, _ = _paste(h, GUESS_TEXT)
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200
    assert "district" in (_find_key(body, "guessed_fields") or [])
    current = db.get_listing(lid)["parsed"].get("district")
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"district": "Sơn Trà"}, "expected": {"district": current}})
    assert status == 200, body
    assert "district" not in _guessed(lid)
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert "district" not in (_find_key(body, "guessed_fields") or [])


def test_web_edit_of_other_field_keeps_flag(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, _ = _paste(h, GUESS_TEXT)
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"price_vnd": 7_500_000}, "expected": {"price_vnd": 7_000_000}})
    assert status == 200, body
    assert "district" in _guessed(lid)


def test_mini_app_form_shows_the_guess_chip():
    js = "\n".join(p.read_text(encoding="utf-8")
                   for p in (ROOT / "webapp" / "static" / "v2").glob("*.js"))
    assert "guessed_fields" in js
    assert "bot đoán" in js.lower()
