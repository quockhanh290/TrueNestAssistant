FWDSPLIT round 2. Read D:\TrueNest\codex_rules.md first. Same work tree D:\TrueNest\TrueNestFS (now on main 1ce0b42 with your round-1 changes uncommitted; keep them). The tree also carries new sim scenarios Q36-Q38 in scripts/e2e (written by another agent; do not edit them).

Round 1 still fails the real case in the simulator. Sim scenario Q38 (scripts/e2e/scenarios/q.py): the broker has a listing under 2 hours old made from a forwarded channel photo with caption; then forwards a 10-photo album without caption from a person, then 4.5 s later the text. The bot still says "Ảnh này cho tin <b>2PN · Hải Châu</b> phải không anh?" and the 10 photos stay only in ctx.user_data. Coordinator's reading of your diff: db.forward_photo_action returns "start" for an album only when the forward_join state is invalid AND its kind is "closed"; when the state is missing (None) or of another kind, it still returns "route", and route asks the recent-listing question. The acceptance test test_a1 passes only because it seeds a "closed" state.

Required: a forwarded album (more than one photo in the same media group) never asks the recent-listing question and never parks photos in ctx.user_data, whatever the forward_join state is (none, closed, stray, expired, other source). It starts a forward photo draft that a forwarded text within the window joins. A single forwarded photo and the broker's own photos keep today's behaviour.

Check (PYTHONUTF8=1, tree root, do not set BOT_DB_PATH):
  python -m scripts.e2e.runner --scenario Q38   -> must print "Q38  ĐẠT"
  python -m scripts.e2e.runner --scenario Q36 ; same for Q37, Q20, Q21 -> must stay ĐẠT
  python -m pytest tests/acceptance/fwdsplit tests/acceptance/fwdalbum tests/acceptance/intake2gap tests/acceptance/msgshape tests/acceptance/fwdfix tests/test_flows.py -q -p no:cacheprovider
Report in under 12 lines.
