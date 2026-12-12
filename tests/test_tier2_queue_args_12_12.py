"""build_cmd cua tier2_queue: ghep doi so pytest (ham thuan, khong ve, khong subprocess)."""
import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "scripts" / "dev" / "tier2_queue.py"
_spec = importlib.util.spec_from_file_location("tier2_queue_mod", _p)
q = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(q)

D = ["tests", "--ignore=tests/acceptance", "-n", "4", "--timeout=120", "-p", "no:cacheprovider"]


def test_kho_rule_real_case():
    extra = "tests/acceptance/kho_rule -n 2 --timeout=120 -q -p no:cacheprovider".split()
    cmd = q.build_cmd(D, extra)
    assert cmd == extra
    assert "tests" not in cmd and "--ignore=tests/acceptance" not in cmd
    assert cmd.count("-n") == 1 and cmd[cmd.index("-n") + 1] == "2"
    assert cmd.count("no:cacheprovider") == 1


def test_flags_only_keeps_default():
    assert q.build_cmd(D, ["-x", "-q"]) == D + ["-x", "-q"]


def test_empty_extra_is_default():
    assert q.build_cmd(D, []) == D


def test_k_value_is_not_target():
    cmd = q.build_cmd(D, ["-k", "foo"])
    assert cmd[:2] == ["tests", "--ignore=tests/acceptance"]
    assert cmd[-2:] == ["-k", "foo"]


def test_timeout_always_present():
    cmd = q.build_cmd(["tests", "-n", "4"], ["tests/x.py"])
    assert cmd == ["-n", "4", "tests/x.py", "--timeout=120"]


def test_caller_timeout_wins():
    cmd = q.build_cmd(D, ["--timeout=30"])
    assert "--timeout=120" not in cmd and cmd.count("--timeout=30") == 1


def test_n_attached_form_replaces_default_n():
    cmd = q.build_cmd(D, ["tests/a.py", "-n2"])
    assert "4" not in cmd and "-n2" in cmd


def test_custom_default_like_tier2_args_env():
    cmd = q.build_cmd(["tests/x", "-q"], ["-x"])
    assert cmd == ["tests/x", "-q", "-x", "--timeout=120"]
