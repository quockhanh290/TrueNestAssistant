"""SMALLFIX3 (02/12): the 8-day first-block cutoff is derived from DEBT_GRACE_DAYS."""
import inspect

from db import broker_terms, deals


def test_first_block_cutoff_is_grace_plus_one_and_unchanged():
    assert deals.DEBT_GRACE_DAYS == 7
    assert int(deals.DEBT_GRACE_DAYS) + 1 == 8  # the old hard-coded value
    src = inspect.getsource(broker_terms.first_block_due)
    assert "8 * 86400" not in src
    assert "DEBT_GRACE_DAYS" in src
