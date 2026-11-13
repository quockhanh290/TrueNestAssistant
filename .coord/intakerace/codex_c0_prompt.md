INTAKERACE C0 (5 intake race fixes). Read D:\TrueNest\codex_rules.md first.
Work tree: D:\TrueNest\TrueNestRACE (detached at main 2dcc068, DUPUPDATE included). Do not fetch, reset or switch it. Do NOT git commit.

Spec: D:\TrueNest\TrueNestAssistant\.coord\intakerace\spec.md. Read all of it. The last section "Owner decisions 5/11" overrides any should/open wording above it. Background: findings.md in the same folder.

Acceptance (do NOT edit): tests/acceptance/intakerace/test_intakerace.py and race_harness.py in your tree (untracked; keep them). On 2dcc068: 35 tests, 23 red, 12 green. All 35 must be green; the 12 green ones are controls and must stay green. If you believe a test contradicts the spec, stop and say so in the report instead of bending code or test.

Scope: product code in feat_intake.py, db/paste_drafts.py, bot.py, utils.py only (and db/__init__.py if a new export is needed). This is the LAST patch on the multi-timer architecture (owner chose direction C); keep changes minimal, no refactor, no new timers beyond what the spec needs.

Must stay green (known pre-existing red: tests/acceptance/fwdfix/test_fwdfix_r5.py line ~225 N2):
  LISTING_AI=0 python -m pytest tests/acceptance/intakerace -q -p no:cacheprovider   (run it twice; no hangs)
  python -m pytest tests/acceptance/intake2 tests/acceptance/intake3 tests/acceptance/fwdfix tests/acceptance/latephoto tests/acceptance/paste_no_photo tests/acceptance/pronoun tests/acceptance/dupupdate tests/acceptance/trialfix tests/test_flows.py tests/test_listing_create_parity.py -q -p no:cacheprovider
Set PYTHONUTF8=1, run from the tree root. If an old test changes expectation because of an owner decision, list it with the decision; never delete a case.
Also run the mutations listed in the spec section "Mutations the gate will run" and report each one red/green.
Report in Vietnamese, at most 30 lines: files changed, counts of each command, mutation results, every old-test expectation changed and why.
