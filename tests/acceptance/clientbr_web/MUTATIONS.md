# CLIENTBR-WEB mutations (round 0, 23/10/2026; re-run on main b4c2be1 after the Q6-Q8 answers)

Each mutation breaks one product function of the reference fix (scratchpad copy of b4c2be1 plus
spec _spec_clientbr_web.md, including 3.7 four or more, Q6 typed counts and 3.8 bot picker, with
a READERFIX stand-in for "không cần studio nữa"). It is applied in process, never by editing the
worktree:
- Python mutations: a pytest plugin monkeypatches the named function (env CBW_MUT); M15 and M16
  re-run parser.py with one line replaced and patch parser.parse_query.
- Front-end mutations: a mutated copy of webapp/static/v2 is made from the reference and the
  page harness reads it through env CBW_V2_DIR (cbw_harness.run_page honours it).

Command: PYTHONIOENCODING=utf-8, a temp BOT_DB_PATH, then
python -m pytest tests/acceptance/clientbr_web -q -p <plugin> --runxfail

| Id | Product function broken | How | Tests turned red (of 29) |
|---|---|---|---|
| M1 | pages-forms.js client body | send only the first selected chip | 4: Studio+1PN saves both, old 2PN + 1PN, new client form, old exact 4 + 1PN |
| M2a | pages-lists.js bedroom tile | tile prints bedLabel(c.bedrooms) again | 2: page tile, 4PN+ chip (tile) |
| M2b | db.client_rules.bedroom_choices_label | label keeps only the first choice | 9: GET, page tile, PUT, POST, parity paste, bot card, 4PN+ chip (mixed labels), picker Studio+1PN summary, pasted studio-or-1PN summary |
| M3 | webapp handlers use bedroom_choice_fields | handler writes the raw list (bypass the domain function) | 5: removing Studio, clearing, PUT canonical, matches, parity drop |
| M4 | db.client_rules.client_bedroom_choices | no fallback to the scalar or the studio type for old rows | 9: old 2PN form, old rows, plain counts, old exact 4, typed 1PN-3PN exact, picker shows the current choice, picker Studio+1PN, picker 4PN+, picker clearing |
| M5 | db.client_rules.bedroom_choice_fields | studio type not cleared when studio is removed | 4: removing Studio, clearing, matches, parity drop |
| M6 | feat_clients._client_req_summary | old scalar summary | 3: bot card, bot card "4PN+", picker 4PN+ card |
| M7 | pages-forms.js load mapping | form preselects only the last stored choice | 3: edit form shows every choice, removing Studio, clearing |
| M8 | db.matching._bedroom_hit | "n+" matched as exactly n | 2: 4+ matches 4/5/6 in every direction, typed 5PN takes 5 and 6 |
| M9 | parser.parse_query | "n+" turned back into n on the bot | 3: bot 4PN+ = web chip, bot "or more" phrases, typed counts from 4 |
| M10 | pages-more.js needTags | prints bedLabel(b) instead of bedroom_choice_labels | 1: matches page prints 4PN+ |
| M11 | db.client_rules.bedroom_choice_text | "4+" printed "4PN" | 8: 4PN+ chip, matching (summary line), bot 4PN+ card, typed counts labels, matches page, picker labels, picker 4PN+, picker clearing |
| M12 | pages-forms.js options | 4PN+ chip value 4 instead of "4+" | 2: 4PN+ chip, old exact 4 (extra chip) |
| M13 | pages-forms.js extra chips | no extra chip for a stored value outside the five | 1: old exact 4 |
| M14 | db.clients._or_more_error | any "n+" accepted, no range or number check | 1: PUT refuses "11+", "0+", "+", "4++" |
| M15 | parser.parse_query Q6 rule | plain counts 4-10 stay exact (only plus phrases widen) | 1: typed counts from 4 |
| M16 | parser.parse_query Q6 rule | lower bound 3 instead of 4 (3PN widened) | 2: typed counts (3PN exact), picker 4PN+ (pasted 3PN) |
| M17 | db.client_rules.toggle_bedroom_choice | single-select: a tap replaces the list | 1: picker keeps several choices |
| M18 | db.client_rules.BEDROOM_OPTIONS | old button set Studio, 1, 2, 3, 4, 5+ | 3: picker shows the five web choices, picker 4PN+, picker clearing |
| M19 | feat_clients._fmt_bedrooms | paste summary prints the scalar again | 3: picker Studio+1PN summary, picker 4PN+ summary, pasted studio-or-1PN summary |
| M20 | feat_clients._paste_bedroom_picker | picker ignores the stored list (ticks from the scalar only) | 2: picker keeps several choices, pasted studio-or-1PN opens with both ticked |

All 21 mutations are killed, and every one of the 29 tests is red under at least one mutation.

Baseline (23/10, b4c2be1):
- reference with --runxfail: 29 passed;
- main with --runxfail: 29 failed, AssertionError each (junit failure type);
- main without --runxfail: 29 xfailed;
- full suite: see spec section 7.
