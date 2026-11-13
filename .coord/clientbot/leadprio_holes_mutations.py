"""LEADPRIO hole mutations (04/11/2026) for scripts/dev/gate_mut_plugin.py.

MUTATIONS = {name: (patch_fn, [target tests])}. Patches rewrite functions in memory; nothing on disk changes.
"""
import importlib
import inspect
import textwrap

FILE = "tests/acceptance/leadprio/test_leadprio_holes.py::"


def sp(modname, func, *edits):
    """All edits of one function in one call: getsource cannot read a function that was re-exec'd."""
    mod = importlib.import_module(modname)
    src = textwrap.dedent(inspect.getsource(getattr(mod, func)))
    for old, new in edits:
        if src.count(old) != 1:
            raise RuntimeError(f"BUILD_ERROR {modname}.{func}: {old!r} found {src.count(old)} times")
        src = src.replace(old, new)
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)


def l5_submit_redecides():
    # The window decision is recomputed on every submit instead of read from the stored round.
    sp("db.lead_priority", "submit_refusal", ('if state["has_window"] is None:', "if True:"))


def l5_send_redecides():
    # Every later lead send overwrites the stored decision.
    sp("db.lead_priority", "mark_first_sent",
       ('if row and row.get("first_sent_at") is not None:\n        return False', "pass"),
       (" AND first_sent_at IS NULL", ""))


def l6_old_row_cap():
    from db import renter, renter_owner
    orig = renter_owner.request_cap

    def request_cap(request_row, path=None):
        rr = renter.get_request(renter_owner._renter_id(request_row) or "", path=path) or {}
        stored = (rr.get("parsed_fields") or {}).get("max_brokers")
        return int(stored) if stored else orig(request_row, path=path)
    renter_owner.request_cap = request_cap


def l7_no_owner_check():
    sp("db.lead_priority", "can_request_more",
       ('if not row or row.get("renter_telegram_id") != tg_id:', "if not row:"))


L5 = [FILE + "test_a_broker_at_50_who_joins_after_the_first_send_does_not_start_a_window"]
L5_MOVE = [FILE + "test_a_lead_sent_later_in_the_round_does_not_move_the_window"]
MUTATIONS = {
    "L5a": (l5_submit_redecides, L5),
    "L5b": (l5_send_redecides, L5_MOVE),
    "L6": (l6_old_row_cap, [FILE + "test_an_old_row_that_stored_3_or_10_brokers_still_holds_exactly_five"]),
    "L7": (l7_no_owner_check, [FILE + "test_only_the_owner_can_ask_for_more_even_when_the_round_is_full"]),
}
