"""CXTHUMB acceptance tests (Opus, round 0, 08/11/2026; gate rules G1, G10-G12, R21).

The "Cần xem" screen shows a REAL thumbnail for every held item that has photos (kept post,
kept photos, loose photos, duplicate question, unsaved draft) instead of only a kind icon.
Spec: .coord/cxthumb/spec.md. Direction fixed by the owner 08/11: extend the signed
/api/tgphoto URL of PHOTOINV to held photos; ownership is re-checked on the server at every
request; a forged/expired URL is refused before any Telegram call.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here; make the
tests pass in product code. If a test looks wrong, stop and report file:line and the reason.

Behaviour, not sentences (G10): field presence, HTTP status, served bytes, Telegram call log.
No network: Telegram is faked at photos._get_file_path / photos._download_file (the two helpers
webapp/server.py already uses), and urllib.request.urlopen is blocked. Every test has its own
SQLite file (cx_harness). Never import this file outside pytest.

On main every test_* is red because list/detail items carry no thumbnail field and the page has
no <img>; test_guard_* / test_control_* are green on main (fixture works, PHOTOINV path kept).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/cxthumb -q -p no:cacheprovider
"""
import hashlib
import http.client
import io
import json
import os
import re
import sys
import threading
import time
import urllib.request
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "canxem"))

from core import config  # noqa: E402
import db  # noqa: E402
from cx_harness import FULL_PARSED, OTHER, OWNER, POST, Harness  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
SECRET = "777001:CXTHUMB-SECRET-TOKEN-do-not-leak"
TG_URL = re.compile(r"/api/tgphoto/[A-Za-z0-9_\-]+\.[0-9a-fA-F]+")


def _server():
    webapp = str(ROOT / "webapp")
    if webapp not in sys.path:
        sys.path.insert(0, webapp)
    import server
    return server


def _image(fid):
    """A small real JPEG whose bytes differ per Telegram file id."""
    from PIL import Image
    color = tuple(hashlib.sha256(fid.encode()).digest()[:3])
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color).save(buf, "JPEG", quality=95)
    return buf.getvalue()


class Thumbs:
    """Cần xem harness + fake Telegram file API + a plain browser GET (no initData, like <img>)."""

    def __init__(self, monkeypatch, tmp_path):
        self.h = Harness(monkeypatch, tmp_path)
        self.mp = monkeypatch
        self.tg_calls = []
        self.missing = set()
        self.store_calls = []
        server = _server()
        from media import photo_store
        from media import photos
        monkeypatch.setattr(server, "BOT_TOKEN", SECRET)
        monkeypatch.setattr(config, "BOT_TOKEN", SECRET, raising=False)

        def get_file_path(file_id, bot_token, *a, **k):
            self.tg_calls.append(("getFile", file_id))
            assert bot_token == SECRET, "server must use its own bot token"
            return None if file_id in self.missing else f"photos/{file_id}.jpg"

        def download_file(file_path, bot_token, *a, **k):
            fid = file_path.rsplit("/", 1)[-1][:-len(".jpg")]
            self.tg_calls.append(("download", fid))
            return None if fid in self.missing else _image(fid)

        monkeypatch.setattr(photos, "_get_file_path", get_file_path)
        monkeypatch.setattr(photos, "_download_file", download_file)

        def no_net(*a, **k):
            raise AssertionError("network blocked in acceptance tests: %r" % (a[:1],))
        monkeypatch.setattr(urllib.request, "urlopen", no_net)

        def recorder(name):
            def rec(*a, **k):
                self.store_calls.append(name)
                return None
            return rec
        for mod, name in ((photos, "store_photo_bytes"), (photos, "_store_local_photo"),
                          (photos, "_r2_put"), (photos, "upload_listing_photos"),
                          (photo_store, "store_new_photos"), (photo_store, "schedule_new_photos")):
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, recorder(name))

    # -- data ------------------------------------------------------------
    def draft_listing(self, uid=OWNER, photos=("dl1", "dl2")):
        return db.create_listing(uid, status="draft", parsed=dict(FULL_PARSED),
                                 raw_text="Cho thuê căn hộ " + "x" * 60,
                                 photo_file_ids=list(photos))

    # -- web -------------------------------------------------------------
    def items(self, uid=OWNER):
        return self.h.items(uid)

    def item(self, kind, raw_id, uid=OWNER):
        found = self.h.item(kind, raw_id, uid)
        assert found, ("item not listed", kind, raw_id, self.h.items(uid))
        return found

    def detail(self, kind, raw_id, uid=OWNER):
        return self.h.web("GET", f"/api/canxem/{kind}/{raw_id}", uid=uid)

    def browser_get(self, url):
        """GET like an <img> tag: no initData header, no demo parameters."""
        assert isinstance(url, str) and url, url
        path = urlparse(url).path
        server = _server()
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
            try:
                conn.request("GET", path)
                resp = conn.getresponse()
                return resp.status, resp.getheader("Content-Type") or "", resp.read()
            finally:
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=5)

    def sql(self, statement, values=()):
        return self.h.sql(statement, values)


@pytest.fixture
def t(monkeypatch, tmp_path):
    return Thumbs(monkeypatch, tmp_path)


def _thumb(item):
    """The list/detail thumbnail field (spec 2). Red on main: the field does not exist."""
    assert "thumb" in item, ("CXTHUMB spec 2: every Cần xem item carries 'thumb' "
                             "(signed URL or null)", sorted(item))
    return item["thumb"]


def _ok_image(t, url, fid):
    status, ctype, body = t.browser_get(url)
    assert status == 200, (status, body[:200])
    assert ctype.startswith("image/"), ctype
    assert body == _image(fid), f"thumbnail must be the photo {fid}"


def _refused(t, url):
    before = len(t.tg_calls)
    status, _ctype, body = t.browser_get(url)
    assert status in (403, 404, 410), (status, body[:200])
    assert t.tg_calls[before:] == [], "a refused thumbnail URL must not reach Telegram"


def _flip(text, index):
    ch = text[index]
    repl = "A" if ch != "A" else "B"
    if ch in "0123456789abcdef":
        repl = "0" if ch != "0" else "1"
    return text[:index] + repl + text[index + 1:]


# =============================================================== guards / controls (green on main)
def test_guard_fake_telegram_serves_distinct_photos(t):
    assert _image("a") != _image("b") and _image("a") == _image("a")


def test_control_listing_temporary_url_still_served(t):
    """CONTROL (green on main): the PHOTOINV listing URL keeps working after the token is widened."""
    from media import photo_store
    lid = t.draft_listing(photos=("ctl1",))
    entry = db.get_listing(lid)
    from media import listing_photos
    eid = listing_photos.list_entries(entry)[0]["id"]
    url = photo_store.broker_photo_url(lid, eid, OWNER, SECRET)
    _ok_image(t, url, "ctl1")
    t.sql("UPDATE tg_listings SET broker_id=? WHERE id=?", (OTHER, lid))
    _refused(t, url)


# =============================================================== 1. which items carry a thumbnail
def test_every_kind_with_photos_gets_a_working_thumb_of_its_first_photo(t):
    h = t.h
    hold = h.kept_text(photos=("ho1", "ho2"))
    photohold = h.kept_photos(photos=("ph1", "ph2", "ph3"))
    stray = h.choice_hold(photos=("st1", "st2"))
    old = h.listing(photos=1)
    dup, _ = h.dup_hold_on_kept(old, photos=("du1", "du2"))
    draft = t.draft_listing(photos=("dr1", "dr2"))
    expected = {("hold", hold): "ho1", ("photohold", photohold): "ph1",
                ("stray", stray): "st1", ("dup", dup): "du1", ("draft", draft): "dr1"}
    for (kind, raw_id), fid in expected.items():
        url = _thumb(t.item(kind, raw_id))
        assert url and TG_URL.search(url), (kind, url)
        _ok_image(t, url, fid)


def test_dup_held_as_a_draft_listing_shows_that_listings_photo(t):
    old = t.h.listing(photos=1)
    new_id = t.draft_listing(photos=("dn1", "dn2"))
    hold = db.create_duplicate_hold(OWNER, new_id, "listing", [old], chat_id=OWNER)
    _ok_image(t, _thumb(t.item("dup", hold["token"])), "dn1")


def test_items_without_photos_keep_the_icon(t):
    hold = t.h.kept_text(photos=())
    draft = t.draft_listing(photos=())
    for kind, raw_id in (("hold", hold), ("draft", draft)):
        item = t.item(kind, raw_id)
        assert _thumb(item) is None, (kind, item)
        status, body = t.detail(kind, raw_id)
        assert status == 200, body
        assert _thumb(body) is None, body
        assert body.get("thumbs") == [], ("detail 'thumbs' is an empty list when no photo", body)


def test_photohold_with_many_photos_uses_the_first_and_detail_lists_all_in_order(t):
    pid = t.h.kept_photos(photos=("m1", "m2", "m3", "m4"))
    _ok_image(t, _thumb(t.item("photohold", pid)), "m1")
    status, body = t.detail("photohold", pid)
    assert status == 200, body
    thumbs = body.get("thumbs")
    assert isinstance(thumbs, list) and len(thumbs) == 4, body
    for url, fid in zip(thumbs, ("m1", "m2", "m3", "m4")):
        _ok_image(t, url, fid)


def test_list_and_detail_show_the_same_photo(t):
    h = t.h
    cases = [("hold", h.kept_text(photos=("sa1", "sa2"))),
             ("photohold", h.kept_photos(photos=("sb1", "sb2"))),
             ("stray", h.choice_hold(photos=("sc1",))),
             ("draft", t.draft_listing(photos=("sd1",)))]
    for kind, raw_id in cases:
        listed = _thumb(t.item(kind, raw_id))
        status, body = t.detail(kind, raw_id)
        assert status == 200, body
        shown = _thumb(body)
        assert listed and shown, (kind, listed, shown)
        a, b = t.browser_get(listed), t.browser_get(shown)
        assert a[0] == b[0] == 200 and a[2] == b[2], (kind, a[0], b[0])
        assert (body.get("thumbs") or [None])[0] is not None, body
        assert t.browser_get(body["thumbs"][0])[2] == a[2], kind


# =============================================================== 2. who may open the URL
def test_changed_url_is_refused_before_telegram(t):
    pid = t.h.kept_photos(photos=("f1",))
    url = urlparse(_thumb(t.item("photohold", pid))).path
    token = url.rsplit("/", 1)[-1]
    body, sig = token.rsplit(".", 1)
    prefix = url[:-len(token)]
    _refused(t, prefix + body + "." + _flip(sig, len(sig) - 1))       # signature, one char
    _refused(t, prefix + _flip(body, len(body) // 2) + "." + sig)     # payload, one char
    _refused(t, prefix + "garbage")


def test_url_expires(t):
    pid = t.h.kept_text(photos=("x1",))
    url = _thumb(t.item("hold", pid))
    later = time.time() + 25 * 3600
    with patch("time.time", lambda: later):
        status, _c, _b = t.browser_get(url)
    assert status in (403, 404, 410), status


def test_photo_given_to_another_broker_after_the_url_is_refused(t):
    pid = t.h.kept_photos(photos=("o1",))
    sid = t.h.choice_hold(photos=("o2",))
    purl = _thumb(t.item("photohold", pid))
    surl = _thumb(t.item("stray", sid))
    t.sql("UPDATE paste_drafts SET broker_id=? WHERE id=?", (OTHER, pid))
    t.sql("UPDATE paste_photo_holds SET broker_id=? WHERE id=?", (OTHER, sid))
    _refused(t, purl)
    _refused(t, surl)


def test_other_broker_never_receives_the_owners_thumbs(t):
    h = t.h
    pid = h.kept_photos(photos=("n1",))
    sid = h.choice_hold(photos=("n2",))
    urls = [_thumb(t.item("photohold", pid)), _thumb(t.item("stray", sid))]
    paths = [urlparse(u).path for u in urls]
    status, body = h.web("GET", "/api/canxem", uid=OTHER)
    assert status == 200 and body.get("items") == [], body
    for kind, raw_id in (("photohold", pid), ("stray", sid)):
        status, body = t.detail(kind, raw_id, uid=OTHER)
        assert status == 404, (status, body)
        text = json.dumps(body)
        assert not TG_URL.search(text), text
        assert not any(p in text for p in paths), text


def test_dup_pointing_at_another_brokers_listing_never_shows_their_photo(t):
    other_listing = db.create_listing(OTHER, status="submitted", parsed=dict(FULL_PARSED),
                                      raw_text="Cho thuê căn hộ " + "y" * 60,
                                      photo_file_ids=["theirs1", "theirs2"])
    token, _draft = t.h.dup_hold_on_kept(other_listing, photos=("mine1",))
    _ok_image(t, _thumb(t.item("dup", token)), "mine1")
    status, body = t.detail("dup", token)
    assert status == 200, body
    found = TG_URL.findall(json.dumps(body))
    assert found, ("dup detail must show its own photo", body)
    theirs = {_image("theirs1"), _image("theirs2")}
    for path in set(found):
        _s, _c, served = t.browser_get(path)
        assert served not in theirs, "another broker's photo leaked through a dup question"
    assert ("getFile", "theirs1") not in t.tg_calls and ("getFile", "theirs2") not in t.tg_calls


# =============================================================== 3. item gone after the URL was handed out
def test_kept_post_deleted_after_the_url_is_refused(t):
    pid = t.h.kept_text(photos=("d1",))
    url = _thumb(t.item("hold", pid))
    t.sql("DELETE FROM paste_drafts WHERE id=?", (pid,))
    _refused(t, url)


def test_loose_photos_deleted_after_the_url_are_refused(t):
    sid = t.h.choice_hold(photos=("d2",))
    url = _thumb(t.item("stray", sid))
    t.sql("DELETE FROM paste_photo_holds WHERE id=?", (sid,))
    _refused(t, url)


def test_item_expired_after_the_url_is_refused(t):
    pid = t.h.kept_photos(photos=("e1",))
    sid = t.h.choice_hold(photos=("e2",))
    purl = _thumb(t.item("photohold", pid))
    surl = _thumb(t.item("stray", sid))
    past = time.time() - 5
    t.sql("UPDATE paste_drafts SET expires_at=? WHERE id=?", (past, pid))
    t.sql("UPDATE paste_photo_holds SET expires_at=? WHERE id=?", (past, sid))
    _refused(t, purl)
    _refused(t, surl)


def test_item_cancelled_on_the_screen_then_url_is_refused(t):
    pid = t.h.kept_photos(photos=("c1",))
    url = _thumb(t.item("photohold", pid))
    status, body = t.h.act("photohold", pid, "cancel")
    assert status == 200 and body.get("ok"), (status, body)
    _refused(t, url)


# =============================================================== 4. failures and storage
def test_telegram_cannot_serve_gives_a_clean_error_and_keeps_the_photo(t):
    pid = t.h.kept_photos(photos=("gone1", "ok2"))
    url = _thumb(t.item("photohold", pid))
    t.missing.add("gone1")
    status, _c, body = t.browser_get(url)
    assert status in (404, 410, 502, 503), (status, body[:200])
    rows = t.h.rows("SELECT photo_file_ids FROM paste_drafts WHERE id=?", (pid,))
    assert rows and json.loads(rows[0]["photo_file_ids"]) == ["gone1", "ok2"], rows


def test_showing_thumbs_saves_nothing_and_changes_nothing(t):
    h = t.h
    pid = h.kept_photos(photos=("s1", "s2"))
    sid = h.choice_hold(photos=("s3",))
    draft = t.draft_listing(photos=("s4",))
    before = h.rows("SELECT id, photo_file_ids, expires_at FROM paste_drafts ORDER BY id")
    before_h = h.rows("SELECT id, photo_file_ids, expires_at FROM paste_photo_holds ORDER BY id")
    before_l = h.rows("SELECT id, photo_file_ids, photo_urls FROM tg_listings ORDER BY id") \
        if "photo_urls" in {c["name"] for c in h.rows("PRAGMA table_info(tg_listings)")} else None
    for kind, raw_id in (("photohold", pid), ("stray", sid), ("draft", draft)):
        url = _thumb(t.item(kind, raw_id))
        assert t.browser_get(url)[0] == 200, kind
        status, body = t.detail(kind, raw_id)
        for u in body.get("thumbs") or []:
            t.browser_get(u)
    assert t.store_calls == [], ("thumbnails must not download/store photos "
                                 "(PHOTOINV is the only storing path)", t.store_calls)
    assert h.rows("SELECT id, photo_file_ids, expires_at FROM paste_drafts ORDER BY id") == before
    assert h.rows("SELECT id, photo_file_ids, expires_at FROM paste_photo_holds ORDER BY id") \
        == before_h
    if before_l is not None:
        assert h.rows("SELECT id, photo_file_ids, photo_urls FROM tg_listings ORDER BY id") \
            == before_l


def test_api_never_exposes_the_bot_token_or_raw_file_ids(t):
    h = t.h
    pid = h.kept_photos(photos=("rawfid_one",))
    _thumb(t.item("photohold", pid))
    status, body = h.web("GET", "/api/canxem")
    text = json.dumps(body)
    status_d, detail = t.detail("photohold", pid)
    text += json.dumps(detail)
    assert SECRET not in text and SECRET.split(":", 1)[1] not in text
    assert "rawfid_one" not in text, "Telegram file ids stay on the server"


def test_bot_side_list_needs_no_token(t):
    """The bot's Today line counts items through review_queue without a photo token."""
    from intake import review_queue
    pid = t.h.kept_photos(photos=("b1",))
    items = review_queue.list_items(OWNER)
    assert any(i.get("id") == pid for i in items), items
    item = next(i for i in items if i.get("id") == pid)
    assert "thumb" in item and item["thumb"] is None, (
        "without a photo token the shared list keeps 'thumb' null (icon)", item)


# =============================================================== 5. the page
def _page():
    path = V2 / "pages-canxem.js"
    assert path.exists(), path
    return path.read_text(encoding="utf-8")


def test_page_draws_an_img_from_thumb_with_icon_fallback(t):
    js = _page()
    assert re.search(r"\.thumb\b", js), "list row must read item.thumb"
    assert re.search(r"<img\b|createElement\(\s*['\"]img['\"]", js), "a real <img> is drawn"
    assert re.search(r"onerror|addEventListener\(\s*['\"]error['\"]", js), (
        "a photo that fails to load must fall back to the kind icon")
    assert "tn-th--none" in js and "UI.ICON" in js, "the icon tile stays as the fallback"


def test_page_detail_draws_the_photo_grid_from_thumbs(t):
    js = _page()
    assert re.search(r"\.thumbs\b", js), "detail screens draw every held photo from 'thumbs'"


def test_page_stays_on_the_api_layer(t):
    js = _page()
    assert "fetch(" not in js and "XMLHttpRequest" not in js
    assert "window.Telegram" not in js and "location.search" not in js
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", js), "no hex colour outside tokens.css"
    assert "API.canxem" in js
