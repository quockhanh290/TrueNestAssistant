"""P5: old staging share links move to the copied production database."""
import http.client
import threading

import pytest

import webapp.server as server


@pytest.fixture
def live_server():
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv.server_address[1]
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def request(port, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=body)
        response = conn.getresponse()
        data = response.read()
        return response.status, dict(response.getheaders()), data
    finally:
        conn.close()


def test_unset_means_unchanged_response(monkeypatch, live_server):
    monkeypatch.setattr(server, "SHARE_REDIRECT_BASE", None)
    monkeypatch.setattr(server.share, "render_share_page", lambda *a, **k: ("unchanged", 209))

    status, headers, body = request(live_server, "GET", "/s/old-token?lang=en")

    assert (status, body) == (209, b"unchanged")
    assert "Location" not in headers


def test_set_means_301_with_path_and_query_kept(monkeypatch, live_server):
    monkeypatch.setattr(server, "SHARE_REDIRECT_BASE", "https://app.truenest.vn")

    for method in ("GET", "HEAD"):
        status, headers, body = request(
            live_server, method, "/s/aB_12/detail?lang=en&pick=home%3A7"
        )
        assert status == 301
        assert headers["Location"] == (
            "https://app.truenest.vn/s/aB_12/detail?lang=en&pick=home%3A7"
        )
        assert body == b""


def test_post_gets_308(monkeypatch, live_server):
    monkeypatch.setattr(server, "SHARE_REDIRECT_BASE", "https://app.truenest.vn")

    status, headers, _ = request(
        live_server, "POST", "/s/token/book?source=old", body=b'{"listing_id":"l1"}'
    )

    assert status == 308
    assert headers["Location"] == "https://app.truenest.vn/s/token/book?source=old"


def test_non_share_paths_untouched(monkeypatch, live_server):
    monkeypatch.setattr(server, "SHARE_REDIRECT_BASE", "https://app.truenest.vn")

    for path in ("/v2/", "/api/health", "/media/missing.jpg", "/gioi-thieu"):
        status, headers, _ = request(live_server, "GET", path)
        assert status not in (301, 308), path
        assert "Location" not in headers, path


@pytest.mark.parametrize(
    "value",
    (
        "http://app.truenest.vn",
        "https://app.truenest.vn/extra",
        "https://app.truenest.vn?next=https://evil.example",
        "https://user@app.truenest.vn",
        "not-a-url",
    ),
)
def test_invalid_base_ignored(monkeypatch, caplog, live_server, value):
    with caplog.at_level("WARNING", logger="webapp"):
        parsed = server._parse_share_redirect_base(value)
    monkeypatch.setattr(server, "SHARE_REDIRECT_BASE", parsed)
    monkeypatch.setattr(server.share, "render_share_page", lambda *a, **k: ("unchanged", 209))

    status, headers, body = request(live_server, "GET", "/s/old-token")

    assert parsed is None
    assert "SHARE_REDIRECT_BASE" in caplog.text
    assert (status, body) == (209, b"unchanged")
    assert "Location" not in headers
