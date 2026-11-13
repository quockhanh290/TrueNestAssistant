"""UIPOLISH6 acceptance, round 0 (Claude Sonnet; rule R21: Codex must not edit it).
Spec: .coord/uipolish6/_task_uipolish6.md. Base main dcc232c. Items: P no sending without a price, 11, 14+33, 25, 30, 31.
Real path: headless Chromium 390x844 against the real server (harness of tests/acceptance/multi), temp DB;
send rule through the real preview, the real POST /api/share and the real bot picker. Behaviour, not whole sentences (G10).
Copy to tests/acceptance/uipolish6/ before running (the root search needs bot.py above the file).
Guards (green on main on purpose): test_priced_listing_still_prints_price, the two bot save tests, test_web_create_without_price_is_refused, test_unselected_suggestions_stay, test_zalo_hint_kept.
"""
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish6_"), "t.db"))
import pytest  # noqa: E402


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
import db  # noqa: E402
from db import matching, send_rules  # noqa: E402
from listings import write_core  # noqa: E402
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")
LANGS = ("vi", "en", "ko", "zh", "ru")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b):
        m = Mini(h, b)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def nopr(uid, name="NoPrice", status="submitted"):
    """An old row: no real path makes one today, the send rule must still hold if one exists."""
    return db.create_listing(uid, status=status, photo_file_ids=["p"], raw_text="x",
                             parsed={"district": "Sơn Trà", "building_name": name, "bedrooms": 2.0, "area_m2": 50.0},
                             missing_fields=["price_vnd"])


def lines_with(text, name):
    return [ln for ln in text.splitlines() if name in ln]


# ------------------------------------------------ P. no price, nothing to send (owner 31/10: block, no "price on request" words)
FULL = {"district": "Sơn Trà", "building_name": "Save", "bedrooms": 2.0, "bathrooms": 1.0, "property_type": "apartment",
        "furnishing": "full", "available_from": "2026-11-01", "min_lease_months": 6, "deposit_months": 1,
        "pet_policy": "not_allowed", "primary_phone": "0905123456"}


def test_shared_rule_says_a_listing_without_price_is_not_sendable(h):
    me = h.broker(9100)
    assert matching.is_sendable(db.get_listing(nopr(me))) is False
    assert matching.is_sendable(db.get_listing(h.listing(me, "Good"))) is True


@pytest.mark.parametrize("lang", LANGS)
def test_review_refuses_a_listing_without_price_and_says_why(h, lang):
    me = h.broker(9101)
    a, b = nopr(me), h.listing(me, "Good")
    cid = h.client(me)
    pv = send_rules.preview_send(me, [a, b], cid, lang=lang)
    assert not pv.get("ok"), pv
    assert pv.get("kind") == "no_price", pv
    assert "giá" in (pv.get("text_vi") or "").lower(), pv


@pytest.mark.parametrize("status", ["pending_info", "draft", "submitted"])
def test_refusal_names_the_price_not_a_missing_listing(status, h):
    me = h.broker(9105)
    cid = h.client(me)
    r = send_rules.send_refusal(me, [nopr(me, status=status)], cid)
    assert r and r.get("kind") == "no_price", r


def test_web_send_of_listing_without_price_sends_nothing(h):
    me = h.broker(9102)
    a = nopr(me)
    cid = h.client(me)
    for tpl in ("greet", "short", "viewing"):
        code, body = h.web_send(me, cid, [a], lang="vi", template=tpl)
        assert code != 200, (tpl, code, body)
        assert not (isinstance(body, dict) and body.get("message")), (tpl, body)


def test_bot_picker_does_not_offer_a_listing_without_price(h):
    me = h.broker(9103)
    a, b = nopr(me), h.listing(me, "Good")
    cid = h.client(me)
    ids, _ = h.bot_candidates(me, cid)
    assert b in ids and a not in ids, ids


def test_bot_save_without_price_does_not_become_a_listing(h):
    me = h.broker(9106)
    r = write_core.submit_listing(me, raw_text="x", photos=["p"], parsed=dict(FULL))
    assert r.get("submitted") is not True, r
    assert "price_vnd" in r.get("missing_fields", []), r
    assert db.get_listing(r["listing_id"])["status"] != "submitted"


def test_bot_save_with_price_still_works(h):
    me = h.broker(9107)
    r = write_core.submit_listing(me, raw_text="x", photos=["p"], parsed={**FULL, "price_vnd": 9_000_000.0})
    assert db.get_listing(r["listing_id"])["status"] == "submitted", r


def test_web_create_without_price_is_refused(h):
    me = h.broker(9108)
    before = len(db.list_broker_listings(me))
    code, body = h.web("POST", "/api/listings", {"fields": {**FULL, "photo_add_urls": ["https://example.com/a.jpg"]}}, me)
    assert code >= 400 and "price_vnd" in str(body), (code, body)
    assert len(db.list_broker_listings(me)) == before


def test_priced_listing_still_prints_price(h):
    me = h.broker(9104)
    b = h.listing(me, "Good")
    cid = h.client(me)
    t = send_rules.preview_send(me, [b], cid, lang="vi")["text"]
    assert "9tr" in "".join(lines_with(t, "Good")), t


# ------------------------------------------------ UI
def test_photo_hint_is_not_red_when_form_just_opened(h, mini):
    m = mini(h.broker(9111))
    m.open("/listings/new")
    m.settle(500)
    col = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      const r = v.querySelector('.tn-photo-picker__reason'); const g = v.querySelector('.tn-hint');
      if (!r) return null; return [getComputedStyle(r).color, g && getComputedStyle(g).color]; }""")
    assert col is not None, "photo hint missing"
    assert col[0] == col[1], f"photo hint colour {col[0]} differs from a plain hint {col[1]}: reads as an error before any save"


def amen_listing(me, amenities):
    return db.create_listing(me, status="submitted", photo_file_ids=["p"], raw_text="x",
                             parsed={"district": "Sơn Trà", "building_name": "Amen", "price_vnd": 9e6, "bedrooms": 2.0,
                                     "area_m2": 60.0, "amenities": amenities}, missing_fields=[])


def suggestions(m):
    return m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) [data-tag-add="amenities"]')]
                                .map(b => [b.getAttribute('data-tag-value'), b.textContent.trim()])""")


def test_chosen_amenity_code_is_not_offered_again(h, mini):
    me = h.broker(9112)
    lid = amen_listing(me, ["pool"])
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.settle(600)
    sg = suggestions(m)
    assert sg, "no amenity suggestions at all (setup)"
    assert "pool" not in [c for c, _ in sg], f"already chosen but still suggested: {sg[:5]}"


def test_chosen_amenity_typed_as_label_is_not_offered_again(h, mini):
    me = h.broker(9113)
    lid = amen_listing(me, ["Hồ bơi"])
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.settle(600)
    sg = suggestions(m)
    assert sg
    assert "Hồ bơi" not in [t for _, t in sg], f"same words chosen and suggested: {sg[:5]}"


def test_unselected_suggestions_stay(h, mini):
    me = h.broker(9114)
    lid = amen_listing(me, ["pool"])
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.settle(600)
    assert len(suggestions(m)) >= 5


def test_profile_contact_inputs_have_placeholders(h, mini):
    m = mini(h.broker(9115))
    m.open("/profile/edit")
    m.settle(600)
    miss = m.page.evaluate("""() => ['phone','zalo','facebook'].filter(n => { const i = document.querySelector('.view:not([hidden]) [name="'+n+'"]');
         return !i || !(i.getAttribute('placeholder') || '').trim(); })""")
    assert not miss, f"inputs without a placeholder: {miss}"


def test_zalo_hint_kept(h, mini):
    m = mini(h.broker(9116))
    m.open("/profile/edit")
    m.settle(600)
    assert "xoa" in m.page.inner_text(VIEW).lower()


def test_management_fee_has_placeholder(h, mini):
    me = h.broker(9117)
    lid = db.create_listing(me, status="submitted", photo_file_ids=["p"], raw_text="x",
                            parsed={"district": "Sơn Trà", "building_name": "Apt", "price_vnd": 9e6, "bedrooms": 2.0,
                                    "property_type": "apartment"}, missing_fields=[])
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.settle(600)
    ph = m.page.evaluate("""() => { const i = document.querySelector('.view:not([hidden]) [name="management_fee"]');
                                    return i ? (i.getAttribute('placeholder') || '') : null; }""")
    assert ph is not None, "management_fee field not on screen for an apartment"
    assert ph.strip(), "management_fee has no placeholder"


def test_chosen_date_is_shown_as_day_month_year(h, mini):
    me = h.broker(9118)
    lid = db.create_listing(me, status="submitted", photo_file_ids=["p"], raw_text="x",
                            parsed={"district": "Sơn Trà", "building_name": "Dt", "price_vnd": 9e6, "bedrooms": 2.0,
                                    "available_from": "2026-10-19"}, missing_fields=[])
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.settle(600)
    shown = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
        const i = v.querySelector('input[type=date]'); const row = i && i.closest('.tn-fr');
        return row ? row.innerText : null; }""")
    assert shown is not None
    assert "19/10/2026" in shown, f"date field text has no day/month/year line: {shown!r}"


def test_viewing_form_section_titles_do_not_repeat_field_labels(h, mini):
    m = mini(h.broker(9119))
    m.open("/viewings/new")
    m.settle(600)
    d = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      const secs = [...v.querySelectorAll('.tn-sec')].map(e => e.innerText.trim());
      const labs = [...v.querySelectorAll('.tn-fr')].map(f => (f.querySelector('label, b, .tn-fr__l, span') || {innerText: ''}).innerText.trim());
      return {secs: secs, labs: labs}; }""")
    assert d["secs"] and d["labs"], d
    dup = [s for s in d["secs"] if s and s in d["labs"]]
    assert not dup, f"section title repeated as the first field label: {dup} (labels {d['labs'][:6]})"
