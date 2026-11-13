First read D:\TrueNest\codex_rules.md and follow it.

Tree: D:\TrueNest\TrueNestBF2 (your BF2 round 1 work, uncommitted, on main cec17f3). Work only there. Do not commit. Do not edit any test. Do not touch any real DB. If your Codex quota runs out, STOP and say so.

Round 2, one fix. Task 2's branch in db/paste_drafts.py route_intake (the `occupied_until_date` check near the top) runs before the full-post handling. So a whole new rental post that says "đang thuê đến 15/12" while a summary is waiting (pending_listing) or while available_from is asked is routed to "context", the correction path of the waiting listing, instead of "new_post". Before BF2 the same text was new_post in every context. A new post must never land on the waiting listing.

Rule: the occupied-until step only claims text that would not otherwise be a new full post. Short answers keep the round 1 behaviour. Keep one decision point in route_intake; do not add a second reader or touch intake_verdict, looks_like_renter_request or occupied_until_date. Check _handle_confirm_correction in feat_intake.py, which calls the router again, follows the same rule.

Files you may edit: db/paste_drafts.py, feat_intake.py. Anything else: stop and report.

Tests (run from the tree root, all must be green):
python -m pytest D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\test_bf2_r2.py -q -p no:cacheprovider   (6 red now, 13 passed after)
python -m pytest D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf2\test_bf2.py -q -p no:cacheprovider   (66 passed)
python -m pytest tests/acceptance/intake2/test_intake_matrix.py -q -p no:cacheprovider   (1149 passed, 4 skipped)
Then every test file that names route_intake or _handle_confirm_correction (R26), each alone.

Report in English: what changed (function and layer, R24), each test's last summary line verbatim.
