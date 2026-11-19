"""DUPUPDATE2-L4 acceptance, page layer (Opus, written before the code, 19/11/2026).

Mock approved by Khanh 19/11: D:/TrueNest/handoff-2026-11-17/dupupdate2-L4-mock/index.html (4 frames at 390px).
Spec: D:/TrueNest/handoff-2026-11-17/dupupdate2-spec.md section 3; Khanh 17/11 Q2 (a+) / Q3 (a); 19/11:
bottom label "Chỉ thêm ảnh và ô trống" when every changed field is unticked but fills / photos remain.

Real path: the real mini app (webapp/static/v2) in headless Chromium 390x844 against the real webapp/server.py
on a temporary SQLite file (tests/acceptance/multi/mt_harness.Mini, like the dupcmp page tests).
Data: REAL Nhà Tốt ads of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json): pair D (same seller,
price 17tr -> 17.5tr, district Sơn Trà -> Hải Châu, area 80 -> 82; the old post lacks the phone and the
electricity / water units) and pair A (price 8.6tr -> 9.6tr, three photos re-used). Photo codes are the ads' real
dHash / pHash. Screen contract (selectors): [data-dupupdate], [data-dupu-group=change|fill], [data-dupu-field=<f>]
(role=checkbox, aria-checked), [data-dupu-all], [data-dupu-fill=<f>], [data-dupu-photos], [data-dupu-old].

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupupdate2_l4 -q -p no:cacheprovider
"""
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="l4page_"), "t.db"))
os.environ["LISTING_AI"] = "0"
import pytest  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))

from core import config  # noqa: E402
import db  # noqa: E402
from media import listing_photos  # noqa: E402
from media import photos  # noqa: E402
from mt_harness import Harness, Mini  # noqa: E402

pytest.importorskip("playwright.sync_api")

SECRET = "777002:L4-SECRET-TOKEN"
ME = 9402
HERE = Path(__file__).resolve().parent
ADS = json.loads((HERE.parent / "dupupdate2" / "nhatot_ads_extract.json").read_text(encoding="utf-8"))["ads"]
PAIR_D = ("135104190", "134509783")
PAIR_A = ("134735742", "134735798")
FROM_AD = ("price_vnd", "area_m2", "bedrooms")
SKIP = ("description", "highlights", "amenities", "amenities_auto")


def _jpeg():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), (120, 160, 200)).save(buf, "JPEG")
    return buf.getvalue()


JPEG = _jpeg()


def parsed_of(ad_id):
    from intake import parser as listing_parser
    ad = ADS[ad_id]
    fields = listing_parser.parse_listing(ad["description"])["fields"]
    out = {k: v for k, v in fields.items() if v not in (None, "", [], {}) and k not in SKIP}
    for key in FROM_AD:
        if ad.get(key) is not None:
            out[key] = ad[key]
    return out


@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    harness = Harness(monkeypatch, tmp_path)
    import server
    monkeypatch.setattr(server, "BOT_TOKEN", SECRET)
    monkeypatch.setattr(config, "BOT_TOKEN", SECRET, raising=False)
    harness.broker(ME)
    return harness


class Page:
    """Mini + the POST bodies sent to /api/canxem/* and /api/listings + hooks to fail a request."""

    def __init__(self, h, fail=None):
        self.posts = []
        self.fail = fail or {}
        self.m = Mini(h, ME, route_hook=self._hook)
        self.m.page.on("request", self._req)

    def _hook(self, route):
        req = route.request
        path = urlparse(req.url).path
        if path.startswith("/api/tgphoto/"):
            route.fulfill(status=200, content_type="image/jpeg", body=JPEG)
            return True
        key = f"{req.method} {path.split('/')[1]}/{path.split('/')[2] if len(path.split('/')) > 2 else ''}"
        for pat, how in self.fail.items():
            if re.search(pat, f"{req.method} {path}"):
                if how == "abort":
                    route.abort()
                else:
                    route.fulfill(status=how, content_type="application/json",
                                  body=json.dumps({"error": "unauthorized", "error_vi": "hết phiên"}))
                return True
        del key
        return False

    def _req(self, req):
        path = urlparse(req.url).path
        if req.method == "POST" and (path.startswith("/api/canxem/") or path == "/api/listings"):
            try:
                self.posts.append((path, json.loads(req.post_data or "{}")))
            except ValueError:
                self.posts.append((path, {}))

    def eval(self, selector, js):
        return self.m.page.eval_on_selector_all(".view:not([hidden]) " + selector, js)

    def close(self):
        self.m.close()


@pytest.fixture
def pages(h):
    made = []

    def make(**kw):
        p = Page(h, **kw)
        made.append(p)
        return p
    yield make
    for p in made:
        p.close()


def seed(ad_id, tag, *, parsed=None, status="submitted", hashes_of=None):
    ad = ADS[ad_id]
    fids = [f"AgL4{tag}{ad_id}_{i}" for i in range(len(ad["dhashes"]))]
    lid = db.create_listing(ME, raw_text=ad["description"], photo_file_ids=fids,
                            parsed=dict(parsed if parsed is not None else parsed_of(ad_id)), status=status)
    src = ADS[hashes_of or ad_id]
    for fid, dh, ph in zip(fids, src["dhashes"], src["phashes"]):
        db.add_photo_hash(lid, f"telegram:{fid}", dh, ph)
    return lid


def question(pair, tag="a", new_parsed=None, new_hashes=None):
    """Old home + the same seller's later post saved as a new home + its open duplicate question."""
    from db import listing_dupupdate as dupupdate
    old_id = seed(pair[0], "o" + tag)
    new_id = seed(pair[1], "n" + tag, parsed=new_parsed, hashes_of=new_hashes)
    hold = dupupdate.create_duplicate_hold_once(ME, new_id, [old_id])
    assert hold
    return old_id, new_id, hold["token"]


def photo_count(lid):
    return len(listing_photos.list_entries(db.get_listing(lid)))


def open_screen(p, token, old_id=None):
    p.m.open(f"/dupupdate/{token}" + (f"/{old_id}" if old_id else ""))
    p.m.wait("[data-dupu-page]", "screen drawn")


def rows(p):
    return p.eval("[data-dupu-field]", "els => els.map(e => [e.getAttribute('data-dupu-field'), "
                                       "e.getAttribute('aria-checked'), e.classList.contains('off')])")


# =============================================================== 1. groups (mock frame 1)
def test_1_screen_draws_old_card_change_group_fill_group_and_photos(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages()
    open_screen(p, token)
    card = p.eval("[data-dupu-old]", "els => els.map(e => e.innerText)")[0]
    assert "Sơn Trà" in card or "Monarchy" in card or "Căn" in card, card
    assert str(len(ADS[PAIR_D[0]]["dhashes"])) + " ảnh" in card, card
    head = p.eval('[data-dupu-group="change"]', "els => els.map(e => e.innerText.replace(/\\s+/g,' ').trim())")[0]
    assert head.startswith("Khác nhau · 3/3 được chọn") and "Bỏ chọn hết" in head, head
    assert sorted(r[0] for r in rows(p)) == ["area_m2", "district", "price_vnd"], rows(p)
    assert all(r[1] == "true" for r in rows(p)), "mặc định chọn hết (Khanh Q3 a)"
    fill = p.eval("[data-dupu-fill]", "els => els.map(e => e.getAttribute('data-dupu-fill'))")
    assert sorted(fill) == ["electricity_unit", "primary_phone", "water_unit"], fill
    # L4b (Khanh 19/11) replaced "the Sẽ tự thêm group has no ticks": each empty field is now a tick, on by
    # default (tests/acceptance/dupupdate2_l4b/test_l4b_page.py).
    assert p.eval("[data-dupu-fill]", "els => els.map(e => e.getAttribute('aria-checked'))") == ["true"] * 3
    ph = p.eval("[data-dupu-photos]", "els => els.map(e => e.innerText.replace(/\\s+/g,' '))")[0]
    pv = db_preview(token, old)
    assert f"+{pv['photos_new']} ảnh mới" in ph, ph
    mb = p.m.main_button()
    assert mb["text"] == "Cập nhật 3 trường" and not mb["disabled"], mb
    sec = p.eval(".actionbar__btn--secondary", "els => els.map(e => e.innerText.trim())")
    assert sec == ["Vẫn tạo căn mới"], sec


def db_preview(token, old_id):
    from intake import review_queue
    return review_queue.dup_preview(ME, token, old_id)


def test_1b_old_and_new_values_come_from_the_server_preview(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages()
    open_screen(p, token)
    price = p.eval('[data-dupu-field="price_vnd"]', "els => els.map(e => e.innerText.replace(/\\s+/g,' '))")[0]
    assert "17" in price and "17,5" in price.replace(".", ","), price
    district = p.eval('[data-dupu-field="district"]', "els => els.map(e => e.innerText)")[0]
    assert "Sơn Trà" in district and "Hải Châu" in district, district


# =============================================================== 2. unticking (mock frame 3)
def test_2_untick_price_keeps_old_price_and_sends_exact_accept_fields(h, pages):
    old, new, token = question(PAIR_D)
    p = pages()
    open_screen(p, token)
    p.m.tap('[data-dupu-field="price_vnd"]', "untick the price")
    assert ("price_vnd", "false", True) in [tuple(r) for r in rows(p)], rows(p)
    head = p.eval('[data-dupu-group="change"]', "els => els.map(e => e.innerText.replace(/\\s+/g,' '))")[0]
    assert "2/3 được chọn" in head, head
    assert "giữ giá cũ" in p.eval('[data-dupu-field="price_vnd"]', "els => els.map(e => e.innerText)")[0]
    assert p.m.main_button()["text"] == "Cập nhật 2 trường"
    p.m.press_main("save", r"Cập nhật 2 trường")
    p.m.page.wait_for_timeout(400)
    sent = [b for path, b in p.posts if path.endswith("/update")]
    assert sent, p.posts
    assert sorted(sent[-1]["accept_fields"]) == ["area_m2", "district"], sent
    assert sent[-1].get("old_id") == old, sent
    parsed = db.get_listing(old)["parsed"]
    assert parsed["price_vnd"] == 17_000_000.0, "giá bỏ chọn phải giữ giá cũ"
    assert parsed["district"] == "Hải Châu" and parsed["area_m2"] == 82.0
    assert parsed.get("primary_phone"), "ô trống vẫn được điền"
    assert db.get_listing(new)["status"] == "deleted"
    assert "/dupupdate" not in p.m.path(), "xong thì rời màn này"


def test_2b_select_all_link_toggles_and_label_is_fills_only(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages()
    open_screen(p, token)
    p.m.tap("[data-dupu-all]", "Bỏ chọn hết")
    assert all(r[1] == "false" for r in rows(p)), rows(p)
    assert p.m.main_button()["text"] == "Chỉ thêm ảnh và ô trống", p.m.main_button()
    assert "Chọn hết" in p.eval("[data-dupu-all]", "els => els.map(e => e.innerText)")[0]
    p.m.tap("[data-dupu-all]", "Chọn hết")
    assert all(r[1] == "true" for r in rows(p)) and p.m.main_button()["text"] == "Cập nhật 3 trường"
    p.m.tap("[data-dupu-all]", "Bỏ chọn hết lần nữa")
    p.m.press_main("save fills only", r"Chỉ thêm ảnh và ô trống")
    p.m.page.wait_for_timeout(400)
    sent = [b for path, b in p.posts if path.endswith("/update")]
    assert sent and sent[-1]["accept_fields"] == [], sent
    parsed = db.get_listing(old)["parsed"]
    assert parsed["price_vnd"] == 17_000_000.0 and parsed["district"] == "Sơn Trà" and parsed["area_m2"] == 80.0
    assert parsed.get("primary_phone")


# =============================================================== 3. label for photos only (mock frame 4)
def test_3_only_new_photos_has_no_checkbox_and_reads_them_n_anh(h, pages):
    old_parsed = parsed_of(PAIR_A[0])
    old_id = seed(PAIR_A[0], "oq", parsed=old_parsed)
    new_id = seed(PAIR_A[1], "nq", parsed=dict(old_parsed))        # the same fields, only the photos differ
    from db import listing_dupupdate as dupupdate
    token = dupupdate.create_duplicate_hold_once(ME, new_id, [old_id])["token"]
    pv = db_preview(token, old_id)
    assert not pv["change"] and not pv["fill"] and pv["photos_new"] > 0, pv
    p = pages()
    open_screen(p, token)
    assert p.eval("[data-dupu-field]", "els => els.length") == 0
    assert p.m.main_button()["text"] == f"Thêm {pv['photos_new']} ảnh", p.m.main_button()
    p.m.press_main("add photos", r"^Thêm \d+ ảnh$")
    p.m.page.wait_for_timeout(400)
    sent = [b for path, b in p.posts if path.endswith("/update")]
    assert sent and sent[-1]["accept_fields"] == [], sent
    assert photo_count(old_id) == len(ADS[PAIR_A[0]]["dhashes"]) + pv["photos_new"]


def test_3b_nothing_to_do_disables_the_main_button(h, pages):
    old_parsed = parsed_of(PAIR_A[0])
    old_id = seed(PAIR_A[0], "oz", parsed=old_parsed)
    new_id = seed(PAIR_A[0], "nz", parsed=dict(old_parsed))        # the very same post and photos
    from db import listing_dupupdate as dupupdate
    token = dupupdate.create_duplicate_hold_once(ME, new_id, [old_id])["token"]
    pv = db_preview(token, old_id)
    assert not pv["change"] and not pv["fill"] and pv["photos_new"] == 0, pv
    p = pages()
    open_screen(p, token)
    mb = p.m.main_button()
    assert mb["disabled"], mb


# =============================================================== 4. "Vẫn tạo căn mới"
def test_4_make_new_calls_the_new_action(h, pages):
    old, new, token = question(PAIR_D)
    p = pages()
    open_screen(p, token)
    p.m.page.locator(".view:not([hidden]) .actionbar__btn--secondary").first.click()
    p.m.page.wait_for_timeout(500)
    paths = [path for path, _b in p.posts]
    assert any(path.endswith(f"/dup/{token}/new") for path in paths), paths
    assert db.get_listing(old)["parsed"]["price_vnd"] == 17_000_000.0, "căn cũ không đổi"


# =============================================================== 5. the doors
def test_5_cx_detail_links_to_the_screen_and_back_target_is_the_same_data(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait("[data-dupu-open]", "Cần xem: link Chọn trường để cập nhật")
    p.m.tap("[data-dupu-open]", "open the screen")
    p.m.wait("[data-dupu-page]", "screen drawn")
    assert p.m.path().startswith("/v2/dupupdate/" + token), p.m.path()
    assert sorted(r[0] for r in rows(p)) == ["area_m2", "district", "price_vnd"]


def test_5b_startapp_du_maps_to_the_screen():
    src = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    assert re.search(r"\^du_\(\[0-9a-f\]\{12\}\)\$", src) and "'/dupupdate/'" in src, "router.js needs the du_<token> map"


def test_5c_web_form_door_hands_the_candidate_and_body_to_the_screen():
    src = (ROOT / "webapp" / "static" / "v2" / "pages-forms.js").read_text(encoding="utf-8")
    assert "data-dup-update" in src and "'/dupupdate/form'" in src


def test_5d_form_handoff_screen_posts_update_with_the_forms_own_body(h, pages):
    """Entry (b): the screen opened from the create form sends the SAME body + update + accept_fields."""
    old = seed(PAIR_D[0], "ob")
    p = pages()
    p.m.open("/")
    body = {"fields": {"price_vnd": 17_500_000.0, "photo_add_urls": []}}
    cand = {"id": old, "name": "Monarchy", "created_at": 1760000000, "photo_count": 8,
            "preview": {"listing_id": old, "rows": [], "photos_new": 0, "photos_dup": 0,
                        "change": [{"field": "price_vnd", "label": "Giá", "old": 17_000_000.0, "new": 17_500_000.0}],
                        "fill": []}}
    p.m.page.evaluate("([c, b]) => window.TrueNestForms.open('/dupupdate/form', {cand: c, body: b})", [cand, body])
    p.m.wait("[data-dupu-page]", "form handoff screen")
    assert [r[0] for r in rows(p)] == ["price_vnd"]
    assert p.m.main_button()["text"] == "Cập nhật 1 trường"
    p.m.press_main("save", r"Cập nhật 1 trường")
    p.m.page.wait_for_timeout(500)
    sent = [b for path, b in p.posts if path == "/api/listings"]
    assert sent, p.posts
    assert sent[-1]["duplicate_action"] == "update" and sent[-1]["duplicate_of"] == old
    assert sent[-1]["accept_fields"] == ["price_vnd"] and sent[-1]["fields"]["price_vnd"] == 17_500_000.0, sent[-1]


def test_5e_form_handoff_missing_shows_the_empty_state(h, pages):
    p = pages()
    p.m.open("/dupupdate/form")
    p.m.wait_text("Không còn gì để so sánh", "reload with no handoff")


# =============================================================== 6. states: network error, 401
def test_6_network_error_shows_retry_then_loads(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages(fail={r"GET /api/canxem/dup/": "abort"})
    p.m.open(f"/dupupdate/{token}")
    p.m.wait("[data-retry]", "network error: retry button")
    p.fail.clear()
    p.m.tap("[data-retry]", "retry")
    p.m.wait("[data-dupu-page]", "screen after retry")


def test_6b_session_expired_on_load_says_so(h, pages):
    _old, _new, token = question(PAIR_D)
    p = pages(fail={r"GET /api/canxem/dup/": 401})
    p.m.open(f"/dupupdate/{token}")
    p.m.wait_text("Phiên đã hết hạn", "401 state")
    assert not p.m.has("[data-dupu-page]")


def test_6c_session_expired_on_save_keeps_the_screen_and_the_ticks(h, pages):
    old, _new, token = question(PAIR_D)
    p = pages(fail={r"POST /api/canxem/dup/.*/update": 401})
    open_screen(p, token)
    p.m.tap('[data-dupu-field="price_vnd"]', "untick")
    p.m.press_main("save")
    p.m.page.wait_for_timeout(500)
    assert p.m.has("[data-dupu-page]"), "401 khi lưu không được đẩy ra khỏi màn"
    assert ("price_vnd", "false", True) in [tuple(r) for r in rows(p)], "ô đã chọn phải còn nguyên"
    assert db.get_listing(old)["parsed"]["price_vnd"] == 17_000_000.0


def test_6d_loading_state_is_a_skeleton_not_a_blank_page(h, pages):
    _old, _new, token = question(PAIR_D)
    p = pages()
    p.m.page.route("**/api/canxem/dup/**", lambda route: (p.m.page.wait_for_timeout(600), route.continue_()))
    p.m.page.goto(p.m.base + f"/v2/dupupdate/{token}?demo=1&broker_id={ME}")
    p.m.wait('[role="status"]', "skeleton while loading", timeout=1500)


def test_6e_question_gone_says_so(h, pages):
    p = pages()
    p.m.open("/dupupdate/0123456789ab")
    p.m.wait_text("Không tìm thấy mục này", "404: gone")
