MULTI acceptance tests: fixed mutation list (gate rule G1)

Written in round 0, before any MULTI code. The gate applies each mutation to
Codex's finished code by monkeypatch or a throwaway patch (never committed),
runs the named tests, and requires them red. A mutation that stays green means
the tests do not guard that behavior: the gate fixes the tests (not the
criteria, rule G6) and reruns. Names below refer to the contracts in
_spec_multi.md (send_listing_options, send_client_options, the session token
of POST /api/share, the select mode of the board, the review step). If Codex
names a function differently, the gate maps the mutation to it.

Files: API = test_multi_api.py, UI = test_multi_ui.py, PAR = test_multi_parity.py.

Domain layer (db/send_rules.py)

M1. send_listing_options returns every listing of the broker (no sendable filter).
    Red: API test_send_listings_only_own_sendable, UI test_unsendable_cannot_be_picked,
    UI test_picker_empty_state.
M2. send_listing_options does not filter by owner (another broker's listing shows).
    Red: API test_send_listings_only_own_sendable.
M3. send_listing_options ignores the client (no matched-first order).
    Red: API test_send_listings_matched_first_and_suggested.
M4. suggested_ids empty, or more than 3, or taken from non-matching listings.
    Red: API test_send_listings_matched_first_and_suggested, UI test_path_client_first_six_taps.
M5. max_listings hard-coded 4 instead of SEND_MAX_LISTINGS.
    Red: API test_cap_single_source, UI test_cap_from_server.
M6. Plan gate skipped in send_listing_options (Free broker gets the list).
    Red: API test_send_listings_free_broker_refused, UI test_free_broker.
M7. Cancelled-client check skipped, or a foreign client answered 200.
    Red: API test_send_listings_cancelled_and_foreign_client.
M8. send_client_options marks a cancelled client selectable, or drops reason_vi,
    or lists another broker's client.
    Red: API test_send_clients, UI test_cancelled_client_not_choosable.
M9. send_refusal stops naming the unusable listing (listing_ids missing or all ids).
    Red: API test_refusal_names_the_unusable_listing[deleted|rented],
    UI test_deleted_after_tick.
M10. A refused send still creates a page or records the send.
    Red: API test_refusal_names_the_unusable_listing.
M11. Session token ignored (every POST makes a new page).
    Red: API test_session_token_reused_on_language_change, API test_session_token_not_reused_elsewhere,
    UI test_copy_then_language_one_page.
M12. Session token reused for a different listing set.
    Red: API test_session_token_not_reused_elsewhere.
M13. Session token reused for another client.
    Red: API test_session_token_not_reused_elsewhere.
M14. Session token reused across brokers (ownership not checked).
    Red: API test_session_token_not_reused_elsewhere.
M15. Session token reused although the page was cancelled or expired.
    Red: API test_dead_session_page_replaced_with_notice, UI test_dead_page_notice_visible.
M16. Dead page replaced silently (no notice) or with two lines.
    Red: API test_dead_session_page_replaced_with_notice, UI test_dead_page_notice_visible.
M17. Web notice sentence written separately from the bot's (texts differ).
    Red: PAR test_dead_page_notice_same_sentence.
M18. Page language not updated on reuse (stays the first language).
    Red: API test_session_token_reused_on_language_change, UI test_copy_then_language_one_page.
M19. feat_sendclient keeps its own MAX_PICK.
    Red: API test_cap_single_source.
M20. send/listings or the picker breaks without a public address (address check
    moved in front of the picker).
    Red: API test_no_public_address.

Message (reuse of the SENDLINK composer)

M21. Web builds its own message (any template change on one side only, e.g. the
    web drops the closing question or reorders lines).
    Red: PAR test_web_message_equals_bot_copy[vi..ru].
M22. Web sorts listings (by price or id) instead of tick order.
    Red: PAR test_web_message_equals_bot_copy, UI test_review_remove_and_lock.
M23. Language chip not sent (web always vi).
    Red: PAR test_web_message_equals_bot_copy[en|ko|zh|ru], UI test_copy_then_language_one_page.
M24. Mini app hands the title (or url) to the share box instead of the server message.
    Red: UI test_path_listing_first_five_taps, PAR test_web_message_equals_bot_copy.
M25. Clipboard gets a text other than the server message (preview HTML, local template).
    Red: PAR test_web_message_equals_bot_copy, UI test_copy_then_language_one_page.
M26. No-address reminder line not shown on the review step.
    Red: PAR test_no_address_reminder_visible.

Mini app: select mode (pages-listings.js, ui2.js)

M27. Card share button keeps today's direct share (opens Telegram, no select mode).
    Red: UI test_card_share_enters_select_mode, UI test_path_listing_first_five_taps.
M28. No 'Chọn để gửi' button, or it enters with a card ticked.
    Red: UI test_select_button_starts_empty.
M29. Tiếp enabled at 0 picks.
    Red: UI test_select_button_starts_empty.
M30. Cap not enforced in the client (5th pick accepted) or enforced silently
    (no toast or no error haptic).
    Red: UI test_pick_past_cap_refused.
M31. Cap hard-coded in JS.
    Red: UI test_cap_from_server.
M32. Unsendable cards pickable.
    Red: UI test_unsendable_cannot_be_picked.
M33. BackButton leaves the board instead of leaving select mode, or select mode
    survives BackButton.
    Red: UI test_back_leaves_select_mode.
M34. One extra screen or confirm on path A (6 taps).
    Red: UI test_path_listing_first_five_taps.

Mini app: client-first path, choose client, review (pages-lists.js, pages-more.js)

M35. Client profile main button not 'Gửi căn' (today 'Căn hợp với khách').
    Red: UI test_path_client_first_six_taps, UI test_loading_state[picker],
    UI test_error_states[picker-*], UI test_picker_empty_state.
M36. No 'Chọn 3 căn hợp nhất' button, or it ticks non-matching listings.
    Red: UI test_path_client_first_six_taps.
M37. Picker sends straight away (skips the review step).
    Red: UI test_path_client_first_six_taps (tap count and [data-review]).
M38. Cancelled client choosable, or reason hidden.
    Red: UI test_cancelled_client_not_choosable.
M39. Remove button removes the last listing (empty send possible).
    Red: UI test_review_remove_and_lock.
M40. Refused send keeps the deleted listing in the review (broker stuck).
    Red: UI test_deleted_after_tick.
M41. Free broker refusal shows the generic tier text instead of the bot sentence,
    or a page is made before the refusal.
    Red: UI test_free_broker.

Four states and errors

M42. Picker or choose-client screen renders without UI.load (no loading skeleton).
    Red: UI test_loading_state[*].
M43. Network error without a retry button, or 401 with a retry button.
    Red: UI test_error_states[*].
M44. Picker shows a blank list instead of the empty state.
    Red: UI test_picker_empty_state.
M45. Send failure navigates away or clears the review.
    Red: UI test_send_errors[network|401].
M46. Main button not disabled while the POST is in flight, and the Idempotency-Key
    is new per tap (double tap makes two pages).
    Red: UI test_double_tap_send.

Must not happen (N list; each is guarded by the tests named)

N1. A client message on the web that differs from the bot's for the same input
    (PAR P1).
N2. Any phone number in a client message (inherited from SENDLINK; PAR P1 compares
    with the bot text, which SENDLINK keeps phone-free).
N3. A page or a record for a refused send (API A9, UI U11, U14).
N4. A page reused across brokers, clients or listing sets (API A7).
N5. A dead link handed to a client (API A8, UI U13).
N6. A fifth listing in one send, or a cap that differs between bot and web
    (API A10, UI U3, U4).
N7. A cancelled client, a rented, draft, photo-less or deleted listing in a send
    (API A1, A4, A5, A9, UI U5, U9, U11).
N8. Two pages from one double tap (UI U17).
N9. A screen without its four states (UI U15, U16).
N10. Path A longer than 5 taps or path B longer than 6 taps (UI U7, U8).
N11. A self-drawn Back or Close button inside Telegram, or a second bottom bar
     (checked by the gate on screenshots; CLAUDE.md A3).

Added 23/10 after the owner decisions (O1 to O5 of _spec_multi.md).
Files: TPL = test_multi_templates.py, PICK = test_multi_pick_parity.py.

Templates (O3)

M47. Fewer or more than 3 templates, or keys other than greet, short, viewing.
     Red: TPL test_preview_offers_three_templates, TPL test_bot_template_menu,
     TPL test_review_templates_and_edit.
M48. The web fills a template with its own code (bot and web outputs differ for
     any template or language).
     Red: TPL test_template_bot_equals_web[*].
M49. Template ignored on one side (always greet).
     Red: TPL test_template_bot_equals_web[short-*|viewing-*], TPL test_templates_differ.
M50. A template drops listings or sorts them.
     Red: TPL test_template_bot_equals_web (tick order), TPL test_templates_differ.
M51. Preview creates a page or records the send.
     Red: TPL test_preview_offers_three_templates.
M52. Preview fills the link slot (or drops it) instead of keeping {link}.
     Red: TPL test_preview_offers_three_templates.
M53. Bot template button missing, or it pushes a message over 6 buttons.
     Red: TPL test_bot_template_menu.
M54. Edited text replaced by the template, or link slot not filled.
     Red: TPL test_edited_text_rules, TPL test_review_templates_and_edit.
M55. Cap not checked on the server (1001 characters accepted) or unknown slot
     accepted.
     Red: TPL test_edited_text_rules.
M56. Cap not enforced in the review step and not on the server.
     Red: TPL test_review_cap.
M57. Template choice does not change the editable text.
     Red: TPL test_review_templates_and_edit.

One selection for bot and web (O4)

M58. Bot keeps its own candidates (top 8 matches for Pro or first 10).
     Red: PICK test_same_candidates_same_order[*], PICK test_bot_pages_reach_everything.
M59. Web order differs from bot order (for example price sort on one side).
     Red: PICK test_same_candidates_same_order.
M60. Non-matching sendable listings dropped on either side.
     Red: PICK test_same_candidates_same_order, PICK test_bot_pages_reach_everything.
M61. Bot picker without Xem thêm, or more than 6 buttons in one message.
     Red: PICK test_bot_pages_reach_everything.
M62. Unsendable listing on one side.
     Red: PICK test_unsendable_on_neither_side.

No-client row and detail button (O1, O5 Q6)

M63. No Gửi không chọn khách row, or it opens the review step (4 taps from the board).
     Red: UI test_send_without_client_three_taps.
M64. The no-client send passes a client or names one in the message.
     Red: UI test_send_without_client_three_taps.
M65. The detail button keeps today's direct share.
     Red: UI test_detail_button_opens_choose_client.

Must not happen, added

N12. A template text written twice (bot and web) instead of one fill function
     (TPL T3).
N13. A bot message with more than 6 buttons (TPL T2, PICK S1, S2).
N14. A text over 1000 characters handed to a client from the review step (TPL T5, T7).
N15. A listing the web picker offers that the bot cannot reach, or the reverse (PICK S1 to S3).
Added 23/10, final owner decisions (O6, O7). File: TXT = test_multi_template_text.py.

M66. Mẫu chào closing line keeps the hard-coded Anh/chị (today's bot).
     Red: TXT test_no_anh_for_chi[greet], TXT test_approved_wording[greet-*].
M67. Pronoun hard-coded (always anh) in any template, or read on one side only.
     Red: TXT test_no_anh_for_chi[*], TXT test_approved_wording[*-chị].
M68. Pronoun not capitalised at a sentence start (closing line starts with chị or anh).
     Red: TXT test_approved_wording[*].
M69. Any fixed Vietnamese line of a template reworded (first line, link labels, closing).
     Red: TXT test_approved_wording[*].
M70. Mẫu ngắn keeps the comparison line or the house icon, or uses the full
     two-line brief; Mẫu nhắc xem nhà lists listings differently from Mẫu chào.
     Red: TXT test_listing_lines_follow_greet, TXT test_approved_wording[short-*].
M71. Wording right on the web only (bot keeps the old text).
     Red: TXT test_approved_wording[*] (bot = web check).
M72. The no-client row opens the review step, or sends another template or language.
     Red: UI test_send_without_client_three_taps.

N16. A broker who chose chị gets anh or Anh/chị in any client template (TXT).