"""PHOTOINV-2: the renter's offers show a Telegram photo through the server until it is stored.

Owner decision 5/11 (second popup, spec section "Khanh 5/11 (lần 2)"): "always show the
Telegram photo first until the photo is in the store" applies to the broker mini app AND to
the renter's offers (/api/renter/offers/<request> and the home detail inside it). For the
renter the temporary link is signed, valid 1 hour, and only made for a listing that is in
THAT renter's offers (checked on the server when the link is used). The public /s/ page
never uses it (test_photoinv_web.py). Per photo the order is: R2 web_url, else local
/media web_url, else the temporary Telegram link; the list keeps the listing's order.

Reuses the COMPARE world (tests/acceptance/compare/compare_harness.py: temporary SQLite,
real threaded webapp server, renter initData signed by the sale bot). Telegram is faked
at urllib.request.urlopen only (pi_harness.Net). The temporary URL is read from the API
answer and fetched like an <img src>: plain GET, no header.

Red on main 0750939: the renter answer lists only photos that have a web_url (none here).
The CONTROL test is green on main.
"""
import http.client
import io
import os
import pathlib
import re
import sys
import time
import urllib.request
from urllib.parse import urlparse

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "compare"))

from pi_harness import R2_BASE, Net  # noqa: E402
from compare_harness import (  # noqa: E402,F401
    BROKER_TOKEN, L, OTHER_TG, RENTER_TG, ROUTE, SALE_TOKEN, SON_TRA, app, expire, page_of, rw,
)

SECRETS = [t.split(":", 1)[-1] for t in (BROKER_TOKEN, SALE_TOKEN)]


@pytest.fixture
def net(monkeypatch, tmp_path):
    n = Net()
    monkeypatch.setattr(urllib.request, "urlopen", n._fake_urlopen)
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    monkeypatch.setenv("PHOTO_DIR", str(photo_dir))
    monkeypatch.setenv("BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("R2_PUBLIC_BASE", R2_BASE)
    from core import config
    monkeypatch.setattr(config, "BOT_TOKEN", BROKER_TOKEN, raising=False)
    n.photo_dir = str(photo_dir)
    return n


def offered_home(rw, net, photos_spec, tg=RENTER_TG):
    """A home of broker L with the given photos, offered to a fresh request of `tg`.

    photos_spec: list of ("tg", file_id) | ("media", name) | ("r2", key).
    """
    from media import listing_photos
    lid = rw.home(L)
    entries = []
    for kind, value in photos_spec:
        if kind == "tg":
            net.tg_photo(value)
            entries = listing_photos.add_entry(entries, telegram_file_id=value)
        elif kind == "media":
            with open(os.path.join(net.photo_dir, value), "wb") as f:
                f.write(b"\xff\xd8\xff local")
            entries = listing_photos.add_entry(entries, telegram_file_id="tgm-" + value,
                                               web_url="/media/" + value)
        else:
            entries = listing_photos.add_entry(entries, telegram_file_id="tgr-" + value,
                                               web_url=f"{R2_BASE}/{value}")
    rw.db.update_listing(lid, photos=entries)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=tg)
    rw.offer(L, rw.mr_of(rid), [lid])
    return rid, lid


def detail(app, rid, uid=RENTER_TG):
    page = page_of(app, rid, uid=uid)
    assert page["homes"], "no home in the offers answer"
    home = page["homes"][0]
    status, body = app.call("GET", ROUTE + rid + "/home/" + home["key"], uid=uid)
    assert status == 200, (status, body)
    return home, body["home"]


def raw_get(app, url):
    parsed = urlparse(url)
    assert parsed.scheme in ("", "http", "https")
    if parsed.scheme:
        assert parsed.hostname in ("127.0.0.1", "localhost"), f"temporary URL off this server: {url}"
    conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=20)
    try:
        conn.request("GET", parsed.path + (("?" + parsed.query) if parsed.query else ""))
        res = conn.getresponse()
        return res.status, res.getheader("Content-Type") or "", res.read()
    finally:
        conn.close()


def is_temp(url):
    return bool(url) and not url.startswith(R2_BASE) and not url.startswith("/media/")


def flip(url):
    runs = re.findall(r"[A-Za-z0-9_-]{16,}", url)
    assert runs, f"temporary URL carries no hard-to-guess part: {url}"
    run = max(runs, key=len)
    mid = len(run) // 2
    return url.replace(run, run[:mid] + ("A" if run[mid] != "A" else "B") + run[mid + 1:], 1)


def test_renter_sees_telegram_photo_through_the_server(rw, app, net):
    """Red on main: thumb None, photos [] -> the renter sees "Chưa có ảnh"."""
    rid, lid = offered_home(rw, net, [("tg", "rt1"), ("tg", "rt2")])
    home, full = detail(app, rid)
    assert home.get("thumb"), f"offers card has no photo: {home}"
    assert len(full["photos"]) == 2, full["photos"]
    url = full["photos"][0]
    assert is_temp(url), url
    for secret in SECRETS:
        assert secret not in url and secret not in str(full)
    before = len(net.tg_calls)
    status, ctype, body = raw_get(app, url)
    assert status == 200, body[:200]
    assert ctype.startswith("image/"), ctype
    from PIL import Image
    with Image.open(io.BytesIO(body)) as img:
        assert img.size == (64, 64)
    assert ("download", "rt1") in net.tg_calls[before:], "server must fetch from Telegram itself"
    from media import listing_photos
    for e in listing_photos.list_entries(rw.db.get_listing(lid)):
        assert e.get("web_url") is None, "temporary URL must never be stored"


def test_display_order_r2_then_local_then_telegram(rw, app, net):
    """Red on main: the Telegram-only photo is dropped from the list (2 of 3)."""
    rid, _lid = offered_home(rw, net, [("tg", "ord1"), ("media", "a" * 32 + ".jpg"),
                                        ("r2", "broker/" + "b" * 32 + ".jpg")])
    home, full = detail(app, rid)
    got = full["photos"]
    assert len(got) == 3, got
    assert is_temp(got[0]), got
    assert got[1] == "/media/" + "a" * 32 + ".jpg", got
    assert got[2] == f"{R2_BASE}/broker/" + "b" * 32 + ".jpg", got
    assert is_temp(home["thumb"]), "the first photo is Telegram-only, so is the card thumb"


def test_other_renter_or_listing_outside_the_offers_is_refused(rw, app, net):
    """Red on main (no temporary URL). Fix: refused before any Telegram call."""
    rid, lid = offered_home(rw, net, [("tg", "own1")])
    outside = rw.home(L)                         # same broker, never offered to anyone
    _home, full = detail(app, rid)
    url = full["photos"][0] if full["photos"] else None
    assert url and is_temp(url), f"no temporary URL for the renter: {full['photos']}"
    status, _body = app.call("GET", ROUTE + rid, uid=OTHER_TG)
    assert status in (403, 404)
    before = len(net.tg_calls)
    assert raw_get(app, flip(url))[0] in (403, 404)
    for a, b in ((lid, outside), (lid.replace(":", "%3A"), outside.replace(":", "%3A"))):
        if a in url:
            assert raw_get(app, url.replace(a, b))[0] in (403, 404)
    assert net.tg_calls[before:] == [], "refused requests must not reach Telegram"


def test_link_expires_after_one_hour(rw, app, net, monkeypatch):
    """Red on main. Owner 5/11: the renter link lives 1 hour."""
    rid, _lid = offered_home(rw, net, [("tg", "hr1")])
    _home, full = detail(app, rid)
    assert full["photos"] and is_temp(full["photos"][0]), full["photos"]
    url = full["photos"][0]
    later = time.time() + 3600 + 120
    monkeypatch.setattr(time, "time", lambda: later)
    assert raw_get(app, url)[0] in (403, 404, 410)


def test_link_stops_when_the_request_is_no_longer_live(rw, app, net):
    """Red on main. The server re-checks the offer when the link is used."""
    rid, _lid = offered_home(rw, net, [("tg", "ex1")])
    _home, full = detail(app, rid)
    assert full["photos"] and is_temp(full["photos"][0]), full["photos"]
    expire(rw, rid)
    assert raw_get(app, full["photos"][0])[0] in (403, 404, 410)


def test_CONTROL_stored_photos_reach_the_renter_unchanged(rw, app, net):
    """CONTROL (green on main): stored URLs are shown as they are, in order."""
    rid, _lid = offered_home(rw, net, [("media", "c" * 32 + ".jpg"),
                                        ("r2", "broker/" + "d" * 32 + ".jpg")])
    _home, full = detail(app, rid)
    assert full["photos"] == ["/media/" + "c" * 32 + ".jpg",
                              f"{R2_BASE}/broker/" + "d" * 32 + ".jpg"]
