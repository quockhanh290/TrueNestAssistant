"""ERR1-CLEAN acceptance: every error-text site in the mini app is guarded by a
test that renders the real page (gate round 0, rules G1 and G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by writing tests/test_err1_clean_sites.py (and the
product changes in the spec); the gate removes the xfail marks.

Sources (rule R8):
  ERR1 round 4 gate report (scratchpad g_err4, 23/10), ERR1-CLEAN items 1, 3,
  4, 5: 17 of 23 call sites mutated stayed green; askText (u1e:87-88, u1b:67)
  and the noteError, mutateError, vwErr, tools errorHtml sites were caught
  only by tests/test_err1_round4.py, which cuts helpers out of the files
  (pattern B) and is replaced by this lane.
  Re-measured on main f01dfb2 with the gate's 10 test files: see
  _spec_err1_clean.md section 2.

How a site counts as guarded: the mutation from e1c_mutations.py is applied in
a temporary copy of the tree, the guard file runs there in one pytest
process, and at least one guard test FAILS (exit code 1, not a collection
error). On main the guard file does not exist, so every case is red.
"""
import concurrent.futures as cf

import pytest

import e1c_harness as H
import e1c_mutations as M

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="ERR1-CLEAN: error-text site not guarded by a page test")

_SRC = H.read_sources()
_MUTS = M.site_mutations(_SRC) + list(M.NAMED)
_WORKERS = 4


@pytest.fixture(scope="module")
def results():
    """Run every mutation once (4 copies in parallel, rule G7) and cache."""
    guard_present = (H.ROOT / H.GUARD_FILE).exists()
    out = {}
    if not guard_present:
        for m in _MUTS:
            out[m.name] = {"rc": None, "failed": [], "summary": "guard file missing: " + H.GUARD_FILE}
        out["__baseline__"] = dict(out[_MUTS[0].name])
        return out
    trees = [H.make_copy(f"mut{i}") for i in range(_WORKERS)]
    out["__baseline__"] = H.run_pytest(trees[0], [H.GUARD_FILE])

    def worker(w):
        tree, res = trees[w], {}
        for k, m in enumerate(_MUTS):
            if k % _WORKERS != w:
                continue
            orig = H.read_v2(tree, m.file)
            try:
                mutated = m.apply(orig)
            except M.AnchorMissing as exc:
                res[m.name] = {"rc": None, "failed": [], "summary": "ANCHOR MISSING: " + str(exc)}
                continue
            H.write_v2(tree, m.file, mutated)
            try:
                res[m.name] = H.run_pytest(tree, [H.GUARD_FILE])
            finally:
                H.write_v2(tree, m.file, orig)
        return res

    with cf.ThreadPoolExecutor(_WORKERS) as ex:
        for part in ex.map(worker, range(_WORKERS)):
            out.update(part)
    return out


def test_guard_file_runs_green_on_the_unmutated_tree(results):
    base = results["__baseline__"]
    # spec section 4.1: tests/test_err1_clean_sites.py exists and passes.
    assert base["rc"] == 0, base


@pytest.mark.parametrize("mut", _MUTS, ids=[m.name for m in _MUTS])
def test_mutation_turns_the_guard_file_red(results, mut):
    base = results["__baseline__"]
    res = results[mut.name]
    # A baseline that is not green would make every mutation look caught.
    assert base["rc"] == 0, ("baseline not green", base)
    # exit code 1 = tests ran and at least one failed (2+ = crash/collection error)
    assert res["rc"] == 1 and res["failed"], (mut.name, mut.guards, res)
