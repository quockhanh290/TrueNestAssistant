import importlib.util
from pathlib import Path
import subprocess
from types import SimpleNamespace
import xml.etree.ElementTree as ET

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


def _junit(path, cases):
    suite = ET.Element("testsuite")
    for attrs, outcome in cases:
        case = ET.SubElement(suite, "testcase", attrs)
        if outcome:
            ET.SubElement(case, outcome).text = outcome
    ET.ElementTree(suite).write(path, encoding="utf-8")


def test_xunit1_file_rebuilds_collectable_nodes_with_dotted_paths_and_params(tmp_path):
    project = tmp_path / "project"
    dotted = project / "tests.acceptance" / "renterui2"
    dotted.mkdir(parents=True)
    test_file = dotted / "test_x.py"
    test_file.write_text(
        "import pytest\n"
        "class TestY:\n"
        "    @pytest.mark.parametrize('value', [1], ids=['id with spaces [brackets]'])\n"
        "    def test_param(self, value): pass\n",
        encoding="utf-8",
    )
    report = tmp_path / "report.xml"
    attrs = {"classname": "tests.acceptance.renterui2.test_x.TestY",
             "name": "test_param[id with spaces [brackets]]",
             "file": "tests.acceptance/renterui2/test_x.py"}
    _junit(report, [(attrs, "failure")])

    full_node = full_compare.junit_result(report)[1][
        "tests.acceptance.renterui2.test_x.TestY::test_param[id with spaces [brackets]]"]
    gate_node = gate_prep.junit_failed_nodes(report)[0]
    for node in (full_node, gate_node):
        result = subprocess.run(
            ["python", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", node],
            cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        assert result.returncode == 0, result.stdout
        assert "1 test collected" in result.stdout


def test_serial_rerun_collects_unicode_params_and_unittest_classes(tmp_path):
    project = tmp_path / "project"
    test_dir = project / "tests" / "acceptance"
    test_dir.mkdir(parents=True)
    (test_dir / "test_real_ids.py").write_text(
        "import pytest\n"
        "import unittest\n"
        "@pytest.mark.parametrize('place', ['Căn hộ ở Hà Nội, Cầu Giấy'], "
        "ids=['Căn hộ ở Hà Nội, Cầu Giấy'])\n"
        "def test_place(place): pass\n"
        "class TestLegacy(unittest.TestCase):\n"
        "    def test_method(self): pass\n",
        encoding="utf-8",
    )
    initial = tmp_path / "initial.xml"
    rerun = tmp_path / "rerun.xml"
    _junit(initial, [
        ({"classname": "tests.acceptance.test_real_ids",
          "name": "test_place[Căn hộ ở Hà Nội, Cầu Giấy]",
          "file": "tests/acceptance/test_real_ids.py"}, "failure"),
        ({"classname": "tests.acceptance.test_real_ids.TestLegacy", "name": "test_method",
          "file": "tests/acceptance/test_real_ids.py"}, "failure"),
    ])

    status = full_compare.rerun_failures(
        project, initial, rerun, tmp_path / "rerun.log", 120,
        tmp_path / "progress.txt", "lane",
    )

    assert status is None
    counts, failures = full_compare.junit_result(rerun)
    assert counts["passed"] == 2
    assert failures == {}


def test_collection_error_reruns_the_file_instead_of_a_fake_test_id(tmp_path):
    case = ET.Element("testcase", {
        "classname": "", "name": "tests.acceptance.bf2.test_bf2",
        "file": "tests/acceptance/bf2/test_bf2.py",
    })

    assert full_compare._case_node(case) == "tests/acceptance/bf2/test_bf2.py"


@pytest.mark.parametrize("rerun_kind", ["missing", "empty", "zero"])
def test_lane_only_failure_stays_new_when_rerun_did_not_pass_it(tmp_path, rerun_kind):
    base = tmp_path / "base.xml"
    lane = tmp_path / "lane.xml"
    rerun = tmp_path / "rerun.xml"
    _junit(base, [])
    _junit(lane, [({"classname": "tests.test_api", "name": "test_new",
                    "file": "tests/test_api.py"}, "failure")])
    if rerun_kind == "empty":
        rerun.write_text("<testsuite/>", encoding="utf-8")
    elif rerun_kind == "zero":
        rerun.write_text("<testsuite tests='0' errors='1'/>", encoding="utf-8")

    diff = full_compare.failure_diff(base, lane, None, rerun)

    assert diff["new"] == ["tests.test_api::test_new"]
    assert diff["flaky"] == []


def test_lane_failure_is_flaky_only_when_its_rerun_passed(tmp_path):
    base = tmp_path / "base.xml"
    lane = tmp_path / "lane.xml"
    rerun = tmp_path / "rerun.xml"
    attrs = {"classname": "tests.test_api", "name": "test_new", "file": "tests/test_api.py"}
    _junit(base, [])
    _junit(lane, [(attrs, "failure")])
    _junit(rerun, [(attrs, None)])

    diff = full_compare.failure_diff(base, lane, None, rerun)

    assert diff["new"] == []
    assert diff["flaky"] == ["tests.test_api::test_new"]


def test_bad_node_does_not_block_good_rerun_and_missing_case_stays_failing(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "test_good.py").write_text("def test_good(): pass\n", encoding="utf-8")
    base = tmp_path / "base.xml"
    lane = tmp_path / "lane.xml"
    rerun = tmp_path / "rerun.xml"
    _junit(base, [])
    _junit(lane, [
        ({"classname": "test_good", "name": "test_good", "file": "test_good.py"}, "failure"),
        ({"classname": "missing", "name": "test_missing", "file": "missing.py"}, "failure"),
    ])

    status = full_compare.rerun_failures(
        project, lane, rerun, tmp_path / "rerun.log", 120,
        tmp_path / "progress.txt", "lane",
    )
    diff = full_compare.failure_diff(base, lane, None, rerun)

    assert status == "RERUN BROKEN: ran 1 of 2"
    assert diff["new"] == ["missing::test_missing"]
    assert diff["flaky"] == ["test_good::test_good"]


def test_summary_keeps_counts_and_marks_broken_rerun_before_truncated_lists(tmp_path):
    base = tmp_path / "base.xml"
    lane = tmp_path / "lane.xml"
    _junit(base, [])
    _junit(lane, [({"classname": "tests.test_api", "name": f"test_new_{i}",
                    "file": "tests/test_api.py"}, "failure") for i in range(26)])

    full_compare.write_summary(tmp_path, "base-sha", base, lane, None, None,
                               {"lane": "RERUN BROKEN: ran 0 of 26"})
    summary = (tmp_path / "SUMMARY.md").read_text(encoding="utf-8")

    assert "- NEW failures in lane: 26" in summary
    assert "- lane RERUN BROKEN: ran 0 of 26" in summary
    assert "- +20 more" in summary
    assert len(summary.splitlines()) <= 40


def _stub_full_compare_main(monkeypatch, sha):
    monkeypatch.setattr(full_compare, "pytest_xdist_processes", lambda: [])
    monkeypatch.setattr(
        full_compare, "git",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=sha + "\n"),
    )
    monkeypatch.setattr(full_compare, "prepare_base_worktree", lambda *args: None)


@pytest.mark.parametrize("label", ["base", "lane"])
@pytest.mark.parametrize("report_kind", ["missing", "empty"])
def test_full_compare_exits_incomplete_without_finished_junit(
        tmp_path, monkeypatch, label, report_kind):
    sha = "a" * 40
    lane = tmp_path / "lane"
    lane.mkdir()
    out = tmp_path / "out"
    _stub_full_compare_main(monkeypatch, sha)

    def fake_pytest_run(root, xml, log, workers, timeout, progress_file, run_label):
        Path(log).write_text(
            "\n".join(f"{run_label}-log-{index}" for index in range(1, 26)) + "\n",
            encoding="utf-8",
        )
        if run_label != label:
            _junit(xml, [({"classname": "tests.test_ok", "name": "test_ok"}, None)])
            return 0
        if report_kind == "empty":
            Path(xml).write_text("<testsuite/>", encoding="utf-8")
        return 7

    monkeypatch.setattr(full_compare, "pytest_run", fake_pytest_run)

    code = full_compare.main([
        "--base-sha", sha, "--lane", str(lane), "--out", str(out), "--workers", "1",
    ])
    summary_lines = (out / "SUMMARY.md").read_text(encoding="utf-8").splitlines()

    assert code == 7
    # Brief item 2: an unfinished report must use this exact first-line format.
    assert summary_lines[0] == f"INCOMPLETE: {label} pytest exited 7 without a junit report"
    assert f"{label}-log-5" not in summary_lines
    assert summary_lines[-20:] == [f"{label}-log-{index}" for index in range(6, 26)]
    assert (out / "progress.txt").read_text(encoding="utf-8") == f"{label} INCOMPLETE\n"


@pytest.mark.parametrize("label", ["base", "lane"])
def test_full_compare_exits_incomplete_on_timeout(tmp_path, monkeypatch, label):
    sha = "b" * 40
    lane = tmp_path / "lane"
    lane.mkdir()
    out = tmp_path / "out"
    _stub_full_compare_main(monkeypatch, sha)

    def fake_pytest_run(root, xml, log, workers, timeout, progress_file, run_label):
        Path(log).write_text(f"{run_label} last output\n", encoding="utf-8")
        if run_label == label:
            raise TimeoutError(f"{run_label} TIMEOUT after 9 s at 37%")
        _junit(xml, [({"classname": "tests.test_ok", "name": "test_ok"}, None)])
        return 0

    monkeypatch.setattr(full_compare, "pytest_run", fake_pytest_run)

    code = full_compare.main([
        "--base-sha", sha, "--lane", str(lane), "--out", str(out), "--workers", "1",
    ])
    summary_lines = (out / "SUMMARY.md").read_text(encoding="utf-8").splitlines()

    assert code == 124
    # Brief item 2: timeout summaries start with the raised timeout message.
    assert summary_lines[0] == f"INCOMPLETE: {label} TIMEOUT after 9 s at 37%"
    assert summary_lines[-1] == f"{label} last output"
    assert (out / "progress.txt").read_text(encoding="utf-8") == f"{label} INCOMPLETE\n"
