"""REGEN-B UI regression checks outside the immutable acceptance tree."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "acceptance" / "regen"))
from regen_harness import Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_node_render_path_exposes_skipped_reason_and_palette_banner(h):
    uid = h.broker(56101)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    h.legacy_post(lid, {"vi": h.stored_posts(lid)["vi"], "ko": "🏠 한국어 cũ"})
    assert h.web_edit(uid, lid, {"price_vnd": 16_000_000})[0] == 200
    status, body = h.web_regenerate(uid, lid)
    # POSTLANG R-J: provenance-free legacy languages require confirmation.
    assert status == 409 and body["error"] == "hand_edited", body
    status, body = h.web_regenerate(uid, lid, confirm=True)
    assert status == 200 and body["skipped"]
    reason = body["skipped"][0]["error_vi"]
    assert h.web_edit(uid, lid, {"price_vnd": 17_000_000})[0] == 200
    result = h.run_page(uid, "/listings/:id/post", {"id": lid}, [{"click": "Tạo lại bài"}])
    assert result["ok"], result
    assert reason in result["snapshots"][-1]["html"]
