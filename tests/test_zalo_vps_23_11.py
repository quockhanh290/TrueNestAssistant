"""Test chấp nhận: cầu Zalo trên VPS bản thử (docs/design/zalo-vps-2026-11-23.md Z1-Z6).

Viết trước khi có code. Chỉ đọc tệp trong repo + chạy hai tệp test Node; không chạm VPS, không mạng.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
VPS = ROOT / "deploy" / "vps"
ZB = ROOT / "zalo_bridge"

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    tomllib = None


def _directives(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";", "[")) or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out.setdefault(k.strip(), []).append(v.strip())
    return out


HARDENING = ("NoNewPrivileges", "PrivateTmp", "PrivateDevices", "ProtectSystem", "ProtectHome",
             "ProtectKernelTunables", "ProtectKernelModules", "ProtectControlGroups", "RestrictSUIDSGID",
             "RestrictRealtime", "LockPersonality", "ReadWritePaths", "InaccessiblePaths",
             "TemporaryFileSystem", "BindPaths")


def test_z1_unit_runs_the_bridge_as_truenest_with_the_bot_hardening():
    unit = VPS / "truenest-zalo@.service"
    assert unit.exists(), unit
    d = _directives(unit.read_text(encoding="utf-8"))
    bot = _directives((VPS / "truenest-bot@.service").read_text(encoding="utf-8"))
    assert d.get("User") == ["truenest"] and d.get("Group") == ["truenest"]
    assert d.get("Slice") == ["truenest-%i.slice"]
    assert d.get("EnvironmentFile") == ["/etc/truenest/%i.env"]
    for key in HARDENING:     # same lock-down as the broker bot, value for value
        assert d.get(key) == bot.get(key), (key, d.get(key), bot.get(key))
    assert "MemoryDenyWriteExecute" not in d          # V8 needs JIT
    env = " ".join(d.get("Environment", []))
    assert "ZALO_BRIDGE_DATA=/var/lib/truenest/%i/bridge/zalo" in env, env
    assert "TRUENEST_PYTHON=/opt/truenest/venv/bin/python" in env, env
    start = d.get("ExecStart", [""])[0].split()
    assert len(start) == 2 and start[0].startswith("/") and start[0].endswith("/node"), start
    assert start[1] == "/opt/truenest/app/current/%i/zalo_bridge/bridge.js", start
    assert d.get("Restart") == ["on-failure"]
    assert d.get("StartLimitBurst") and d.get("StartLimitIntervalSec")
    mem = d.get("MemoryMax", [""])[0]
    assert mem.endswith("M") and int(mem[:-1]) <= 300, mem


@pytest.mark.skipif(tomllib is None, reason="tomllib needs Python 3.11")
def test_z2_registry_has_the_staging_connector_only():
    reg = tomllib.loads((VPS / "registry.toml").read_text(encoding="utf-8"))
    zalo = [s for s in reg.get("service", []) if "zalo" in s.get("unit", "")]
    assert zalo == [{"name": "zalo-staging", "kind": "connector", "unit": "truenest-zalo@staging.service", "env": "staging",
                     "log_file": "zalo_bridge.log"}], zalo


def test_z3_zca_js_is_pinned_and_locked_with_integrity():
    pkg = json.loads((ZB / "package.json").read_text(encoding="utf-8"))
    want = pkg["dependencies"]["zca-js"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", want), f"zca-js must be an exact version, got {want!r}"
    lock_path = ZB / "package-lock.json"
    assert lock_path.exists(), lock_path
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    pkgs = lock.get("packages", {})
    assert pkgs.get("node_modules/zca-js", {}).get("version") == want
    deps = {k: v for k, v in pkgs.items() if k.startswith("node_modules/")}
    assert deps and all(v.get("integrity") or v.get("link") for v in deps.values()), \
        [k for k, v in deps.items() if not v.get("integrity")][:5]
    gi = (ZB / ".gitignore").read_text(encoding="utf-8")
    assert "data/" in gi and "node_modules/" in gi


def test_z3_deploy_installs_node_packages_only_when_the_lock_changes_and_never_breaks_the_bot():
    sh = (VPS / "deploy.sh").read_text(encoding="utf-8")
    assert "npm ci" in sh and "--omit=dev" in sh and "--ignore-scripts" in sh
    assert "zalo_bridge/package-lock.json" in sh
    assert "bo qua cau Zalo" in sh            # no npm -> skip, the bot deploy goes on


def test_z6_docs_tell_how_to_pair_through_the_ops_bot():
    vps = (VPS / "README.md").read_text(encoding="utf-8")
    assert "truenest-zalo@" in vps and "Cầu Zalo" in vps
    zr = (ZB / "README.md").read_text(encoding="utf-8")
    assert "bot ops" in zr


def _node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return subprocess.run([node, str(ZB / script)], cwd=str(ROOT), capture_output=True,
                          text=True, encoding="utf-8", timeout=120)


def test_z4_z5_node_acceptance_tests_pass():
    r = _node("test_vps.js")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]


def test_existing_zalo_core_tests_still_pass():
    r = _node("test_core.js")
    # Read the runner's own "N/M pass" line (test_core.js grows: 15 -> 20 with BRIDGEEMOJI), no pinned count.
    m = re.search(r"^(\d+)/(\d+) pass\s*$", r.stdout, re.M)
    assert r.returncode == 0 and m and m.group(1) == m.group(2) and int(m.group(2)) >= 15, \
        (r.stdout + r.stderr)[-1500:]
