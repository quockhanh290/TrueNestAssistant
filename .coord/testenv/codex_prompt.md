Read D:\TrueNest\codex_rules.md first and follow it. Work only in this tree (D:\TrueNest\TrueNestM0211, detached at main a76d672). Do not commit. Do not touch product code: only the test files named below. Do not write to any real DB.

## Problem (root cause already found and measured)
The full test suite goes red only when run as a whole. Cause: tests/acceptance/bf1/test_bf1.py:11 runs
    os.environ["BOT_DB_PATH"] = os.path.join(_TMP, "scratch.db")
at import time, during collection. config.py:11 reads BOT_DB_PATH once (tests/conftest.py:19-24 set it to the per-process test DB), so after collection config.DB_PATH and os.environ["BOT_DB_PATH"] disagree. tests/test_flows.py:175-178 (LinhFlowTest.asyncSetUp) deletes the file named by the env var (scratch.db, which does not exist) and then db.init_db() runs on config.DB_PATH, which is never reset, so data leaks from one test to the next. Tests that open os.environ["BOT_DB_PATH"] directly (for example tests/test_high_fixes.py:190-191) see an empty scratch.db ("no such table: brokers").

## Fix, all four
1. tests/acceptance/bf1/test_bf1.py: do not change os.environ at import. Keep the scratch DB path only in the ENV dict passed to its subprocesses (ENV = dict(os.environ, BOT_DB_PATH=<scratch>, LISTING_AI=os.environ.get("LISTING_AI", "0"), PYTHONIOENCODING="utf-8")). Every bf1 test must still pass and still never write the real DB.
2. tests/conftest.py pytest_collection_finish: if os.environ["BOT_DB_PATH"] no longer equals the value conftest set (config.DB_PATH), put it back and print one warning line naming the problem, the same way LISTING_AI is restored there. A collection-time change must never survive into the run.
3. tests/test_flows.py LinhFlowTest.asyncSetUp: delete the file at config.DB_PATH (the path db.init_db() actually uses), not the env var, so the two can never drift apart again.
4. tests/conftest.py fixture at about line 144 (_isolate_named_test_clocks_and_fwdfix_env): also set LISTING_AI=0 for tests under tests/acceptance/intake2/ (the folder does not exist on this tree yet; the condition must simply cover it), so those tests never call the real AI when a key is present.

## Acceptance (run these yourself, PYTHONIOENCODING=utf-8 PYTHONUTF8=1, and paste the summary lines verbatim)
a. Red before your fix, must be 0 failed after:
   python -m pytest -q -p no:cacheprovider -n 0 tests/acceptance/bf1/test_bf1.py tests/test_high_fixes.py tests/test_flows.py tests/test_money_premium.py
b. python -m pytest -q -p no:cacheprovider tests/acceptance/bf1/test_bf1.py  -> all pass.
c. python -m pytest -q -p no:cacheprovider -n 4 tests/test_client_flow_fixes.py tests/test_flows.py tests/test_high_fixes.py tests/test_listing_quality.py tests/test_money_premium.py tests/test_paste_no_photo_round2.py tests/test_sales_flow_fixes.py tests/test_addphoto_upload.py tests/acceptance/bf1/test_bf1.py  -> 0 failed.
d. Every other test file that imports test_flows or mentions BOT_DB_PATH (grep), run per file: 0 new failures.
Do NOT run the full suite; the coordinator runs it outside the sandbox. 32 errors from a missing .coord/fwdfix/sim/corpus.json are known and not yours.

Report: files changed, the four fixes, the verbatim summary lines. If your usage limit runs out, stop and say so.
