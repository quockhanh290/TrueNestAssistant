"""KHO PUBLIC K2: GET /kho, /kho/<id>, /api/kho, /api/kho/<id> over the real webapp.server in a thread.
Public (no auth), noindex in header and meta, never framed, rate-limited, filtered and paged, no phone anywhere."""
import http.client
import json
import re
import sqlite3
import threading
from contextlib import closing

import pytest

from kho_public_harness import A, B, C, D, HASH, NAMES, PHONES, add, db, flip  # noqa: F401

import webapp.server as server  # noqa: E402  (puts webapp/ on sys.path)
import kho_public  # noqa: E402


class Web:
    def __init__(self):
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def get(self, path, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            conn.request("GET", path, headers=headers or {})
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw)
            except ValueError:
                data = raw
            return res.status, data, {k.lower(): v for k, v in res.getheaders()}
        finally:
            conn.close()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    kho_public.reset()
    w = Web()
    yield w
    w.close()
    kho_public.reset()


def seed(db):
    add(db, "h1", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000, district="Hải Châu", bedrooms=2)
    add(db, "h2", B, hashes=[HASH[0], flip(HASH[1], 3)], price_vnd=11_000_000, district="Hải Châu", bedrooms=2)
    add(db, "s1", C, hashes=[HASH[2]], price_vnd=8_000_000, district="Sơn Trà", bedrooms=1)
    # house_floors: a complete house (KHO-RULE card quality, spec 2.0 line 99); see
    # test_public_stock.test_a_single_copy_card_scores_its_own_photos for why the card needs the margin today.
    add(db, "s2", D, hashes=[HASH[3]], price_vnd=15_000_000, district="Sơn Trà", bedrooms=3, property_type="house",
        house_floors=3)


def test_list_needs_no_login_and_groups_same_home(web, db):
    seed(db)
    status, data, _ = web.get("/api/kho")
    assert status == 200
    ids = [i["id"] for i in data["items"]]
    assert ids == ["s1", "h2", "s2"], "sorted by price; h1 and h2 are one home shown as the cheaper h2"
    assert data["total"] == 3 and data["facets"]["all"] == 3
    h2 = next(i for i in data["items"] if i["id"] == "h2")
    assert h2["copies"] == 2 and h2["broker"]["name"] == NAMES[B]


def test_noindex_and_no_framing_on_every_kho_path(web, db):
    seed(db)
    for path in ("/kho", "/kho/h2", "/api/kho", "/api/kho/h2", "/api/kho/nope"):
        status, _, headers = web.get(path)
        assert "noindex" in headers.get("x-robots-tag", ""), path
        assert headers.get("x-frame-options") == "DENY", path
        assert "frame-ancestors 'none'" in headers.get("content-security-policy", ""), path


def test_the_page_shell_has_a_noindex_meta_and_escapes_the_id(web, db):
    status, html, _ = web.get("/kho")
    assert status == 200 and re.search(r'<meta name="robots" content="noindex', html)
    status, html, _ = web.get("/kho/a%22%3Cb")
    assert 'a"<b' not in html and 'data-id="a&quot;&lt;b"' in html


def test_other_pages_are_not_marked_noindex(web, db):
    _, _, headers = web.get("/s/unknown-token")
    assert "x-robots-tag" not in headers


def test_filters(web, db):
    seed(db)

    def q(query):
        return [i["id"] for i in web.get("/api/kho?" + query)[1]["items"]]

    assert q("district=s%C6%A1n%20tr%C3%A0") == ["s1", "s2"]
    assert q("min_price=9000000&max_price=14000000") == ["h2"]
    assert q("bedrooms=1,3") == ["s1", "s2"]
    assert q("property_type=house") == ["s2"]
    assert q("sort=price_desc") == ["s2", "h2", "s1"]
    assert q("district=nowhere") == []


def test_paging(web, db):
    seed(db)
    s, d, _ = web.get("/api/kho?limit=2&page=2")
    assert s == 200 and [i["id"] for i in d["items"]] == ["s2"] and d["total"] == 3 and d["limit"] == 2
    assert web.get("/api/kho?limit=9999")[1]["limit"] == kho_public.MAX_LIMIT


@pytest.mark.parametrize("bad", ["min_price=abc", "limit=-1", "page=x", "sort=random", "bedrooms=1,x"])
def test_a_bad_query_is_400(web, db, bad):
    seed(db)
    assert web.get("/api/kho?" + bad)[0] == 400


def test_detail_and_unknown_id(web, db):
    seed(db)
    s, d, _ = web.get("/api/kho/h2")
    assert s == 200 and d["id"] == "h2" and d["price_vnd"] == 11_000_000
    # Rewritten for KHO-RULE (spec .coord/kho-rule/spec.md 2.J line 196-197): every live copy of every home is indexed,
    # so the id of the hidden copy h1 opens the page of its home h2 (it used to be 404).
    s, d, _ = web.get("/api/kho/h1")
    assert s == 200 and d["id"] == "h2" and d["price_vnd"] == 11_000_000, (s, str(d)[:200])
    assert web.get("/api/kho/nope")[0] == 404


def test_no_phone_street_or_internal_id_in_any_response(web, db):
    seed(db)
    texts = [json.dumps(web.get(p)[1], ensure_ascii=False) for p in ("/api/kho", "/api/kho/h2", "/api/kho/s1?lang=en")]
    blob = " ".join(texts)
    for secret in list(PHONES.values()) + ["0909999999", "Bach Dang", "Secret Tower", "raw post", "telegram_file_id",
                                           "fh2_0"]:
        assert secret not in blob, secret
    assert not re.search(r'"broker_id"|"primary_phone"|"street"', blob)


def test_rate_limit_is_429_after_the_limit(web, db, monkeypatch):
    seed(db)
    monkeypatch.setattr(kho_public, "_rate", kho_public.PersistentWindow("kho", 3, 60))
    # ADMINSETTINGS 04/12 (3ea6c3f9): _rate_hit re-reads the cap from the admin setting KHO_WEB_PER_MINUTE on every
    # hit, so the cap of 3 is set through that setting (the admin UI floor is 10, the read itself is not clamped).
    from db import settings
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, path=None: 3 if key == "KHO_WEB_PER_MINUTE" else real_get(key, path))
    codes = [web.get("/api/kho")[0] for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    assert web.get("/api/kho/h2")[0] == 429, "list and detail share the visitor's budget"


def test_a_second_request_inside_the_cache_window_does_not_regroup(web, db, monkeypatch):
    seed(db)
    calls = []
    real = kho_public.public_stock.public_stock
    monkeypatch.setattr(kho_public.public_stock, "public_stock", lambda *a, **k: calls.append(1) or real(*a, **k))
    web.get("/api/kho")
    web.get("/api/kho")
    web.get("/api/kho/h2")
    assert len(calls) == 1
    web.get("/api/kho?lang=en")
    assert len(calls) == 2, "the cache is per language"


def test_only_public_photos_are_listed(web, db):
    """KHO-RULE (spec 2.L line 222, 3.6 line 318): the card needs 5 web_url photos to be on /kho at all, so the
    fixture has 5 public photos (absolute and relative urls) and one Telegram-only photo, which is never listed."""
    add(db, "p1", A, hashes=[HASH[0]], photos=6)
    with closing(sqlite3.connect(db)) as conn:
        entries = [{"id": "e0", "telegram_file_id": "tg0", "web_url": "https://r2.example/a.jpg"},
                   {"id": "e1", "telegram_file_id": "tg1", "web_url": None},
                   {"id": "e2", "telegram_file_id": "tg2", "web_url": "/media/x.jpg"},
                   {"id": "e3", "telegram_file_id": "tg3", "web_url": "https://r2.example/c.jpg"},
                   {"id": "e4", "telegram_file_id": "tg4", "web_url": "https://r2.example/d.jpg"},
                   {"id": "e5", "telegram_file_id": "tg5", "web_url": "/media/y.jpg"}]
        conn.execute("UPDATE tg_listings SET photos=? WHERE id='p1'", (json.dumps(entries),))
        conn.commit()
    s, d, _ = web.get("/api/kho/p1")
    assert [p["ref"] for p in d["photos"]] == ["e0", "e2", "e3", "e4", "e5"]
    s, d, _ = web.get("/api/kho")
    assert d["items"][0]["thumb"] == "https://r2.example/a.jpg" and d["items"][0]["photo_count"] == 5
    assert "photos" not in d["items"][0]
