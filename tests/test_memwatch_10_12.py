"""TUNNELWATCH vong 2: lich su bo nho + canh bao (tgkit/memwatch.py), cgroup gia trong tmp_path."""
from pathlib import Path

import pytest

from tgkit import admin_notify, memwatch

MB = 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]
T0 = 1_800_000_000.0


def put(d, current, peak=None, high=None, events=0, psi="1.50"):
    d.mkdir(parents=True, exist_ok=True)
    (d / "memory.current").write_text(str(int(current * MB)))
    if peak is not None:
        (d / "memory.peak").write_text(str(int(peak * MB)))
    (d / "memory.high").write_text("max" if high is None else str(int(high * MB)))
    (d / "memory.events").write_text(f"low 0\nhigh {events}\nmax 0\noom 0\n")
    (d / "memory.pressure").write_text(f"some avg10={psi} avg60=0.00 avg300=0.00 total=1\nfull avg10=0.00 avg60=0 avg300=0 total=0\n")


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    sent = []
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append(text) or True)
    cg = tmp_path / "cg"
    sl = cg / "truenest.slice" / "truenest-staging.slice"

    def setup(slice_mb, web=300, bot=200):
        put(sl, slice_mb, slice_mb, high=1300, events=61_000_000)
        put(sl / "truenest-web@staging.service", web, web + 20)
        put(sl / "truenest-bot@staging.service", bot, bot + 10)

    return {"cg": cg, "sl": sl, "csv": tmp_path / "logs" / "memwatch.csv", "sent": sent, "setup": setup}


def run(w, now):
    return memwatch.run("staging", root=w["cg"], csv=w["csv"], now=now)


def test_missing_slice_is_skipped(world):
    assert run(world, T0) == "skip" and not world["csv"].exists()


def test_csv_rows_for_slice_and_each_unit(world):
    world["setup"](500)
    assert run(world, T0) == "ok"
    lines = world["csv"].read_text().splitlines()
    assert lines[0] == memwatch.HEADER
    scopes = [line.split(",")[1] for line in lines[1:]]
    assert scopes == ["truenest-staging.slice", "truenest-bot@staging.service", "truenest-web@staging.service"]
    slice_row = lines[1].split(",")
    assert slice_row[2] == str(500 * MB) and slice_row[4] == "61000000" and slice_row[5] == "1.50"


def test_missing_peak_file_is_blank_not_error(world):
    world["setup"](500)
    (world["sl"] / "truenest-web@staging.service" / "memory.peak").unlink()
    run(world, T0)
    row = [l for l in world["csv"].read_text().splitlines() if "web@" in l][0].split(",")
    assert row[3] == "" and row[2] == str(300 * MB)


def test_alert_needs_two_runs_then_one_message_then_recovery_below_70(world):
    world["setup"](1100)                       # 84.6% of 1300
    assert run(world, T0) == "high" and world["sent"] == []
    run(world, T0 + 300)
    run(world, T0 + 600)
    assert len(world["sent"]) == 1
    assert "1100 MB / 1300 MB" in world["sent"][0] and "web@staging 300 MB" in world["sent"][0]
    world["setup"](1000)                       # 76.9%: between 70 and 80 -> no recovery yet
    run(world, T0 + 900)
    assert len(world["sent"]) == 1
    world["setup"](800)                        # 61.5%
    run(world, T0 + 1200)
    run(world, T0 + 1500)
    assert len(world["sent"]) == 2 and "xuống" in world["sent"][1]


def test_single_spike_is_silent(world):
    world["setup"](1100)
    run(world, T0)
    world["setup"](600)
    run(world, T0 + 300)
    world["setup"](1100)
    run(world, T0 + 600)
    assert world["sent"] == []


def test_rotation_drops_rows_older_than_14_days(world):
    world["setup"](500)
    run(world, T0)
    run(world, T0 + 15 * 86400)
    stamps = {l.split(",")[0] for l in world["csv"].read_text().splitlines()[1:]}
    assert len(stamps) == 1


def test_summary_slope_mb_per_hour(world):
    world["setup"](500)
    for i in range(6):
        put(world["sl"] / "truenest-web@staging.service", 300 + 10 * i)   # +10 MB per hour
        run(world, T0 + i * 3600)
    result = memwatch.summary("staging", hours=48, csv=world["csv"], now=T0 + 6 * 3600)
    slope = result["truenest-web@staging.service"][0]
    assert slope == pytest.approx(10.0, abs=0.01)
    assert result["truenest-bot@staging.service"][0] == pytest.approx(0.0, abs=0.01)


def test_units_wiring():
    inst = (ROOT / "deploy/vps/install.sh").read_text(encoding="utf-8")
    assert "truenest-memwatch@$e.timer" in inst
    assert "tgkit.memwatch --env %i run" in (ROOT / "deploy/vps/truenest-memwatch@.service").read_text(encoding="utf-8")
    assert "OnUnitActiveSec=5min" in (ROOT / "deploy/vps/truenest-memwatch@.timer").read_text(encoding="utf-8")


def test_memwatch_only_enabled_when_env_has_code_dir_memwatchprod_12_12():
    """prod.env + logs existed since 05/12 but app/current/prod did not: memwatch@prod failed 200/CHDIR every 5 min."""
    inst = (ROOT / "deploy/vps/install.sh").read_text(encoding="utf-8")
    sec = inst.split("== 9.")[1].split("== 10.")[0]
    assert '[ -d "$TN_ROOT/app/current/$e" ]' in sec
    assert sec.index('app/current/$e') < sec.index("enable --now")
    svc = (ROOT / "deploy/vps/truenest-memwatch@.service").read_text(encoding="utf-8")
    assert "ConditionPathExists=/opt/truenest/app/current/%i" in svc
    assert svc.index("ConditionPathExists=/opt/truenest/app/current/%i") < svc.index("[Service]")
    readme = (ROOT / "deploy/vps/README.md").read_text(encoding="utf-8")
    assert "disable --now truenest-memwatch@prod.timer" in readme

