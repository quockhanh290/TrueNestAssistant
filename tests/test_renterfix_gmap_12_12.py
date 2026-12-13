"""RENTERFIX 12/12 (lỗi 3): the renter's pin map. When Google's map cannot be built (create() throws), the box falls back
to the static map instead of staying an empty slot."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parent / "gmap_create_fail_harness.js"


def _run(throws):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    done = subprocess.run([node, str(HARNESS), throws], capture_output=True, text=True, timeout=25, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_dynamic_map_is_used_when_google_builds_it():
    out = _run("0")
    assert out["created"] == 1 and "data-near-gmap-slot" in out["html"], out


def test_a_throwing_google_map_falls_back_to_the_static_map():
    out = _run("1")
    assert out["created"] == 1, out
    assert "data-near-gmap-slot" not in out["html"], "an empty Google slot is left on screen"
    assert "data-near-map" in out["html"] and "maps.example/static" in out["html"], out["html"]
