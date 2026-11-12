"""DUPCMP acceptance tests, page layer (Opus, round 0, 12/11/2026; gate rules G1, G10-G12, R21).

Spec: .coord/dupcmp/spec.md section 3 (selectors are the contract). Mock approved by Khanh 12/11:
ui/mock-dupcompare-2026-11-12/ (index.html one old home, multi.html three old homes).

Real path (R7): the real mini app (webapp/static/v2) in headless Chromium 390x844 against the real
webapp/server.py on a temporary SQLite file, through tests/acceptance/multi/mt_harness.Mini (the same
harness the other v2 browser tests use). Photo URLs are the real signed /api/tgphoto URLs; only their bytes
are served by the test (no Telegram). Post texts are real forwarded posts (cases.py).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here. test_guard_* are
green on 5eb3235 on purpose; every other test is a strict xfail, red by AssertionError on 5eb3235.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupcmp -q -p no:cacheprovider
"""
import datetime as _dt
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="dupcmp_"), "t.db"))
os.environ["LISTING_AI"] = "0"
import pytest  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402
import db  # noqa: E402
import listing_photos  # noqa: E402
import photos  # noqa: E402
from cases import CASE1_NEW, CASE1_OLDS, CASE2_NEW, CASE2_OLDS  # noqa: E402
from mt_harness import Harness, Mini  # noqa: E402

pytest.importorskip("playwright.sync_api")

SECRET = "777001:DUPCMP-SECRET-TOKEN"
ME = 9401
VN = _dt.timezone(_dt.timedelta(hours=7))
XF = pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="DUPCMP round 0: compare-on-the-spot page not built yet (spec section 3)")


def _jpeg():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), (120, 160, 200)).save(buf, "JPEG")
    return buf.getvalue()


JPEG = _jpeg()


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
    """Mini + the bytes of every signed photo URL + a log of POST bodies (one browser per test)."""

    def __init__(self, h, rewrite=None):
        self.posts = []
        self.rewrite = rewrite
        self.m = Mini(h, ME, route_hook=self._hook)
        self.m.page.on("request", self._req)

    def _hook(self, route):
        req = route.request
        path = urlparse(req.url).path
        if path.startswith("/api/tgphoto/"):
            route.fulfill(status=200, content_type="image/jpeg", body=JPEG)
            return True
        if self.rewrite and req.method == "GET" and path.startswith("/api/canxem/"):
            resp = route.fetch()
            data = resp.json()
            route.fulfill(status=resp.status, content_type="application/json",
                          body=json.dumps(self.rewrite(data)))
            return True
        return False

    def _req(self, req):
        if req.method == "POST" and urlparse(req.url).path.startswith("/api/canxem/"):
            try:
                self.posts.append((urlparse(req.url).path, json.loads(req.post_data or "{}")))
            except ValueError:
                self.posts.append((urlparse(req.url).path, {}))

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


_SEQ = [0]


def mk(rec, status=None, created=None, **over):
    _SEQ[0] += 1
    parsed = {k: v for k, v in {**rec["parsed"], **over}.items() if v is not None}
    lid = db.create_listing(ME, status=status or rec["status"], parsed=parsed, raw_text=rec["raw"],
                            photo_file_ids=[f"p{_SEQ[0]}_{i}" for i in range(rec["photos"])])
    if created is not None:
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(config.DB_PATH)) as conn:
            conn.execute("UPDATE tg_listings SET created_at=? WHERE id=?", (created, lid))
            conn.commit()
    return lid


def dup(new_rec, old_ids):
    new_id = mk(new_rec, status="draft")
    return db.create_duplicate_hold(ME, new_id, "listing", list(old_ids), chat_id=ME)["token"]


def photo_count(lid):
    return len(listing_photos.list_entries(db.get_listing(lid)))


def server_detail(h, token):
    status, body = h.web("GET", f"/api/canxem/dup/{token}", None, ME)
    assert status == 200, (status, body)
    return body


# =============================================================== guards (green on 5eb3235)
def test_guard_dup_screen_keeps_its_two_bottom_buttons(h, pages):
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait("[data-cx-compare]", "dup detail: compare block (CANXEM)")
    mb = p.m.main_button()
    assert mb and mb["text"] == "Cập nhật căn cũ", mb                       # pages-canxem.js:279
    sec = p.eval(".actionbar__btn--secondary", "els => els.map(e => e.innerText.trim())")
    assert sec == ["Vẫn tạo tin mới"], sec                                   # pages-canxem.js:276


# =============================================================== 1. photos (D1)
@XF
def test_two_photo_rows_with_count_date_and_status(h, pages):
    created = _dt.datetime(2026, 11, 9, 20, 0, tzinfo=_dt.timezone.utc).timestamp()   # 10/11 VN
    old = mk(CASE1_OLDS[0], created=created)
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-photorow="new"]', "D1: photo row of the new post")
    p.m.wait('[data-cx-photorow="old"]', "D1: photo row of the old home")
    assert p.m.count('[data-cx-photorow="new"] [data-zoom] img') == CASE1_NEW["photos"]
    assert p.m.count('[data-cx-photorow="old"] [data-zoom] img') == CASE1_OLDS[0]["photos"]
    head = p.eval('[data-cx-photorow="old"]', "els => els.map(e => e.innerText)")[0]
    assert "Tin cũ" in head and "Đang đăng" in head and "10/11" in head, head
    assert str(CASE1_OLDS[0]["photos"]) in head, head
    new_head = p.eval('[data-cx-photorow="new"]', "els => els.map(e => e.innerText)")[0]
    assert "Tin mới" in new_head and str(CASE1_NEW["photos"]) in new_head, new_head
    srcs = p.eval('[data-cx-photorow="old"] [data-zoom] img', "els => els.map(e => e.getAttribute('src'))")
    assert all("/api/tgphoto/" in s for s in srcs), srcs


@XF
def test_tap_a_photo_zooms_it(h, pages):
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-photorow="old"] [data-zoom]', "D1: tappable old photo")
    src = p.eval('[data-cx-photorow="old"] [data-zoom] img', "els => els[1].getAttribute('src')")
    p.m.page.locator('.view:not([hidden]) [data-cx-photorow="old"] [data-zoom]').nth(1).click()
    p.m.settle()
    p.m.wait("body [data-cx-lightbox]", "D1: zoomed photo (may sit outside the view)")
    shown = p.m.page.eval_on_selector("[data-cx-lightbox] img", "e => e.getAttribute('src')")
    assert shown == src, (shown, src)


# =============================================================== 2. compare table (D2)
@XF
def test_table_draws_the_server_rows_and_groups(h, pages):
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-row="price_vnd"]', "D2: compare rows carry data-cx-row")
    server = server_detail(h, token)["olds"][0]
    keys = p.eval("[data-cx-row]", "els => els.map(e => e.getAttribute('data-cx-row'))")
    assert keys == [r["key"] for r in server["rows"]], keys
    assert keys[:2] == ["price_vnd", "address"], keys
    diff_rows = p.eval("[data-cx-row]", "els => els.filter(e => e.querySelectorAll('.is-diff').length)"
                                        ".map(e => e.getAttribute('data-cx-row'))")
    assert diff_rows == [r["key"] for r in server["rows"] if r["differs"]], diff_rows
    assert p.m.count("[data-cx-row] .is-diff") == 2 * len(diff_rows)
    groups = p.eval("[data-cx-group]", "els => els.map(e => [e.getAttribute('data-cx-group'), e.innerText.trim()])")
    assert groups == [["diff", "Khác nhau · 4"], ["same", "Giống nhau hoặc thiếu tin · 7"]], groups


@XF
def test_empty_side_reads_a_dash_and_is_not_coloured(h, pages):
    old = mk(CASE1_OLDS[0])            # area 100, no floor; the new post: floor 4, no area
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-row="area_m2"]', "D2: area row")
    cells = p.eval('[data-cx-row="area_m2"] [data-cx-cell], [data-cx-row="floor_number"] [data-cx-cell]',
                   "els => els.map(e => [e.getAttribute('data-cx-cell'), e.innerText.trim(), e.classList.contains('is-diff')])")
    assert ["new", "—", False] in cells and ["old", "—", False] in cells, cells
    assert not any(c[2] for c in cells), cells


@XF
def test_page_does_not_recompute_the_groups(h, pages):
    """The server says district differs (it does not, really): the page must follow the server."""
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])

    def rewrite(data):
        for entry in data.get("olds") or []:
            rows = entry.get("rows") or []
            for r in rows:
                if r.get("key") == "district":
                    r["differs"], r["group"] = True, "diff"
            entry["rows"] = ([r for r in rows if r.get("group") == "pin"] +
                             [r for r in rows if r.get("group") == "diff"] +
                             [r for r in rows if r.get("group") == "same"])
            entry["diff_count"] = sum(1 for r in rows if r.get("group") == "diff")
            entry["same_count"] = sum(1 for r in rows if r.get("group") == "same")
        return data
    p = pages(rewrite=rewrite)
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-row="district"]', "D2: district row")
    assert p.m.count('[data-cx-row="district"] .is-diff') == 2, "the page must colour what the server marks"
    groups = p.eval("[data-cx-group]", "els => els.map(e => e.innerText.trim())")
    assert groups == ["Khác nhau · 5", "Giống nhau hoặc thiếu tin · 6"], groups


# =============================================================== 3. raw texts (D3)
@XF
def test_both_raw_texts_are_folded(h, pages):
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('details[data-cx-raw="old"]', "D3: folded raw text of the old home", visible=False)
    info = p.eval("details[data-cx-raw]", "els => els.map(e => [e.getAttribute('data-cx-raw'), e.open, e.textContent])")
    assert [i[0] for i in info] == ["new", "old"] and not any(i[1] for i in info), [i[:2] for i in info]
    assert "Nhà 3 tầng 4pn 4wc" in info[0][2] and "MAI CHÍ THỌ" in info[1][2], info


# =============================================================== 4. several old homes (D4)
@XF
def test_pick_the_second_old_home_and_update_it(h, pages):
    olds = [mk(rec) for rec in CASE2_OLDS]
    token = dup(CASE2_NEW, olds)
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait(f'[data-cx-old="{olds[0]}"]', "D4: pick card per old home")
    cards = p.eval("[data-cx-old]", "els => els.map(e => [e.getAttribute('data-cx-old'), e.getAttribute('aria-checked')])")
    assert cards == [[olds[0], "true"], [olds[1], "false"], [olds[2], "false"]], cards
    p.m.tap(f'[data-cx-old="{olds[1]}"]', "D4: pick the second old home")
    cards = p.eval("[data-cx-old]", "els => els.map(e => e.getAttribute('aria-checked'))")
    assert cards == ["false", "true", "false"], cards
    price_old = p.eval('[data-cx-row="price_vnd"] [data-cx-cell="old"]', "els => els.map(e => e.innerText)")
    assert price_old and "22" in price_old[0] and "25" not in price_old[0], price_old
    raw_old = p.eval('details[data-cx-raw="old"]', "els => els.map(e => e.textContent)")
    assert raw_old and "Hyori" in raw_old[0], "raw text follows the picked card"
    before = [photo_count(o) for o in olds]
    p.m.press_main("D4: update the picked old home", expect=r"^Cập nhật căn cũ$")
    sent = [b for path, b in p.posts if path.endswith("/update")]
    assert sent == [{"old_id": olds[1]}], sent
    after = [photo_count(o) for o in olds]
    assert after[1] > before[1] and after[0] == before[0] and after[2] == before[2], (before, after)


@XF
def test_one_old_home_shows_no_pick_cards(h, pages):
    old = mk(CASE1_OLDS[0])
    token = dup(CASE1_NEW, [old])
    p = pages()
    p.m.open(f"/canxem/dup/{token}")
    p.m.wait('[data-cx-photorow="old"]', "D1: old photo row")
    assert p.m.count("[data-cx-old]") == 0


# =============================================================== 5. duplicate draft (D5)
@XF
def test_duplicate_draft_uses_the_same_compare_block(h, pages):
    old = mk(CASE1_OLDS[0])
    street = db.get_listing(old)["parsed"].get("street")
    draft = mk(CASE1_NEW, status="draft", street=street)
    p = pages()
    p.m.open(f"/canxem/draft/{draft}")
    p.m.wait('[data-cx-photorow="old"]', "D5: the draft screen shows the old home's photos")
    assert p.m.count('[data-cx-photorow="old"] [data-zoom] img') == CASE1_OLDS[0]["photos"]
    keys = p.eval("[data-cx-row]", "els => els.map(e => e.getAttribute('data-cx-row'))")
    assert keys[:2] == ["price_vnd", "address"], keys
    mb = p.m.main_button()
    assert mb and mb["text"] == "Cập nhật căn cũ", mb                       # CXDRAFT, pages-canxem.js:252
