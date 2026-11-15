"""Nen gzip cho tep tinh (ra soat khach thue 15/11): chi khi client xin, noi dung giai nen y het."""
import gzip
import http.client
import os
import shutil
import threading

import pytest

from webapp import server

SOURCE_STATIC = os.path.join(os.path.dirname(server.__file__), "static")


@pytest.fixture
def srv(tmp_path, monkeypatch):
    static = tmp_path / "static"
    shutil.copytree(SOURCE_STATIC, static)
    monkeypatch.setattr(server, "STATIC_DIR", str(static))
    s = server.Server(("127.0.0.1", 0), server.Handler)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    try:
        yield s, static
    finally:
        s.shutdown(); s.server_close(); t.join(timeout=5)


def get(s, path, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=10)
    c.request("GET", path, headers=headers or {})
    r = c.getresponse()
    out = r.status, dict(r.getheaders()), r.read()
    c.close()
    return out


def test_js_is_gzipped_when_asked_and_identical_after_decode(srv):
    s, static = srv
    raw = (static / "v2" / "pages-me.js").read_bytes()
    assert len(raw) > 1024
    st, h, body = get(s, "/static/v2/pages-me.js?v=abc", {"Accept-Encoding": "gzip"})
    assert st == 200 and h["Content-Encoding"] == "gzip" and h["Vary"] == "Accept-Encoding"
    assert "immutable" in h["Cache-Control"]
    assert len(body) < len(raw) / 2 and gzip.decompress(body) == raw
    assert int(h["Content-Length"]) == len(body)


def test_no_gzip_without_accept_encoding_and_fonts_untouched(srv):
    s, static = srv
    raw = (static / "v2" / "pages-me.js").read_bytes()
    st, h, body = get(s, "/static/v2/pages-me.js")
    assert st == 200 and "Content-Encoding" not in h and body == raw
    font = next((static / "v2" / "fonts").glob("*.woff2"))
    st, h, body = get(s, "/static/v2/fonts/" + font.name, {"Accept-Encoding": "gzip"})
    assert st == 200 and "Content-Encoding" not in h


def test_etag_304_still_works_with_gzip(srv):
    s, _ = srv
    st, h, _ = get(s, "/static/v2/me.css", {"Accept-Encoding": "gzip"})
    assert st == 200 and "ETag" in h
    st2, _, _ = get(s, "/static/v2/me.css", {"Accept-Encoding": "gzip", "If-None-Match": h["ETag"]})
    assert st2 == 304
