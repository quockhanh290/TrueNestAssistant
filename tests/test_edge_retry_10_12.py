"""EDGERETRY 10/12: Worker thu lai o bien (deploy/cloudflare/edge-retry/worker.js). Logic chay bang Node, khong goi mang."""
import shutil
import subprocess
from pathlib import Path

import pytest

DIR = Path(__file__).resolve().parents[1] / "deploy" / "cloudflare" / "edge-retry"


@pytest.mark.skipif(shutil.which("node") is None, reason="can Node")
def test_worker_node_suite_passes():
    out = subprocess.run(["node", "--test", str(DIR / "worker.test.mjs")], capture_output=True, text=True,
                         encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-1000:]
    assert "# fail 0" in out.stdout


def test_wrangler_routes_staging_and_prod_and_no_secret():
    """793a91c5: Khanh cai Worker mot lan, route prod bat cung staging (tu hieu luc khi co DNS)."""
    text = (DIR / "wrangler.toml").read_text(encoding="utf-8")
    live = [l for l in text.splitlines() if "pattern" in l and not l.lstrip().startswith("#")]
    assert len(live) == 2 and "staging.truenest.vn/*" in live[0] and "app.truenest.vn/*" in live[1]
    import re
    assert not re.search(r"[A-Za-z0-9_-]{35,}", text)          # no secret-looking string


def test_deploy_script_reads_token_from_env_only():
    text = (DIR / "deploy.ps1").read_text(encoding="utf-8")
    assert "CLOUDFLARE_API_TOKEN" in text
    assert "Write-Host $env:CLOUDFLARE_API_TOKEN" not in text and "Set-Content" not in text and "Out-File" not in text
