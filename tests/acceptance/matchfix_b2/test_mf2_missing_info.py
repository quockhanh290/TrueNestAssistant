"""MATCHFIX B2 acceptance: old listings missing required fields still match,
and the broker is told (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 23/10 (Q1+Q2, relayed by the coordinator): listings saved before the
    required-field rule that miss required fields STILL MATCH (no blocking).
    The broker is told in two places: the listing detail shows a label that
    names the missing fields, and Today shows one line "N căn thiếu thông tin"
    that opens the listing at the missing field. Same on bot and web. New
    listings still cannot be saved without all 12 (REQSPECS, main e41b781).
  field list and Vietnamese labels: main e41b781 db/listing_rules.py
    REQUIRED_LISTING_FIELDS and listing_error_text (labels dict).
  measured 23/10 on 45ad178: bot detail (feat_listings.py:366-455) shows only
    the completeness hint of utils.completeness_score (no bathrooms, no
    deposit); GET /api/listing/<id> (webapp/api.py:379-384) has no
    missing_required key; db/today.py:151-214 has no missing-info item.
  spec = _spec_matchfix_b2.md section 3.4.

Each red assertion is preceded by the guard that the incomplete listing is
still matched, so "hide incomplete listings" can never pass these tests.
"""
import pytest

import db
import db.matching as matching
from db import today
from mf2_harness import OTHER, OWNER, Harness, fold, item_text

# main e41b781 db/listing_rules.py listing_error_text labels
LABEL = {"bathrooms": "Số phòng tắm", "deposit_months": "Tiền cọc",
         "available_from": "Ngày trống", "min_lease_months": "Thời hạn thuê tối thiểu"}
MISSING = ("bathrooms", "deposit_months")        # required order of the 12-field list


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _still_matches(h, lid, name):
    """Guard: the incomplete listing is matched on the shared rule, bot and web."""
    cid = h.client(name="Lan", bedrooms=2, district="Sơn Trà")
    shared = matching.client_matches(OWNER, db.get_client(cid), limit=None)
    assert lid in [i["listing"]["id"] for i in shared["items"]]
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    assert lid in [i.get("id") for i in body.get("items", [])], body
    assert name in h.texts(h.tap(OWNER, f"client:match:{cid}"))
    return cid


def _detail(h, lid):
    out = h.tap(OWNER, f"detail:{lid}:0:s:a")          # feat_listings.py:458-467
    return h.texts(out), h.buttons(out)


def _today_texts(h):
    shared = today.today_items(OWNER)
    bot_text = h.texts(h.tap(OWNER, "menu:back"))      # bot.py:335-339, 1025
    _, body = h.web("GET", "/api/today")               # webapp/api.py:1136
    web_text = "\n".join(item_text(i) for i in body.get("today_items") or [])
    return shared, bot_text, web_text, body


# ---------------------------------------------------------------- detail label
def test_bot_listing_detail_names_missing_fields_and_offers_edit(h):
    lid = h.listing(drop=MISSING, building_name="ThieuA")
    _still_matches(h, lid, "ThieuA")
    text, buttons = _detail(h, lid)
    assert "thieu thong tin" in fold(text), text
    for field in MISSING:
        assert LABEL[field] in text, (field, text)
    assert LABEL["available_from"] not in text, text   # present field not named
    # one button opens the edit of a missing field (feat_listings.py:848-880)
    edit = [b for b in buttons
            if any(b[1].startswith(f"editfield:{lid}:{f}:") for f in MISSING)]
    assert edit, buttons


def test_web_listing_detail_lists_missing_fields_same_as_bot(h):
    lid = h.listing(drop=MISSING, building_name="ThieuB")
    _still_matches(h, lid, "ThieuB")
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200, body
    missing = body.get("missing_required")
    assert isinstance(missing, list), body.keys()
    assert [m.get("field") for m in missing] == list(MISSING), missing
    assert [m.get("label") for m in missing] == [LABEL[f] for f in MISSING], missing
    bot_text, _ = _detail(h, lid)
    for m in missing:                                   # bot = web
        assert m["label"] in bot_text, (m, bot_text)


def test_complete_listing_has_no_missing_label_on_bot_and_web(h):
    lid = h.listing(building_name="DuC")
    _, body = h.web("GET", f"/api/listing/{lid}")
    assert body.get("missing_required") == [], body.get("missing_required")
    text, buttons = _detail(h, lid)
    assert "thieu thong tin" not in fold(text), text
    # paired must-read: an incomplete listing of the same broker is labelled
    other = h.listing(drop=("min_lease_months",), building_name="ThieuC")
    other_text, _ = _detail(h, other)
    assert LABEL["min_lease_months"] in other_text, other_text


# ---------------------------------------------------------------- Today line
def test_today_counts_published_incomplete_listings_on_bot_and_web(h):
    h.listing(building_name="DuD")
    shared, bot_text, web_text, _ = _today_texts(h)
    assert "thieu thong tin" not in fold(bot_text + web_text)   # guard: none yet
    a = h.listing(drop=("bathrooms",), building_name="ThieuD1")
    h.listing(drop=("deposit_months", "pet_policy"), building_name="ThieuD2")
    draft = db.create_listing(OWNER, status="draft",
                              parsed={"price_vnd": 9_000_000, "district": "Sơn Trà"},
                              raw_text="nháp " + "x" * 60, photo_file_ids=["p"])
    h.listing(uid=OTHER, drop=("bathrooms",), building_name="KhacE")
    assert draft
    _still_matches(h, a, "ThieuD1")
    shared, bot_text, web_text, _ = _today_texts(h)
    # 2 = the two published incomplete listings of this broker; the draft and
    # the other broker's listing are not counted (spec 3.4, coordinator default)
    assert "2 căn thiếu thông tin" in "\n".join(item_text(i) for i in shared), shared
    assert "2 căn thiếu thông tin" in bot_text, bot_text
    assert "2 căn thiếu thông tin" in web_text, web_text
    assert len(shared) <= 3, shared


def test_today_line_opens_listing_at_missing_field_on_bot_and_web(h):
    lid = h.listing(drop=("deposit_months",), building_name="ThieuF")
    _still_matches(h, lid, "ThieuF")
    shared, bot_text, _, body = _today_texts(h)
    line = [i for i in shared if "thieu thong tin" in fold(item_text(i))]
    assert line, shared
    assert line[0].get("target") == f"/listings/{lid}/edit?field=deposit_months", line
    web_line = [i for i in body.get("today_items") or []
                if "thieu thong tin" in fold(item_text(i))]
    assert web_line and web_line[0].get("target") == line[0]["target"], web_line
    menu = h.tap(OWNER, "menu:back")
    buttons = h.buttons(menu)
    assert [b for b in buttons
            if b[1].startswith(f"editfield:{lid}:deposit_months:")], buttons
    assert len(buttons) <= 6, buttons                  # owner 18/10: <= 6 buttons
    asked = h.texts(h.tap(OWNER, f"editfield:{lid}:deposit_months:0:s:a"))
    assert "coc" in fold(asked), asked                 # the edit asks for the deposit
