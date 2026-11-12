# RUIFIX17 spec (round 0, Opus, 12/11/2026) - renter lane

Base: main 3c8538c, branch ruifix17. Owner (Khanh) popup 12/11 evening: do everything. Coordinator narrowed the
lane on 12/11 after a read-only check: only S3 and item 3 need code; B11, M3, S1 are already on main; B14 is a
recorded decision only.

Acceptance tests: tests/acceptance/ruifix17/ (rule R21: the coder does not edit them).

## 0. Items dropped because main already has them (no new test)

- B11 (send-to-client tap answered twice). Done in cda1e30 (S2CFAST, 11/11): feat_sendclient.py:188-220 _ack /
  _acked, every s2c handler decorated (s2c_done at :439, s2c_lang at :506). Covered by
  tests/acceptance/s2cfast/test_s2cfast_bot.py:48 test_once_done_with_stored_language_reaches_composed_message.
- M3 (/me empty block in the middle, "My request" row repeats the open-bot button). Done in b0b4720 (RUIFIX12):
  webapp/static/v2/renter.css:224 (empty state at the top, min-height 0), webapp/static/v2/me.css:13
  (.me-state--flow), pages-me.js paintState empty shows only the Privacy row. Test:
  tests/acceptance/ruifix12/test_rf12_m3_m5_me_phone.py.
- S1 (/s/ shows untranslated highlight chips). Done in b0b4720: translate.py:765 empties parsed highlights on a
  foreign page; Vietnamese keeps them. Tests: tests/acceptance/ruifix12/test_rf12_s1_highlights_lang.py
  (:47 hidden, :78 Vietnamese guard); RUIFIX15 3b9d783 did the same for amenities.
- B14: owner 12/11: NO {n} counter on the deal_check button. Nothing to build, no test. Item closed.

## 1. (none - numbering kept from the brief)

## 2. S3 - one Russian count rule

Today the rule "n%10==1 and n%100!=11 -> one; n%10 in 2..4 and n%100 not in 12..14 -> few; else many" is
written three times:
- db/send_message.py:271 _ru_variant (вариант / варианта / вариантов)
- db/send_message.py:279 _ru_object_clause (объект, который / объекта, которые / объектов, которые)
- post_template.py:139 _ru_count_form(value, forms) (2 or 3 forms; with 2 forms: first form only for "one")

Wanted:
- New pure module ru_plural.py at the repo root (layer: domain, R24; no imports at all) with
  ru_form(n, forms): n is an int; forms has 3 entries (one, few, many) or 2 entries (one, other; the second entry
  is used for both few and many, same as post_template.py:142-143 today).
- _ru_variant, _ru_object_clause, _ru_count_form keep their names, signatures and outputs (R25; feat_sendclient.py
  imports _ru_variant at :34 and :436). Their bodies call the rule through the module attribute:
  `import ru_plural` then `ru_plural.ru_form(...)` (not `from ru_plural import ru_form`), so one patch of
  ru_plural.ru_form changes all three. _ru_count_form keeps its int(value) conversion.
- After the change db/send_message.py and post_template.py contain no `% 10` or `% 100` expression.

Files the coder may change: ru_plural.py (new), db/send_message.py (only the two helpers), post_template.py (only
_ru_count_form).

Not in this lane (noted for the coordinator): a fourth copy on the renter side, renter_text.py:1173-1182
offer_block_meta. See question Q1.

Tests (tests/acceptance/ruifix17/test_rf17_ru_plural.py):
- guards, green on main: the three helpers give the right form for 1, 2, 5, 11, 21, 22, 12, 14, 0, 111, 101, 104;
  two-form table; feat_sendclient._ru_variant still exported; fill_template greet in Russian for 1, 2, 5 listings.
- strict xfail, red today on AssertionError (ImportError of ru_plural is turned into an assertion where it matters):
  test_one_shared_rule_matches_every_count, test_all_three_helpers_follow_the_one_rule (patch ru_plural.ru_form to
  "always the first form"; all three helpers must follow), test_structure_only_one_definition_of_the_rule (AST count
  of %10 / %100 is 0 in the two caller files, ru_plural.py exists and has no imports; asked for in the brief).

## 3. Root cause of the red renterui5 test d2 (tests/acceptance/renterui5/test_renterui5_ui.py:124)

Symptom: after tapping Keep on /v2/me/privacy the test sees 0 kept rows, expects 2 (line 143). Red on 495656c and
on 3c8538c.

Mechanism (verified by reading the code path and by the run log):
1. pages-me.js:178-181: the Keep tap posts /api/renter/kept/<rid>, then calls loadData().
2. loadData() first calls privacyState('loading') (pages-me.js:161), which replaces the whole page with two skeleton
   blocks (pages-me.js:150, :154). The kept list is gone until GET /api/renter/me answers.
3. The test waits a fixed 400 ms (line 141) and counts. In the failing run the POST /api/renter/kept returned, and
   the following GET /api/renter/me was still running when the test ended (its 200 line appears only in the
   teardown log, then ConnectionAbortedError). So the test counted the skeleton.
4. The final state is right: renter_kept.page keeps the homes when choice is 'keep' (renter_kept.py:85-89),
   renter_hub.py:233-236 still sends them. Guard test in this lane shows it once the page settles.

History: 8832085 (RENTERUI5 code, 09/11) removed the two buttons in place after the POST, with no reload; the test
passed. 24b3fef (RENTERUI5 gate-2 fix, 10/11, item "G2 privacy reloads after drop") replaced that with loadData()
for BOTH choices. That was needed for Drop (the list must go) but not for Keep; the skeleton flash on Keep is a
side effect, not a design choice. The gate passed at the time (24b3fef message: renterui5 92 green), so then
/api/renter/me answered within 400 ms. Why it is slower now was NOT measured (no bisect run; candidates: later work
added to renter_hub.me). The mechanism does not depend on it: any reply slower than the fixed wait shows the skeleton.

Measured 12/11 on 3c8538c (MutationObserver, this lane's test): page states after the Keep tap were
ready -> loading -> ready, smallest kept-row count 0 (2 expected).

Verdict: a code defect (the Keep tap wipes the kept list for the length of a network call, against RENTERUI5 D2
"after Keep the homes stay, the buttons go"), made visible by a test that also depends on server speed. The old
test is NOT changed (rule: do not flip old tests). Once the code is fixed, the old test passes whatever the speed.

Wanted behaviour: after Keep or Drop, the kept list on screen never goes through the loading skeleton. Allowed
fixes (coder chooses, front-end only):
- Keep: remove the two buttons in place (as 8832085 did) and optionally refresh data quietly; Drop: reload as
  today (24b3fef G2 stays: after Drop the list goes away).
- or: a quiet reload for both choices that keeps the current content until the new data arrives (no
  privacyState('loading') on a reload after a save).
The first paint of the page keeps its loading state (RENTERUI5 four states, rule 13).

Files the coder may change: webapp/static/v2/pages-me.js (privacy route only).

Tests (tests/acceptance/ruifix17/test_rf17_kept_after_keep.py):
- guard (green): after Keep and once the page settles, every kept home shows and no keep button is left.
- strict xfail: a MutationObserver installed before the tap records the smallest kept-row count and the states the
  page passes through until it settles; min must equal the number of homes and 'loading' must not appear.
  Red today on AssertionError (min 0, states contain 'loading').
- Old test tests/acceptance/renterui5/test_renterui5_ui.py:124 must turn green after the fix (gate checks it).

Proposal for the coordinator (not done here): line 141 of the old test (fixed 400 ms wait) could wait for the POST
and the settled state instead; only after Khanh/coordinator agree, since it is an acceptance file of another lane.

## 4. Mutations (gate runs each against tests/acceptance/ruifix17/ only)

- M1 ru_plural.ru_form: swap few and many (return forms[2] for 2..4). Red: test_one_shared_rule_matches_every_count,
  test_guard_three_helpers_give_the_same_form_for_each_count, test_guard_filled_russian_template_uses_the_right_form.
- M2 ru_plural.ru_form: drop the 11-14 exception. Red: test_one_shared_rule_matches_every_count (11, 12, 14, 111),
  test_guard_three_helpers... (11, 12, 14, 111).
- M3 db/send_message._ru_object_clause: put back its own copy of the rule (inline %10 / %100). Red:
  test_all_three_helpers_follow_the_one_rule, test_structure_only_one_definition_of_the_rule.
- M4 post_template._ru_count_form: `from ru_plural import ru_form` instead of the module attribute. Red:
  test_all_three_helpers_follow_the_one_rule.
- M5 pages-me.js privacy Keep handler: call privacyState('loading') before the reload again. Red:
  test_keep_tap_never_takes_the_kept_homes_off_the_screen.
- M6 pages-me.js privacy Keep handler: skip the save's effect on the buttons (leave both buttons after Keep). Red:
  test_guard_after_keep_the_settled_page_shows_every_kept_home_and_no_buttons.

## 5. Must not happen

- No change to db/rawdesc.py, db/descsrc.py (security lane SEC8), renter_text.py, webapp/share.py, translate.py.
- No change to any file under tests/acceptance/ (R21; this lane's tests included).
- After Drop the kept list must still disappear (24b3fef G2; tests/acceptance/renterui5/test_renterui5_fix2.py).
- Russian broker messages and post texts byte-for-byte the same as main for every count.

## 6. Questions for Khanh / coordinator

- Q1: renter_text.py:1173-1182 offer_block_meta has a fourth copy of the same rule (renter offers page,
  "объект / объекта / объектов"). Default proposed: fold it into ru_plural.ru_form in this lane as well (one line
  change, renter side, same output); the structural test would then also cover renter_text.py. Until answered,
  not in scope and not tested.
- Q2: the old renterui5 test waits a fixed 400 ms. Default proposed: leave it; the code fix makes it pass.
