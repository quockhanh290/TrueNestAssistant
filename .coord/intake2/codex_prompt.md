You work in D:\TrueNest\TrueNestNAME, detached at main 30cbdaa. Do not commit.
Read D:\TrueNest\codex_rules.md first; rules R1 to R26 apply.
Task: D:\TrueNest\TrueNestAssistant\.coord\intake2\_task_intake2.md, all of it. Also read D:\TrueNest\TrueNestAssistant\.coord\intake2\old-tests.md.
The frozen rule is D:\TrueNest\TrueNestAssistant\.coord\intake2\measure\cand_v8_frozen.py, sha 09b4c151620c. Copy patterns character for character.
Acceptance tests: copy D:\TrueNest\TrueNestAssistant\.coord\intake2\tests\test_intake2.py over tests/acceptance/intake2/test_intake2.py and do not edit it.
Your sandbox blocks Node and C:\tmp, so the simulator, pregate and web tests cannot run here: the coordinator runs them afterwards. Use a temp BOT_DB_PATH inside this tree's _e2e_run folder. Never touch a real DB. Set PYTHONIOENCODING=utf-8 PYTHONUTF8=1 for the tests. For the acceptance file set LISTING_AI=0; do not set LISTING_AI=0 for a full pytest run.
A test with a failed subtest still prints as passed in pytest, so read SUBFAIL lines or use .coord/intake2/baseline_by_test.sh.
If your usage limit is reached, stop and say so. If a test seems wrong, stop and report it, do not edit it.
Submit in English: files changed, acceptance count red and green per test, tests run under R26, anything you could not run.
