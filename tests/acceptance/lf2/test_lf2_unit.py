"""LF2 acceptance: the systemd unit, registry and env template for truenest-embed@<env>.

Spec .coord/lf2/spec.md section 6.  ACCEPTANCE FILE (R21).
Limits come from the LF1 VPS measurement (D:/TrueNest/handoff-2026-11-17/lf1-vps-measure.md, "Ket luan"):
own unit inside truenest.slice, MemoryMax=600M, CPUQuota=100%, Nice=10, 1-2 torch threads.
The unit file IS the deliverable here, so reading it is the real path (systemd reads the same text).
"""
import importlib
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VPS = ROOT / "deploy" / "vps"
WEIGHTS = "/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth"   # spec 6.1
REPO = "/opt/truenest/models/dinov2/repo"                            # spec 6.1
VENV_PY = "/opt/truenest/embed-venv/bin/python"                      # spec 6.2


def _unit():
    sections, current = {}, None
    for raw in (VPS / "truenest-embed@.service").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = sections.setdefault(line[1:-1], {})
            continue
        key, _, value = line.partition("=")
        current.setdefault(key.strip(), []).append(value.strip())
    return sections


def test_unit_limits_from_lf1():
    svc = _unit()["Service"]
    assert svc["MemoryMax"] == ["550M"]          # 798d614b (TUNNELWATCH vong 3): embed High 450M, Max 550M
    assert svc["CPUQuota"] == ["100%"]
    assert svc["Nice"] == ["10"]
    assert svc["Slice"] == ["truenest-%i.slice"]          # child of truenest.slice (truenest.slice:1-3)
    assert svc["User"] == ["truenest"]
    assert svc["Restart"] == ["on-failure"]
    env = " ".join(svc.get("Environment", []))
    assert "OMP_NUM_THREADS=1" in env and "TRUENEST_ENV=%i" in env
    assert svc["EnvironmentFile"] == ["/etc/truenest/%i.env"]


def test_unit_runs_the_worker_module_from_its_own_venv():
    svc = _unit()["Service"]
    (exec_start,) = svc["ExecStart"]
    assert exec_start.split()[0] == VENV_PY
    assert exec_start.split()[1:3] == ["-m", "media.embed_service"]
    assert svc["WorkingDirectory"] == ["/opt/truenest/app/current/%i"]
    mod = importlib.import_module("media.embed_service")
    assert callable(mod.main)


def test_unit_is_skipped_not_failed_without_weights_or_venv():
    conditions = _unit()["Unit"].get("ConditionPathExists", [])
    assert WEIGHTS in conditions and VENV_PY in conditions and f"{REPO}/dinov2/hub/backbones.py" in conditions


def test_unit_hardening_matches_web_unit():
    svc = _unit()["Service"]
    web = {}
    for raw in (VPS / "truenest-web@.service").read_text(encoding="utf-8").splitlines():
        key, sep, value = raw.strip().partition("=")
        if sep and not raw.startswith("#"):
            web.setdefault(key, value)
    for key in ("NoNewPrivileges", "ProtectSystem", "ProtectHome", "PrivateTmp", "InaccessiblePaths",
                "TemporaryFileSystem", "BindPaths", "ReadWritePaths"):
        assert svc[key] == [web[key]], key


def test_registry_lists_both_envs_as_worker():
    data = tomllib.loads((VPS / "registry.toml").read_text(encoding="utf-8"))
    embed = {s["unit"]: s for s in data["service"] if s["unit"].startswith("truenest-embed@")}
    assert set(embed) == {"truenest-embed@prod.service", "truenest-embed@staging.service"}
    assert {s["kind"] for s in embed.values()} == {"worker"}       # registry.toml:8 lists 'worker'
    assert {s["env"] for s in embed.values()} == {"prod", "staging"}
    assert {s["log_file"] for s in embed.values()} == {"embed.log"}


def test_env_template_names_the_paths():
    text = (VPS / "env.example").read_text(encoding="utf-8")
    assert f"EMBED_WEIGHTS={WEIGHTS}" in text
    assert f"EMBED_HUB_REPO={REPO}" in text
    assert "EMBED_THREADS=1" in text


def test_weights_never_in_git():
    tracked = [p for p in ROOT.rglob("*.pth") if ".git" not in p.parts and "node_modules" not in p.parts]
    assert tracked == []
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "torch" not in req                                      # bot/web venv stays without torch (spec 6.2)
    assert "torch" in (ROOT / "requirements-embed.txt").read_text(encoding="utf-8").lower()
