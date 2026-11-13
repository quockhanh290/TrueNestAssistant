# DUPWEB - the web add-listing form must ask about a suspected duplicate

Base: main e4f6515. Owner decision 31/10/2026: when the web add-listing form meets a suspected duplicate, it shows the suspected listing and a button "Vẫn tạo mới", like the add-client form (which already has this), and it matches the bot. Root cause measured 31/10 (rootcause-2026-10-31.md, error 5): webapp/api.py create_listing drops the possible_duplicate result of write_core.submit_listing, answers 201 with status draft, and pages-forms.js shows "Căn đã được đăng" for a draft. A draft stays in the broker's list.

## Files you may change (only these two)
- webapp/api.py
- webapp/static/v2/pages-forms.js

Do not touch: db/listings.py (duplicate criteria), write_core.py, server.py, forms.js, ui2.js, any CSS, any test. Acceptance tests live in tests/acceptance/dupweb/test_dupweb.py (copy of .coord/dupweb/tests/test_dupweb.py). Do not edit, rename, skip or xfail them. If a file outside the two seems needed, stop and say which and why.

## Layers (rule R24)
- Domain: the verdict stays in write_core.submit_listing and db.find_potential_duplicates. Do not copy the criteria into api.py or JS.
- Web handler (api.py): only maps the existing result kind possible_duplicate to HTTP 409 and removes the draft. No new rule.
- Front-end (pages-forms.js): only shows the 409 and resends. No rule about what a duplicate is.

## Required behaviour
1. POST /api/listings with no duplicate_action (ask) and write_core answering kind possible_duplicate:
   - answer HTTP 409 with body: error = duplicate_listing, error_vi = one Vietnamese sentence for the banner, candidates = list of objects, each with id (the existing listing id) and name (the listing's display name, the same text the bot prints, from listing_rules.listing_display_name), plus price_vnd, district and status if cheap.
   - The call must leave no extra row: the draft that submit_listing created in this call must not stay visible (set it to status deleted, or avoid creating it; your choice). The existing listing is untouched.
   - A 409 must not be stored by the idempotency layer (same as the add-client 409), so the retry below with the same Idempotency-Key runs for real.
   - Same for an exact duplicate by content hash (same body sent twice).
2. The same body plus duplicate_action new, same Idempotency-Key, creates exactly one listing with status submitted (HTTP 201, same body shape as today). Sending it again with the same key returns the same listing id and creates no second row.
3. Bot = web: for the same data the web answers 409 exactly when the bot (submit_listing with ask) answers possible_duplicate, and candidates[0].id is the listing the bot names.
4. Non-duplicate create is unchanged (201, submitted). duplicate_action new on a duplicate is unchanged (201, submitted).
5. Form (pages-forms.js, route /listings/new only): copy the add-client pattern in the same file (onConflict, send with extra, data-dup-new).
   - On 409 with error duplicate_listing: show a warning banner titled like "Có thể trùng căn" with the error_vi text, then the candidate rows (each opens that listing, /listings/<id>; show name, and price if present), then one soft button with the plus icon and the text "Vẫn tạo mới" carrying the attribute data-dup-new. If candidates is empty or missing, still show the sentence and the button.
   - Never show the done card "Đã lưu căn" or "Căn đã được đăng" for a 409.
   - The button resends the same body plus duplicate_action new with the same Idempotency-Key. While that request is in flight a second tap sends nothing.
   - Network error on the resend: the usual error text, the banner and button stay. 401: the usual expired screen. Form values stay in all cases.
   - Also correct the done card: it must say "Căn đã được đăng" only when the response status is submitted. For any other status that is not pending_info, say the listing is saved but not live (keep the existing wording style, owner approves the text below).
   - Use only tokens and classes already used by the add-client banner. No hex colours, no fetch( outside api.js, no window.Telegram. Haptics through PF.haptic as in the client form.

## Out of scope this round (owner questions open, tests only record today's behaviour)
- Editing a listing (PUT /api/listing/<id>) and the status step to submitted (PUT /api/listing/<id>/status) both call submit_listing with duplicate_action new, so they publish a matching listing without asking. Measured 31/10: both return 200 and the listing becomes submitted. Do not change them. The guard tests test_guard_edit_path_* and test_guard_status_submit_path_* must stay green.
- The duplicate criteria are not changed here. Note for the owner: db/listings.py find_potential_duplicates flags any live listing of the same broker with the same bedrooms, price within 10 percent, and the same district OR the same building name. Same district alone is enough, so two different buildings in one district at similar price are asked. Test case broad_same_district_other_building records that the bot and the web agree on this.

## Text to approve (Vietnamese, shown to the broker)
- Banner title: Có thể trùng căn
- error_vi: Căn này có vẻ giống một căn đã đăng. Anh/chị xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác. Use the broker pronoun helper the add-client sentence uses if one exists in api.py; otherwise a fixed neutral wording.
- Hint above the rows: Bấm vào một căn để mở căn đó.
- Button: Vẫn tạo mới
- Done card when not live: Căn đã được lưu nhưng chưa đăng.

## How to prove it
- Run tests/acceptance/dupweb, all green (the guards were already green).
- Run before submitting every test file that mentions api.create_listing or POST /api/listings (list in old-tests.md) and the add-client form tests, and report which changed.
- Real Telegram not tested; Chromium 390 x 844 only. Say so in the commit message.
