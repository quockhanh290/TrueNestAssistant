# LEADPRIO round 2 - old test edits (Sonnet, 02/11/2026)

Worktree D:\TrueNest\TrueNestLP. Rule of the owner (2/11): cap fixed at 5, no 3/5/10 choice, no max_brokers edit,
no set_max_brokers / min_brokers / below_proposed / rb:nb. Spec: spec-leadprio.md L2, L4, L6, L7, section 10.
Absence of the removed features on bot and web is already pinned in tests/acceptance/leadprio
(test_bot_offers_no_3_5_10_choice, test_web_offers_no_3_5_10_choice, test_old_3_5_10_paths_cannot_change_the_cap...).

Note: tests/acceptance/cb2a/test_cb2a.py already carried an earlier uncommitted edit (cap cases 3/10 re-pointed to 5,
g4 string test `cap == 5`). I kept it, then applied the class A rule on top (3 and 10 cases removed).

| file | test | what changed | why (spec rule) |
|---|---|---|---|
| cb2a/test_cb2a.py | test_g4_cap_decides_who_gets_a_slot_and_who_waits[3/10] (bot, web) | CAP_CASES/CAP_IDS: removed (3,..) and (10,..); cap-5 and garbage cases untouched | L6 fixed 5 |
| cb2a/test_cb2a.py | test_g4_request_flips_to_matched_exactly_at_the_cap[3/10] | same parametrization | L6 |
| cb2a/test_cb2a.py | test_g4_end_to_end_three_proposals_flip_a_cap_of_three... | removed the `cap3` case; `default5` kept | L6 |
| cb2b/test_cb2b.py | test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full | parametrize [3,5,10] -> [5] | L6 |
| cb2b/test_cb2b.py | test_racing_for_the_last_slot_has_exactly_one_winner | parametrize [3,5,10] -> [5] | L6 |
| cb2b/test_cb2b.py | test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected | no max_brokers=3; 5 proposers + 2 late (was 3 + 2); queue rows 7 (was 5) | L6, scaled to 5 slots |
| cb2b/test_cb2b.py | test_the_drop_rule_is_one_shared_domain_function | cap 5: 6 brokers, 5 send, 6th not due | L6 |
| cb2b/test_cb2b.py | test_pin_the_race_harness_shows_one_winner_on_todays_hold_slot | 4 takers + 4 racers (was 2+4, cap 3) | L6 |
| cb2b/test_cb2b.py | test_a_full_request_does_not_open_the_form, test_a_full_refusal_comes_from_the_shared_rule | 6 brokers / 5 slots (was 4 / 3) | L6 |
| cb2b/test_cb2b.py | test_who_already_proposed_can_open_and_resend_on_a_full_request (not in the fail list, same premise) | 5 brokers, slots 5 | L6 |
| cb3/test_cb3_after.py | test_the_count_of_brokers_is_locked_too | body replaced by `not hasattr(rules, "set_max_brokers")` (feature gone; cap immutability pinned in leadprio) | L6 |
| cb3/test_cb3_gate_r4.py | test_every_notice_kind_in_the_code_has_a_scene_here | added scene_round_full (rw.scene + a 5th broker N1 sends), KEYS["round_full"]="notice_round_full", SCENES entry; every per-scene test now runs it | L7 notice:round_full |
| cb3/test_cb3_gate_r4.py | test_no_notice_reaches_the_renter_before_seven | expected told count is 2 for the round_full scene (its fifth proposal also brings the usual proposals notice), 1 for all others | follows from the new scene |
| cb3/test_cb3_shortlist.py | test_a_key_of_another_request_is_unknown_here | no edit in the file: fixed by compare_harness.offer (below) | L2/L4 |
| compare/compare_harness.py | CWorld.offer (+ new lift_to_50) | before submit, a listing scoring < 50 gets the cheapest missing quality fields (min_lease_months, electricity_price, water_price, description, deposit_months, bathrooms, area_m2) until it scores >= 50. Shared by compare auth/contact/more and cb3. Assertions untouched | L2/L4: inside the 30-minute window only listings >= 50 may be sent |
| compare/test_compare_more.py | test_the_old_read_functions_are_byte_for_byte_the_same_as_the_base | propose_refusal may differ from base only by lines inserted after `if renter_request:` (difflib: only equal/insert ops, insert after the branch line). Any deletion, edit or insert elsewhere still fails | spec section 5 |
| compare/test_compare_text_bot.py | test_the_just_saved_message_has_it_too | rb:nb buttons: `len==3` -> `== []` | L6 |
| reqedit/reqedit_harness.py | RWorld.lister | listings carry area_m2, bathrooms, min_lease_months, description (score 36 -> 50) unless the caller passes them | L2/L4 (proposals refused with priority_window otherwise) |
| reqedit/test_reqedit_bot_web.py | test_get_returns_fields_in_the_edit_shape... | fields have no max_brokers; options have no max_brokers (was [3,5,10]) | L6 |
| reqedit/test_reqedit_bot_web.py | test_saved_message_keeps_the_count_buttons_and_adds_edit[5 langs] | no rb:nb buttons; Edit button + saved text asserts kept | L6 |
| reqedit/test_reqedit_extra.py | test_http_lowering_the_count_under_the_proposers_is_409... | PUT max_brokers 3 and 5 both 400, no below_proposed/min_allowed, data unchanged | L6 |
| reqedit/test_reqedit_gate.py | test_after_the_limit_only_the_broker_count_can_still_be_saved_over_http | at the limit max_brokers is 400 and stored value unchanged | L6 |
| reqedit/test_reqedit_gate.py | test_the_page_shows_the_count_only_form_at_the_limit... | pages-request.js has no `mountLimitForm` and no `max_brokers` | L6 |
| reqedit/test_reqedit_gate.py | test_a_broker_who_already_proposed_is_not_requeued_by_a_larger_count | trigger is a max_price edit + window + dispatch; same assertion (stays failed) | L6 |
| reqedit/test_reqedit_gate_bugs.py | test_a_broker_who_turned_leads_off_is_not_requeued; ..._debt_or_banned[debt, banned] | requeue trigger max_brokers 10 -> max_price 13tr; assertions unchanged | L6 |
| reqedit/test_reqedit_gate_bugs.py | test_the_count_button_tells_the_renter_the_smallest_allowed_number | a tap on stale rb:nb:...:3 answers once, cap stays 5, stored count unchanged | L6 (stale callback changes nothing) |
| reqedit/test_reqedit_notify.py | test_lowering_the_count_below..., test_the_bot_buttons_for_the_count..., test_raise_lower_raise... | become absence checks: max_brokers edit -> ok False reason invalid; no min_brokers in status; set_max_brokers missing; cap stays 5 | L6 |
| reqedit/test_reqedit_notify.py | test_raising_the_count_after_it_was_full_requeues... | full request (5 sent, 2 dropped) stays full after a max_brokers edit attempt; dropped stay failed | L6 (room only by request more, pinned in leadprio) |
| reqedit/test_reqedit_notify.py | test_a_broker_who_blocked_the_bot..., test_requeue_does_not_flap..., test_the_unique_row_per_broker... | no cap=3; 6 brokers / 5 proposals; requeue trigger is a price edit | L6 |
| reqedit/test_reqedit_rules.py | test_all_eight_fields..., test_edit_gives_the_same_hidden_row... | full_change() has 7 fields (no max_brokers) | L6 |
| reqedit/test_reqedit_rules.py | test_empty_changes_and_same_values_are_not_edits | no max_brokers key in the same-value dict | L6 |
| reqedit/test_reqedit_rules.py | test_edit_status_shape_and_counts | status has no min_brokers | L6 |
| reqedit/test_reqedit_rules.py | test_changing_only_the_broker_count_is_not_a_requirement_edit | max_brokers edit refused (invalid), cap 5, change_count 0 | L6 |
| reqedit/test_reqedit_rules.py | test_a_mixed_edit_after_the_limit_is_refused_whole | mix is price + pets (was price + count); still limit_reached, snapshot unchanged | L6 |
| reqedit/test_reqedit_rules.py | test_the_old_helper_still_exists_and_the_bot_button... | set_max_brokers absent, "max_brokers" not in EDIT_FIELDS, edit refused, cap 5 | L6 |
| test_backend_hardening.py | TestOwnershipMatrix.test_request_routes_are_explicitly_handler_owned | added "/api/renter/offers/{request}/more" to the allowlist | L7 route |

Left alone (not mine): class C (pages-offers.js fetch tests passed already in my run), class D
(test_reqedit_gate_bugs::test_an_edit_during_the_scan_cannot_send_the_old_budget, test_matching_web_followup,
test_miniapp_cleanup x2), tests/acceptance/leadprio.

## Round 3: test_cb1 (Sonnet, 02/11/2026)

File: tests/acceptance/clientbot/test_cb1.py (D:\TrueNest\TrueNestLP). Result: 115 passed.

| file | test | change | spec rule |
|---|---|---|---|
| test_cb1.py | test_text_map_has_every_kind_in_five_languages, ..._languages_are_real_and_not_vietnamese, ..._fallback_is_english_and_unknown_kind_raises | KINDS constant: dropped ask_brokers and brokers_updated only; all checks unchanged | section 10 |
| test_cb1.py | test_broker_count_text_says_max_no_guarantee_disturbance_and_five_listings_in_every_language | replaced by test_broker_count_texts_are_gone_in_every_language (kinds absent from rt.KINDS, rt.get raises KeyError); BROKER_WORDS table removed | L6 / section 10 |
| test_cb1.py | test_fully_readable_text_needs_one_confirm_tap_and_saves_everything | dropped pf max_brokers == 5; rb:nb codes {3,5,10} -> no rb:nb button and no max_brokers in pf; other asserts same | L6 |
| test_cb1.py | test_broker_count_defaults_to_five_and_a_later_tap_only_updates + test_broker_count_ignores_other_accounts_bad_values_and_closed_requests | merged into test_broker_count_choice_is_gone_and_a_stale_tap_changes_nothing: no rb:nb button, no max_brokers stored, stale/foreign/bad/closed rb:nb taps change nothing, still 1 request + 1 queue row. Cap value 5 itself is pinned in tests/acceptance/leadprio | L6 |

## Note from the final gate (2026-11-03)
Not logged above: the cb2a harness (lines ~73, 149, 687, 894) and cb2b harness (~108, 126) call mark_first_sent(has_window=False), forcing every old flow to run without a priority window. The gate measured it: skipping all 82 calls, cb2a + cb2b still pass 342/342, so it hides nothing; it is redundant.
