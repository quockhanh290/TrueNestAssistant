# MENUFIX spec (round 0, Opus, 10/11/2026, main ca4141a, branch menufix)

Source: owner decisions 10/11 (4 items), review .coord/botmenu/review-2026-11-10.md (main worktree),
screenshots .coord/audit5/shots6/ (welcome-loading, deal-detail). Acceptance tests: tests/acceptance/menufix/.
Code lands AFTER GEOLITE merges (GEOLITE touches pages-hub.js /welcome redirect, db/core.py, bot.py).
Do not touch: webapp/share.py, /s/ routes, pages-me|offers|schedule|debrief|contacts|kept.js, renter_*.

## 1. Command menu (owner item 1)
1.1 New constant feat_menu.MENU_COMMANDS: ordered list of (command, Vietnamese description), exactly
    menu, clients, viewings, premium, thongbao, help. Suggested descriptions (review A5): "Mở menu chính",
    "Khách của tôi", "Lịch xem nhà", "Gói và nâng cấp", "Cài đặt thông báo", "Hướng dẫn". Descriptions are
    not pinned by tests (only 1-256 chars, all different).
1.2 feat_menu.post_init builds BotCommand list from MENU_COMMANDS only. /start is not in the menu.
1.3 No handler is removed: all 23 CommandHandlers of bot.py:2012-2038 stay. /start and /menu keep giving the
    same main menu keyboard (bot.py:228-231, 350-351). Admin/test (approve, testtier, pilotmode, metrics,
    deallog, baocao) and flow commands (skip, huy) stay out of the menu.
1.4 Chat menu button (feat_menu.py:99-101) unchanged.

## 2. /help command line (owner item 2)
2.1 The "Lệnh: ..." line of HELP_TEXT (bot.py:178) is built from feat_menu.MENU_COMMANDS at render time
    ("Lệnh: /menu · /clients · ..."), not typed. Changing the constant changes the line (test patches it).
    Render in cmd_help and show_help (both use HELP_TEXT.format). HELP_TOPICS fallback (bot.py:391) may keep
    HELP_TEXT; if so it must use the same builder.
    Layer (R24): a pure function, e.g. feat_menu.help_command_line(); bot.py only calls it.

## 3. Foreign-language highlights in the "Gửi khách" message (owner item 3)
Path today: db/send_message.py build_client_message -> fill_template -> _listing_brief (:216-264) ->
highlight_i18n.translate_highlight (:47-57). Bot (feat_sendclient s2c_lang -> send_rules.prepare_send) and
web (/api/send/preview -> send_rules.preview_send, /api/share -> prepare_send) share it.
3.1 Order for each highlight h of a non-vi message (max 3, as now):
    a. catalog: HIGHLIGHT_I18N lookup ignoring case ("view biển" == "View biển"; use casefold on both
       sides, keep the "Cách biển {n} phút đi bộ" pattern case-insensitive too) -> table text;
    b. else the stored AI translation of h for the message language, if usable (3.2);
    c. else fold_place_name(h) (old behaviour).
3.2 Usable stored row = same rule /s/ uses (translate.py listing_for_public_render :536-544):
    db.translations.get_content_translation(listing_id, lang) exists, not content_stale, and provider not in
    ("mymemory", "lingva"). Only the row of the message language; never borrow another language.
3.3 Mapping source -> translation: the row's highlights list is positional against
    translations.public_source_content(listing)["highlights"] (cleaned list). Use it only when both lists have
    the same length; map by the cleaned source text (clean_public_text of h). Length differs -> 3.1c.
3.4 Read only: no AI or provider call, no schedule_listing_translation, no table creation while building the
    message. A missing table/row or any read error = no translation (R14 safe default). Prefer a read-only
    reader (pattern of get_translation_readonly) in db/translations.py.
3.5 vi message unchanged byte for byte (send_message.py:239-241).
3.6 Layer (R24): the lookup lives in a domain function (db/ or highlight_i18n.py), called from
    _listing_brief with the listing id; bot and web keep calling the same build_client_message.
3.7 Note: _listing_brief receives listing dicts with "id" from gate.usable_listing; dicts with no id (old
    tests call it with id 1 and no DB row) must still work (3.1c).

## 4. Mini app UI (owner item 4)
4.1 /v2/deals/<id> (pages-lists.js:498-560): the commission input shows the amount with forms.js
    moneyFormat (TrueNestForms.moneyFormat; 2000000 -> "2.000.000", the style of every type:'money' field,
    forms.js:252). Reuse the helper, no new formatter (R15). Should also re-format on change like forms.js
    (moneyCommit) - not tested.
4.2 bodyForChanges compares the parsed amount (TrueNestForms.moneyParse(v).value, as pages-forms.js:80
    money()) with deal.commission_vnd, and sends the parsed whole number, so an untouched "2.000.000" is not a
    change and "2.500.000" / "2500000" / "2,5tr" all store 2500000.
4.3 /welcome loading (pages-hub.js:90-97, both the inline skeleton at :91 and UI.load skeleton at :96): a
    skeleton shaped like the real welcome card: inside UI.skWrap, a "tn-card tn-empty" box with skeleton bars
    for heading, two text lines and a button (>= 4 tn-skb). No avatar list rows. Build it from UI sb/skWrap
    helpers (a small UI.skEmpty()/skWelcome() in ui2.js is fine). Must not assume what a registered broker
    sees after loading (GEOLITE redirects to the hub).
4.4 Four states (CLAUDE.md B13) unchanged: loading (new skeleton), error, 401, unregistered card.

## Files expected to change
feat_menu.py (MENU_COMMANDS, post_init, help line builder), bot.py (HELP_TEXT line), highlight_i18n.py
and/or db/translations.py (read-only lookup), db/send_message.py (_listing_brief passes listing id),
webapp/static/v2/pages-lists.js (/deals/:id), webapp/static/v2/pages-hub.js (/welcome skeleton),
webapp/static/v2/ui2.js (optional skeleton helper). Existing test to update (brief names it, R2):
tests/test_bot_menu.py::test_post_init_sets_short_commands_and_menu_button_despite_an_error (pins the old
4-command list start/menu/thongbao/help; owner item 1 replaces it with the 6).

## Acceptance tests (tests/acceptance/menufix/, no xfail markers, same style as geolite)
mf_harness.py + mf_page.js (copy of groupd/gd_page.js: loading snapshot, form fields readable by name).
Measured on main ca4141a: 32 tests, 17 red (AssertionError), 15 green (must-stay guards).
- test_mf1_menu.py 8: red 5 (six commands, from constant, out-of-menu set, help line, help follows
  constant); green 3 (menu button, handlers kept, /start = /menu).
- test_mf3_highlights.py 14: red 7 (en stored, ko/zh/ru stored, case-insensitive, no AI call, bot=web);
  green 7 (catalog beats AI, en no row, no borrowing, vi unchanged, stale, free provider, count mismatch).
- test_mf4_ui.py 10: red 5 (3 display amounts, skeleton shape, no avatar rows); green 5 (untouched not a
  change, 3 save inputs, unregistered card).

## Mutations (each must turn the named test red)
M1.1 keep "start" in post_init list -> test_mf1_menu_is_exactly_the_six_commands_in_order
M1.3 post_init with its own typed list -> test_mf1_menu_is_sent_from_the_shared_constant
M1.4 drop CommandHandler("start") or ("skip") -> test_mf1_every_menu_command_has_a_handler_and_no_handler_is_removed
M1.5 menu = every registered command -> test_mf1_admin_flow_and_start_commands_stay_out_of_the_menu
M2.1 HELP_TEXT typed list -> test_mf2_help_line_follows_the_constant_not_a_typed_copy
M3.1 translate_highlight ignores stored row -> test_mf3_en_custom_highlights_use_the_stored_translation
M3.2 use whole AI list (catalog too) -> test_mf3_catalog_item_keeps_the_table_even_with_a_stored_row
M3.3 always read the en row -> test_mf3_other_languages_use_their_own_stored_row,
     test_mf3_language_without_its_own_row_does_not_borrow_another
M3.4 ignore content_stale -> test_mf3_stale_row_is_not_used
M3.5 drop provider check -> test_mf3_free_provider_row_is_not_used
M3.6 zip lists of different length -> test_mf3_row_with_a_different_count_is_not_used
M3.7 exact-case lookup -> test_mf3_catalog_lookup_ignores_case
M3.8 call translate_listing/schedule when no row -> test_mf3_no_ai_call_while_building_the_message
M3.9 lookup only on one side -> test_mf3_bot_and_web_print_the_same_highlight_line
M4.1 raw String(commission_vnd) in the input -> test_mf4a_commission_field_shows_thousands_separators
M4.2 formatted display + raw string compare -> test_mf4a_untouched_formatted_amount_is_not_a_change
M4.3 send formatted text parsed as decimal -> test_mf4a_saving_a_new_amount_stores_the_whole_number
M4.5 keep UI.skRows(3,'av') -> test_mf4b_welcome_skeleton_is_shaped_like_the_welcome_card,
     test_mf4b_welcome_skeleton_has_no_avatar_rows

## Must not happen
A handler removed; /start missing from bot.main; AI call or table write during message build; vi message
changes; any change to /s/ rendering (webapp/share.py, translate.listing_for_public_render); a new money
formatter; the deal save rewriting an unchanged amount.

## Open questions for the owner
Q1 /welcome: the real screen is ONE card (heading, text, button). Spec reads "phủ bố cục thật" as a skeleton
   with the same card shape (Option A, tested). Option B: hub-shaped skeleton (Hôm nay + nav rows), since
   GEOLITE sends registered brokers to the hub - needs a test change.
Q2 Rows from free providers (mymemory/lingva) are ignored, same as /s/. OK?
Q3 AI list length differs from source -> fold all custom items (no partial use). OK?

## Khanh 10/11 — answers
- Q1 = B: the /welcome loading skeleton takes the hub's loading shape (same ordered row classes as the hub skeleton, 'Hôm nay' section); test_mf4b_welcome_skeleton_is_shaped_like_the_hub replaces the card-shaped test (coordinator edit, red on main for the right reason).
- Q2: free-service translations (mymemory/lingva) are not used, same as /s/.
- Q3: AI translation with a different item count is not used; typed amenities fall back to accent folding.

