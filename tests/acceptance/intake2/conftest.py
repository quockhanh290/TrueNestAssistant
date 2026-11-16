"""MATRIX_MUTATE gate (16/11, .coord/matrix-mutate/REPORT.md): a mutation run of the intake matrix that leaves
every cell green proves nothing, so the run fails with "đột biến sống sót".

Counts only test_intake_matrix.py cells, on the controller too under xdist (reports reach pytest_runtest_logreport
there). Without MATRIX_MUTATE this file does nothing.
"""
import os

_MATRIX = "test_intake_matrix.py::"
_seen = {"ran": 0, "red": 0}


def pytest_runtest_logreport(report):
    if not os.environ.get("MATRIX_MUTATE") or _MATRIX not in report.nodeid:
        return
    if report.when == "call" and not report.skipped:
        _seen["ran"] += 1
        _seen["red"] += report.failed
    elif report.when == "setup" and report.failed:
        _seen["ran"] += 1
        _seen["red"] += 1


def pytest_sessionfinish(session, exitstatus):
    which = os.environ.get("MATRIX_MUTATE")
    if not which or getattr(session.config, "workerinput", None) is not None or not _seen["ran"]:
        return
    if _seen["red"] == 0:
        session.exitstatus = 1
    session.config._matrix_mutate_line = (
        f"MATRIX_MUTATE={which}: {_seen['red']}/{_seen['ran']} ô đỏ"
        + ("  -> ĐỘT BIẾN SỐNG SÓT (không ô nào đỏ)" if _seen["red"] == 0 else ""))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    line = getattr(config, "_matrix_mutate_line", None)
    if line:
        terminalreporter.write_line(line, red="SỐNG SÓT" in line)
