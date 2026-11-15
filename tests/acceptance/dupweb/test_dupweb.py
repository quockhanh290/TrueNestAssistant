"""DUPWEB acceptance, round 0 (Claude Sonnet; rule R21: Codex must not edit this file).
Spec: .coord/dupweb/_task_dupweb.md. Base main e4f6515. Owner decision 31/10: the web add-listing form, on a
suspected duplicate, shows the suspected listing and a button "Vẫn tạo mới" (like the add-client form), same as the bot.
Real path: real webapp/server.py + Chromium 390x844 via the harness of tests/acceptance/multi, temp DB, no real DB.
Copy to tests/acceptance/dupweb/ before running (the root search needs bot.py above the file).
Behaviour, not whole sentences (G10): data fields, status, row counts, selectors, keywords.
Guards (green on main on purpose, named test_guard_ / test_ui_guard_): non-duplicate create, direct duplicate_action
new, the two edit paths as measured today, non-duplicate UI save, parity on non-duplicates.
Contract the tests fix (same shape as the add-client 409, api_clients_deals.py:300):
  POST /api/listings with no duplicate_action on a suspected duplicate answers HTTP 409,
  {"error": "duplicate_listing", "error_vi": text, "candidates": [{"id", "name", ...}]}, name = the listing's display name;
  the call leaves NO extra row (no draft); the same body + duplicate_action "new" (same Idempotency-Key) then creates one
  live (submitted) listing. The form shows a banner with the candidates and one button [data-dup-new] reading "Vẫn tạo mới".
"""
import io
import os
import pathlib
import sys
import tempfile
from urllib.parse import urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="dupweb_"), "t.db"))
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
from media import photos  # noqa: E402
from listings import write_core  # noqa: E402
from mt_harness import Harness, Mini, EXPIRED_TITLE  # noqa: E402

pytest.importorskip("playwright.sync_api")

OLD = "OLDTOA"                       # building name of the listing already live
PHOTO = ["https://example.com/a.jpg"]
BASE = {"district": "Sơn Trà", "building_name": OLD, "bedrooms": 2.0, "bathrooms": 1.0, "property_type": "apartment",
        "furnishing": "full", "available_from": "2026-11-01", "min_lease_months": 6, "deposit_months": 1,
        "pet_policy": "not_allowed", "primary_phone": "0905123456", "price_vnd": 9_400_000.0}
DUP_TEXT_KEYS = ("Vẫn tạo",)       # keyword of the button, not the whole sentence


@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def seeded(h, uid):
    me = h.broker(uid)
    old = h.listing(me, OLD)            # 2PN, 9tr, Sơn Trà, submitted
    return me, old


def rows(me):
    return [r for r in db.list_broker_listings(me, limit=200) if r["status"] != "deleted"]


def statuses(me):
    return sorted(r["status"] for r in rows(me))


def post(h, me, extra=None, idem=None, **over):
    body = {"fields": {**BASE, "photo_add_urls": PHOTO, **over}}
    body.update(extra or {})
    return h.web("POST", "/api/listings", body, me, idem=idem)


def cand_ids(body):
    return [str(c.get("id")) for c in (body.get("candidates") or [])] if isinstance(body, dict) else []


# =============================================================== API: what the server answers
def test_guard_non_duplicate_goes_live(h):
    me, old = seeded(h, 9301)
    code, body = post(h, me, bedrooms=3.0)           # 3PN vs 2PN: not a duplicate
    assert code == 201 and body["status"] == "submitted", (code, body)
    assert statuses(me) == ["submitted", "submitted"], statuses(me)


def test_suspected_duplicate_answers_409_with_the_old_listing(h):
    me, old = seeded(h, 9302)
    code, body = post(h, me)                          # 2PN, 9.4tr, same district: suspected
    assert code == 409, f"suspected duplicate must answer 409, got {code}: status={body.get('status') if isinstance(body, dict) else body!r}"
    assert body.get("error") == "duplicate_listing", body
    assert str(old) in cand_ids(body), f"candidates must name the old listing {old}: {body.get('candidates')!r}"
    names = " ".join(str(c.get("name")) for c in body.get("candidates") or [])
    assert OLD in names, f"candidate must carry the listing's name: {names!r}"
    assert str(body.get("error_vi") or "").strip(), "a Vietnamese sentence for the banner is required"


def test_409_leaves_no_extra_row_and_old_untouched(h):
    me, old = seeded(h, 9303)
    before = db.get_listing(old)["status"]
    post(h, me)
    assert statuses(me) == ["submitted"], f"the refused create must leave no draft: {statuses(me)}"
    assert db.get_listing(old)["status"] == before


def test_409_changes_no_counter_event_or_listing_row(h):
    import sqlite3
    me, old = seeded(h, 9390)

    def counts():
        c = sqlite3.connect(db.DB_PATH) if hasattr(db, "DB_PATH") else db.connect()
        try:
            return (c.execute("SELECT listings_count FROM brokers WHERE user_id=?", (me,)).fetchone()[0],
                    c.execute("SELECT COUNT(*) FROM tg_events").fetchone()[0],
                    c.execute("SELECT COUNT(*) FROM tg_listings").fetchone()[0])
        finally:
            c.close()
    before = counts()
    code, _ = post(h, me)
    assert code == 409, code
    assert counts() == before, (before, counts())


def test_van_tao_moi_makes_exactly_one_live_listing(h):
    me, old = seeded(h, 9304)
    key = "dupweb-k-9304"
    c1, b1 = post(h, me, idem=key)
    assert c1 == 409, f"first call must ask (409), got {c1}"
    c2, b2 = post(h, me, extra={"duplicate_action": "new"}, idem=key)
    assert c2 == 201 and b2["status"] == "submitted", (c2, b2.get("status"), b2.get("error"))
    assert statuses(me) == ["submitted", "submitted"], f"one old + exactly one new, no draft: {statuses(me)}"


def test_second_tap_with_same_key_does_not_make_a_second_listing(h):
    me, old = seeded(h, 9305)
    key = "dupweb-k-9305"
    c1, _ = post(h, me, idem=key)
    assert c1 == 409, f"first call must ask (409), got {c1}"
    c2, b2 = post(h, me, extra={"duplicate_action": "new"}, idem=key)
    c3, b3 = post(h, me, extra={"duplicate_action": "new"}, idem=key)
    assert c2 == 201 and c3 == 201 and b2["id"] == b3["id"], (c2, c3, b2.get("id"), b3.get("id"))
    assert len(rows(me)) == 2, [r["id"] for r in rows(me)]


def test_guard_direct_new_twice_same_key_is_one_listing(h):
    me, old = seeded(h, 9306)
    a = post(h, me, extra={"duplicate_action": "new"}, idem="dupweb-k-9306")
    b = post(h, me, extra={"duplicate_action": "new"}, idem="dupweb-k-9306")
    assert a[0] == 201 and b[0] == 201 and a[1]["id"] == b[1]["id"], (a[0], b[0])
    assert len(rows(me)) == 2


def test_exact_same_content_is_also_asked(h):
    me, old = seeded(h, 9307)
    first = post(h, me, extra={"duplicate_action": "new"}, idem="dupweb-k-9307a")
    assert first[0] == 201
    again = post(h, me, idem="dupweb-k-9307b")        # identical fields a second time
    assert again[0] == 409, f"identical content must be asked too, got {again[0]}"
    assert len(rows(me)) == 2, "old + first new only; the refused one leaves nothing"


# ------------------------------------------------ bot = web on the same data
# (price, bedrooms, district, building) against the live 2PN, 9tr, Sơn Trà, OLDTOA
DUP_CASES = {
    "price+5pct": (9_400_000.0, 2.0, "Sơn Trà", OLD),
    "price+10pct_edge": (9_900_000.0, 2.0, "Sơn Trà", OLD),
    "same_building_other_district": (9_000_000.0, 2.0, "Hải Châu", OLD),
}
NON_CASES = {
    # DUPFIX (owner popup 12/11): district + rooms + price alone is no longer a duplicate;
    # the field rule needs the same building or a street both sides name.
    "broad_same_district_other_building": (8_500_000.0, 2.0, "Sơn Trà", "A-COMPLETELY-OTHER-BLOCK"),
    "other_bedrooms": (9_400_000.0, 3.0, "Sơn Trà", "NEWB"),
    "price_far": (12_000_000.0, 2.0, "Sơn Trà", "NEWB"),
    "other_district_other_building": (9_400_000.0, 2.0, "Hải Châu", "NEWB"),
}


def bot_and_web(h, case, uid):
    price, beds, district, building = case
    bot_me, bot_old = seeded(h, uid)
    web_me, web_old = seeded(h, uid + 1)
    fields = {**BASE, "price_vnd": price, "bedrooms": beds, "district": district, "building_name": building}
    res = write_core.submit_listing(bot_me, raw_text="x", photos=["p"], parsed=dict(fields),
                                    source="bot", duplicate_action="ask", check_missing=True)
    code, body = h.web("POST", "/api/listings", {"fields": {**fields, "photo_add_urls": PHOTO}}, web_me)
    return res, bot_old, code, body, web_old, web_me


@pytest.mark.parametrize("name", sorted(DUP_CASES))
def test_bot_and_web_both_call_it_a_duplicate_of_the_same_listing(h, name):
    res, bot_old, code, body, web_old, _ = bot_and_web(h, DUP_CASES[name], 9400 + 2 * sorted(DUP_CASES).index(name))
    assert res["kind"] == "possible_duplicate" and res["duplicate"]["id"] == bot_old, res
    assert code == 409 and cand_ids(body) == [str(web_old)], f"web must reach the bot's verdict: {code} {cand_ids(body)}"


@pytest.mark.parametrize("name", sorted(NON_CASES))
def test_guard_bot_and_web_both_say_not_a_duplicate(h, name):
    res, bot_old, code, body, web_old, _ = bot_and_web(h, NON_CASES[name], 9420 + 2 * sorted(NON_CASES).index(name))
    assert res["kind"] != "possible_duplicate", res
    assert code == 201 and body["status"] == "submitted", (code, body.get("status"))


# ------------------------------------------------ other paths, measured 31/10 (guards; owner question open)
def test_guard_edit_path_today_publishes_without_asking(h):
    """MEASURED on e4f6515: completing a pending_info listing by PUT /api/listing/<id> publishes it with
    duplicate_action new, no question. Out of scope for DUPWEB: Codex must not change this (owner question)."""
    me, old = seeded(h, 9440)
    p = db.create_listing(me, status="pending_info", photo_file_ids=["x"], raw_text="r",
                          parsed={**BASE, "price_vnd": None, "building_name": "PEND"}, missing_fields=["price_vnd"])
    code, body = h.web("PUT", f"/api/listing/{p}", {"fields": {"price_vnd": 9_300_000}}, me)
    assert code == 200 and db.get_listing(p)["status"] == "submitted", (code, db.get_listing(p)["status"])


def test_guard_status_submit_path_today_publishes_without_asking(h):
    me, old = seeded(h, 9441)
    d = db.create_listing(me, status="draft", photo_file_ids=["x"], raw_text="r",
                          parsed={**BASE, "building_name": "DRAFTX"}, missing_fields=[])
    code, body = h.web("PUT", f"/api/listing/{d}/status", {"status": "submitted"}, me)
    assert code == 200 and db.get_listing(d)["status"] == "submitted", (code, body)


# =============================================================== mini app (Chromium 390x844)
def jpeg():
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(out, "JPEG")
    return out.getvalue()


def fill_form(m, *, price="9400000", beds="2", building=OLD):
    m.open("/listings/new")
    m.wait('input[name="price_vnd"]', "add-listing form")
    m.page.locator(".tn-photo-picker__input").set_input_files({"name": "a.jpg", "mimeType": "image/jpeg", "buffer": jpeg()})
    m.page.wait_for_function("document.querySelector('[data-photo-state]').dataset.photoState === 'ready'")
    v = ".view:not([hidden]) "
    m.page.fill(v + 'input[name="price_vnd"]', price)
    m.page.fill(v + 'input[name="building_name"]', building)
    m.page.select_option(v + 'select[name="district"]', "Sơn Trà")
    for name, val in (("bedrooms", beds), ("bathrooms", "1"), ("property_type", "apartment"),
                      ("furnishing", "full"), ("pet_policy", "not_allowed")):
        m.page.click(v + f'[data-chips="{name}"] button[data-v="{val}"]')
    m.page.fill(v + 'input[name="min_lease_months"]', "6")
    m.page.fill(v + 'input[name="deposit_months"]', "1")
    m.page.fill(v + 'input[name="available_from"]', "2026-11-01")
    m.settle(200)


def save(m):
    m.press_main("Lưu căn", expect=r"^Lưu căn")


def to_dup_screen(m):
    fill_form(m)
    save(m)
    m.wait("[data-dup-new]", "the 'Vẫn tạo mới' button on a suspected duplicate")


def test_ui_guard_non_duplicate_saves_and_says_live(h, mini):
    me, old = seeded(h, 9501)
    m = mini(me)
    fill_form(m, beds="3")
    save(m)
    m.wait_text("Đã lưu căn", "done card")
    assert "đã được đăng" in m.all_text() and not m.has("[data-dup-new]")
    assert statuses(me) == ["submitted", "submitted"]


def test_ui_suspected_duplicate_shows_the_old_listing_not_posted(h, mini):
    me, old = seeded(h, 9502)
    m = mini(me)
    to_dup_screen(m)
    txt = m.all_text()
    assert OLD in txt, f"the suspected listing's name must be shown: {txt[:400]!r}"
    assert "Đã lưu căn" not in txt and "đã được đăng" not in txt, "must not claim the listing is posted"
    assert any(k in m.page.locator(".view:not([hidden]) [data-dup-new]").first.inner_text() for k in DUP_TEXT_KEYS)
    assert statuses(me) == ["submitted"], f"nothing extra saved yet: {statuses(me)}"


def test_ui_van_tao_moi_creates_one_live_listing(h, mini):
    me, old = seeded(h, 9503)
    m = mini(me)
    to_dup_screen(m)
    m.tap("[data-dup-new]", "Vẫn tạo mới")
    m.wait_text("Đã lưu căn", "done card after Vẫn tạo mới")
    assert "đã được đăng" in m.all_text(), "now it is live and says so"
    assert statuses(me) == ["submitted", "submitted"], f"exactly one new live row, no draft: {statuses(me)}"


def test_ui_double_tap_on_van_tao_moi_makes_one_listing(h, mini):
    me, old = seeded(h, 9504)
    m = mini(me)
    to_dup_screen(m)
    m.page.evaluate("() => { const b = document.querySelector('.view:not([hidden]) [data-dup-new]'); b.click(); b.click(); }")
    m.wait_text("Đã lưu căn", "done card")
    m.settle(600)
    assert len(rows(me)) == 2 and statuses(me) == ["submitted", "submitted"], statuses(me)


# ------------------------------------------------ four states on the new screen (CLAUDE.md rule 13)
def second_post_hook(how, held=None):
    seen = {"posts": 0}

    def hook(route):
        req = route.request
        if req.method != "POST" or urlparse(req.url).path != "/api/listings":
            return False
        seen["posts"] += 1
        if seen["posts"] == 1:
            return False                                   # the real 409
        if how == "hold":
            held.append(route)
            return True
        if how == "network":
            route.abort()
        else:
            route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
        return True
    hook.seen = seen
    return hook


def test_ui_state_loading_second_tap_is_ignored_while_saving(h, mini):
    me, old = seeded(h, 9511)
    held = []
    hook = second_post_hook("hold", held)
    m = mini(me, route_hook=hook)
    to_dup_screen(m)
    m.page.evaluate("() => { document.querySelector('.view:not([hidden]) [data-dup-new]').click(); }")
    m.page.wait_for_timeout(400)
    m.page.evaluate("() => { const b = document.querySelector('.view:not([hidden]) [data-dup-new]'); if (b) b.click(); }")
    m.page.wait_for_timeout(300)
    assert hook.seen["posts"] == 2, f"one ask + one 'new' only while the first is in flight: {hook.seen['posts']}"
    for r in held:
        r.continue_()
    m.wait_text("Đã lưu căn", "done card")
    assert len(rows(me)) == 2


def test_ui_state_network_error_keeps_the_question(h, mini):
    me, old = seeded(h, 9512)
    m = mini(me, route_hook=second_post_hook("network"))
    to_dup_screen(m)
    m.tap("[data-dup-new]", "Vẫn tạo mới (network down)")
    m.wait_text("Không kết nối được máy chủ", "network error text")
    assert "Đã lưu căn" not in m.all_text() and m.has("[data-dup-new]"), "can try again"
    assert statuses(me) == ["submitted"]


def test_ui_state_session_expired_shows_the_expired_screen(h, mini):
    me, old = seeded(h, 9513)
    m = mini(me, route_hook=second_post_hook("401"))
    to_dup_screen(m)
    m.tap("[data-dup-new]", "Vẫn tạo mới (401)")
    m.wait_text(EXPIRED_TITLE, "401 state")
    assert "Đã lưu căn" not in m.all_text()


def test_ui_state_empty_candidates_still_asks(h, mini):
    """A 409 whose candidate list is empty or missing still shows the sentence and the button, never 'posted'."""
    me, old = seeded(h, 9514)

    def hook(route):
        if route.request.method == "POST" and urlparse(route.request.url).path == "/api/listings":
            route.fulfill(status=409, content_type="application/json",
                          body='{"error":"duplicate_listing","error_vi":"Căn này có thể trùng căn đã đăng.","candidates":[]}')
            return True
        return False
    m = mini(me, route_hook=hook)
    fill_form(m)
    save(m)
    m.wait("[data-dup-new]", "button with an empty candidate list")
    assert "Đã lưu căn" not in m.all_text() and "Căn này có thể trùng" in m.all_text()
