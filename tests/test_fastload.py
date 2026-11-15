"""FASTLOAD gates through the real webapp HTTP handler."""
import hashlib
import http.client
from html.parser import HTMLParser
import os
from pathlib import Path
import shutil
import sys
import threading

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

import server  # noqa: E402


SOURCE_STATIC = ROOT / "webapp" / "static"
IMMUTABLE = "public, max-age=31536000, immutable"


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []
        self.preloads = []
        self.events = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("type") == "application/x-truenest-script":
            self.scripts.append(attrs["src"])
            self.events.append(("source", attrs["src"]))
        elif tag == "script" and attrs.get("type") == "module":
            self.events.append(("loader", None))
        elif tag == "link" and attrs.get("rel") == "stylesheet":
            self.styles.append(attrs["href"])
        elif tag == "link" and attrs.get("rel") == "preload" and attrs.get("as") == "script":
            self.preloads.append(attrs["href"])
            self.events.append(("preload", attrs["href"]))


def parse_assets(body):
    parser = AssetParser()
    parser.feed(body.decode("utf-8"))
    return parser


@pytest.fixture
def app(tmp_path, monkeypatch):
    static = tmp_path / "static"
    shutil.copytree(SOURCE_STATIC, static)
    monkeypatch.setattr(server, "STATIC_DIR", str(static))
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv, static
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def get(app, path, headers=None):
    srv, _ = app
    conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=10)
    conn.request("GET", path, headers=headers or {})
    response = conn.getresponse()
    result = response.status, dict(response.getheaders()), response.read()
    conn.close()
    return result


def source_assets(static):
    return parse_assets((static / "v2" / "index.html").read_bytes())


def assert_versioned(url):
    path, marker, version = url.partition("?v=")
    assert marker == "?v=" and len(version) == 12
    assert all(char in "0123456789abcdef" for char in version)
    return path, version


def test_index_versions_every_local_asset_and_preserves_script_order(app):
    _, static = app
    expected = source_assets(static)
    status, headers, body = get(app, "/v2/")
    served = parse_assets(body)
    assert status == 200
    assert headers["Cache-Control"] == "no-cache"
    # Meaning: every local script/stylesheet in the source index is served, versioned and in order;
    # the number of assets is whatever the page declares (it grows with features), never zero.
    assert len(served.scripts) == len(expected.scripts) > 0
    assert len(served.styles) == len(expected.styles) > 0
    assert [assert_versioned(url)[0] for url in served.scripts] == expected.scripts
    assert [assert_versioned(url)[0] for url in served.styles] == expected.styles
    assets = served.scripts + served.styles
    assert assets
    for url in assets:
        path, version = assert_versioned(url)
        asset = static / path.removeprefix("/static/")
        assert version == hashlib.sha256(asset.read_bytes()).hexdigest()[:12]


def test_index_hash_changes_after_asset_content_changes(app):
    _, static = app
    first = parse_assets(get(app, "/v2/")[2])
    target_url = first.scripts[0]
    target_path, first_hash = assert_versioned(target_url)
    target = static / target_path.removeprefix("/static/")
    target.write_bytes(target.read_bytes() + b"\n// fastload hash change\n")
    stat = target.stat()
    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
    second = parse_assets(get(app, "/v2/")[2])
    second_path, second_hash = assert_versioned(second.scripts[0])
    assert second_path == target_path
    assert second_hash != first_hash
    assert second_hash == hashlib.sha256(target.read_bytes()).hexdigest()[:12]


BROKER_ONLY = ["pages-forms", "pages-hub", "pages-listings", "pages-lists", "pages-more",
               "pages-tools", "pages-canxem", "pages-admin"]


def _base(url):
    return url.split("?")[0].rsplit("/", 1)[-1].removesuffix(".js")


def test_static_preloads_are_the_renter_set_and_precede_the_execution_loader(app):
    # Khach thue khong duoc tai ma moi gioi: tep nhom moi gioi khong co preload tinh,
    # loader them preload bang JS chi khi man khong phai man khach (ra soat 15/11).
    served = parse_assets(get(app, "/v2/")[2])
    assert [u for u in served.scripts if _base(u) not in BROKER_ONLY] == served.preloads
    assert not [u for u in served.preloads if _base(u) in BROKER_ONLY]
    assert {"pages-me", "pages-offers", "pages-schedule", "forms", "ui2"} <= {_base(u) for u in served.preloads}
    loader_index = served.events.index(("loader", None))
    preload_indexes = [i for i, event in enumerate(served.events) if event[0] == "preload"]
    assert len(preload_indexes) == len(served.preloads) > 0
    assert max(preload_indexes) < loader_index


def test_loader_skip_list_matches_and_renter_screens_do_not_need_skipped_scripts(app):
    body = get(app, "/v2/")[2].decode("utf-8")
    for name in BROKER_ONLY:
        assert "'%s'" % name in body, name
    assert "TrueNestPlatform.path()" in body   # location chi doc qua lop boc nen tang


def test_static_cache_headers_etag_and_font_contract(app):
    status, headers, _ = get(app, "/static/v2/platform.js?v=abc")
    assert status == 200
    assert headers["Cache-Control"] == IMMUTABLE

    status, headers, body = get(app, "/static/v2/platform.js")
    assert status == 200 and body
    assert headers["Cache-Control"] == "no-cache"
    etag = headers["ETag"]
    assert etag.startswith('"') and etag.endswith('"')

    status, headers, body = get(app, "/static/v2/platform.js", {"If-None-Match": etag})
    assert status == 304
    assert body == b""

    status, headers, _ = get(app, "/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2")
    assert status == 200
    assert headers["Cache-Control"] == server.FONT_CACHE_CONTROL
