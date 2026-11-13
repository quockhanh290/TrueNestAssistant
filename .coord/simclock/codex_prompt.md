SIMCLOCK. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestCLK (detached at main 3d725b9).

Problem (verified by reading code): in the broker simulator, scripts/e2e/fake_clock.py FakeClock pins time.time to a fixed value, and scripts/e2e/fake_telegram.py BotLayer.advance(seconds) only runs a real asyncio.sleep; it never moves time.time or db._now. scripts/e2e/scenarios/q.py never calls clock.advance. So every "N seconds later" in the sim is 0 seconds for the product: windows such as FORWARD_JOIN_WINDOW (db/paste_drafts.py, 5 s from state["at"]), the 5-second intake buffer deadline and the 2-hour "recent listing" check are never really exercised.

Fix (sim infrastructure only; do not touch product code):
1. BotLayer.advance(seconds) moves the fake clock forward by the same amount (time.time and whatever product-time source the clock already patches, e.g. db._now) AND lets the event loop run the due work, so product deadlines computed from time.time expire as they would in real time.
2. Keep the sim fast: if real sleeps are needed for asyncio tasks, keep them short; the whole sim (python -m scripts.e2e.runner --all) must not take more than about 1.5x its current wall time. Measure before and after and report both.
3. Do not change any scenario's assertions. After the clock fix, some scenarios may turn red because they relied on a frozen clock. Do NOT "fix" them by editing expectations. List each one that changes result (code, check message), and say for each whether the scenario's timing intent (as written in its docstring) is now actually tested.
Do not add new scenarios; another agent writes those.

Run before you finish (PYTHONUTF8=1, from the tree root; do not set BOT_DB_PATH):
  python -m scripts.e2e.runner --all > _simclock_after.log 2>&1   (and the same on a clean `git stash` state for the before numbers, or note the before count 149/149)
  grep -cE '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' on the output lines.
  python -m pytest tests -q -p no:cacheprovider -k "e2e or sim or fake_clock"
Report in under 20 lines: files changed, sim wall time before/after, and the list of scenarios whose result changed.
