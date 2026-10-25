# READER-EN2 round 0: proof and mutations (23/10/2026, updated with the owner answers Q1, Q2, Q6)

Spec: _spec_reader_en2.md at the worktree root. Base: 0f503be. Python 3.11.4.
All runs: python -m pytest tests/acceptance/reader_en2 -q -p no:cacheprovider, PYTHONDONTWRITEBYTECODE=1, BOT_DB_PATH in a temp folder.

## Proof

- 0f503be, normal run: 30 xfailed.
- 0f503be, --runxfail: 30 failed, every one by AssertionError: test_en2_area.py:66 (3 cases), :81, :98, :122; test_en2_movein.py:73 (7 cases), :89, :99, :114; test_en2_parity.py:48, :57; test_en2_two_areas.py:73 (3 cases), :89 (4 cases), :106, :130, :153, :181, :200.
- Throwaway reference (scratchpad re_ref\tree, commit ref3 0b80d06, never committed to the product), --runxfail: 30 passed; reader_en2 and reader_en together: 59 passed.
- At 0f503be several two-district tests are red at their first read (no reader yet); the later parts of those tests (web create refusing accepted_areas, the label, the PUT reset, the matcher) are proven red by the B mutations below, not by the base run.

## Existing tests

- 17 files of spec section 5: 464 passed, 6 xfailed on the reference (same as 0f503be).
- 23 more files that touch the changed paths (req_summary, /api/clients, /api/client/, the paste confirm and fix, merge_requirements, accepted_areas, parse_client_freetext): reference 299 passed, 23 xfailed. 0f503be: 298 passed, 23 xfailed, 1 failed (tests/test_write_groundwork.py test_too_large_json_body_is_413_before_the_handler), which passes when run alone (1 passed), so it is a timing failure on the base run, not related to this lane.

## Corpus (G4)

- 979 RID leads (spec section 1 item 14): area read in 502 (base 282): 348 one area, 154 two or more districts (73 from places, 81 from the beach); 0 rows with both a district and accepted_areas; move-in 178; budgets 585 and bedrooms 319 unchanged.
- 9,960 RentInDanang listing posts: the first reference changed 0 listing prices and 0 listing-search budgets; ref3 changes no listing code.

## Mutations (source edit on the reference, run with --runxfail, restore by git checkout)

Script: scratchpad re_ref\mutate.py, ids A1-A9, B1-B16. "Red" = tests that fail; each failure is an AssertionError. 25 of 25 caught.

| Id | Broken behaviour | Red tests |
|---|---|---|
| A1 | paste never uses the English place reader | 18 |
| A2 | the English place reader overrides a catalog unit | 1: unit wins |
| A3 | excluded places are returned as areas | 2: excluded place, bot = web area |
| A4 | two districts collapse to the first unit (the old round-0 default) | 11 |
| A5 | the requirement edit never uses the English place reader | 2: requirement edit, edit replaces both |
| A6 | paste never stores the move-in date | 10 |
| A7 | move-in read against a fixed date instead of today (db.vntime) | 2: year_rolls_over, asap |
| A8 | the viewing guard of the move-in reader removed | 1: numeric_date pair |
| A9 | the web parse drops the move-in date | 2: web = bot move-in, web create |
| B1 | the beach rule removed | 7 |
| B2 | the beach negation check removed | 5 |
| B3 | the exclusion spans ignored for the beach | 1: not_too_far pair (the "don't send ..." list) |
| B4 | the confirm line prints district only | 2: label, paste fix area |
| B5 | the label prints only the first district | 2: label, paste fix area |
| B6 | the web create refuses accepted_areas | 1: web create |
| B7 | GET /api/client without area_label | 1: label |
| B8 | merge_requirements drops accepted_areas | 2: requirement edit, edit replaces both |
| B9 | the confirm move-in line removed | 2: confirm line, fix before saving |
| B10 | "📅 Dọn vào" missing from the fix picker | 1: fix before saving |
| B11 | an unreadable move-in answer is accepted (no ask again) | 1: fix before saving |
| B12 | the "📍 Khu vực" fix uses only the catalog reader | 1: paste fix area |
| B13 | the matcher ignores accepted_areas | 1: matches either district |
| B14 | the bot client card prints no area for two districts | 1: label |
| B15 | the web create does not pass accepted_areas on | 1: web create |
| B16 | db/clients.py:455-458 reset on district change removed | 1: edit replaces both |

First run: B3 was not caught, because the guard "anywhere except near the beach" is also stopped by the negation check ("except"). The guard was changed to "please don't send places on a busy road, a noisy street or close to the beach" (only the exclusion span stops it); B3 is red and B2 still red (5). Earlier round: A8 needed the probe "free for a viewing from 5 November".

## Must not happen (gate checks besides these tests)

- 0 of the 282 base area reads change; budgets (585) and bedrooms (319) on the 979 leads unchanged; 0 rows with both district and accepted_areas.
- 0 of the 9,960 listing price reads change.
- One landmark list (data/client_landmarks.json, sourced), one area reader, one move-in reader, one area label, one clock (db.vntime).

## Owner answers Q9 and Q10 (second popup 23/10), re-proof on main b4c2be1

- Folder on b4c2be1 (43 tests: the 30 older ones, test_en2_beach_optional.py 6, test_en2_paste_box.py 7), normal run: 43 xfailed. With --runxfail: 43 failed, all 43 by AssertionError. The 30 older tests fail at the same lines as on 0f503be; test_en2_beach_optional.py at :81, :100, :118 (the required half: b4c2be1 has no beach rule); test_en2_paste_box.py at :136 (no paste box on /v2/clients/new) and :299 (api2.js has no client parse call).
- Reference rebased onto b4c2be1 (scratchpad re_ref\en2tree, commits "q10 ref" and "q9 ref", never committed to the product): 43 passed. The 20 existing test files that touch the client form, forms.js or api2.js: 175 passed, 2 failed, the same 2 as on b4c2be1 (tests/test_listing_edit_all_form_fields.py).

| Id | Product function | How it is broken | Tests that turn red |
|----|------------------|------------------|---------------------|
| C1 | client_request beach rule | the optional check is off (every beach word fires, as before Q10) | 5: the 4 optional pairs, the bot edit with an optional beach |
| C2 | client_request beach rule | the optional marker is looked for in the whole sentence, not the beach clause | 1: "a pool would be a bonus" |
| C3 | client_request beach rule | preference words count as optional (the Q11 option) | 1: "beachfront if possible" in test_en2_two_areas.py |
| P1 | pages-forms.js paste box | accepted_areas not sent with Lưu khách | 1: bot = web, beach case |
| P2 | pages-forms.js paste box | the ward read is kept after the broker picks another district | 1: edits before saving |
| P3 | pages-forms.js paste box | the "tầm" flag is kept after the broker changes the budget | 1: edits before saving |
| P4 | pages-forms.js paste box | an empty box still calls the parse route | 1: empty box |
| P5 | pages-forms.js paste box | a failed read clears budget_max | 1: loading then network error |
| P6 | pages-forms.js paste box | a 401 is shown as a plain error, not the session screen | 1: expired session |
| P7 | pages-forms.js paste box | "Đọc tin" stays enabled while reading | 1: loading then network error |
| P8 | pages-forms.js paste box | move_in_date not filled | 2: bot = web, both cases |
| P9 | pages-forms.js paste box | a text with nothing to read still fills the name | 1: nothing to read |
| P10 | pages-forms.js paste box | the two districts line is not shown | 1: bot = web, beach case |

All 13 new mutations are caught. P10 first survived, because the body text also holds the district select options (one option per line); the check now wants both names on one line.
## Refresh on 3d84d4a (24/10/2026)

- Before: 1 failed (XPASS strict, an_thuong: HOIAN already reads An Thượng into Ngũ Hành Sơn), 42 xfailed.
- After: 2 passed (GUARD: test_guard_bot_paste_reads_an_thuong_and_ignores_plain_words, test_guard_hoi_an_beach_stays_without_an_area), 42 xfailed, 0 failed; --runxfail: 42 failed, all AssertionError, 2 passed.
- Changed expectations (owner ruling 24/10, HOIAN name clash): "in Hai Chau district" -> ward None; paste box text "ở phường Hải Châu" so a ward is read; paste fix typed "Hải Châu" -> ward None (main still stores ward Hải Châu there, a HOIAN residue this lane closes). Details: _spec_reader_en2.md section 1b.
- The mutation table above was run on the b4c2be1 reference and was not rerun on 3d84d4a (no reference rebased onto 3d84d4a).
