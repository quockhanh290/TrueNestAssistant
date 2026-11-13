"""S9 mutations for scripts/dev/gate_mut_plugin.py (04/11/2026). Patches functions in memory only."""
import importlib
import inspect
import textwrap

F = "tests/acceptance/s9/test_s9_messages.py::"


def sp(modname, func, *edits):
    mod = importlib.import_module(modname)
    src = textwrap.dedent(inspect.getsource(getattr(mod, func)))
    for old, new in edits:
        if src.count(old) != 1:
            raise RuntimeError(f"BUILD_ERROR {modname}.{func}: {old!r} found {src.count(old)} times")
        src = src.replace(old, new)
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)


def no_wait():
    # The ask goes out as soon as the viewing is booked instead of one hour after it.
    sp("renter_notify", "plan", ('next_try_at=float(intent["slot_at"]) + 3600', "next_try_at=now"))


def no_still_booked():
    # A queued ask is sent even after the viewing was cancelled.
    sp("renter_notify", "_still_due", ("        if not current:\n            return False\n", ""))


def page_no_wait():
    # The shared page lists a viewing as soon as it is booked.
    sp("renter_debrief", "_home_rows", ('"AND i.slot_at+3600<=? ORDER BY', '"AND ?>0 ORDER BY'))


def page_any_status():
    # The shared page keeps listing a viewing after it was cancelled.
    sp("renter_debrief", "_home_rows", ("i.status='booked' AND i.viewing_id IS NOT NULL", "i.viewing_id IS NOT NULL"))


def both_no_wait():
    no_wait()
    page_no_wait()


def both_no_booked():
    no_still_booked()
    page_any_status()


D = "tests/acceptance/s9/test_s9_data.py::"
MUTATIONS = {
    "S9_PAGE_NO_WAIT": (page_no_wait, [D + "test_before_the_asking_hour_the_page_is_empty_and_writing_is_refused"]),
    "S9_PAGE_ANY_STATUS": (page_any_status, [D + "test_a_cancelled_viewing_is_not_asked_about"]),
    "S9_BOTH_NO_WAIT": (both_no_wait, [F + "test_no_ask_goes_out_before_one_hour_after_the_viewing"]),
    "S9_BOTH_NO_BOOKED": (both_no_booked, [F + "test_a_viewing_cancelled_before_the_hour_gets_no_ask_and_no_reminder"]),
    "S9_NO_WAIT": (no_wait, [F + "test_no_ask_goes_out_before_one_hour_after_the_viewing"]),
    "S9_NO_STILL_BOOKED": (no_still_booked, [F + "test_a_viewing_cancelled_before_the_hour_gets_no_ask_and_no_reminder"]),
}
