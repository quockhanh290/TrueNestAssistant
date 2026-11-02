import importlib.util
import os
from pathlib import Path


ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("gate_prep_small2", ROOT / "scripts/dev/gate_prep.py")
gate_prep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate_prep)


def test_serial_rerun_selects_classes_param_ids_and_first_run_failure(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    marker = tmp_path / "first-run.marker"
    (project / "test_sample.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "import pytest\n"
        "class TestAlwaysRed:\n"
        "    def test_in_class(self):\n"
        "        assert False, 'persistent class failure'\n"
        "@pytest.mark.parametrize('value', [1], ids=['id with spaces [brackets]'])\n"
        "def test_parametrized(value):\n"
        "    assert False, 'persistent parametrized failure'\n"
        "def test_only_first_run():\n"
        "    marker = Path(os.environ['SMALL2_MARKER'])\n"
        "    if not marker.exists():\n"
        "        marker.write_text('seen', encoding='utf-8')\n"
        "        assert False, 'first run only'\n",
        encoding="utf-8",
    )
    previous_marker = os.environ.get("SMALL2_MARKER")
    os.environ["SMALL2_MARKER"] = str(marker)
    logs = tmp_path / "logs"
    logs.mkdir()
    try:
        result, _seconds, rerun, flaky = gate_prep.full_suite_run(
            project, "small2", logs, workers=1, timeout=120,
        )
    finally:
        if previous_marker is None:
            os.environ.pop("SMALL2_MARKER", None)
        else:
            os.environ["SMALL2_MARKER"] = previous_marker

    returncode, counts, failures = result
    assert returncode == 1
    assert rerun == 3
    assert flaky == ["test_sample::test_only_first_run"]
    assert counts["failed"] == 2
    assert counts["errors"] == 0
    assert "test_sample.TestAlwaysRed::test_in_class" in failures
    assert "test_sample::test_parametrized[id with spaces [brackets]]" in failures


def test_zero_case_serial_rerun_is_a_tool_error(tmp_path, monkeypatch):
    logs = tmp_path / "logs"
    logs.mkdir()
    calls = 0

    def fake_pytest_run(root, target, outlog, runxfail=False, timeout=1200,
                        plugin=None, mutation=None, workers=0):
        nonlocal calls
        calls += 1
        if calls == 1:
            Path(outlog).with_suffix(".xml").write_text(
                '<testsuite><testcase classname="test_sample" name="test_red">'
                '<failure>red</failure></testcase></testsuite>', encoding="utf-8",
            )
            return 1, {"passed": 0, "failed": 1, "xfailed": 0, "xpassed": 0,
                       "errors": 0, "skipped": 0}, ["test_sample::test_red"]
        return 5, {"passed": 0, "failed": 0, "xfailed": 0, "xpassed": 0,
                   "errors": 0, "skipped": 0}, []

    monkeypatch.setattr(gate_prep, "pytest_run", fake_pytest_run)
    result, _seconds, rerun, flaky = gate_prep.full_suite_run(
        tmp_path, "zero", logs, workers=1, timeout=120,
    )

    returncode, counts, failures = result
    assert returncode == 5
    assert rerun == 1
    assert flaky == []
    assert counts["errors"] == 1
    assert failures == ["serial rerun: collected 0 tests"]
