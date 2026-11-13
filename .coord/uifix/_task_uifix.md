# UIFIX - five mini app fixes found on a real phone (final spec for Codex, round 1)

ACCEPTANCE: .coord/uifix/test_uifix.py (copy to tests/acceptance/uifix/ before round 1). Rule R21: do not edit it.
Read first: D:\TrueNest\codex_rules.md (R1-R26), repo CLAUDE.md (section A.3 bottom button, colors only through tokens.css, no hex, Telegram calls only in platform.js, four UI states), D:\TrueNest\gate_rules.md.
Owner decisions 30/10/2026 (sections 1-3 below), coordinator details marked (C). Base: main 63fea7d. Never open the real broker_bot.db. Pure front-end change: no server or domain change.

## 0. Measured causes (verify in code before editing)
1. pages-listings.js:247 appends the button .tn-select-ring at the end of the card article without positioning. app2.css:661 makes it a 44x44 bordered circle on the surface color with a check-mark character, so it falls to the last row of the card.
2. pages-listings.js:306 and :320 call render() on every pick. render() assigns listEl.innerHTML (line 250), so every card and photo is rebuilt. No network call, only DOM rebuild, but the page looks reloaded and the photo flickers.
3. app2.css .actionbar has justify-content flex-end and the buttons are flex 0 1 auto, so the bar is a small button on the right. It is pinned at bottom 0 and floats above the keyboard. forms.js:477-488 scrolls the field away from the bar on focusin.
4. platform.js:187-191 lockSwipe turns vertical swipes off only while a bottom sheet (ui2.js:316/318) or the photo viewer (pages-listings.js:493/501) is open, then turns them on again.
5. The only way out of select mode is the Telegram BackButton (pages-listings.js onBack near line 358). Nothing visible on the screen.

## 1. Selection ring (card select mode, board /listings)
- The ring button stays a 44x44 touch area (button with data-pick, aria-pressed, aria-disabled as today) and is positioned absolutely at the top-right corner of the card photo (.tn-ph), inside the photo box. Put it inside the photo wrapper or position it against it; the test measures geometry, not DOM place.
- It contains a child span with class tn-select-ring__dot, about 28px, which is the only visible part.
- Unticked: empty ring on a semi-transparent background (alpha strictly between 0 and 1), through tokens (color-mix on a token is fine). Ticked: solid color of the token --c-primary with an icon from the existing icon set (ICON.check, an svg) inside the dot. No check-mark character in the markup.
- No hex color in any tn-select-ring rule.
- A listing that cannot be sent: aria-disabled true, ring computed opacity below 1 (dim), tap does nothing (no select, no detail).
- (C) Tap anywhere on a card in select mode selects or unselects it: the title link, the photo, the action buttons (call, share, book, status) and empty areas. It never opens the detail and never runs the card action (no sheet, no call). Tap on an unsendable card does nothing at all (no select, no navigation). Outside select mode nothing changes.
- Implementation hint (C): one delegated click handler on listEl that, when selectMode is true, finds the closest .tn-lc, prevents default and stops propagation (the router also listens for data-go clicks, so stop it in the capture phase or before the router sees it), and toggles that card.

## 2. Pick must not rebuild the list
- Selecting or unselecting a card updates only: that card (ring aria-pressed, dot content), the count text in the count line (element data-select-count keeps its place), and the bottom button Tiep (n) through App.refreshChrome(). It does not assign listEl.innerHTML and does not call render().
- Observable rule: after a pick, every DOM node inside the other cards, and the .tn-list element, is the same node as before; window scroll position unchanged.
- A refused pick (cap reached) also changes nothing in the DOM except the toast. Cap value comes from the server as today (sendMax), not hard-coded.
- Entering and leaving select mode, Xem them (loadMore) and reload may still rebuild. Selection must survive Xem them.
- The card share button (data-act share) in select mode takes the same path as a tap on the card.
- Keep one function that toggles a pick (cap check, haptic, toast) for both the ring tap and the card tap (R24: no duplicate rule).

## 3. Bottom action bar (all screens that have one, built in router.js paintFallback and app2.css)
- Full width: one button fills the bar width minus the side margins (--gutter); two buttons share the width equally (flex 1 1 0). Still pinned to the bottom when no text field has focus (bottom 0, safe-area padding as today).
- While a text-entry control has focus the whole bar is hidden. Text-entry = textarea, and input of type text, search, tel, email, url, number, password or no type. select, checkbox, radio, button, submit, range, file, color do not hide it. Decision at the router layer (router.js), one delegated focusin/focusout pair on the document, for every screen with a bar, not only forms.
- Hidden bar: the bar stays in the DOM (its buttons still work, Luu still saves the typed data) but is not painted (for example hidden attribute or a class with display none) and the view does not reserve space: view padding-bottom drops by the bar height (no blank gap). When the field loses focus the bar and the padding come back.
- Moving focus from one text field to another must not paint the bar in between (no setTimeout longer than a frame, no show-then-hide). Decide from document.activeElement after the event, not from a counter. The test samples every animation frame.
- Focus, then navigate to another screen: the new screen's bar is visible (state is derived from the focused element when chrome is painted, not stored per screen as a stale flag). Back to the old screen: its bar shows if its field is no longer focused.
- Remove the focusin block in forms.js (about lines 477-488). It is dead code once the bar hides. Do not leave a replacement.
- (C) Do not change Telegram MainButton / SecondaryButton usage, do not add a new bar, do not add a floating button.
- Saving with the keyboard closed: type in a field, blur, tap Luu, the typed value is saved (test saves the broker display name on /profile/edit).

## 4. Pull-down must not minimize the app (all screens)
- platform.js init(): after inTelegram() and since('7.7'), call disableVerticalSwipes exactly once at start. Older Telegram or outside Telegram: no call, no error.
- Never call enableVerticalSwipes anywhere: remove the false branch of lockSwipe (make lockSwipe a no-op or remove it and its callers ui2.js:316/318 and pages-listings.js:493/501). Opening or closing a sheet or the photo viewer makes no swipe call.
- CSS: overscroll-behavior-y none on html (and body) so the stretch effect is gone.
- Only platform.js touches window.Telegram. Note for the comment in code: Telegram documentation says the user can still minimize by dragging the title bar; that is Telegram behaviour and is not handled.

## 5. Visible Huy to leave select mode
- The count line (.tn-select-head, text Da chon N/cap) gets a text button Huy on the right, attribute data-select-cancel. It is a content button: not in the bottom bar, not a drawn Back button.
- Tap on Huy leaves select mode and clears the selection, with the same function the BackButton onBack uses (one shared function). The Tiep button disappears. Back on the board afterwards looks exactly like before entering (the Chon de gui button is back, no rings). Entering select mode again shows Da chon 0.
- In select mode the Chon de gui button is not shown (hidden or removed). BackButton behaviour stays as it is.

## 6. Files that may change
webapp/static/v2/pages-listings.js (select mode only: ring markup, delegated click, pick handler, count line, Huy), webapp/static/v2/app2.css (.tn-select-ring rules, .actionbar rules, html overscroll, hidden-bar and padding rules), webapp/static/v2/router.js (paintFallback, focus handling), webapp/static/v2/forms.js (delete the focusin block only), webapp/static/v2/platform.js (init swipe call, lockSwipe), webapp/static/v2/ui2.js (only the two lockSwipe lines).
Nothing else. Tests under tests/ that pin old behaviour: see section 8.

## 7. Must not happen
- No change to the Telegram native buttons, no new bottom bar, no floating button, no tab bar.
- No setTimeout longer than one frame (use none if possible) for hiding or showing the bar.
- No change to UI.listingCard (ui2.js) or any card builder outside select mode; the ring is added the same way as today or inside the photo wrapper only when selectMode.
- No hex color anywhere outside tokens.css; no new font; no call to window.Telegram outside platform.js; no fetch in UI code.
- No change to server, db, bot, or sending rules; cap stays server-sourced.
- The bar must not be hidden by a select, checkbox or radio focus.

## 8. Old tests that pin old behaviour (report as G2, do not edit silently)
- tests/test_miniapp_gallery.py lines 68-69 assert_red_when_removed PF.lockSwipe(true) and PF.lockSwipe(false): conflicts with section 4 if lockSwipe is removed. Keep PF.lockSwipe(true) as a harmless no-op call, or report.
- tests/test_web_photo_upload.py::test_keyboard_viewport_keeps_focused_price_above_luu (line 194): checks the field stays above the bar; with the bar hidden on focus the intent changes. Run it, report the result, do not edit.
- tests/test_bottom_bar.py and tests/acceptance/multi/test_multi_ui.py use .actionbar__btn--main; run them (R26) and report.
- Existing test_multi_ui tests that tap data-pick or Chon de gui must stay green.

## 9. Gate (done by the reviewer, not by tests)
Screenshots at 390px with the keyboard open (text field focused: no bar, no blank gap) and closed (full-width bar pinned); select mode with ring in the photo corner and Huy visible; pull-down on a real iPhone or Android Telegram (no minimize at the top of the page); then CLAUDE.md gate items for a UI screen.

## 10. Acceptance map (rule R19)
Ring geometry and tokens: test_ring_small_dot_in_photo_corner, test_ring_states_use_tokens, test_ring_rules_have_no_hex, test_unsendable_ring_dim_and_inert. Card tap: test_tap_anywhere_on_card_toggles_without_opening. No rebuild: test_pick_updates_only_that_card, test_pick_at_cap_refused_without_rebuild (guard, green on main), test_card_share_button_in_select_mode_keeps_dom, test_more_while_selecting_keeps_selection (guard, green on main). Huy: test_cancel_button_exits_like_back. Swipe: test_swipes_disabled_once_at_start[7.7|8.0], test_swipes_untouched_below_77_or_outside_telegram (guards), test_sheet_open_close_never_reenables_swipes, test_root_scroller_has_no_overscroll, test_no_enable_vertical_swipes_in_source. Bar: test_bar_pinned_full_width_one_button, test_bar_two_buttons_share_width, test_bar_hides_while_text_field_focused, test_bar_does_not_flash_between_two_fields, test_bar_stays_for_select_checkbox_radio, test_bar_hides_for_textarea_number_email_search, test_focus_then_navigate_new_screen_bar_not_hidden, test_save_works_after_keyboard_closed, test_legacy_focusin_scroll_removed_from_forms.
