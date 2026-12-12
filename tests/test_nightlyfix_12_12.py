"""NIGHTLYFIX 12/12: slow-on-purpose tests have their own limit for both guards; the nightly runner uses
--timeout=120 and a scheduler that survives a replaced worker."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# `import conftest` picks another conftest.py in a full run (tests/acceptance/*): take the one pytest loaded.
_CONF = ROOT / "tests" / "conftest.py"
conftest = next(m for m in list(sys.modules.values())
                if getattr(m, "__file__", None) and Path(m.__file__).resolve() == _CONF)


@pytest.mark.parametrize("prefix,limit", conftest.SLOW_LIMITS_S)
def test_every_slow_prefix_still_exists_and_is_above_the_default_guards(prefix, limit):
    assert (ROOT / prefix).exists(), f"{prefix} moved or was renamed: update SLOW_LIMITS_S"
    assert limit > 120 and limit > conftest.HANG_LIMIT_S


def test_chatfix_cold_child_run_has_room():
    # 03/12 nightly: 168-173 s per first chatfix test on each of 3 workers; the child itself times out at 900 s.
    assert conftest._slow_limit("tests/acceptance/chatfix/test_cf_a3_price_one_msg.py") >= 900
    assert conftest._slow_limit("tests/test_flows.py") is None


def test_unlisted_test_has_no_own_timeout(request):
    own = conftest._item_timeout(request.node)
    assert own is None   # this file is not in the table: --timeout / the 180 s hang guard still apply


def test_nightly_script_flags():
    src = (ROOT / "scripts" / "dev" / "nightly_full.ps1").read_text(encoding="utf-8")
    assert "'--timeout=120'" in src
    assert "'--dist','load'" in src and "--max-worker-restart=" in src
    assert "'--dist','loadgroup'" not in src
    assert "tier2-queue" in src   # waits for the shared queue like the runner copy did


def test_nightly_script_never_dies_silently_while_waiting_for_the_queue():
    # 11/12 13:00 run: killed (267014) during the queue wait; log was 5 bytes and no summary -> unexplained.
    src = (ROOT / "scripts" / "dev" / "nightly_full.ps1").read_text(encoding="utf-8")
    start = src.index('"" | Set-Content -Encoding utf8 $log')
    wait = src.index("while ($true)")
    assert 'Say "bat dau ban dem' in src[start:wait]              # a log line before the wait starts
    assert "CHUA XONG" in src[start:wait] and "Set-Content -Encoding utf8 $summary" in src[start:wait]
    loop = src[wait:src.index("cho hang xong sau")]
    assert "van cho:" in loop and "TotalMinutes -ge 10" in loop    # heartbeat inside the loop
    assert "-OperationTimeoutSec" in loop                          # a hung CIM call cannot freeze the loop silently

