# SENDLINK fixed mutation list (gate round 0, rule G1)

Written by the gate before any code (updated 23/10 with the owner answers
Q3-Q7 and the coordinator defaults Q1, Q2, Q8, Q9). From round 1 the gate
applies each mutation below to Codex's implementation (in process:
monkeypatch, or a code edit re-applied after importlib.reload) and runs ONLY
the named test file(s). Each named test must turn red. A mutation that leaves
every named test green fails the round. Codex may not edit this file or the
tests in this folder (R21).

Test files:
  BOT = tests/acceptance/send_share_link/test_send_share_link_bot.py   (46 tests)
  WEB = tests/acceptance/send_share_link/test_send_share_link_web.py   (36 tests)
  PAR = tests/acceptance/send_share_link/test_send_share_link_parity.py (15 tests)

Shared functions named below are the ones the brief names (_spec_sendlink.md):
public_base_url, share_links, build_client_message, prepare_send, and the
admin notice function (called "the admin notice" below). If Codex names them
differently, the report must map each name; the gate mutates the mapped one.

Measured at round 0 (base 45ad178, no product change): 97 tests, all strict
xfail (97 xfailed); with --runxfail 97 failed, 97 of 97 on AssertionError,
0 import, fixture or other errors.

## Mutations

M1. build_client_message: drop the /s/ link line.
    Red: BOT test_bot_message_has_one_link_in_the_decided_place (all 20),
    WEB test_web_message_has_the_returned_link_in_the_decided_place, PAR (all 15).

M2. build_client_message: put the link line after the closing question.
    Red: BOT test_bot_message_has_one_link_in_the_decided_place,
    WEB test_web_message_has_the_returned_link_in_the_decided_place.

M3. build_client_message: put the link line before the list.
    Red: same as M2.

M4. build_client_message: drop the comparison line for 2 to 4 listings.
    Red: BOT test_bot_message_has_one_link_in_the_decided_place[n=2,3,4],
    BOT test_bot_comparison_line_points_to_a_page_with_the_comparison_view,
    WEB test_web_message_has_the_returned_link_in_the_decided_place[n=2,4].

M5. build_client_message: also add the comparison line for 1 listing.
    Red: BOT test_bot_message_has_one_link_in_the_decided_place[n=1],
    BOT test_bot_single_listing_send_uses_the_common_flow_with_link,
    WEB test_web_message_has_the_returned_link_in_the_decided_place[n=1].

M6. share_links: another fragment (for example #compare instead of #so-sanh).
    Red: BOT test_bot_comparison_line_points_to_a_page_with_the_comparison_view,
    BOT test_bot_message_has_one_link_in_the_decided_place[n>=2].

M7. build_client_message: take the contact number from the listing
    (parsed primary_phone).
    Red: BOT test_bot_message_has_one_link_in_the_decided_place,
    WEB test_web_message_has_the_returned_link_in_the_decided_place.

M8. build_client_message: add a broker phone line (the old single-listing
    line "📱 Liên hệ: ...") to every message, or only to the one-listing one.
    Red: BOT test_bot_message_has_one_link_in_the_decided_place,
    BOT test_bot_single_listing_send_uses_the_common_flow_with_link,
    WEB test_web_message_has_the_returned_link_in_the_decided_place, PAR.

M9. Link labels: use the Vietnamese label for every language.
    Red: BOT test_bot_link_labels_are_in_the_message_language[en,ko,zh,ru].

M10. Link labels: change the Vietnamese label text, or drop the count from
     the comparison label.
     Red: BOT test_bot_link_labels_are_in_the_message_language[vi-*] (and
     [*-3] for the count).

M11. feat_sendclient.s2c_lang: compose without prepare_send (no page at
     compose), page creation put back in s2c_sent.
     Red: BOT test_bot_page_is_created_at_compose_with_the_chosen_set,
     BOT test_bot_message_has_one_link_in_the_decided_place,
     BOT test_bot_abandoned_compose_page_stays_in_the_share_list, PAR.

M12. feat_sendclient.s2c_sent: put back create_share_page (old
     feat_sendclient.py:568) after the page made at compose.
     Red: BOT test_bot_page_is_created_at_compose_with_the_chosen_set,
     BOT test_bot_double_sent_tap_makes_one_page.

M13. prepare_send: ignore existing_token (new page on every compose).
     Red: BOT test_bot_language_switch_reuses_the_token.

M14. prepare_send: reuse existing_token even when the listing set changed.
     Red: BOT test_bot_reselect_makes_a_new_page_for_the_new_set.

M15. prepare_send: reuse the newest live page of the same client and set
     across separate sends.
     Red: BOT test_bot_second_send_gets_a_new_page,
     WEB test_web_second_send_gets_a_new_page.

M16. prepare_send: do not store the language on the page (or store the first
     language of the session instead of the last).
     Red: BOT test_bot_language_switch_reuses_the_token,
     BOT test_bot_page_is_created_at_compose_with_the_chosen_set,
     WEB test_web_message_has_the_returned_link_in_the_decided_place, PAR.

M17. prepare_send: store an unknown language code as given (not vi).
     Red: BOT test_bot_unknown_language_falls_back_to_vi_with_link,
     WEB test_web_unknown_language_falls_back_to_vi.

M18. feat_sendclient (compose step): call record_sent_to_client at compose.
     Red: BOT test_bot_page_is_created_at_compose_with_the_chosen_set,
     BOT test_bot_single_listing_send_uses_the_common_flow_with_link.

M19. feat_clients.client_send_listing: put back the old direct message
     (record at tap, no common flow, no link, broker phone line).
     Red: BOT test_bot_single_listing_send_uses_the_common_flow_with_link.

M20. public_base_url: return WEBAPP_URL as it is (no https, localhost or
     127.0.0.1 check).
     Red: WEB test_bot_without_public_address_sends_without_link,
     WEB test_web_without_public_address_sends_without_link,
     WEB test_missing_public_address_broker_sees_one_reminder_line,
     WEB test_missing_public_address_tells_the_admin_once_per_vietnam_day.

M21. public_base_url: accept http:// addresses that are not local.
     Red: WEB test_bot_without_public_address_sends_without_link[http://share.example.test-None],
     WEB test_web_without_public_address_sends_without_link[http://share.example.test-None].

M22. public_base_url: accept a local address when WEBAPP_DEV=1.
     Red: WEB test_bot_without_public_address_sends_without_link[*-1],
     WEB test_web_without_public_address_sends_without_link[*-1].

M23. prepare_send: when public_base_url is None, refuse the send (no
     record_sent_to_client, no message).
     Red: WEB test_bot_without_public_address_sends_without_link,
     WEB test_web_without_public_address_sends_without_link.

M24. prepare_send: when public_base_url is None, still create the page.
     Red: WEB test_bot_without_public_address_sends_without_link,
     WEB test_web_without_public_address_sends_without_link.

M25. Remove the broker reminder line (bot), or return it only on one side.
     Red: WEB test_missing_public_address_broker_sees_one_reminder_line.

M26. The admin notice: removed.
     Red: WEB test_missing_public_address_tells_the_admin_once_per_vietnam_day.

M27. The admin notice: queued on every send without address (no per-day
     limit), or the day taken from the host clock or UTC instead of
     db.vntime.
     Red: WEB test_missing_public_address_tells_the_admin_once_per_vietnam_day.

M28. The admin notice: queued also for a normal https send.
     Red: WEB test_missing_public_address_tells_the_admin_once_per_vietnam_day.

M29. feat_match.process_outbox_notifications: no branch for the admin notice
     kind (row stays pending, admin gets nothing).
     Red: WEB test_missing_public_address_tells_the_admin_once_per_vietnam_day.

M30. webapp/api.create_share: compose with lang fixed to vi.
     Red: PAR for lang en, ko, zh, ru;
     WEB test_web_message_has_the_returned_link_in_the_decided_place (stored lang).

M31. webapp/api.create_share: pronoun fixed to anh (fixture broker is chị).
     Red: PAR for lang vi.

M32. webapp/api.create_share: keep the body title while the bot uses the
     shared default (or the reverse).
     Red: PAR (page titles differ).

M33. webapp/api.create_share: return 400 for an unknown lang code.
     Red: WEB test_web_unknown_language_falls_back_to_vi.

M34. webapp/api.create_share: compose no message when there is no client_id.
     Red: WEB test_web_share_without_client_composes_a_nameless_message.

M35. feat_sendclient.s2c_copy: send the HTML-escaped message.
     Red: BOT test_bot_html_name_does_not_break_the_link.

M36. feat_sendclient.s2c_copy: hand out the stored message without checking
     that its page is still live.
     Red: BOT test_bot_copy_after_page_died_recomposes_with_a_new_page[cancelled] and [expired].

M37. feat_sendclient.s2c_copy: on a dead page, recompose with a new page but
     say nothing to the broker (or two notice lines).
     Red: BOT test_bot_copy_after_page_died_recomposes_with_a_new_page.

M38. feat_sendclient.s2c_copy: on a dead page, warn only (no new page, no
     recomposed message).
     Red: BOT test_bot_copy_after_page_died_recomposes_with_a_new_page.

M39. prepare_send: skip send_refusal (compose and page for a listing deleted
     after it was ticked).
     Red: BOT test_bot_listing_deleted_before_compose_reopens_the_picker.

M40. Compose or "Đã gửi" refusal for a deleted listing: show the refusal
     text with only a menu button (no reopened picker).
     Red: BOT test_bot_listing_deleted_before_compose_reopens_the_picker,
     BOT test_bot_listing_deleted_before_sent_reopens_the_picker.

M41. Reopened picker still lists the deleted listing.
     Red: same as M40.

M42. Idempotency: drop idempotent=True from POST /api/share
     (webapp/server.py:325-328).
     Red: WEB test_web_retry_with_same_key_makes_one_page.
     (Not measurable at round 0: the test is red today on the missing message.)

M43. Ownership: require_owned_client removed from s2c_start and the owner
     check skipped in prepare_send.
     Red: BOT test_bot_other_broker_cannot_send_for_my_client.

M44. webapp/share.py: drop the broker contact bar from the /s/ page.
     Red: BOT test_bot_page_is_created_at_compose_with_the_chosen_set.

## Must not happen (any round)

N1. A client message with no /s/ link while the public address is a valid
    https address (bot multi, bot single, web with or without a client).
N2. Two different /s/ tokens in one message; a link after the closing
    question; a comparison line in a one-listing message.
N3. A page created at "Đã gửi" in addition to the page made at compose.
N4. A token reused across two separate sends, or a new token on a language
    switch inside one compose session.
N5. A localhost or 127.0.0.1 link, or an http:// link, shown to a broker or a
    client, also with WEBAPP_DEV=1.
N6. A send blocked because the public address is missing (still send, without
    a link); a page created for such a send.
N7. More than one admin notice per Vietnam day for a missing address; an
    admin notice for a normal send; a notice that stays pending.
N8. "Đã gửi" recorded before the broker taps "Đã gửi" on the bot.
N9. The bot and the mini app composing different text for the same broker,
    client, listings and language; different page titles, lifetimes or
    stored language; a reminder line on one side only.
N10. Any phone number in a client message (owner's or broker's); the broker
     contact missing from the /s/ page.
N11. A share page holding a deleted listing or a listing of another broker;
     a page or message made for a client of another broker.
N12. A dead (cancelled or expired) /s/ link handed out by Copy.
N13. A code change needed when the domain replaces the tunnel address (the
     base comes only from configuration).
N14. A rule, query or URL join added inside a Telegram handler or an HTTP
     handler instead of the shared domain function (R24, gate G8).
