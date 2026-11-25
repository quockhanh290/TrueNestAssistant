"""BRIDGEACK (docs/design/bridgeack-2026-11-25.md): chạy test chấp nhận phía cầu Zalo bằng node."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_zalo_bridge_ack_node_tests():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(ROOT / "tests" / "test_bridgeack_zalo_25_11.js")], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]
