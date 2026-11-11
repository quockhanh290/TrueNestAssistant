# MENUFIX mutations (Sonnet, 10/11/2026) - in-process, no disk edit
Python: pytest plugin patching modules at pytest_configure (MUTPY=...). JS: node --require preload patching fs.readFileSync (MUTJS=...).
Scripts: C:/tmp/dbgmf/mutplug.py, C:/tmp/dbgmf/jsmut.js (not committed).
| Mutation | Red tests |
| M1.1 post_init adds "start" | menu_is_exactly_the_six, sent_from_constant, admin_flow_and_start_out (+menu_button: artifact of my mutated post_init omitting the button) |
| M1.3 post_init typed own list | menu_is_sent_from_the_shared_constant (+menu_button artifact) |
| M2.1 help line typed | mf2_help_line_follows_the_constant |
| M3.1 ignore stored row | en_custom_use_stored, other_languages x3, no_ai_call, bot_and_web_same |
| M3.4 ignore content_stale | NOT RED (14 passed). Cause: test_mf3_stale_row_is_not_used stores a row with 1 item vs 3 source, so the count rule (3.3) also rejects it; the stale rule is masked. Test weakness, not a code defect. |
| M3.5 no provider check (+no count check) | free_provider_row_is_not_used, row_with_different_count |
| M3.6 zip without count check | row_with_a_different_count_is_not_used |
| M3.7 exact-case catalog | catalog_lookup_ignores_case (+10 others, the folded dict was replaced wholesale) |
| M3.8 translate_listing when no row | no_ai_call_while_building_the_message |
| M4.1 raw String() in input | commission_field_shows_thousands_separators x3 |
| M4.2 raw string compare | untouched_formatted_amount_is_not_a_change |
| M4.3 parseFloat instead of moneyParse | untouched_formatted..., saving_new_amount [2.500.000], [2,5tr] |
| M4.5 skeleton = skRows(3,av) | welcome_skeleton_is_shaped_like_the_hub, welcome_skeleton_has_no_avatar_rows |
Not run: M1.4/M1.5 (handler/registry mutations), M3.2, M3.3, M3.9 (need structural edits; covered by the passing guards).
