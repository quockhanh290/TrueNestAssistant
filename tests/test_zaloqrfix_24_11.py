"""ACCEPTANCE ZALOQRFIX (docs/design/zaloqrfix-2026-11-24.md) — viết trước, Codex không sửa.

Chạy zalo_bridge/test_qrlogin.js (FakeZalo chép đúng cách zca-js 2.2.0 gọi callback) dưới pytest.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_zaloqrfix_node_acceptance_tests_pass():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(ROOT / "zalo_bridge" / "test_qrlogin.js")], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]
