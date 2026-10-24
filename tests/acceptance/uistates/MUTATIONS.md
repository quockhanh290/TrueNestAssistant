# UISTATES mutation list (round 0, fixed)

Each mutation breaks one behaviour in a scratch copy of the tree with a throwaway reference fix
applied, then runs only the target test files with --runxfail. A mutation is caught when at least
one test turns red. The gate replays this list against Codex's fix; the list does not change
between rounds (G1).

Measured 23/10/2026 on the reference fix over af8b7c9: 23 of 23 mutations caught (M1-M16 rerun
after the owner answers, M17-M23 added for Q5).

| id | product file | how it is broken | tests that turn red (measured) |
|----|--------------|------------------|--------------------------------|
| M1 | ui2.js | the shared not-found state renders no link | links_to_its_list x11 (11 failed, 12 passed) |
| M2 | ui2.js | the not-found link always goes to the hub "/" | links_to_its_list x11 (11 failed, 12 passed) |
| M3 | ui2.js | the not-found sentence is the old not_found error text again (check and retry, anh/chị) | sentence_fits_a_missing_item x11 (11 failed, 12 passed) |
| M4 | ui2.js | errorState's 404 branch is the old "Không tìm thấy" block again | 19 failed, 4 passed: every screen that reaches 404 through errorState, plus the shared test; deal-edit and template-detail stay green because they call the shared state directly |
| M5 | pages-lists.js | deal-edit shows its own "Không còn deal này" empty state again | links_to_its_list[deal-edit], sentence[deal-edit], shared test (3 failed) |
| M6 | pages-tools.js | template-detail's missing state uses the data-back button again | links_to_its_list[template-detail], sentence[template-detail], shared test (3 failed) |
| M7 | pages-more.js | client-matches passes the listings list key instead of clients | links_to_its_list[client-matches] (1 failed) |
| M8 | ui2.js | the not-found state adds a Thử lại button | 22 failed, 1 passed (links and sentence on every screen) |
| M9 | pages-lists.js | the /xbroker empty state has no action again | both xbroker tests (2 failed) |
| M10 | pages-lists.js | the /xbroker empty action goes to /listings/new | next_step_is_notification_settings (1 failed, 1 passed) |
| M11 | pages-lists.js | the /xbroker empty action goes to a route that does not exist | both xbroker tests (2 failed) |
| M12 | pages-lists.js | the /xbroker empty sentence says anh/chị | has_exactly_one_next_step (1 failed, 1 passed) |
| M13 | pages-tools.js | /tools/templates gets its own network block again | templates_network_error_is_the_shared_block (1 failed) |
| M14 | ui2.js | errorState's network block loses the Thử lại button | templates test and the shared not-found test (2 failed, 22 passed) |
| M15 | ui2.js | tapping Thử lại no longer reloads | templates test (1 failed) |
| M16 | forms.js | fatal mode does not pass the list key to the shared state | links_to_its_list[listing-edit, client-edit, template-edit] (3 failed) |
| M17 | pages-listings.js | the empty "Khách hợp với căn" state has no link again | listing_clients_empty_links_to_edit_this_listing (1 failed, 2 passed) |
| M18 | pages-listings.js | that link goes to the listing detail instead of its edit form | listing_clients_empty_links_to_edit_this_listing (1 failed, 2 passed) |
| M19 | pages-listings.js | that link goes to a route that does not exist | listing_clients_empty_links_to_edit_this_listing (1 failed, 2 passed) |
| M20 | pages-more.js | the empty "Căn hợp với khách" state has no link again | client_matches_empty_links_to_edit_this_client (1 failed, 2 passed) |
| M21 | pages-more.js | that link goes to the client detail instead of the needs form | client_matches_empty_links_to_edit_this_client (1 failed, 2 passed) |
| M22 | pages-more.js | the "Sửa nhu cầu hiện làm qua bot" sentence is back | client_matches_empty_drops_the_bot_sentence (1 failed, 2 passed) |
| M23 | pages-listings.js | the empty "Khách hợp với căn" sentence says anh/chị | listing_clients_empty_links_to_edit_this_listing (1 failed, 2 passed) |

M17-M23 target test_uistates_empty_matches.py (owner answer Q5, 23/10). They pin the empty
state's text and link only, not how "Căn hợp với khách" loads its data, so they hold after MULTI
rewrites that load.

## Base and reference runs (measured 23/10/2026)

- af8b7c9 (worktree base), --runxfail: 29 failed, every one on AssertionError.
- af8b7c9, normal mode: 29 xfailed.
- 76c7322 (main after REGEN-A, exported read-only into a scratch copy), --runxfail: 29 failed, every one on AssertionError.
- Reference fix over af8b7c9: 29 passed. Reference fix over 76c7322: applies without change, 29 passed.
- 47 existing test files that read the v2 front end, run at 76c7322 with and without the reference fix:
  the only new red is tests/test_miniapp_u1d.py:53-59 (TestTemplatesNetworkError), which pins the
  templates' own network sentence that this lane removes. The lane must update it (see spec, Q3).
  Two tests in test_listing_edit_all_form_fields.py fail in both scratch copies because they call
  git show; they are not affected by the fix.

## Must not happen (checked by the tests above)

- A not-found state with a Thử lại button, a data-back button, or a sentence asking to check and retry.
- A not-found state that leads anywhere other than the list the navigation map gives for that screen.
- A list screen (/xbroker) with a bottom button, or an empty /xbroker with zero or two next steps.
- A network error on any screen without the shared sentence and a working Thử lại.
- New sentences that hard-code anh/chị.
- An empty match screen with no next step, or with a step that does not open the form that changes the match.
- The "Căn hợp với khách" empty state saying the needs are edited on the bot.
