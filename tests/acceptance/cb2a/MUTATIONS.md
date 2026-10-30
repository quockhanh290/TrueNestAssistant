# CB2a mutation list (gate round 0, 30/10/2026)

Each mutation: product function, how it is broken, the tests that must turn red. The gate applies these to the finished lane; a mutation that stays green means a missing test.
Status: M-A..M-E were run in-process on the base commit (pins, see end of file): verified. All others: NOT yet verified against a real implementation (none exists); the send-queue tests were only shown to go green with a throwaway reference sender (11 of 11).
Test names are in test_cb2a.py (prefix match is enough).

## Group 1 virtual owner
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M1 | db.match.top_match_requesters | remove the user_id > 0 filter | test_g1_top_match_requesters_drops_virtual_and_non_positive_ids, test_g1_phantom_probe_has_no_leak_except_the_allowed_one |
| M2 | feat_match._reveal_contacts | remove the early return for the virtual owner | test_g1_reveal_contacts_returns_before_any_send_or_stat, test_g1_virtual_owner_stats_never_move_on_any_path[reveal_contacts], test_g1_phantom_probe_has_no_leak_except_the_allowed_one |
| M3 | db.match.create_match_request | bump_match_stats again for the virtual owner | test_g1_virtual_owner_stats_never_move_on_any_path[*] (create, create_then_delete), probe |
| M4 | db.match.delete_match_request | refund bump (-1) for the virtual owner | ..._never_move_on_any_path[create_then_delete] |
| M5 | db.match.add_match_response | bump responses_received on the virtual owner | ..._never_move_on_any_path[response], ...[propose] |
| M6 | db.match.list_requests_for | no broker_id > 0 filter (or filter only == PH, so -5 shows) | test_g1_renter_request_is_hidden_from_every_broker_list_bot_and_web, test_g1_list_requests_for_and_open_xbroker_hide_every_non_positive_owner |
| M7 | db.match.list_open_xbroker_requests | no filter | test_g1_list_requests_for_and_open_xbroker_hide_every_non_positive_owner |
| M8 | webapp.api.get_today / get_xbroker_requests | read its own query instead of list_requests_for | test_g1_renter_request_is_hidden_from_every_broker_list_bot_and_web |
| M9 | db.match.list_requests_for | hide too much: also hide real requests | test_g1_renter_request_is_hidden... (real in ids_bot), test_g1_list_requests_for_and_open_xbroker_hide... |
| M10 | db.match.hold_slot / propose path | refuse a hidden renter request by id | test_g1_hidden_request_can_still_be_held_and_proposed_by_id |
| M11 | db.match._close_notice_rows / pending_close_notices | keep the owner row for the virtual owner | test_g1_pending_close_notices_never_address_the_virtual_owner, test_g1_outbox_tick_sends_nothing..., probe |
| M12 | db.match.sync_requirement_change | keep the sync_owner notice | test_g1_requirement_change_makes_no_notice_for_the_virtual_owner, probe |
| M13 | feat_match.process_outbox_notifications | post the expiry text to the old group or edit the group message for a renter request | test_g1_outbox_tick_sends_nothing_to_the_virtual_owner_or_the_old_group |
| M14 | feat_match._notify_new_response / _send_full_summary | remove the early return | test_g1_new_response_and_full_summary_send_nothing..., test_g1_no_message_reaches_a_negative_id..., test_g1_notify_new_response_with_missing_renter_row_is_silent |
| M15 | feat_match.match_connect_decline | remove the early return | test_g1_connect_decline_sends_nothing_for_a_virtual_owner |
| M16 | db.renter_owner.owner_delivery | return route broker with the negative id, or crash when the renter row is missing, or return skip for a real owner | test_g1_owner_delivery_routes_by_owner, test_g1_owner_delivery_skips_when_the_renter_row_is_missing |
| M17 | db.renter_owner.is_virtual_owner | treat every negative id as virtual (or only == PH is fine; mutation: ids < 0) | test_g1_is_virtual_owner_and_real_broker_sql (-5), test_g1_top_match_requesters... |
| M18 | db.match.match_overview_stats / db.core.get_metrics_summary | count virtual requests or brokers; or drop the renter line | test_g1_overview_and_metrics_count_only_real_brokers_and_requests, test_g1_renter_requests_get_their_own_count_line |
| M19 | scripts/dry_run_studio_migration.py | no renter-client:% exclusion | test_g1_dry_run_studio_migration_ignores_virtual_renter_clients |

## Group 2 close sync
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M20 | db.renter_owner.sync_closed | step 2 missing (renter closed, match stays open) | test_g2_customer_close_closes_the_broker_side_at_once, test_g2_renter_closed_behind_the_back_is_caught_by_sync, test_g2_renter_row_decides_even_when_the_match_request_is_a_little_younger |
| M21 | db.renter_owner.sync_closed | step 3 missing (match closed, renter stays open) | test_g2_match_request_closed_first_closes_the_renter_request, test_g2_expire_old_requests_alone_also_closes_the_renter_row |
| M22 | db.match.expire_old_requests | does not call the sync | test_g2_expire_old_requests_alone_also_closes_the_renter_row |
| M23 | feat_match.process_outbox_notifications | tick does not run the sync | test_g2_the_tick_runs_the_sync_by_itself |
| M24 | renter_rules.close_request_for | does not run the sync (broker side waits for the tick) | test_g2_customer_close_closes_the_broker_side_at_once |
| M25 | db.renter_owner.sync_closed | boundary: closes at 6 days 23 h, or never closes at exactly expires_at | test_g2_expiry_after_seven_days_closes_both_tables_at_the_same_call |
| M26 | db.renter_owner.sync_closed | not idempotent (rewrites updated_at / closed_at every run) | test_g2_second_run_changes_nothing |
| M27 | db.match._close_notice_rows | notify holders who never proposed | test_g2_expiry_message_counts_one_for_proposers_none_for_holders_none_for_owner, test_g2_customer_close_message_counts_are_the_same |
| M28 | db.match._close_notice_rows | notify the chosen broker | test_g2_chosen_broker_is_not_told_the_request_closed |
| M29 | db.match.pending_close_notices | do not claim (close_notified_at) so a restart repeats | test_g2_expiry_message_counts_..., test_g2_two_close_paths_racing_still_send_one_message_each, test_g2_expiry_first_then_customer_close_does_not_double_notify |
| M30 | db.match._close_notice_rows | drop the notice to proposers on the customer-close path (reason closed_by_customer unhandled) | test_g2_customer_close_message_counts_are_the_same |
| M31 | db.match.hold_slot | accepts a hold on a closed renter request | test_g2_holding_a_slot_on_an_already_closed_renter_request_is_refused_and_silent |
| M32 | db.renter_owner.sync_closed | crash on a PH match request with no renter row | test_g2_sync_survives_a_match_request_whose_renter_row_is_missing |

## Group 3 receiver rule
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M33 | db.matching.receiver_may_get_lead | ignore the request argument (renter request falls to the old branch) | test_g3_receiver_rule_given_the_request[*-renter], test_g3_bot_lead_goes..., test_g3_proposal_and_trial_counter[free_exhausted-renter] |
| M34 | db.matching.receiver_may_get_lead | renter branch applied to every request | test_g3_receiver_rule_given_the_request[*-broker], test_g3_proposal_and_trial_counter[free_exhausted-broker] |
| M35 | db.matching.receiver_may_get_lead | request=None changes (always True) | test_pin_receiver_rule_without_a_request_is_todays_rule |
| M36 | db.matching.requester_may_send_leads | virtual owner not allowed (or only when the pilot is on) | test_g3_requester_rule_virtual_owner_is_always_allowed, test_g3_bot_lead_goes_by_the_receiver_rule[*-renter] |
| M37 | feat_match.notify_matching_brokers | still requires the poster's broadcast tier for the virtual owner | test_g3_bot_lead_goes_by_the_receiver_rule[*-renter] |
| M38 | feat_match.notify_matching_brokers | requester rule dropped for real requesters (Free requester can push) | test_pin_a_free_requester_still_cannot_push_a_broker_to_broker_lead, test_g3_requester_rule_for_real_requesters_follows_plan_and_trial_period |
| M39 | db.match.hold_slot | check_trial runs for renter requests | test_g3_bot_and_web_agree_on_holding_a_slot[free_exhausted-renter], test_g3_proposal_and_trial_counter[free_exhausted-renter] |
| M40 | db.match.consume_first_proposal_trial | renter request consumes a trial use | test_g3_proposal_and_trial_counter[free_fresh-renter] |
| M41 | feat_match.notify_matching_brokers | consumes a trial use when it sends | test_g3_bot_lead_goes_by_the_receiver_rule[free_fresh-*] |
| M42 | feat_match.notify_matching_brokers | ignore notify_match off, or notify twice, or notify an engaged broker or one without a matching listing | test_g3_renter_lead_respects_the_lead_notification_off_switch, test_g3_renter_lead_goes_once_only_to..., test_pin_broker_lead_respects_the_off_switch_too |
| M43 | webapp.api.hold_xbroker_slot / submit_propose | its own trial check for renter requests (bot and web drift) | test_g3_bot_and_web_agree_on_holding_a_slot, test_g3_proposal_and_trial_counter |

## Group 4 cap
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M44 | db.match.hold_slot | cap stays MAX_RESPONDERS for renter requests | test_g4_cap_decides_who_gets_a_slot_and_who_waits[5-*], [10-*], [missing-*] |
| M45 | db.match.hold_slot | broker request also reads max_brokers | test_pin_broker_to_broker_requests_keep_the_fixed_cap_of_three |
| M46 | cap reader | garbage (None, "abc", 0, -1, 4, 7, 100, True, 3.5, list, dict) not mapped to 5, or an exception | test_g4_cap_decides_who_gets_a_slot_and_who_waits[<each garbage id>-*] |
| M47 | cap reader | reads only the match request, not the renter row (cap always 5) | [3-*], [10-*] |
| M48 | feat_match._notify_new_response | flip to matched at MAX_RESPONDERS for a renter request | test_g4_request_flips_to_matched_exactly_at_the_cap[*], test_g4_end_to_end_three_proposals_flip_a_cap_of_three_but_not_the_default |
| M49 | feat_match._notify_new_response | flip at cap - 1 or cap + 1 | test_g4_request_flips_to_matched_exactly_at_the_cap[*] |
| M50 | db.match.hold_slot | waitlist row not written for the broker past a renter cap | test_g4_cap_decides_who_gets_a_slot_and_who_waits (match_waitlist) |
| M51 | cap reader | string cap crashes | test_g4_a_string_cap_never_crashes_and_is_a_number_the_renter_could_choose |

## Group 5 send queue (db.send_queue)
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M52 | send_due | no overall pacing (send everything due) | test_g5_overall_pace_is_at_most_25_per_second |
| M53 | send_due | pace 26+ per second, or paces with real time.sleep / real clock instead of `now` | test_g5_overall_pace_is_at_most_25_per_second |
| M54 | send_due | no one-per-chat-per-second rule | test_g5_one_message_per_chat_per_second |
| M55 | send_due | 429 retried at once, or waits a fixed 1 s, or marks failed | test_g5_429_waits_exactly_the_given_seconds_then_sends_once |
| M56 | send_due | Forbidden / Chat not found retried | test_g5_forbidden_and_chat_not_found_fail_at_once_and_never_retry |
| M57 | send_due | give up after 4 or 6 attempts, or never | test_g5_other_errors_retry_and_give_up_after_five_attempts[*] |
| M58 | enqueue | no unique key on (request, broker, kind), or unique on request only | test_g5_table_has_the_columns_and_a_unique_key_per_request_broker_kind |
| M59 | send_due | a sent row can be sent again after enqueue | test_g5_a_sent_row_is_never_sent_or_enqueued_again |
| M60 | send_due | one failing broker blocks the slice | test_g5_a_failed_row_for_one_broker_does_not_hold_back_the_others |
| M61 | send_due / enqueue | sends to the virtual owner id | test_g5_nothing_is_ever_sent_to_the_virtual_owner |
| M62 | db.renter.migrate | send_queue table or a column missing | test_g5_table_has_the_columns_... and every other g5 test |

## Group 6
| # | Product function | How it is broken | Tests that must be red |
|---|---|---|---|
| M63 | any CB2a path | calls renter.queue_message (a new kind) or messages the renter id | test_g6_whole_cb2a_flow_adds_no_renter_queue_row_and_no_customer_message, test_g6_the_new_modules_never_write_to_the_renter_message_queue |
| M64 | sync_closed / tick | marks or consumes the renter_request_created row | test_g6_whole_cb2a_flow_... (rows must be identical afterwards) |

## Mutations already run (pins, in-process on the base commit)
| # | Mutation | Red test (as observed) |
|---|---|---|
| M-A | db.matching.receiver_may_get_lead always (True, None) | test_pin_receiver_rule_without_a_request_is_todays_rule[free_exhausted], [free_fresh] |
| M-B | db.match.MAX_RESPONDERS = 5 | test_pin_broker_to_broker_requests_keep_the_fixed_cap_of_three |
| M-C | feat_match._reveal_contacts no-op | test_pin_real_owner_still_gets_heads_up_summary_decline_and_contact_cards |
| M-D | db.get_notify_prefs always notify_match True | test_pin_broker_lead_respects_the_off_switch_too |
| M-E | db.match._close_notice_rows returns [] | test_pin_broker_to_broker_request_close_still_notifies_responders_and_owner |

## Added 30/10/2026 (surviving mutants of the first gate run)
| # | Mutation | Red test |
|---|---|---|
| M25a | renter.expire_requests: `expires_at<=?` becomes `<` | test_g2_request_closes_exactly_at_expires_at |
| M13b | feat_match slot_reopened: group post without the owner_delivery check | test_g1_slot_reopened_for_a_renter_request_posts_nothing_to_the_old_group |
| M53b | send_due sleeps (time.sleep) | test_g5_send_due_never_sleeps |
| M60 | send_due: break after the first failing row | test_g5_a_failing_first_row_does_not_stop_the_same_slice |
| M61a | enqueue accepts the virtual owner | test_g5_enqueue_for_the_virtual_owner_leaves_no_row |
| M61b | send_due query without the virtual-owner filter | test_g5_a_row_already_in_the_table_for_the_virtual_owner_is_never_sent |

Known and left without a test (coordinator, 30/10): M23 is an equivalent mutant (the tick also calls expire_old_requests, which already runs sync_closed). M32 (match request with client_id NULL) has no real case; recorded only. sync_closed does not run as one transaction (step 1 commits on its own); accepted, the next call repairs it.
