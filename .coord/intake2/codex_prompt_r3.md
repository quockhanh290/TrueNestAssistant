You work in D:\TrueNest\TrueNestNAME, the same tree with your INTAKE2 work, not committed. Do not commit. Rules in D:\TrueNest\codex_rules.md apply. Task: D:\TrueNest\TrueNestAssistant\.coord\intake2\_task_intake2.md. This is round 3. The owner allows four rounds, so fix the causes, not the symptoms.

The gate failed. Read D:\TrueNest\TrueNestAssistant\.coord\intake2\gate\gate_opus.md: it has the case and the lines for each defect. A second agent reproduced every one.
Acceptance: tests/acceptance/intake2/test_intake2_r3.py (new, 56 tests, 30 red, plus 23 subtest failures inside tests that print PASSED) and tests/acceptance/intake2/test_intake2.py (60 tests, d1 gained two sentences). Do not edit any test. Count SUBFAILED too: a test with a red subtest still prints PASSED.

Fix:
1. Pasting C within 5 seconds while B sits in a hand basket and A waits: B is overwritten and lost, even with photos. No post may vanish silently. _handle_confirm_correction, feat_intake.py near 2011.
2. A waits, B pasted, album follows: the photos must go to B, A keeps its photos. _flush_media_group_inner near 2405 runs its confirming branch first.
3. A text-only basket followed within 5 seconds by a photo or album whose caption is a full post, or a sale post: no listing may hold the text of two posts. next_post_action must also judge a basket with no photo when coming from a caption. A short caption still joins, as FWDFIX. Guard b6 stays.
4. Duplicate listing: the three new flush sites (bot.py near 833, _handle_single_photo, _flush_media_group_inner near 2467) must remove the basket from _buffers before _process_buffer, as _flush_after does.
5. Posting limit: the new routes skip it. Text path, photo and album, while A waits and while the bot asks another field. Same result as with no A waiting. _handle_confirm_correction opens a basket without the check.
6. Album of a sale post or a renter request while the bot asks another field: mark the album rejected as the forward path does. A sale leaves no draft, a renter request puts no photo on A.
7. G8. The three-way rule (renter request / refuse / new post) is hand-copied in five UI functions, and code compares the display sentence "là bài đăng bán". Add db/paste_drafts.intake_route(text, *, photo_context=False) returning (action, reason), action one of renter_request, not_rental, new_post, correction. next_post_action and all five call it. In parser.py a constant SALE_REASON replaces the string at both places, and comparison goes through the constant.
8. on_photo moves a photo into the hand basket only when a summary is waiting. With no summary the receipt question and the photo limit run as on main.

Owner decisions of 1/11:
9. Search: a post that looks like a search is a listing only at 40 characters or more. Add listing_rules.search_step_applies(text, kind): True when looks_like_query and not post_is_full_post, and (kind != "listing" or len(text.strip()) < 40). bot.py step 4 calls only this function.
10. Correction button: when a typed text reads as a renter request while a summary waits, the suggestion gets a second button beside clients:frompost, meaning "this is a correction for this listing". Only on the typed path through _handle_confirm_correction, not for captions or forwards. In _send_renter_suggestion_to_chat, when confirming: callback paste:fix:<8 hex token>, store ctx.user_data["renter_fixes"][token] = {"text", "listing_id"}, at most 5 entries, nothing in the DB. Add a fix branch in kept_paste_callback before the final part that treats any unknown action as a draft pick. Use pop, so a second press does nothing. Run only when confirming.listing_id == listing_id, else say it expired as the other branches do. Split the part after the verdict block of _handle_confirm_correction into a shared function taking chat_id, so the callback can call it. If the text changes nothing the broker gets the existing "Em chưa hiểu" reply and the listing is unchanged. The v8 rule is frozen, do not touch it.
11. Strike needs no product change: keep what you have. A hand post with photos that is refused counts, with or without a waiting summary. A forward never counts.

Do not touch db/matching.py, db/renter*.py, feat_renter*.py, webapp/static/v2/forms.js, and do not stage db/__init__.py line endings. New time.time() deadlines need the # ui-timer marker.

Run with PYTHONIOENCODING=utf-8 PYTHONUTF8=1, LISTING_AI=0 and a temp BOT_DB_PATH inside _e2e_run: python scripts/dev/sep_check.py; tests/acceptance/intake2; tests/acceptance/fwdfix; test_pnp_r4.py; every test file that names a file you changed (R26). Do not run sim or pregate, the sandbox blocks them.
If your usage limit is reached, stop and say so.
Submit in English: what changed per item, counts of each run including SUBFAILED.
