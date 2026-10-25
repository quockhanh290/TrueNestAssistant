import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("gate_prep", ROOT / "scripts/dev/gate_prep.py")
gate_prep = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(gate_prep)


def test_excluded_file_rules():
    assert gate_prep.excluded("TASK.md")
    assert gate_prep.excluded("tests/_tmp_db_guard_x.py")
    assert gate_prep.excluded("ui/mock_home.html")
    assert gate_prep.excluded("secret.key")
    assert not gate_prep.excluded("tests/acceptance/reader/test_read.py")


def test_pytest_summary_parser():
    counts, failures = gate_prep.parse_pytest("FAILED tests/test_a.py::test_x - AssertionError\n2 passed, 1 failed, 1 xfailed")
    assert counts["passed"] == 2
    assert counts["failed"] == 1
    assert counts["xfailed"] == 1
    assert failures == ["tests/test_a.py::test_x"]


def test_pytest_summary_parser_distinguishes_xpass(tmp_path):
    report = tmp_path / "report.xml"
    report.write_text('<testsuite><testcase><failure message="[XPASS(strict)] rule">[XPASS(strict)] rule</failure></testcase></testsuite>')
    counts, _ = gate_prep.parse_pytest("", report)
    assert counts["xpassed"] == 1
    assert counts["failed"] == 0


def test_static_scan_only_added_lines(tmp_path):
    assert "fetch" in gate_prep.SCAN_RE.search("fetch('/x')").group(0)


def test_summary_line_caps_failure_names():
    line = gate_prep.summary_line("x", {"passed": 0}, [f"t{i}" for i in range(45)])
    rows = line.splitlines()
    assert len(rows) == 12  # _brief_gatekit_r2.md: failing ids are capped at 10, one per line.
    assert rows[0] == "- x: passed=0"  # _brief_gatekit_r2.md: counts stay on one summary line.
    assert rows[-1] == "  (+35 more)"  # _brief_gatekit_r2.md: overflow is explicit.
    assert all(len(row) <= 200 for row in rows)  # _brief_gatekit_r2.md: line length cap.


def test_conflict_stops_before_tests_and_writes_hunks(tmp_path, monkeypatch):
    merged = tmp_path / "merged"
    merged.mkdir()
    conflict = merged / "broken.py"
    conflict.write_text("<<<<<<< ours\nold\n=======\nnew\n>>>>>>> main\n", encoding="utf-8")
    out = tmp_path / "out"
    repo = tmp_path / "repo"
    repo.mkdir()
    lane = tmp_path / "lane"
    lane.mkdir()
    monkeypatch.setattr(gate_prep, "prepare_tree", lambda *args: (merged, [("CONFLICT", "broken.py")]))

    def should_not_run(*args, **kwargs):
        raise AssertionError("test step ran after a merge conflict")

    monkeypatch.setattr(gate_prep, "pytest_run", should_not_run)
    rc = gate_prep.main(["--lane", str(lane), "--lane-base", "base", "--main", "sha",
                         "--repo", str(repo), "--out", str(out), "--accept", "tests/x.py"])
    summary = (out / "PREP_SUMMARY.md").read_text(encoding="utf-8")
    assert rc == 1
    assert "## Conflicts" in summary  # _brief_gatekit_r2.md: conflict hunks are reported.
    assert "<<<<<<< ours" in summary
    assert "accept tests/x.py" not in summary


def test_error_entry_contains_path_and_exception_line(tmp_path):
    report = tmp_path / "report.xml"
    report.write_text(
        '<testsuite><testcase classname="tests.test_api" name="test_import">'
        '<error>Traceback (most recent call last):\nImportError: missing dependency</error>'
        '</testcase></testsuite>', encoding="utf-8")
    counts, failures = gate_prep.parse_pytest("", report)
    assert counts["errors"] == 1
    assert failures == ["tests.test_api::test_import: ImportError: missing dependency"]


def _write_cache_fixture(tmp_path, sha="main-a", files=None):
    files = files or ["tests/test_a.py"]
    source = tmp_path / "source.xml"
    source.write_text("<testsuite><testcase classname='x' name='y'/></testsuite>", encoding="utf-8")
    gate_prep.store_full_cache(tmp_path / "cache", sha, files, source, ["- full main: passed=1"])
    return tmp_path / "cache", files


def test_full_cache_hit_reuses_xml_and_summary(tmp_path):
    cache, files = _write_cache_fixture(tmp_path)
    dest = tmp_path / "logs" / "full_main.xml"
    hit = gate_prep.load_full_cache(cache, "main-a", files, dest)
    assert hit is not None
    assert hit[1] == ["- full main: passed=1"]
    assert dest.read_text(encoding="utf-8").startswith("<testsuite>")


def test_full_cache_misses_when_sha_changes(tmp_path):
    cache, files = _write_cache_fixture(tmp_path)
    assert gate_prep.load_full_cache(cache, "main-b", files, tmp_path / "out.xml") is None


def test_full_cache_misses_when_test_list_changes(tmp_path):
    cache, files = _write_cache_fixture(tmp_path)
    assert gate_prep.load_full_cache(cache, "main-a", files + ["tests/test_b.py"], tmp_path / "out.xml") is None


def test_full_cache_misses_when_entry_is_corrupt(tmp_path):
    cache, files = _write_cache_fixture(tmp_path)
    key, _, _ = gate_prep.full_cache_key("main-a", files)
    (cache / key / "junit.xml").write_text("not xml", encoding="utf-8")
    assert gate_prep.load_full_cache(cache, "main-a", files, tmp_path / "out.xml") is None
