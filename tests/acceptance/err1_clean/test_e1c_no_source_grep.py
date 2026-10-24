"""ERR1-CLEAN acceptance: the error-text tests check behaviour, not source text
(gate round 0; ERR1-CLEAN items 1, 3 and 4; rule R7 "grepping source text is
not a test", pattern C in the ERR1 round 4 gate report).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

The page files get a rewrite that changes no behaviour (e1c_mutations.
equivalent_rewrite: every UI.errorText( call becomes UI['errorText'](, and a
comment holding "e.message" is put on top). The guard file and every test file
ERR1 added or edited must stay green on that copy.

On main this is red because tests/test_miniapp_u1e.py:87-88 and
tests/test_miniapp_u1b.py:67 assert the literal "return UI.errorText(e);" in
pages-more.js, and tests/test_err1_round4.py mutates by replacing the text
"UI.errorText(e)" (test_err1_round4.py:61-65, :87), so they fail on the
rewritten copy; the guard file tests/test_err1_clean_sites.py is also missing.
"""
import pytest

import e1c_harness as H
import e1c_mutations as M


def test_error_tests_stay_green_under_an_equivalent_rewrite():
    tree = H.make_copy("rewrite")
    plain = H.run_pytest(tree, H.ERR1_TEST_FILES)
    assert plain["rc"] == 0, ("ERR1 test files not green before the rewrite", plain)   # guard
    for f in M.FILES:
        H.write_v2(tree, f, M.equivalent_rewrite(f, H.read_v2(tree, f)))
    res = H.run_pytest(tree, [H.GUARD_FILE] + H.ERR1_TEST_FILES)
    assert res["rc"] == 0 and not res["failed"], res
    assert H.GUARD_FILE in res.get("files", []), ("missing " + H.GUARD_FILE, res)   # spec 4.1
