"""REQSPECS-CLEAN acceptance: the rented-by-deal event must be checked for changed_by deal.

Written by the gate (round 0). Codex must not edit this file (R21).

Carried gap from the REQSPECS r19 gate (scratchpad g_req19/wcmut.py, run again
on 4c61fa0 on 23/10): in tests/test_write_core.py the E2EFIX1 delta check
(_assert_tables_with_explicit_diffs, lines 390-400) accepts the extra
submitted -> rented tg_events row whatever its changed_by is. Mutation
m_changed_by (changed_by deal -> web on the current side) stays green.
db/deals.py:155-156 calls change_listing_status(..., source="deal") and
db/listing_rules.py:206 writes it as changed_by, so the real value is deal.

This test feeds the real comparison method two table snapshots shaped like
the flow output and checks that a wrong changed_by is refused while the real
one is accepted. It goes green when test_write_core.py asserts
changed_by == "deal" on the extra event.
"""
import copy

import pytest

# Import the module, not the class: a TestCase class in this module's
# namespace would be collected and run again here.
import test_write_core as _twc


def _event(old, new, changed_by):
    return {"id": "<id>", "listing_id": "<id>", "old_status": old,
            "new_status": new, "changed_by": changed_by}


def _snapshots(extra_changed_by):
    historical = {
        "tg_listings": [{"id": "<id>", "status": "submitted"}],
        "tg_events": [_event(None, "draft", "broker"),
                      _event("draft", "submitted", "bot")],
        "viewings": [], "deals": [], "clients": [],
    }
    current = copy.deepcopy(historical)
    current["tg_listings"][0]["status"] = "rented"
    current["tg_events"].append(_event("submitted", "rented", extra_changed_by))
    norm = _twc.TestWriteFlowEquivalence._normalise_tables
    return norm(historical), norm(current)


def _refused(case, historical, current):
    try:
        case._assert_tables_with_explicit_diffs(historical, current)
    except AssertionError:
        return True
    return False


def test_rc_rented_event_from_deal_must_carry_changed_by_deal():
    case = _twc.TestWriteFlowEquivalence("test_head_and_write_core_bot_flows_are_equivalent")
    # Control: the real value written by db/deals.py:156 is accepted.
    assert not _refused(case, *_snapshots("deal"))
    # Any other actor on the rented event must fail the equivalence check.
    assert _refused(case, *_snapshots("web"))  # PINNED: red on 4c61fa0
    assert _refused(case, *_snapshots("broker"))
    assert _refused(case, *_snapshots(None))
