Read D:\TrueNest\codex_rules.md first and follow it exactly. Same tree and rules as .coord/redesign/prompt_botphone.md (read it). Your previous diff in this tree stays; continue from it.

Fix 1 (one item): the coordinator found that an old button `editfield:<lid>:landlord_phone:<page>:<filt>` (from the R2b-1 sub-menu, still in real chats) now crashes the bot with KeyError 'landlord_phone' (feat_listings.py ~1090). It must: not crash, not start a landlord edit (do not set ctx.user_data["editing"] for it), and answer briefly that the landlord number is edited in the mini app (a web_app button to /listings/<lid>/edit is fine). Typing a number afterwards must store nothing in landlord_phone and must not change primary_phone. Handle it at the callback/UI layer; do not touch the domain rules or the web.

The acceptance test test_bot_edit_menu_has_no_landlord_phone_and_keeps_one_tap_contact now covers this and is red; it must be green. Do not edit it. Delete tests/acceptance/redesign/test_tmp_oldbtn.py if it is still there (coordinator probe).
Checks: tests/acceptance/redesign (quiet pytest, temp BOT_DB_PATH, timeout 300 s per file) plus tests/acceptance/trialfix/test_trialfix2.py run BOTH here and in D:\TrueNest\TrueNestAssistant (read-only); report both counts exactly.
Report to the -o file, max 15 lines.
