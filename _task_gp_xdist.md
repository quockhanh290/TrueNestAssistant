Tool task GP-XDIST (26/10). Report in Vietnamese, at most 12 lines. Rules D:\TrueNest\codex_rules.md. No network, no commit, do not touch broker_bot.db.

Edit only scripts/dev/gate_prep.py (and a new test file tests/test_gate_prep_xdist.py for it). Nothing else.

Goal: the two full-suite runs (full main, full merged) take about 48 minutes each serially. Measured 26/10 on main: pytest -n 12 (pytest-xdist, installed) took 653 s for the same 4511 tests, and only 2 results differed from the serial run, both browser tests timing out under load (tests/acceptance/multi/test_multi_parity.py web_message_equals_bot_copy[ru], tests/acceptance/multi/test_multi_templates.py test_review_cap).

Change:
1. New option --workers N (default 12; 0 = serial as today). The full-suite runs use -n N.
2. After a parallel full run, collect the failed test ids from the junit xml and rerun only those, serially, in the same tree with the same env (own junit xml, e.g. full_main_rerun.xml). A test counts as failed only if it also fails in the serial rerun. Merge the results so the existing summary lines, the full-suite diff and the main cache by sha keep working with the final per-test result. Write in PREP_SUMMARY.md one line per tree: workers, seconds, number rerun, number flaky (failed in parallel, passed serial) with up to 10 flaky ids.
3. Each xdist worker must get its own database: env_for sets one BOT_DB_PATH; make sure parallel workers do not share one sqlite file (for example set BOT_DB_PATH per worker via a conftest-free approach such as the PYTEST_XDIST_WORKER variable read where the path is built, ONLY if the code already supports it; otherwise leave BOT_DB_PATH as is and report it — the measured run above shared one path and still matched).
4. Acceptance and related runs stay serial (they are short).
Test: tests/test_gate_prep_xdist.py with a tiny fake test folder (one pass, one always-fail, one fail-only-on-first-run using a marker file) checking the merge: always-fail stays failed, the flaky one counts as flaky and passed. Run it, and run gate_prep --help.
If out of quota, STOP and say so.
