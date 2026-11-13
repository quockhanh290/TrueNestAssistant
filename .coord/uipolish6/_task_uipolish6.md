# UIPOLISH6 round 1 - client message price, amenity suggestions, form hints (UI review 30/10 items 11, 14, 25, 30, 31, 33 + new price question mark). Base main dcc232c.

Measurements: .coord/uipolish6/measure.md (read it). Rules: D:\TrueNest\codex_rules.md. The acceptance test is read-only for you (R21):
.coord/uipolish6/tests/test_uipolish6.py, copied by the coordinator to tests/acceptance/uipolish6/.
Another session owns the renter flow and /s/ pages: do not touch renter, client-bot or share.py code. FWDFIX owns feat_intake.py, parser.py, db/paste_drafts.py: do not touch.

Files you may edit (nothing else): db/matching.py, db/send_rules.py, webapp/static/v2/forms.js, webapp/static/v2/pages-forms.js, tests listed in old-tests.md. An old test that fails only because its made-up listing has no price may get a price_vnd in its fixture, nothing else; list each one.
The renter session has an uncommitted edit of db/matching.py and forms.js in another tree: keep your change small so the merge stays clean.
Do NOT edit app2.css, utils.py, ui2.js (round 2 owns them). No new colour, no hex, tokens only.

## A. No price, nothing to send (owner 31/10: replaces the "price on request" plan; no such words anywhere)
Owner rule: a listing without a price is not a listing. Measured on main: saving is already blocked. write_core.submit_listing leaves it pending_info and is the only code that sets "submitted"; POST /api/listings and edits refuse an empty required field; 14 of 14 real listings have a price. The "?" in a client message only appears on a row no real path makes (the old test built one by hand). Hold the rule for old rows, in one place:
1. db/matching.py is_sendable: for a real row, also require a truthy parsed price_vnd (same place the photo rule sits). Status-only mappings keep their branch: photo_rules depends on it.
2. db/send_rules.py send_refusal: a listing without a price, in any status except deleted, returns kind "no_price", text_vi "Căn này chưa có giá, thêm giá rồi gửi nhé." This check runs before the no_photo and not_found answers. preview_send and POST /api/share pass that refusal through as they do for no_photo. Confirm the web shows text_vi.
Do not change _fmt_price_lang or utils.fmt_price. Do not add any "no price" words to client messages. Keep the draft: a pending_info row without a price stays, the bot and the "+ giá" chip are how it gets its price.

## B. Photo hint (item 11) - pages-forms.js about line 338
The hint "needs at least 1 photo" is grey (the same colour as .tn-hint) while the form has not been saved; it becomes red only after the save was pressed with no photo.
Use an existing class or token; no new colour.

## C. Amenity and highlight suggestions (item 30) - forms.js line 126
The suggestion row hides a suggestion when the field already holds its code, or holds the same words as its label (compare without case and without surrounding spaces).
Suggestions that are not chosen stay. Applies to every tag field that has suggestions (amenities, highlights). Adding a tag by hand still works. Removing a chosen tag shows its suggestion again.

## D. Placeholders and hints (items 14, 33, 25) - pages-forms.js
- /profile/edit: phone, zalo and facebook inputs get a short placeholder (for example a sample number, a sample link). The Zalo hint about "xoa" stays.
- Listing form: management_fee gets a placeholder in the same style as "Vi du 2". 
- /viewings/new (and the other forms in this file): a section title must not equal the label of the first field under it. Where they are equal, change the field label to the more specific words (for example "Chon khach" is not allowed to repeat "Khach"); keep field names and data-row hooks.

## E. Date shown in day/month/year (item 31) - forms.js or pages-forms.js
Under a filled date input show a line "dd/mm/yyyy" computed in JavaScript from the input value (no locale call that depends on the phone), updated when the date changes, empty when no date. The existing hint stays.
Owner chose this on 31/10.

## Hooks the test reads
.tn-photo-picker__reason, .tn-hint, [data-tag-add="amenities"] with data-tag-value, inputs named phone / zalo / facebook / management_fee, input[type=date] inside .tn-fr, .tn-sec, .tn-fr.

## Out of scope
Everything in round 2 (measure.md): pages-more.js, pages-listings.js, pages-lists.js, pages-tools.js, ui2.js, app2.css. /s/ pages. Renter screens. Price rules and the money format of the mini app.

## Old tests that will change or must stay
See .coord/uipolish6/old-tests.md.

## Acceptance
.coord/uipolish6/tests/test_uipolish6.py. All red must pass, guards stay green. Run R26 on the files in old-tests.md before submit.
