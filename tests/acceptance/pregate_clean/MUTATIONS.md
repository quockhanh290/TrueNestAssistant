# PREGATE-CLEAN fixed mutation list (gate round 0, rules G1 and G9)

Written by the gate before any code. From round 1 the gate applies each
mutation to Codex's pregate.py or tests/test_pregate.py and runs ONLY the named
test(s) with --runxfail. Each named test must turn red. A mutation that leaves
its named test green fails the round. Codex may not edit this file or the tests
in this folder (R21).

File: ACC = tests/acceptance/pregate_clean/test_pregate_clean.py

The function names below are those of the gate's reference fix. Codex names
the matching places in its own code in the report; the gate maps them before
mutating. In-process mutations patch the pregate module object that ACC loads
(attribute replacement through a pytest plugin, not an edit on disk). M10 and
M11 change tests/test_pregate.py in a scratch copy, because ACC runs that file
in a subprocess.

## Mutations

M1. C6 loop guard: a loop over name.method() gets no owner name (only a loop
    over a bare name can be guarded).
    Red: ACC test_c6_len_of_owner_name_guards_loop_over_its_method_call,
    ACC test_c6_self_assert_of_name_guards_loop.

M2. C6 loop guard: an assert-style call guards only through len(name), not
    when the name is a direct argument (self.assertTrue(kinds) stops guarding).
    Red: ACC test_c6_self_assert_of_name_guards_loop.

M3. C6 loop guard: an if test counts as a guard again (2d7f582 behaviour).
    Red: ACC test_c6_enclosing_if_is_not_a_guard.

M4. The pregate temp cleanup does nothing.
    Red: ACC test_main_removes_every_pregate_test_folder_it_created.

M5. The cleanup runs right after C2, before C4 reads the C2 result files.
    Red: ACC test_main_removes_every_pregate_test_folder_it_created
    (scenario B: the ImportError xfail is no longer reported by C4).

M6. C4 file selection goes back to the text search of 2d7f582.
    Red: ACC test_c4_selects_files_by_real_xfail_markers_not_by_strings.

M7. C4 file selection reads ast but only accepts the chain pytest.mark.xfail
    (a bare mark.xfail after from pytest import mark is missed).
    Red: ACC test_c4_selects_files_by_real_xfail_markers_not_by_strings.

M8. C6 no-assertion rule: same-file helpers never count.
    Red: ACC test_c6_counts_assertions_made_in_same_file_helpers.

M9. C6 no-assertion rule: any call to a same-file function counts, whether or
    not it asserts.
    Red: ACC test_c6_counts_assertions_made_in_same_file_helpers.

M10. tests/test_pregate.py: the C8 crash test goes back to its 2d7f582 form
    (check_c2 stubbed as a function of positional arguments only).
    Red: ACC test_c8_crash_test_turns_red_when_a_c8_crash_does_not_set_exit_one.

M11. tests/test_pregate.py: remove the cleanup for tests that call check_c2,
    _run_files or check_c4 directly (the autouse fixture in the reference fix).
    Red: ACC test_pregate_test_file_leaves_no_pregate_test_folders.

## Measured 23/10 on the gate's reference fix (scratch copy, not in the worktree)

- 2d7f582 without the fix: 8 of 8 ACC tests red with AssertionError under
  --runxfail; 8 xfailed without it.
- Reference fix: 8 of 8 green under --runxfail; tests/test_pregate.py 44 passed;
  0 pregate-test-* folders left after a full run of that file (36 on 2d7f582).
- Every mutation above turned its named test red (M1 turned 2 red, the others
  1 each). M10 on the reference fix also turns ACC red at its control step,
  because the reference adds an "only FAIL C8 lines" assertion to the C8 crash
  test; with the whole 2d7f582 form of the test (the base run) ACC is red at
  assert code != 0.
- A first version of the ACC temp-folder suite test selected two tests that go
  through main; main's cleanup then also removed the folders the direct-call
  tests had left, and M11 survived. The selection now holds only the two
  direct-call tests, and M11 is caught.

## Not covered by a mutation (say so, do not assume)

- That cleanup also happens when main itself raises outside a check (it never
  does on 2d7f582: each check is wrapped by _safe).
- pregate-clean-* leaks (spec question Q2).
