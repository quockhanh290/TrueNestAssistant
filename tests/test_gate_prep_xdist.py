import importlib.util
import os
from pathlib import Path


ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("gate_prep", ROOT / "scripts/dev/gate_prep.py")
gate_prep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate_prep)


def test_parallel_failures_are_serially_merged(tmp_path):
    fake = tmp_path / "fake"
    fake.mkdir()
    marker = tmp_path / "first-run.marker"
    (fake / "test_fake.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "def test_always_fails():\n"
        "    assert False, 'persistent'\n"
        "def test_fails_only_first_run():\n"
        "    marker = Path(os.environ['FAKE_MARKER'])\n"
        "    if not marker.exists():\n"
        "        marker.write_text('seen')\n"
        "        assert False, 'parallel-only'\n",
        encoding="utf-8",
    )
    old_marker = os.environ.get("FAKE_MARKER")
    os.environ["FAKE_MARKER"] = str(marker)
    logs = tmp_path / "logs"
    logs.mkdir()
    try:
        (result, _seconds, rerun, flaky) = gate_prep.full_suite_run(fake, "fake", logs, 1, 120)
    finally:
        if old_marker is None:
            os.environ.pop("FAKE_MARKER", None)
        else:
            os.environ["FAKE_MARKER"] = old_marker

    _rc, counts, failures = result
    assert rerun == 2
    assert flaky == ["test_fake::test_fails_only_first_run"]
    assert counts["failed"] == 1
    assert "test_fake::test_always_fails" in failures
    assert "test_fake::test_fails_only_first_run" not in failures
