# DEAL30 fixed mutation list (round 0, 07/11/2026). Spec: .coord/deal30/spec.md

Each mutation breaks one PRODUCT function after the lane lands; the named tests must turn red (R5). Run each mutation
only against the files named (G7).

| id | product function (to be written) | how it is broken | must turn red |
|----|----------------------------------|------------------|---------------|
| M1 | db/deal_source.truenest_link | always return None | test_deal30_fee.py::test_truenest_client_deal_charges_30_percent, ::test_web_and_bot_record_the_same_terms |
| M2 | db/deal_source.truenest_link | ignore the closed outcome, keep only the client card link | test_deal30_fee.py::test_closed_report_makes_another_card_truenest |
| M3 | db/deal_source.truenest_link | treat any shortlisted home as TrueNest | test_deal30_fee.py::test_closed_report_makes_another_card_truenest (second deal) |
| M4 | db/deal_source.fee_terms | charge own deals at the settings rate | test_deal30_fee.py::test_own_client_deal_has_no_fee, ::test_month_summary_and_web_list_count_only_charged_fees |
| M5 | db/deal_source.fee_terms | ignore settings TRUENEST_FEE_ENABLED | test_deal30_fee.py::test_switch_off_records_deal_without_asking_money |
| M6 | db/deal_source.fee_terms | use config.PLATFORM_FEE_RATE instead of settings TRUENEST_FEE_RATE | test_deal30_fee.py::test_rate_comes_from_settings |
| M7 | db/gate.fee_owed_for_deal | recompute from the current switch/rate instead of stored fee_vnd | test_deal30_fee.py::test_switch_change_does_not_touch_old_deals |
| M8 | db/deal_source.deal_fee_vnd | commission * config rate | test_deal30_fee.py::test_month_summary_and_web_list_count_only_charged_fees |
| M9 | webapp/api_clients_deals.create_deal_api | queue deal_fee_instructions for every deal again | test_deal30_fee.py::test_web_and_bot_record_the_same_terms |
| M10 | db/deal_outcome.rented_by_candidates | return [] | test_deal30_rented.py::test_bot_and_web_ask_the_same_renter |
| M11 | webapp/api.set_status | drop ask_renter (bot keeps it) | test_deal30_rented.py::test_bot_and_web_ask_the_same_renter |
| M12 | db/deal_outcome.answer_rented_by | ignore the request_id (no closed outcome) | test_deal30_rented.py::test_yes_makes_the_deal_truenest_and_no_does_not |
| M13 | feat_remind_viewings (TrueNest branch) | send main's markup for every viewing | test_deal30_outcome.py::test_truenest_viewing_asks_if_it_happened_own_viewing_unchanged |
| M14 | feat_remind_viewings (TrueNest branch) | send the TrueNest markup for every viewing | same test (own viewing part, R25) |
| M15 | db/deal_outcome.record_listing_outcome | skip the broker ownership check | test_deal30_outcome.py::test_another_broker_cannot_answer |
| M16 | renter_text deal_check_ask (en) | "Your broker says {home} is closed. Is it?" | test_deal30_renter_check.py::test_question_is_neutral_in_all_languages |
| M17 | renter_notify.outbox_batch | no quiet hours for notice:deal_check | test_deal30_renter_check.py::test_deal_check_waits_for_quiet_hours_and_three_hours |
| M18 | renter_notify.outbox_batch | no 3 hour gap | same test (second half) |
| M19 | renter_notify._add for deal_check | ref = outcome code (a second question on a changed answer) | test_deal30_renter_check.py::test_renter_is_asked_once_and_the_answer_never_changes_the_deal |
| M20 | renter_deal_check.record_answer | set the deal fee to 0 on not_renting | same test |
| M21 | db/remind_viewings due outcome query | nudge every 24 h | test_deal30_silence.py::test_broker_is_asked_at_0_24_72_hours_then_silence_is_recorded |
| M22 | db/deal_outcome silence write | record at + 72 h | same test |
| M23 | dov:/dol: callbacks | refuse after a silence event | test_deal30_silence.py::test_late_answer_is_always_taken |
| M24 | db/deal_outcome.silence_flag | threshold 2 / no 90 day window | test_deal30_silence.py::test_three_silences_in_90_days_only_flag |

## Must not happen
- An own-client deal (no released TrueNest intent, no closed report) owes any fee or blocks scheduling.
- A deal's fee changes after creation because the switch or the rate changed.
- The renter text names the broker, the broker's answer, or words for closed/confirmed/reported.
- More than one notice:deal_check per (request, listing); any renter reminder for it.
- An OWN viewing's R2 message differs from main (text or buttons).
- A silence flag changes matching, scheduling, tier or debt.
- The fee switch, rate or bank text read anywhere except db.settings.get (a DB value wins over env; env is only the
  default, owner approved for ADMINCFG). config.PLATFORM_FEE_RATE used for any new deal.

## Added 07/11 after Khanh's answers (test_deal30_decided.py)
| M25 | db/deal_source.fee_terms | ignore pilot when the switch is on | test_deal30_decided.py::test_pilot_waives_truenest_fee_and_stays_waived |
| M26 | db/gate.fee_owed_for_deal | return False while the switch is off | test_deal30_decided.py::test_switch_off_keeps_existing_debt_and_lock |
| M27 | db/deal_source.truenest_link | window 180 days / no window | test_deal30_decided.py::test_attribution_window_is_90_days |
| M28 | db/deal_outcome.answer_rented_by | no flag on "khach khac" | test_deal30_decided.py::test_other_client_answer_is_flagged_and_renter_still_asked |
| M29 | write_core.record_deal | no flag for a deal on another card | test_deal30_decided.py::test_deal_on_another_card_is_flagged_not_charged |
| M30 | db/deal_outcome.answer_rented_by | no notice:deal_check on "khach khac" | test_deal30_decided.py::test_other_client_answer_is_flagged_and_renter_still_asked |

## Added 07/11 after the Sonnet cross-check (G12)
| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M31 | db/deals.update_deal | recompute the fee with settings TRUENEST_FEE_RATE | test_deal30_fee.py::test_commission_edit_uses_the_stored_rate |
| M32 | db/deal_source.fee_terms | int() instead of round() | test_deal30_fee.py::test_odd_commission_rounds_to_whole_vnd |
| M33 | db/deal_source.fee_terms | check the switch before pilot | test_deal30_decided.py::test_pilot_on_switch_off_is_pilot_reason |
| M34 | db/deal_outcome.record_listing_outcome | queue notice:deal_check for every outcome | test_deal30_renter_check.py::test_other_outcomes_do_not_ask_the_renter |
| M35 | db/remind_viewings due outcome query | keep nudging after an answer / re-ask answered homes | test_deal30_silence.py::test_answer_stops_the_nudges |
| M36 | db/deal_outcome late answer | do not set answered_late | test_deal30_silence.py::test_late_answer_is_always_taken |
| M37 | deal:tn callback | open the deal flow without the client/home | test_deal30_outcome.py::test_after_yes_each_home_gets_four_outcomes_and_bot_equals_web |

## Not encoded
- Legacy 20% rows: none exist (deals table 0 rows, counted read-only 07/11), so no test.
