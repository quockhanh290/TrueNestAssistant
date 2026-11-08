"""TILEFALLBACK (owner 08/11): the bot machine's network (FPT Telecom VN) resets every
connection to *.openstreetmap.org since ~07/11, so no map can be drawn.  Tiles must fall
back to tile.openstreetmap.de (same OSM data, same z/x/y scheme) and every failed fetch
must leave one WARNING in the log (until now failures were swallowed silently).

Written by the coordinator before the code.
"""
import io
import logging

import pytest
from PIL import Image


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (256, 256), (10, 120, 200)).save(buf, "PNG")
    return buf.getvalue()


class Net:
    """Fake http_get: hosts listed in `down` raise like the FPT reset, others return a tile."""

    def __init__(self, down=()):
        self.down = tuple(down)
        self.calls = []

    def __call__(self, url, headers=None, timeout=None):
        self.calls.append((url, dict(headers or {})))
        if any(h in url for h in self.down):
            raise ConnectionResetError(10054, "An existing connection was forcibly closed by the remote host")
        return _png()


@pytest.fixture
def mr(monkeypatch, tmp_path):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path))
    import map_render
    monkeypatch.setattr(map_render, "_sleep", lambda s: None)
    return map_render


def _hosts(net):
    return [u.split("/")[2] for u, _ in net.calls]


def test_primary_down_falls_back_to_openstreetmap_de(mr, monkeypatch):
    net = Net(down=["openstreetmap.org"])
    monkeypatch.setattr(mr, "http_get", net)
    data = mr.fetch_tile(17, 104940, 60640)
    assert data, "fetch_tile must return the fallback tile when openstreetmap.org is unreachable"
    assert any(h == "tile.openstreetmap.de" for h in _hosts(net)), _hosts(net)
    de = [u for u, _ in net.calls if "openstreetmap.de" in u][0]
    assert de.endswith("/17/104940/60640.png"), de


def test_fallback_tile_is_cached_so_the_next_call_makes_no_request(mr, monkeypatch):
    net = Net(down=["openstreetmap.org"])
    monkeypatch.setattr(mr, "http_get", net)
    assert mr.fetch_tile(16, 52469, 29810)
    n = len(net.calls)
    assert mr.fetch_tile(16, 52469, 29810)
    assert len(net.calls) == n, "a cached tile must not be fetched again"


def test_primary_up_never_touches_the_fallback(mr, monkeypatch):
    net = Net()
    monkeypatch.setattr(mr, "http_get", net)
    assert mr.fetch_tile(15, 26234, 15160)
    assert _hosts(net) == ["tile.openstreetmap.org"], _hosts(net)


def test_fallback_gets_the_same_identifying_user_agent(mr, monkeypatch):
    net = Net(down=["openstreetmap.org"])
    monkeypatch.setattr(mr, "http_get", net)
    mr.fetch_tile(17, 1, 1)
    de = [h for u, h in net.calls if "openstreetmap.de" in u]
    assert de and de[0].get("User-Agent") == mr.USER_AGENT


def test_every_failed_source_logs_one_warning(mr, monkeypatch, caplog):
    net = Net(down=["openstreetmap.org", "openstreetmap.de"])
    monkeypatch.setattr(mr, "http_get", net)
    with caplog.at_level(logging.WARNING):
        assert mr.fetch_tile(17, 2, 3) is None
    warns = [r for r in caplog.records if r.levelno >= logging.WARNING]
    text = " | ".join(r.getMessage() for r in warns)
    assert len(warns) == 2, f"one WARNING per failed source, got {len(warns)}: {text}"
    assert "tile.openstreetmap.org" in text and "tile.openstreetmap.de" in text, text
    assert "17/2/3" in text, f"the warning names the tile: {text}"


def test_fallback_success_still_logs_the_primary_failure(mr, monkeypatch, caplog):
    net = Net(down=["openstreetmap.org"])
    monkeypatch.setattr(mr, "http_get", net)
    with caplog.at_level(logging.WARNING):
        assert mr.fetch_tile(17, 4, 5)
    warns = [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warns) == 1 and "tile.openstreetmap.org" in warns[0], warns


def test_whole_map_renders_when_primary_is_down(mr, monkeypatch):
    net = Net(down=["openstreetmap.org"])
    monkeypatch.setattr(mr, "http_get", net)
    png = mr.render_map_image({"level": "street", "lat": 16.055, "lon": 108.241, "radius_m": 300})
    assert png, "render_map_image must succeed from the fallback source"
    img = Image.open(io.BytesIO(png))
    assert img.size == tuple(mr.IMAGE_SIZE)


def test_attribution_still_credits_openstreetmap(mr):
    assert "OpenStreetMap" in mr.OSM_ATTRIBUTION
