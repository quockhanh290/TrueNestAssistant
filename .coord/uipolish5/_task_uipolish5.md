# UIPOLISH5 - matches screen and dashboard/profile numbers (UI review 30/10, items 8, 9). Base main 9ed0e4d.

Measurements: .coord/uireview/measure-8-9.md (read it). Owner decisions of 30/10 are final, quoted below.
Rules: D:\TrueNest\codex_rules.md. Acceptance test is read-only for you (R21):
.coord/uipolish5/tests/test_uipolish5.py, copied by the coordinator to tests/acceptance/uipolish5/.
Another session owns the client flow: do not touch renter or client-bot code.

Files you may edit: utils.py, feat_notify.py, db/listing_rules.py, db/send_rules.py, db/send_message.py, webapp/api.py,
webapp/static/v2/pages-more.js, pages-hub.js, pages-lists.js, app2.css (and ui2.js only if the legend needs it),
tests listed at the end. No new colour, no hex, tokens only. Nothing else.

## A. One "listed" set (item 9)
Owner: "Dang dang: one set for Dashboard and Profile, without draft and pending_info. The set also computes the reputation score."
- utils.PROFILE_ACTIVE_STATUSES becomes ("submitted", "uncertain", "active"), same members as dashboard "Con trong".
  Update its comment and the broker_profile_score docstring. Score, profile counts and bot profile text all follow.
- GET /api/today adds `listed_count` = number of the broker's listings in that one tuple, computed from status_counts
  and PROFILE_ACTIVE_STATUSES. The dashboard reads it for "Con trong" instead of adding statuses in JavaScript.
  Profile "Can dang dang" and dashboard "Con trong" must always be the same number.
- Measured score change, before the change: the one real broker, 14 submitted, stays 45. Built cases: 10 good + 3 drafts 87 to 94;
  drafts only 76 to no score.
- No score side effect: feat_notify shows "Diem uy tin: X -> Y" in two messages (notify_false_refresh, penalize_false_amenity).
  When a score is None print the em dash, never the word None.

## B. Dashboard donut adds up (item 9)
Owner: add group "Chua dang" so the groups add up to the centre number.
Every non-deleted status lands in exactly one group, shown only when above 0:
Con trong (listed_count), Dang chot (negotiating + deposited), Da thue (rented),
Chua dang (draft + pending_info), Het han (expired, also counted in the centre today with no group; not an owner word, coordinator's choice).
Legend numbers always add up to the centre. Chua dang and Het han use the existing `rest` arc key with the existing token. If `.tn-s-rest` has no
dot colour, add one with an existing token.

## C. Reputation block (item 9)
Owner: show weights. pages-lists.js bar3 labels are exactly "Tin đầy đủ (60%)" and "Độ mới của tin (40%)".
Under the bars, only when p.false_refresh_reports > 0, one line exactly "Trừ N điểm do báo sai trạng thái" with N = reports x 10, same penalty the bot prints.
Confirm get_profile_api returns false_refresh_reports; add it if missing, default 0. The score formula does not change.

## D. Matches screen /clients/:id/matches (item 8), file pages-more.js render (about lines 205-243)
1. Client name: the identity card prints the client's name as text (h1 inside .tn-id__t, as the profile card does), fallback "Khách".
2. One number: stat tile "căn khớp" and the count line use the same value, matchedItems.length, on the send-inventory path.
   Count line text exactly "N căn hợp với khách". Never "căn phù hợp" on this path.
3. Group heading "Hợp với khách" only when at least one listing matches. Group heading "Tất cả căn còn trống (M)" with M = unmatched count,
   only when M > 0.
4. Owner: "Chọn tất cả" selects only matching listings. Tapped again it clears only those; a hand-picked unmatched listing stays selected.
   With no match there is no "Chọn tất cả" and no count line, only the existing empty state, then the inventory group.
5. Old fallback path (API.clientMatches, no empty_state key): keep its behaviour, word "căn phù hợp" replaced by "căn hợp với khách".

## E. Card title (item 8)
Owner: split for web. The bot's label stays exactly as today: picker_labels output and every bot caller unchanged, item["title"] unchanged.
- Add in db/listing_rules.py one helper returning, per listing row, `title_plain` (listing_display_name) and `title_hint`.
  title_hint is "đăng dd/mm" (same format as picker_labels) only when another row in the same list has same display name, same price and same area; else "".
- Send items carry both fields. Check webapp/api.py lines about 276, 361, 443: any response consumed by pickCard carries them too.
- pickCard prints title_plain, falling back to titleOf(l). The price is not repeated in the title. title_hint, when set, is a small line under the title using the existing .tn-pk__d class.
- CSS .tn-pk__t: wraps, no nowrap, no ellipsis, no line clamp (a clamp adds an ellipsis). A long real name takes at most 2 lines at 390 px.
- The aria-label on the select ring uses the same plain title.
- Other screens using titleOf keep working when the fields are absent.

## F. Review step before sending, /send/review (found on a real iPhone by the owner 30/10; UI review never reached this screen)
Measured: pages-more.js paint (about lines 123-135) writes bare button, textarea and span elements with no classes, so the browser defaults show:
a small black textarea, raw pills, counter stuck to the box, and a duplicate preview block.
Measured with build_client_message on the box text, these reach the client:
 a) 1 listing: "📊 So sánh 1 căn: " with nothing after it.
 b) no public address: "🔗 Xem ảnh và chi tiết: " and the compare label, both bare.
 c) broker removes the link line from a Vietnamese message: "🔗 Photos and details: <url>" in English.
Cause of a): preview_send always passes "{compare_link}", and the page always posts the box as text=.
Owner decision (popup 30/10): hide links from the box. Box holds only the words, links are added on send; remove the duplicate preview.

Server (db/send_rules.py, db/send_message.py; bot and web share them):
- preview_send returns text with no link line, no compare line, no {link}/{compare_link}, no double blank gap where they were, in all 3 templates and 5 languages.
- build_client_message with text=: when the box has no placeholder, insert the link line just before the last non-empty line (after it if the text is one line),
  labels from the language of the send and the template (same table fill_template uses, never hard-coded English). Add the compare line only with 2 or more listings.
  No public address: add nothing. Never a label with no URL after it, in any path; a placeholder typed by hand keeps working in place, and a line left as a bare label is dropped.
  Decide "already has the link" by the share URL, not by the word http: a broker's own link must not stop the share link being added.
- The final message respects the 1000 cap: preview returns `text_limit` (max_chars minus the room the links need); box maxlength and the counter use it.
Page (pages-more.js, app2.css, tokens only):
- Remove data-preview and .tn-review-preview. One box, wrapped in the existing form field .tn-fr look with label "Nội dung", full width, grows with its text with no inner scroll, min height about 160 px.
- Under the box, right aligned, the counter in .tn-hint. Under that, one .tn-hint line "Link xem ảnh và chi tiết sẽ tự gắn vào tin khi gửi." When d.reminder is set, show the reminder through UI.note instead of that line.
- Template and language buttons use .tn-chip, current one marked by aria-pressed="true" with the same look as .tn-chip[aria-selected="true"]. Templates show which is current too.
- Language chips show native names, same five and order as share_text.NATIVE (Tiếng Việt, English, 한국어, 中文, Русский), not codes; the row wraps so nothing is cut at 390 px. data-lang keeps the code.
- "Bỏ" is tn-btn tn-btn--soft tn-btn--sm. data-result uses .tn-hint. Blocks 12 px apart, none overlapping.
- Keep hooks data-template, data-lang, data-message, data-counter, data-remove, data-result.
Bot: its send flow keeps working; bare-label and language rules apply to it through the shared function. Do not change bot screens.

## G. Missing mark on the list card (owner on a real iPhone 30/10, REPLACES the "N thiếu" mark on the photo from UIPOLISH3)
Owner: nothing about missing data sits on the photo. A missing item shows in the row where that item belongs, same text size as that row, dashed chip like before UIPOLISH3.
Approved render: built by .coord/uipolish5/mock_missing/build.py (patch list and CSS there are the reference), images mock-dark.png, mock-light.png, with short words chosen by the owner.
- ui2.js listingCard: remove the mark from the photo and remove the .tn-lc__missing-mark class. photo_badge stays.
- Each field in cardMissing(l) draws one chip at its own place, exact text:
  price_vnd "+ giá" in place of the price (in the price row), bedrooms "+ PN", bathrooms "+ WC", area_m2 "+ m²" in the .tn-specs row at that item's position,
  amenities "+ tiện ích" in the amenities row (the row appears only for it), available_from "+ ngày trống" in the footer availability slot.
  These short card words are set only for the card chips; the labels in _card_missing keep working elsewhere.
  photos: when no photo_badge shows and the field is missing, chip "+ ảnh" in the footer availability slot after any date, keeping data-photo-link.
- Chip: class .tn-lc__gap, CSS from the mock (dashed 1.5px --st-soon mix, light scheme --c-text-3, pill, height 22 px, font inherits the row, tokens only).
  The tap area is at least 32 px high through a pseudo element, without making the row taller.
- Tap: same as today: data-edit-field + data-edit-path opens the edit form at that field; data-photo-link opens the bot. Each chip opens ITS OWN field, not the first missing one. aria-label "Bổ sung <label>".
- No button inside a link: .tn-lc__link must not wrap chips. Use a stretched link: the title link covers the info area through ::after, chips sit above it (position relative, z-index). Tapping elsewhere on the card still opens the detail. Keep class .tn-lc__link.
- At 390 px no row goes past the card padding, with all of bedrooms, bathrooms, area missing or one present.
- Tests: tests/acceptance/uipolish3/test_uipolish3.py part 5 (test_card_missing_*) pinned the old owner decision; the owner reversed it. Remove the checks of the mark on the photo; part G tests take over.

## Spec gaps closed by the coordinator
- C: N is always reports x 10, even when the score is clamped at 0.
- D.3: with no match the group heading "Tất cả căn còn trống (M)" still shows when M > 0.

## Hooks the acceptance test reads
Stable: `.tn-id__t h1`, `.tn-id__stats`, `data-all`, `data-pick`, `data-cards`, `.tn-pk__t`, `.tn-pk__d`, `.tn-legend`, `.tn-lg`, `.tn-dn`, stat tile labels.

## Out of scope
Matching rules, picker order, score formula, bot text, Dashboard layout other than the legend, /s/ pages.
The bot profile still says "gui tin dau tien" for a drafts-only broker; leave it.

## Old tests that will change (fill in by the test author, verified by Grep)
SEE .coord/uipolish5/old-tests.md.
tests/acceptance/uistates/test_uistates_after_ab.py lines 55, 62: strict xfail marks must be removed, these two now pass.

## Acceptance
.coord/uipolish5/tests/test_uipolish5.py. All red cases must pass, guards stay green. Run R26 on the files listed in old-tests.md before submit.
