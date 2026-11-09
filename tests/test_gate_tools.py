import importlib.util
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).parents[1]


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/dev/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate_prep = load_tool("gate_prep")
full_compare = load_tool("full_compare")


def test_pytest_timeout_keeps_three_value_shape_and_summary(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 17, output="tests/test_a.py . [ 42%]")

    monkeypatch.setattr(gate_prep, "run", timeout)
    result = gate_prep.pytest_run(tmp_path, ".", tmp_path / "pytest.log", timeout=17)

    assert len(result) == 3  # gate_prep.py:pytest_run contract is rc, counts, failures.
    returncode, counts, failures = result
    assert returncode == 124
    assert counts["errors"] == 1
    assert failures == ["TIMEOUT after 17 s at 42%"]  # Brief: timeout line includes seconds and progress.
    assert "  TIMEOUT after 17 s at 42%" in gate_prep.summary_line("full lane", counts, failures)


def test_gate_prep_rejects_lane_that_is_not_a_directory(tmp_path, capsys):
    lane_file = tmp_path / "lane.txt"
    lane_file.write_text("not a directory", encoding="utf-8")

    with pytest.raises(SystemExit) as raised:
        gate_prep.main(["--lane", str(lane_file), "--lane-base", "base",
                        "--repo", str(tmp_path), "--out", str(tmp_path / "out")])

    assert raised.value.code == 2
    assert f"--lane must be an existing directory: {lane_file}" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_gate_prep_rejects_mutations_that_are_not_python_files(tmp_path, capsys):
    mutations = tmp_path / "mutations.txt"
    mutations.write_text("MUTATIONS = {}", encoding="utf-8")

    with pytest.raises(SystemExit) as raised:
        gate_prep.main(["--lane", str(tmp_path), "--lane-base", "base",
                        "--repo", str(tmp_path), "--out", str(tmp_path / "out"),
                        "--mutations", str(mutations)])

    assert raised.value.code == 2
    assert f"--mutations must be an existing .py file: {mutations}" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_full_compare_reports_only_lane_only_failures_as_new(tmp_path):
    base = tmp_path / "base.xml"
    lane = tmp_path / "lane.xml"
    base.write_text(
        "<testsuite>"
        "<testcase classname='tests.test_api' name='test_common'><failure>red</failure></testcase>"
        "<testcase classname='tests.test_api' name='test_fixed'><failure>red</failure></testcase>"
        "<testcase classname='tests.test_api' name='test_ok'/>"
        "</testsuite>", encoding="utf-8")
    lane.write_text(
        "<testsuite>"
        "<testcase classname='tests.test_api' name='test_common'><failure>red</failure></testcase>"
        "<testcase classname='tests.test_api' name='test_fixed'/>"
        "<testcase classname='tests.test_api' name='test_new'><failure>red</failure></testcase>"
        "</testsuite>", encoding="utf-8")

    diff = full_compare.failure_diff(base, lane)

    assert diff["new"] == ["tests.test_api::test_new"]  # Brief: NEW means failing only on lane.
    assert diff["fixed"] == ["tests.test_api::test_fixed"]
    assert diff["flaky"] == []
