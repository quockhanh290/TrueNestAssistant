Read D:\TrueNest\codex_rules.md first and follow it. Work only in this tree (D:\TrueNest\TrueNestNAME, detached at main a76d672 plus the uncommitted INTAKE2 work of rounds 1-6). Do not commit, do not reset or revert the tree, do not write to any real DB.

Round 6 fixed L1/L2/L3 on the main path. The gate then pressed every button for real and found three blockers, all inside L1 (the duplicate question must never lose a post and every button must work at every entry: forwarded album, typed album, forwarded text, typed text). Full report: D:\TrueNest\TrueNestAssistant\.coord\intake2\gate\gate_r6.md (read "Lỗi chặn" and "Không chặn").

New acceptance file written by the gate: tests/acceptance/intake2/test_intake_matrix_taps.py. Do not edit, rename or skip it. Today 11 cells are red; all must be green.

## Fix
B1. "Xem tin cũ" raises TypeError at all four entries: feat_intake.py:2025-2027 joins a list with a tuple (python-telegram-bot 21.6 keyboards are tuples). Build the rows as lists. Fix `imgdup:view`, which has the same pattern, too.
B2. The duplicate question raises TypeError (`time.time() - None`) when the earlier copy is still in the open buffer (no listing id, no created time). Typed text gets no answer; an album gets "Album này xử lý bị lỗi". The question must work for a buffer copy too, or the buffer case must be handled before the question; either way the broker gets exactly one answer and nothing is lost.
B3. Text entries (forwarded text, typed text): after "Vẫn tạo" or "Gộp" the bot says "Em đã giữ bài…" and then "Tin này không còn nữa." Tell "kept, waiting for photos" apart from "gone", send exactly one sentence, and keep the Gộp choice so the link to the old listing is written when the kept post becomes a listing.
Also, decided by the coordinator (owner rule: the broker flow must cover every case):
B4. A late photo of an album that is waiting on the duplicate question is dropped silently. Keep it with that album's held unit, so whatever the broker presses, the photo ends up where the album goes.
B5. Two duplicate questions in a row: the buttons of the first act on the second. Each button must act only on its own question (tie the callback to its draft), and a button of a question that is already answered must say so and do nothing.
Add cells for B4 and B5 in a NEW file tests/acceptance/intake2/test_intake_r7_extra.py (you may write this one), each red on the current tree.

## Checks to run yourself (PYTHONIOENCODING=utf-8 PYTHONUTF8=1 LISTING_AI=0), paste summary lines verbatim
- tests/acceptance/intake2/test_intake_matrix_taps.py and test_intake_r7_extra.py: 0 failed.
- tests/acceptance/intake2/ other files, tests/test_flows.py, tests/test_high_fixes.py, tests/test_listing_create_parity.py, tests/acceptance/fwdfix/: 0 failed. Run each file alone (a known collection bug in tests/acceptance/bf1/test_bf1.py breaks mixed runs; it is being fixed elsewhere, do not touch it).
- Every other test file that mentions feat_intake, duplicate, dup_ or imgdup (grep), per file: no new failures.
Do NOT run the full suite; the coordinator runs it, plus the sim and the matrix, outside the sandbox.

Report: files changed, B1-B5, verbatim summary lines. If your usage limit runs out, stop and say so.
