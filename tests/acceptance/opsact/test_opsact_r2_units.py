"""OPSACT turn 2, spec 2.6: the ops-act unit and timer, read statically (nothing is installed here).

RED on main (reason): truenest-ops-act@.service / .timer and their README lines do not exist.
"""
import fnmatch
import re

import pytest

from opsact_r2_harness import ROOT

VPS = ROOT / "deploy" / "vps"
SERVICE = "truenest-ops-act@.service"
TIMER = "truenest-ops-act@.timer"


def read(name):
    p = VPS / name
    if not p.exists():
        pytest.fail(f"OPSACT r2: deploy/vps/{name} chưa có")
    return p.read_text(encoding="utf-8")


def directives(name):
    section, out = "", {}
    for line in read(name).splitlines():
        s = line.strip()
        if not s or s.startswith(("#", ";")):
            continue
        if s.startswith("["):
            section = s.strip("[]")
        elif "=" in s:
            k, v = s.split("=", 1)
            out.setdefault((section, k.strip()), []).append(v.strip())
    return out


def seconds(value):
    m = re.fullmatch(r"(\d+)\s*(s|sec|seconds?|m|min|minutes?)?", value.strip())
    if not m:
        return None
    return int(m.group(1)) * (60 if (m.group(2) or "s").startswith("m") else 1)


@pytest.mark.parametrize("key", [
    ("Unit", "ConditionPathExists"), ("Service", "Type"), ("Service", "User"), ("Service", "Group"),
    ("Service", "WorkingDirectory"), ("Service", "EnvironmentFile"), ("Service", "Environment"),
    ("Service", "ReadWritePaths"), ("Service", "ProtectSystem"), ("Service", "ProtectHome"),
], ids=lambda k: k[1])
def test_service_follows_the_ops_report_unit(key):
    assert directives(SERVICE).get(key) == directives("truenest-ops-report@.service")[key]


def test_service_runs_only_act_scan():
    d = directives(SERVICE)
    assert d[("Service", "ExecStart")] == ["/opt/truenest/venv/bin/python -m tgkit.ops_report --env %i act-scan"]
    assert not [k for k in d if k[1] in ("ExecStartPre", "ExecStartPost")]


def test_service_runs_as_truenest_not_root_and_is_locked_down():
    d = directives(SERVICE)
    assert d[("Service", "User")] == ["truenest"] and d[("Service", "ProtectSystem")] == ["strict"]
    paths = " ".join(d[("Service", "ReadWritePaths")]).split()
    assert sorted(paths) == ["/var/lib/truenest/%i", "/var/lib/truenest/ops"]


def test_service_has_a_time_limit():
    d = directives(SERVICE)
    limit = seconds(d.get(("Service", "TimeoutStartSec"), ["infinity"])[0])
    assert limit and limit <= 300


def test_timer_fires_every_5_minutes():
    d = directives(TIMER)
    every = d.get(("Timer", "OnUnitActiveSec"), []) + d.get(("Timer", "OnUnitInactiveSec"), [])
    cal = d.get(("Timer", "OnCalendar"), [])
    if cal:
        assert not every and len(cal) == 1
        assert re.fullmatch(r"(\*-\*-\* )?\*:0{1,2}/0?5(:00)?", cal[0]), cal
    else:
        assert [seconds(v) for v in every] == [300], every
        first = d.get(("Timer", "OnBootSec")) or d.get(("Timer", "OnActiveSec")) or d.get(("Timer", "OnStartupSec"))
        assert first, "an interval timer needs a first trigger"


def test_timer_starts_the_unit_of_its_own_env_and_can_be_enabled():
    d = directives(TIMER)
    assert d.get(("Timer", "Unit"), ["truenest-ops-act@%i.service"]) == ["truenest-ops-act@%i.service"]
    assert d[("Install", "WantedBy")] == ["timers.target"]


def test_install_copies_both_files():
    read(SERVICE)
    read(TIMER)
    loop = [line for line in read("install.sh").splitlines() if line.startswith("for f in") and "truenest" in line
            and ".timer" in line]
    assert loop
    globs = re.findall(r"truenest\S*\*\.\w+", loop[0].replace('"', ""))
    for name in (SERVICE, TIMER):
        assert any(fnmatch.fnmatch(name, g) for g in globs), (name, globs)


def test_readme_tells_how_to_enable_it_and_what_to_do_at_the_prod_cut():
    text = read("README.md")
    sections = [s for s in re.split(r"(?m)^## ", text) if "truenest-ops-act@" in s]
    assert sections, "OPSACT r2: README chưa ghi truenest-ops-act@"
    body = "\n".join(sections)
    assert re.search(r"systemctl enable --now [^\n`]*truenest-ops-act@staging\.timer", body)
    lines = text.splitlines()
    near = {j for i, line in enumerate(lines) if "truenest-ops-act@" in line
            for j in range(max(0, i - 8), min(len(lines), i + 9))}
    assert any("prod" in lines[j] for j in near), "README: việc khi cắt prod, ghi cạnh lệnh bật truenest-ops-act@"
