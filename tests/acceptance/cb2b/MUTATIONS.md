# CB2b mutation list (fixed at round 0, 30/10/2026, gate)

Each mutation is applied by monkeypatch or a throwaway copy, never left on disk. Run each only against the
named test. New function names are the interface at the top of test_cb2b.py.

| # | Product function | How it is broken | Test that must turn red |
|---|---|---|---|
| 1 | renter_post.mask_contacts | grouped money exception removed | test_a_budget_string_survives_masking[100.000.000] |
| 2 | renter_post.mask_contacts | money word exception removed | test_a_budget_string_survives_masking[123456789k] |
| 3 | renter_post.mask_contacts | phone run only matches unbroken digits | test_a_phone_or_handle_is_removed[+84 905 123 456] |
| 4 | renter_post.mask_contacts | handles need 10 characters | test_a_phone_or_handle_is_removed[lien he @lan_thue] |
| 5 | renter_post.mask_contacts | link rule drops wa.me | test_a_link_email_or_app_handle_is_removed[wa.me/84905123456] |
| 6 | renter_post.mask_contacts | a phone right after money is swallowed as money | test_money_next_to_a_phone_keeps_the_money_and_loses_the_phone |
| 7 | renter_post.build_broker_post | appends original_text | test_broker_post_never_carries_who_the_renter_is |
| 8 | renter_post.build_broker_post | prints every parsed field, note included | test_broker_post_never_carries_who_the_renter_is |
| 9 | db.renter.fetch_unsent_messages | kinds ignored | test_fetch_unsent_can_be_limited_to_one_kind |
| 10 | db.renter.fetch_unsent_messages | default filters to renter_request_created | test_pin_fetch_unsent_default_output_is_every_kind_in_order |
| 11 | db.renter_scan.bridge_request | does not check match_request_ids first | test_crash_after_bridge_before_mark_makes_no_second_match_request |
| 12 | db.renter_scan.dispatch_once | reads every kind and marks it sent | test_dispatch_leaves_other_message_kinds_unsent |
| 13 | db.renter_scan.dispatch_once | marks sent, a failed scan is not remembered | test_crash_during_the_scan_does_not_lose_the_request |
| 14 | db.renter_scan.bridge_request | stores original_text as summary or raw | test_match_request_row_holds_no_renter_original_text |
| 15 | db.renter_scan.bridge_request | summary hand built, differs from request_summary_line | test_stored_summary_is_the_broker_flow_summary_line |
| 16 | db.renter_scan.prefilter_broker_ids | district compared by exact string | test_prefilter_never_drops_a_broker_the_full_matcher_keeps |
| 17 | db.renter_scan.prefilter_broker_ids | ignores ward only listings | test_prefilter_never_drops_a_broker_the_full_matcher_keeps |
| 18 | db.renter_scan.prefilter_broker_ids | price compared as JSON text, so "12000000" drops | test_prefilter_never_drops_a_broker_the_full_matcher_keeps |
| 19 | db.renter_scan.prefilter_broker_ids | returns all real brokers | test_prefilter_removes_brokers_rather_than_passing_everyone |
| 20 | db.renter_scan.prefilter_broker_ids | user_id filter dropped | test_scan_never_picks_a_non_positive_broker |
| 21 | db.renter_scan.prefilter_broker_ids | a missing setting read as off | test_scan_respects_the_lead_off_switch_and_default_on |
| 22 | db.renter_scan.scan_request | ignores match_notifications | test_scan_skips_a_broker_already_told_or_already_engaged |
| 23 | db.renter_scan.scan_request | ranks all brokers, prefilter unused | test_scan_ranks_only_the_brokers_the_prefilter_kept |
| 24 | db.renter_scan.scan_request | stops at max_brokers rows | test_every_matching_broker_is_told_whatever_the_renter_cap |
| 25 | feat_renter_dispatch.dispatch_tick | calls dispatch_once on the loop | test_the_scan_runs_off_the_event_loop_thread |
| 26 | feat_renter_dispatch.dispatch_tick | sends directly instead of queueing | test_dispatch_tick_queues_and_never_sends_a_private_message |
| 27 | lead text | lists all listings | test_private_message_shows_at_most_three_listing_lines |
| 28 | feat_renter_dispatch sender | button uses url, not web_app | test_private_message_has_the_web_app_button_and_the_off_button |
| 29 | feat_renter_dispatch sender | off button removed | test_private_message_has_the_web_app_button_and_the_off_button |
| 30 | db.send_queue.send_due, enqueue | negative ids allowed (today's code) | test_a_negative_id_in_the_queue_is_never_sent_to |
| 31 | feat_renter_dispatch.dispatch_tick | channel error propagates | test_failed_channel_post_blocks_nothing_and_is_tried_again |
| 32 | feat_renter_dispatch.dispatch_tick | channel button is web_app | test_channel_post_is_one_masked_summary_with_a_url_button |
| 33 | channel text | not passed through mask_contacts | test_channel_text_is_masked_whatever_the_post_builder_returns, test_channel_text_hides_a_phone_that_sits_in_a_printed_field |
| 34 | startapp code | holds the bare id with a colon | test_channel_button_opens_this_request_with_a_rule_16_startapp_code |
| 35 | feat_renter_dispatch.dispatch_tick | closing edit repeats every tick | test_closing_the_request_edits_the_channel_post_once |
| 36 | feat_renter_dispatch.dispatch_tick | edit error propagates | test_a_failed_closing_edit_harms_nothing |
| 37 | feat_renter_dispatch.dispatch_tick | empty channel logs each tick | test_empty_channel_setting_skips_the_post_keeps_private_and_logs_once_per_request |
| 38 | webapp.api.get_propose | calls take_slot_on_submit on GET | test_pin_opening_the_page_takes_no_slot |
| 39 | webapp.api.submit_propose | slot taken before the listing checks | test_a_listing_that_does_not_fit_is_refused_and_takes_no_slot |
| 40 | webapp.api.submit_propose | slot taken before debt and ban checks | test_pin_a_broker_in_debt_is_refused_and_takes_no_slot |
| 41 | webapp.api.submit_propose | stale check skipped for renter requests | test_a_stale_listing_is_refused_and_takes_no_slot |
| 42 | webapp.api.submit_propose | slot not released when the save fails | test_a_failed_save_releases_the_slot_and_a_retry_works |
| 43 | db.match.propose_refusal | slot history still gives slot_expired | test_a_released_slot_does_not_turn_into_slot_expired |
| 44 | db.match.take_slot_on_submit | count read outside the write lock | test_racing_for_the_last_slot_has_exactly_one_winner |
| 45 | db.match.take_slot_on_submit | uses MAX_RESPONDERS, not request_cap | test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full |
| 46 | db.match.propose_refusal | full also refuses who already has a row | test_who_already_proposed_can_open_and_resend_on_a_full_request |
| 47 | webapp.api.get_propose | no full refusal on GET | test_a_full_request_does_not_open_the_form |
| 48 | db.match.propose_refusal | slot_expired kept for renter requests | test_an_empty_slot_older_than_an_hour_can_still_send |
| 49 | webapp.api.get_propose | slot_expired not cleared for renter requests | test_an_empty_old_slot_is_not_shown_as_expired_on_the_page |
| 50 | db.match.consume_first_proposal_trial | consumes for renter requests | test_sending_never_touches_a_trial_use |
| 51 | db.match.propose_refusal | no_slot dropped for every request | test_pin_broker_request_still_refuses_without_a_hold |
| 52 | db.match.propose_refusal | slot_expired dropped for every request | test_pin_broker_request_empty_slot_still_expires_after_an_hour |
| 53 | webapp.api.get_propose | preselect_ids from a separate sort, not the ranked list | test_preselect_is_the_top_five_in_ranked_order |
| 54 | webapp.api.get_propose | preselect_ids filled after proposing | test_preselect_is_empty_once_the_broker_has_proposed |
| 55 | webapp.api.get_propose | preselect or hold_on_submit also on broker requests | test_broker_request_page_has_no_preselect_and_no_hold_on_submit |
| 56 | webapp.api.get_propose | requirements_raw left as the JSON of all client fields | test_the_propose_page_data_exposes_nobody |
| 57 | pages-more.js | REFUSAL_TITLE without full | test_page_has_a_title_for_the_full_refusal |
| 58 | db.send_queue.send_due | overall limit raised to 40 | test_500_messages_go_out_paced_through_429s_without_a_duplicate |
| 59 | db.send_queue.send_due | a 429 counted as sent | test_500_messages_go_out_paced_through_429s_without_a_duplicate |
| 60 | channel text | uses its own summary | test_same_summary_in_private_message_channel_and_page |
| 61 | renter_post.mask_contacts | + run treated as grouped money | test_a_dotted_international_phone_is_not_read_as_grouped_money |
| 62 | renter_post.mask_contacts | every dotted group removed | test_round_grouped_money_is_kept[905.123.000] |
| 63 | db.renter_scan.lead_still_due | always True (D12 off) | test_a_queued_lead_is_dropped_when_the_request_closed, test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected |
| 64 | db.renter_scan.lead_still_due | ignores request_open, so age expiry is missed | test_a_queued_lead_is_dropped_when_the_request_closed[expired] |
| 65 | db.renter_scan.lead_still_due | uses MAX_RESPONDERS, not request_cap | test_the_drop_rule_is_one_shared_domain_function |
| 66 | db.renter_scan.lead_still_due | drops a broker who already proposed | test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected |
| 67 | db.send_queue.send_due | a dropped row stays queued and is checked again | test_a_queued_lead_is_dropped_when_the_request_closed |
| 68 | db.send_queue.send_due | a dropped row marked sent | test_a_queued_lead_is_dropped_when_the_request_closed |
| 69 | db.renter_scan.scan_request | debt brokers skipped | test_a_broker_in_debt_hears_of_the_lead_without_its_details |
| 70 | db.renter_scan.scan_request | debt brokers get the normal text | test_a_broker_in_debt_hears_of_the_lead_without_its_details |
| 71 | feat_renter_dispatch sender | limited message keeps the web_app button | test_a_broker_in_debt_hears_of_the_lead_without_its_details |
| 72 | feat_renter_dispatch sender | limited message loses the off button | test_a_banned_broker_hears_the_true_reason_and_the_end_date |
| 73 | db.renter_scan.scan_request | limited broker told without a matching listing | test_a_broker_in_debt_hears_of_the_lead_without_its_details |
| 74 | db.renter_scan.scan_request | banned reads as a fee problem | test_a_banned_broker_hears_the_true_reason_and_the_end_date |
| 75 | db.renter_scan.scan_request | ban checked before debt | test_debt_and_a_ban_together_read_as_debt |
| 76 | db.send_queue.send_due | 429 attempts not counted against the limit (today's code) | test_a_429_attempt_counts_against_the_limit_in_send_due |
| 77 | db.send_queue.send_due | one chat sent twice in a tick | test_many_messages_for_one_chat_go_one_per_second |
| 78 | db.renter_scan.bridge_request | expiry not set | test_bridge_gives_the_match_request_the_renter_requests_expiry |
| 79 | db.match.take_slot_on_submit | runs before request_open | test_pin_sending_on_a_closed_request_takes_no_slot |
| 80 | renter_post.mask_contacts | last-group-000 condition dropped from the money exception | test_a_dotted_run_that_is_not_round_money_is_a_phone[905.123.456], [337.123.142] |
| 81 | renter_post.mask_contacts | leading-0 condition dropped from the money exception | test_a_dotted_run_that_is_not_round_money_is_a_phone[090.512.300] |

## Must not happen

- A queued lead sent after its request closed, expired or reached its cap (D12, a broker who already proposed excepted). A dropped row retried.
- A limited message (D13) holding a summary, listing line, renter data or any button but the off button. Fee words in a banned broker's message.
- A private or public message, queue payload or GET /api/propose body holding the renter name, phone, id, Telegram id, original text or a free note field.
- Any send to the virtual owner or to a negative id other than BOARD_CHANNEL_ID (G4). A negative id in send_queue reaching the sender.
- A web_app button in the channel; a startapp code with a colon or upper case.
- Two match requests for one renter request; two send_queue rows for one (request, broker, kind); a broker told twice.
- A request lost because of a crash, a broken queue row or a failed channel post.
- A renter message kind other than renter_request_created consumed by the dispatcher.
- A rule, query or eligibility check in feat_renter_dispatch.py or webapp/api.py; telegram imported by renter_post.py, db/renter_scan.py or db/send_queue.py.
- The scan on the event loop, or a sleep or long loop inside send_due or a tick.
- GET /api/propose writing a slot, history or waitlist row. A refused send leaving a slot. A failed save leaving a slot.
- A slot past the cap; more than one winner of the last slot; a resend refused because the request is full.
- A trial use spent on a renter request; a lead text that mentions trial uses.
- Any change for broker-to-broker requests except the two new keys of GET /api/propose (hold step, no_slot, slot_expired, trial and the three hard-coded 3s all stay).
- Channel message ids stored in match_requests.group_message_id.
- More than 25 sends in any one second, or one chat twice in one second.

## Result at the final round (30/10/2026)

84 mutants run: the 81 above plus 3 for test_cb2b_r2.py. 78 caught. The 6 survivors do not change behaviour:
M2 (the money-word check is a dead branch, the trailing lookahead already skips such text),
M21 (brokers.notify_match is NOT NULL), M33 (the channel text is masked twice before this call),
M40 and M79 (hold_slot checks debt, ban and open state itself before it takes a slot),
M81 (the grouped money pattern already needs a first digit of 1 to 9).
