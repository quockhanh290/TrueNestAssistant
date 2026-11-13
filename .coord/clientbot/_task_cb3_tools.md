# CB3 gate tools (brief for Codex)

Report in Vietnamese. Do NOT git commit. This is tooling only. Create ONLY these new files in D:\TrueNest\TrueNestAssistant\.coord\clientbot: run_cb3_gate.py, shots_cb3.py, run_mutations_cb3.py. Touch nothing else, in any tree. In particular do not run anything inside D:\TrueNest\TrueNestCB1 except reading: another Codex is working there and a pytest run there would collide with it.

READ
- run_compare_gate.py, shots_compare.py, run_mutations_compare.py in that folder: the models. Keep their shape and flags.
- D:\TrueNest\TrueNestCB1\tests\acceptance\cb3\MUTATIONS.md, read only.
- D:\TrueNest\TrueNestAssistant\.coord\clientbot\spec-cb3.md sections 6, 7, 12.

DO
1. run_cb3_gate.py: same steps as the compare gate, pointed at tests/acceptance/cb3. Each step writes its own file. One red step does not stop the rest. A failed test is rerun alone, individually, in a separate pytest process, and the result says red-alone or green-alone; never trust a rerun that collected 0 tests, report that as tool failure. Print one short summary file at the end with counts per step.
2. shots_cb3.py: 390px light and dark, against a throwaway database, for /v2/schedule and /v2/pick in loading, empty, network error, 401 and normal states, plus with keyboard open on the contact input, plus the compare page with ticked homes. No real database, no port 8765. Print the output directory and count. State clearly any shot it could not take.
3. run_mutations_cb3.py: read MUTATIONS.md, apply each mutation in process or on a temp copy of the tree, never on the source tree, run only the named test, restore. Output for each: BAT, SONG, or KHONG AP DUOC. Count KHONG AP DUOC apart: it is not a pass. A --list flag prints the parsed mutations without running anything.

CHECK
Run each script with --help and run_mutations_cb3.py --list. Do not run the gate itself: the code does not exist yet. Say how many mutations parsed against the number in the file; any line that did not parse is listed.
