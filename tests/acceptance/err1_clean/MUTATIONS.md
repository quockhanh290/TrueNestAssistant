ERR1-CLEAN fixed mutation list (gate round 0, rules G1 and G9)

Written by the gate. Codex must not edit this folder (rule R21).

All mutations are applied in a temporary copy of the tree (e1c_harness.make_copy), never to the
working files. The code for every entry is in e1c_mutations.py; this file names them, says how the
product is broken and which test must turn red.

A. Site mutations (generated from the current source, one per call site)

Product function: every place that turns an error into the sentence the broker reads, that is each
UI.errorText(x) call in forms.js, pages-forms.js, pages-listings.js, pages-lists.js, pages-more.js,
pages-tools.js, and each errorText(x) call inside ui2.js (the definition itself is skipped).

How it is broken: that one call becomes (x).message. For a server body without a usable error_vi,
api2.js:16 and api2.js:79 set message to the raw code (for example no_slot), so the page shows the raw
code: the exact regression ERR1 (593e2c9) removed.

Count on main f01dfb2: 51 sites (ui2.js 6, forms.js 17, pages-forms.js 3, pages-listings.js 5,
pages-lists.js 7, pages-more.js 9, pages-tools.js 4). The list is regenerated from the source at
collection time, so a site added by another lane (SENDLINK, R2WEB) is included, and the site
forms.js:86 (reasonText) disappears once the lane deletes it.

Test that must turn red: tests/test_err1_clean_sites.py (written by Codex). The acceptance case
test_e1c_sites_guarded.py::test_mutation_turns_the_guard_file_red[site:<file>:<line>] checks that
the guard file, run alone in one pytest process on the mutated copy, exits with code 1 and at least
one FAILED test (code 2 or more, a collection error, does not count).

Today on main every case is red because the guard file does not exist. Re-measured with the 10
test files the ERR1 round 4 gate used: see _spec_err1_clean.md section 2 for how many of the 51
sites stay green today.

B. Named semantic mutations (rules inside the shared renderer)

B1 named:ui2_reason_before_code. ui2.js:275 errorText: drop ERROR_TEXT[reason] so a bad_field body
   with a reason and no error_vi reads the generic bad_field sentence instead of the reason sentence
   (for closed_at not_epoch_seconds: "Thời gian chưa đúng, anh/chị chọn lại giúp em nhé.").
   Red: tests/test_err1_clean_sites.py via test_mutation_turns_the_guard_file_red[named:ui2_reason_before_code].
B2 named:ui2_propose_cooldown_wording. ui2.js:176: propose_cooldown goes back to "vừa gửi, chờ thêm
   một chút". webapp/api.py sends propose_cooldown only for a banned broker, so the sentence must mean
   restricted. Red: same case, [named:ui2_propose_cooldown_wording].
B3 named:forms_stray_double_period. forms.js:251: drop .replace(/[.]$/, ''), so a field error with no
   matching input ends in "..". Red: [named:forms_stray_double_period].
B4 named:forms_serverText_raw_reason. forms.js:93 serverText: the fallback returns the raw reason
   (for example not_epoch_seconds) instead of its sentence. Red: [named:forms_serverText_raw_reason].

C. Equivalent rewrite (control, must stay GREEN)

Every UI.errorText( in the six page files becomes UI['errorText'](, and a comment holding the texts
e.message er.message err.message x.message is put at the top of each page file. Behaviour does not
change. test_e1c_no_source_grep.py runs the guard file plus the 7 test files ERR1 added or edited
(u1b, u1b2, u1c, u1e, fresh_after_write, v2_errors, err1_round4 when present) on that copy: all must
pass. On main 3 tests fail there: test_err1_round4.py::test_every_ui_file_uses_real_shared_renderer_
and_mutation_turns_red, test_miniapp_u1b.py::TestScreens::test_upgrade_reads_server_plan_cards_and_pending
(line 67), test_miniapp_u1e.py::test_propose_renders_upfront_refusal_instead_of_form (lines 87-88).

D. Direct behaviour tests (red on main today)

D1 test_e1c_dead_code.py::test_forms_module_no_longer_exports_reason_text. Product: forms.js:615
   export. Mutation that must keep it red after the fix: put reasonText back into the export.
D2 test_e1c_note_error.py::test_note_too_long_shows_the_server_sentence. Product: pages-forms.js:104-109
   noteError. Mutation: put the out_of_range branch back in front of UI.errorText (the main code).
   Red: this test and test_note_error_keeps_the_fallback_only_without_a_server_sentence.
D3 test_e1c_note_error.py::test_note_error_keeps_the_fallback_only_without_a_server_sentence, second
   half. Mutation: delete the 4.000 fallback entirely, so a body without error_vi shows the generic
   bad_field sentence. Red: this test (assert "4.000" in the sheet error).

Must not happen
- A guard test that reads the JS source as text and asserts on it (rule R7). Section C catches the
  common form.
- A guard test that cuts a helper out of a file and runs it alone (pattern B, test_err1_round4.py).
  The site mutations are applied at each call site, so a helper-only test leaves sites green.
- Wrapping or moving error-text call sites so fewer sites exist (the site list would shrink without
  any behaviour being guarded). The gate compares the per-file site count with main: only forms.js
  may drop, by exactly the reasonText site.
- A Python error sentence of spec 3.8 left hardcoded to anh, or a second pronoun rule written next
  to get_pronoun's (one domain function, spec 3.8).
- A copy of the fixed 429 line in any .js file (one source, spec 3.5).
- An edit to utils.py or get_pronoun in this lane (REQSPECS-CLEAN owns it).

E. Pronoun and 429 tests (added 23/10 after owner answers Q1, Q2)
Owner rule of 23/10 (round 0c): never chosen = bạn (it replaced anh/chị).
Feasibility measured (round 0c): a crude reference fix in a temp copy turned all 25 pronoun, bot and
profile tests plus the 2 note tests green (27 passed); without REQSPECS-CLEAN's get_pronoun change
(default bạn) exactly one stays red, test_e1c_pronoun_parity.py[unset] (1 failed, 26 passed). The mutations below are the expected red
sets, reasoned from the asserts, NOT run on a fixed tree (no fix exists yet); the gate should run
them on Codex's tree.
E1 The domain pronoun function returns "anh" for a broker who never chose. Red: every [unset] case
   (429, note, server x4, parity).
E2 It ignores the stored row (always the default). Red: every [chi] case.
E3 listing_create_gate keeps "Anh đã gửi đủ..." hardcoded. Red: 429[chi], 429[unset], the
   rateLimitText test, parity[chi], parity[unset].
E4 forms.js 429 branch drops the fixed line. Red: 429[chi], [anh], [unset] and the rateLimitText
   test (count == 1).
E5 The line is shown twice (server puts it inside error_vi and forms.js appends it again). Red:
   429[*] (count == 1).
E6 The line is built in the browser from /api/profile pronoun. Red: 429[unset] (the profile says
   anh for a broker who never chose, webapp/api_clients_deals.py:874).
E7 webapp/api_clients_deals.py:89 does not pass the broker. Red: note[chi], server[chi-client],
   server[chi-required]; the [unset] cases stay green (no broker means the never-chosen form).
E8 webapp/api_clients_deals.py:924 does not pass the broker. Red: server[chi-profile].
E9 The write_core.py viewing time texts skip the function. Red: server[chi-viewing],
   server[unset-viewing].
E10 rateLimitText kept as it is on main. Red: the rateLimitText test.
E1b The domain function returns the old anh/chị for a broker who never chose. Red: every [unset]
   case (assert_pronoun rejects anh/chị).
E11 A bot button reply (feat_intake.py:104-110 or feat_write.py:652-657) shows text_vi without the
   gate's line. Red: test_e1c_bot_429.py for that site, all three pronouns.
E12 (replaced 23/10 round 0d by section F: Q7 answered, the typed path is now read by
   test_e1c_strike.py.)
E13 webapp/api_clients_deals.py:874 still sends anh for an unset broker. Red: both
   test_e1c_profile_unset.py tests.
E14 Only the server is fixed and pages-forms.js:720 keeps || 'anh'. Red:
   test_profile_form_unset_preselects_nothing_and_save_keeps_it_unset (chip Anh pressed).

F. One strike and the level line (added 23/10 round 0d, owner Q7 and Q1 re-decided)
Owner rule: the hourly limit is one spam strike on every path; the line says the data is kept and
gives the strike level, never "không bị phạt". In every E mutation above, "the fixed line" now means
this line (assert_strike_line in e1c_pron_harness.py).
Measured, NOT reasoned: each mutation below was applied on top of a crude reference fix in a temp
copy (ref_fix4.py; the fix itself turns all 52 pronoun, note, bot, profile and strike tests green,
51 + the typed guard, and 51 with 1 red parity[unset] without REQSPECS-CLEAN's default). Red sets:
Runs F1-F6 used the first bot = web version (4 cases, new-listing button only); the final
version has 8 cases (both buttons).
F1 bot.py:861 keeps its own record_spam_violation next to the shared function (two strikes for one
   typed listing). Red: test_typed_text_at_the_limit_records_exactly_one_strike (2 strikes). 1 red.
F2 webapp/api.py keeps calling the pure gate (no strike on the web, no line). Red: 429[chi, anh,
   unset], the rateLimitText test, web 429 one strike, level[web, strike 1-4], bot = web (all 4
   cases of the 4-case version; 8 in the final version). Measured 13 red.
F3 The level wording is fixed at strike 1 whatever the counter says. Red: level[strike2, 3, 4] on
   web and both buttons (9) and bot = web [strike3] for the new-listing button (2). Measured 11 red
   (with the earlier 4-case bot = web; 8-case version adds the write-button strike3 cases).
F4 The line keeps "Việc này không bị phạt, ...". Red: 429 x 4, bot_429 x 6, level x 12, bot = web.
   Measured 26 red (4-case bot = web).
F5 The strike is recorded inside listing_create_gate (the banned-only checks bot.py:629 and
   feat_intake.py:1638 then strike too, and the buttons strike twice). Red: bot_429 x 6, both button
   one-strike tests, level[button x 8], bot = web x 4, and the typed guard. Measured 21 red.
F6 The new-listing button words its line differently from the web (an emoji prefix). Red: bot = web
   [new_listing_button x 4]. Measured 4 red.
F7 Same for the write-a-post button. Red: bot = web [write_new_button x 4]. Measured 4 red (run on
   the final 8-case bot = web).
F8 (forwarded text) bot.py:655-660 keeps the pure gate. Red:
   test_forwarded_text_at_the_limit_records_one_strike_and_shows_the_line (0 strikes). Reasoned and
   checked by the f01dfb2 run, where it is red with "(0, ...)".

Added round 0e (owner Q8, Q9, Q10, 23/10). The reference fix (ref_fix4.py, now with the album key,
the not-saved line and the photo sites) turns 64 tests green (63 + the typed guard; 63 with 1 red
parity[unset] without REQSPECS-CLEAN's default). Measured red sets on top of it:
F9 One strike per photo (the album key ignored). Red: album[manual], album[forwarded] (2 strikes
   by the 2nd photo, then the mute answers the rest). Measured 2 red.
F10 The typed path shows the kept line ("vẫn còn") instead of the not-saved line. Red:
   typed level x 4, typed pronoun x 2, typed = forwarded x 2. Measured 8 red.
F11 The wait is fixed at "1 giờ" whatever the lock (strike 3 says "gửi lại sau 1 giờ" while muted
   24 hours). Red: typed level[strike3], typed = forwarded[strike3]. Measured 2 red. (Before the
   wait check was tied to the text after "gửi lại sau", this mutation survived; fixed in round 0e.)
F12 The manual photo site (feat_intake.py:1735-1737) does not call the shared function. Red:
   album[manual], single photos[manual]. Measured 2 red.
Added round 0f (owner Q11 and held drafts, 23/10). Reference fix now also replies once per album
with the photo line and gates _complete_kept_photo / complete_photo_first_text. Measured: plain
tree 69 green (68 + 1 parity[unset] red without REQSPECS-CLEAN); PASTE tree (wt49 copy + wt39
files) 73 green, and 72 red by AssertionError + 1 guard green without the fix. Red sets:
F13 kept_paste_callback path not gated (PASTE tree). Red: test_choosing_a_post_for_held_photos...
   (11 listings for a limit of 10). Measured 1 red.
F14 complete_photo_first_text not gated (PASTE tree). Red: test_description_for_held_photo_draft...
   (the draft was lost). Measured 1 red.
F15 One reply per photo again on the manual photo site. Red: album strike[manual], album
   reply[manual], held album. Measured 3 red (the crude mutation also crashed on the missing line
   key for repeated photos; the reply-count assert alone catches it, see album reply[manual]).
Must not happen (round 0f): a gate inside _process_buffer for every buffer (normal buffers are
gated at their start); deleting or editing the held draft on a refusal.

Must not happen (round 0e): the album mark kept in a bot handler or in ctx.user_data (domain
layer only); "vẫn còn" on the typed, forwarded or photo path; a line break inside the not-saved
line.
Must not happen (gate checks the diff):
- A strike recorded from feat_intake.py:1638, :1655-1657 or :1735-1737 (photos, question Q8).
- A change to db/spam.py levels, decay or record_spam_violation (levels are derived, not new).
- The level wording or the line copied into a .js file, or a second copy in a bot handler.
