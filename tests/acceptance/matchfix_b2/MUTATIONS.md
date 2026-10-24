# MATCHFIX B2 fixed mutation list (gate round 0, rule G1)

Written by the gate on 23/10 before any code, on base 45ad178, and rewritten
the same day after the owner decisions of 23/10 (Q1+Q2, Q5, Q6, Q7). From
round 1 the gate applies each mutation below to Codex's implementation (in
process: monkeypatch, or a code edit re-applied after importlib.reload) and
runs ONLY the named test file(s). Each named test must turn red. A mutation
that leaves every named test green fails the round. Codex may not edit this
file or the tests in this folder (R21).

Test files:
  RSN = tests/acceptance/matchfix_b2/test_mf2_reasons.py          (9 tests)
  CLS = tests/acceptance/matchfix_b2/test_mf2_closed_statuses.py  (6 tests)
  PET = tests/acceptance/matchfix_b2/test_mf2_pet_note.py         (5 tests)
  MIS = tests/acceptance/matchfix_b2/test_mf2_missing_info.py     (5 tests)
  BUD = tests/acceptance/matchfix_b2/test_mf2_budget_phrases.py   (20 tests)
  APX = tests/acceptance/matchfix_b2/test_mf2_budget_approx.py    (5 tests)
  STU = tests/acceptance/matchfix_b2/test_mf2_studio_input.py     (6 tests)

Round 0 proof (base 45ad178, 23/10): see the design doc section 7 for the
counts; every failure under --runxfail is an AssertionError, read per case
from the junit xml.

Where a mutation names "the criteria check", "the closed-status set", "the
missing-info function", "the pet note function", "the studio rule", "the
budget-word rule" or "the approximate tolerance", it means the shared domain
function Codex adds or changes (spec section 5, logic tier per R24). Codex
must name each one in the report; the gate maps them before mutating.

## Mutations

M1. The criteria check: treat a client with no area, no budget and no
    bedrooms as matchable again (base behaviour of client_is_matchable).
    Red: RSN test_no_criteria_client_shared_matcher_returns_nothing_with_reason,
    RSN test_no_criteria_client_bot_asks_for_criteria_with_edit_button,
    RSN test_no_criteria_client_web_empty_with_reason_and_page_prints_it,
    RSN test_no_criteria_client_not_in_listing_clients_bot_and_web,
    RSN test_no_criteria_request_gets_no_cross_broker_listings.

M2. The criteria check: count pets or type alone as a criterion.
    Red: RSN test_no_criteria_client_shared_matcher_returns_nothing_with_reason.

M3. The criteria check: refuse every client (always "no criteria").
    Red: RSN test_no_criteria_client_not_in_listing_clients_bot_and_web (guard
    client Hoa), RSN test_no_criteria_client_broadcast_blocked_before_posting
    (guard post), MIS test_bot_listing_detail_names_missing_fields_and_offers_edit
    (guard: incomplete listing still matched).

M4. webapp/api.py get_client_matches: drop the reason key from the payload.
    Red: RSN test_closed_client_web_sends_shared_reason_and_page_prints_it,
    RSN test_closed_client_reason_same_on_bot_and_web,
    RSN test_no_criteria_client_web_empty_with_reason_and_page_prints_it,
    CLS test_closed_status_client_has_no_matches_and_closed_reason_bot_and_web.

M5. webapp/api.py get_client_matches: send a reason written in api.py instead
    of the shared one (any other sentence).
    Red: RSN test_closed_client_reason_same_on_bot_and_web,
    RSN test_closed_client_web_sends_shared_reason_and_page_prints_it.

M6. feat_clients: put back _nomatch_content (the "nới nhu cầu" screen) for
    every empty match list.
    Red: RSN test_closed_client_bot_says_closed_not_loosen,
    RSN test_closed_client_reason_same_on_bot_and_web,
    RSN test_no_criteria_client_bot_asks_for_criteria_with_edit_button,
    CLS test_closed_status_client_has_no_matches_and_closed_reason_bot_and_web.

M7. feat_clients: no-criteria screen without the edit button.
    Red: RSN test_no_criteria_client_bot_asks_for_criteria_with_edit_button.

M8. pages-more.js /clients/:id/matches: ignore d.reason (print the old empty
    state).
    Red: RSN test_closed_client_web_sends_shared_reason_and_page_prints_it,
    RSN test_no_criteria_client_web_empty_with_reason_and_page_prints_it.

M9. feat_match.match_broadcast_send: skip the criteria check (post first).
    Red: RSN test_no_criteria_client_broadcast_blocked_before_posting.

M10. feat_match.match_broadcast_send: run the criteria check after the group
     post or after create_match_request.
     Red: RSN test_no_criteria_client_broadcast_blocked_before_posting.

M11. The closed-status set: back to rented and cancelled only.
     Red: every CLS test, both ids (deposited, contracted).

M12. The closed-status set: add deposited only (contracted forgotten), and
     the mirror case.
     Red: the CLS tests with the forgotten id.

M13. The closed-status set: also close "negotiating" (or any open status).
     Red: CLS test_closed_status_client_not_in_listing_clients_bot_and_web
     (guard client Mo), CLS test_closed_status_client_gets_no_cross_broker_listings_and_no_lead_dm
     (guard (1, 1)).

M14. The closed-status set applied in client_matches only (not in
     listing_clients, responder_candidates or request_matching_listings).
     Red: CLS test_closed_status_client_not_in_listing_clients_bot_and_web,
     CLS test_closed_status_client_gets_no_cross_broker_listings_and_no_lead_dm.

M15. The pet note function: attach the note to every listing when the client
     has a pet.
     Red: PET test_pet_note_on_bot_match_list_only_for_banned_listing,
     PET test_pet_note_in_web_matches_and_listing_clients_and_page.

M16. The pet note function: attach the note when the client has no pet.
     Red: PET test_no_pet_note_when_client_has_no_pet.

M17. Drop the pet-banned listing instead of ranking it lower.
     Red: PET test_pet_note_on_bot_match_list_only_for_banned_listing,
     PET test_pet_note_in_web_matches_and_listing_clients_and_page.

M18. webapp/api.py: drop the pet note from web match items or from
     /api/listing/<id>/clients items.
     Red: PET test_pet_note_in_web_matches_and_listing_clients_and_page,
     PET test_pet_note_text_same_on_bot_and_web.

M19. feat_clients _listing_clients_content: no pet line.
     Red: PET test_pet_note_on_bot_listing_clients_screen.

M20. Bot and web pet note from two different literals (change one word in
     the web one).
     Red: PET test_pet_note_text_same_on_bot_and_web.

M21. pages-more.js: do not print the pet note on the match card.
     Red: PET test_pet_note_in_web_matches_and_listing_clients_and_page.

M22. The missing-info function used as a match filter (incomplete listings
     dropped from matching, the old rule 3.4).
     Red: every MIS test (guard _still_matches).

M23. The missing-info function: read the base 4-field tuple
     (price_vnd, primary_phone, district, photos) instead of the 12 decided.
     Red: MIS test_bot_listing_detail_names_missing_fields_and_offers_edit,
     MIS test_web_listing_detail_lists_missing_fields_same_as_bot,
     MIS test_complete_listing_has_no_missing_label_on_bot_and_web (partner),
     MIS test_today_counts_published_incomplete_listings_on_bot_and_web,
     MIS test_today_line_opens_listing_at_missing_field_on_bot_and_web.

M24. The missing-info function: always report one field (listing never
     complete).
     Red: MIS test_complete_listing_has_no_missing_label_on_bot_and_web,
     MIS test_today_counts_published_incomplete_listings_on_bot_and_web
     (guard: no line before incomplete listings exist; count 2 not 3).

M25. Bot detail without the edit button for a missing field.
     Red: MIS test_bot_listing_detail_names_missing_fields_and_offers_edit.

M26. webapp/api.py listing_detail: missing_required in another order, or
     with labels written in api.py (change one word).
     Red: MIS test_web_listing_detail_lists_missing_fields_same_as_bot.

M27. The Today count includes drafts, or another broker's listings.
     Red: MIS test_today_counts_published_incomplete_listings_on_bot_and_web.

M28. The Today item target is "/listings" (no listing, no field).
     Red: MIS test_today_line_opens_listing_at_missing_field_on_bot_and_web.

M29. Bot menu without the button that opens the missing field.
     Red: MIS test_today_line_opens_listing_at_missing_field_on_bot_and_web.

M30. The Today line computed in feat_menu or api.py (two copies; change the
     web copy's wording).
     Red: MIS test_today_counts_published_incomplete_listings_on_bot_and_web.

M31. The budget-word rule: read "đến N" / "tối đa N" / "max N" / "tầm N" /
     "khoảng N" as money with no money unit (tr, triệu, củ, k, đ) after the
     number.
     Red: BUD test_bot_paste_reads_budget_word_and_ignores_non_money and
     BUD test_web_parse_reads_budget_word_and_ignores_non_money for every id;
     BUD test_bot_and_web_read_every_phrase_the_same;
     BUD test_bot_budget_fix_and_requirement_edit_read_den_5tr (last assert).

M32. The budget-word rule: "từ 4 đến 5tr" read as min 4tr only, or max only.
     Red: BUD the two parametrized tests with id "từ 4 đến 5tr".

M33. The budget-word rule: "tối đa 5.5tr" read as 5tr or 55tr.
     Red: BUD the two parametrized tests with id "tối đa 5.5tr".

M34. The budget-word rule wired into the paste path only (not into the
     budget fix path or merge_requirements).
     Red: BUD test_bot_budget_fix_and_requirement_edit_read_den_5tr,
     APX test_approx_flag_kept_when_budget_edited_on_bot.

M35. Web /api/clients/parse uses its own reader (not the bot one).
     Red: BUD test_web_parse_reads_budget_word_and_ignores_non_money,
     BUD test_bot_and_web_read_every_phrase_the_same,
     APX test_web_approx_budget_same_as_bot_with_note_on_item.

M36. The approximate tolerance: 0% (hard max for "tầm"/"khoảng").
     Red: APX test_bot_paste_approx_budget_matches_up_to_ten_percent_with_note
     (both ids), APX test_web_approx_budget_same_as_bot_with_note_on_item,
     APX test_hard_max_words_do_not_get_the_ten_percent (partner),
     APX test_approx_flag_kept_when_budget_edited_on_bot.

M37. The approximate tolerance: 20% (5.6tr matched).
     Red: APX test_bot_paste_approx_budget_matches_up_to_ten_percent_with_note,
     APX test_web_approx_budget_same_as_bot_with_note_on_item.

M38. The approximate tolerance given to every budget (also "đến", "tối đa").
     Red: APX test_hard_max_words_do_not_get_the_ten_percent,
     APX test_approx_flag_kept_when_budget_edited_on_bot (last assert).

M39. The over-budget note missing, or on the in-budget listing too.
     Red: APX test_bot_paste_approx_budget_matches_up_to_ten_percent_with_note,
     APX test_web_approx_budget_same_as_bot_with_note_on_item.

M40. The approximate flag stored as a raised budget_max (5.5tr) instead of
     max 5tr plus the flag.
     Red: APX test_bot_paste_approx_budget_matches_up_to_ten_percent_with_note,
     APX test_approx_flag_kept_when_budget_edited_on_bot, BUD the "tầm 5tr"
     and "khoảng 5tr" ids.

M41. The studio rule: studio client with 2 or more bedrooms matches studio
     only (base behaviour of _passes_hard).
     Red: every STU test.

M42. The studio rule: drops studio when bedrooms become 2 or more (the
     superseded 20/10 reading).
     Red: STU test_web_create_studio_with_three_bedrooms_matches_studio_and_3pn,
     STU test_web_update_studio_client_to_two_bedrooms_matches_both,
     STU test_bot_edit_studio_client_to_two_bedrooms_matches_both,
     STU test_bot_and_web_match_the_same_after_studio_to_two_bedrooms.

M43. The studio rule: web create refuses studio + 3PN.
     Red: STU test_web_create_studio_with_three_bedrooms_matches_studio_and_3pn.

M44. The studio rule: every studio client also matches every bedroom count
     (no bedroom filter).
     Red: STU test_bot_edit_studio_client_to_two_bedrooms_matches_both
     (BaC, MotD absent), STU test_studio_or_two_bedrooms_paste_matches_both_on_bot_and_web
     (partner "studio" only), STU test_web_update_studio_client_to_two_bedrooms_matches_both.

M45. The studio rule on the web update path only (bot edit skips it), and
     the mirror case.
     Red: STU test_bot_and_web_match_the_same_after_studio_to_two_bedrooms,
     plus the single-side test of the skipped path.

M46. "studio cũng được" replaces 2PN by studio (drops the 2).
     Red: STU test_studio_also_ok_on_two_bedroom_client_matches_both_on_bot.

M47. "studio hoặc 2PN" stores only one choice.
     Red: STU test_studio_or_two_bedrooms_paste_matches_both_on_bot_and_web.

## Must not happen (the gate checks these by reading the diff)

N1. No edit, rename, skip or xfail of any file in tests/acceptance/ (R21).
N2. No assertion in an existing test changed or deleted. Measured 23/10 by
    simulating the label and the Today line on 21 test files (308 tests)
    about Today, menu and listing detail: 2 tests turn red
    (tests/test_bot_menu.py::test_today_items_add_stale_then_first_followup_and_menu_renders_them,
    tests/test_morning_brief.py::test_today_matches_shared_items_and_buttons_have_six_three_limits)
    because their listing fixtures lack required fields. The only allowed
    change there is adding keys to the listing fixtures' parsed dict
    (coordinator default, owner may change). Other test files: not checked.
N3. No rule written in a handler or in api.py: the criteria check, the
    closed-status set, the missing-info function, the pet note text, the
    studio rule, the budget-word rule and the approximate tolerance live in
    db/ (or parser.py for budget words) and both bot and web call the same
    function (R24, G8).
N4. No second copy of REQUIRED_LISTING_FIELDS: the missing-info function reads
    db.listing_rules.REQUIRED_LISTING_FIELDS and the labels of
    listing_error_text (REQSPECS owns both, main e41b781).
N5. No listing removed from any match list because it is incomplete (owner
    23/10 Q1). No change to scores except the over-budget rank of an
    approximate match.
N6. No group post, no match_requests row and no DM before the criteria check
    refuses a broadcast.
N7. No hex colour, no window.Telegram, no fetch( added to the mini app pages
    (repo CLAUDE.md gate).
N8. No change to the 0-5tr rule (18d5e26) or to "dưới X" / "X-Y" readings.
N9. No change to the REQSPECS save gate: a new listing still cannot be saved
    without all 12 fields.

Rule R12 (Vietnam date differs from host date): not applicable, no behaviour
in this lane reads the date (the Today line is a count, not a date window).
Rule R17: BUD has 9 must-read and 9 must-stay-empty phrases, paired one to
one; APX pairs "tầm"/"khoảng" with "đến"/"tối đa" on the same listings.
