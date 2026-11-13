# REDESIGN R2b-1 spec (Claude Opus, 05-06/11/2026, base main 77b9089 with R1 + R2a merged; revised after G12)

Scope: outline items 2 (landlord_phone), 3 (phone_is_own) and 6b (bot = web for the clients matching one listing) of `.coord/redesign/r2-outline.md`. Items 5a/5b/5c and the bot list of open clients are R2b-2 (`spec-r2b2.md`): do not build them here.

## 0. Running the acceptance
Acceptance: `tests/acceptance/redesign/test_redesign_r2b1.py` (16 test items) with the helpers `render_v2.js` and `render_form_v2.js` in the same folder. Codex must not edit them (R21).
**This lane (Codex round 1) always runs with `R2B_ROUND=1`.** That skips `test_redesign_r2b2.py` and the R1 test that follows the R2b-2 chip rule. Once R2b-2 is merged the flag means nothing.

    PowerShell: $env:R2B_ROUND='1'; python -m pytest tests/acceptance/redesign -q --no-header -p no:cacheprovider
    bash:       R2B_ROUND=1 python -m pytest tests/acceptance/redesign -q --no-header -p no:cacheprovider

Measured on 77b9089 (R2B_ROUND=1): r2b1 has 13 red, all AssertionError for the missing feature, and 3 green on purpose. The 3 guards must stay green:
- `test_intake_parser_and_ai_never_fill_landlord_phone`;
- `test_forward_to_save_and_ai_supplement_never_store_landlord_phone`;
- `test_landlord_phone_absent_from_every_client_text_surface`.

The updated R1 test `test_detail_has_no_landlord_row_or_market_line_without_fields` is also red (section 4). A scratch reference implementation outside the repo makes all of them green. With landlord_phone editable but not dropped in listing_supplements, the reference turns the supplement guard red (mutation checked).

Also run before submitting (R26), with R2B_ROUND=1: all of `tests/acceptance/redesign/` and every test that names:
- `db/listing_rules.py`, `db/listing_supplements.py`, `db/validate.py`, `schema.py`;
- `webapp/api.py` listing_detail / update_listing;
- `feat_listings.py` edit menu, `feat_clients.py` lclients, `bot.py` callback routing;
- `share.py`, `post_template.py`, `utils.py`;
- `pages-listings.js`, `pages-forms.js`.

## 0b. Layers (R24) and file rules
- Logic lives in domain functions (`db/listing_rules.py`, `db/validate.py`, `db/listing_supplements.py`). `webapp/api.py` and the bot call them and shape the output; the front only reads fields.
- Do NOT touch `db/__init__.py`; import by module path. A re-export you cannot avoid becomes a manual merge snippet (R18).
- `db/` never imports webapp modules.
- `webapp/api.py` calls `listing_rules.phone_is_own(...)` through the module object at call time (spy test).
- R25: keep the main lines you do not need to change. No hex colours outside tokens.css, no fetch/window.Telegram in UI files.

## 1. landlord_phone (owner decision 05/11)
Rule: the number in a forwarded or pasted post is always the poster's number and goes only to `primary_phone` ("Số trong tin"). `landlord_phone` ("Chủ nhà") is never filled automatically; only the broker types it, in the edit form (web) or the edit menu (bot).

1.1 **Data.**
- Add `landlord_phone` to `schema.ALLOWED_PARSED_FIELDS` and to `listing_rules.EDITABLE_LISTING_FIELDS`.
- Validation uses the primary_phone rule (`normalize.normalize_phone`): "0938 777 666" is stored as "0938777666", and "123" is a FieldError.
- It is optional, and an empty value clears it.
- It is never a missing/required field (`listing_quality_missing`, `missing_required_fields`). Setting or clearing it does not change `listing_quality`.

1.2 **Web.**
- `PUT /api/listing/<id> {"landlord_phone": ...}` goes through `edit_listing_field`.
- `GET /api/listing/<id>` returns `landlord_phone` next to `phone` (= primary_phone, unchanged).

1.3 **Never filled automatically:**
- intake: forward plus photo plus Lưu, even when the AI reader returns a landlord_phone;
- the rule parser;
- the AI listing reader;
- the web paste reader;
- **`db/listing_supplements.py` `understand_reply`**: its AI branch whitelists `EDITABLE_LISTING_FIELDS`, so once landlord_phone is editable it must be excluded explicitly, the same way primary_phone is.

1.4 **Bot edit menu, callback names fixed.**
- The edit menu (`edit:<lid>:<page>`, still at most 6 buttons) replaces the "📱 Liên hệ" button with `editphone:<lid>:<page>:<filt>`.
- That opens a sub-menu (at most 6 buttons) with "Số trong tin" `editfield:<lid>:primary_phone:<page>:<filt>` and "Chủ nhà" `editfield:<lid>:landlord_phone:<page>:<filt>`.
- `bot.py` routes `editphone:` before `edit:`.
- The typed value is stored by `edit_listing_field`, so it is the same stored value as on the web.
- The test only taps buttons seen on screen (edit menu, editphone, the landlord editfield), never a save, status or delete button.

1.5 **Front detail** (`.tn-detail-contact`). Row order: "Chủ nhà" first, "Số trong tin" second.
- landlord_phone set: the Chủ nhà row has the solid `button.tn-call[data-call=<landlord>]`; the Số trong tin call is the quiet `tn-call tn-call--q`.
- landlord_phone empty: the row shows "Chủ nhà · Chưa có", with no call button and `data-edit-field="landlord_phone"` (one tap opens the edit form). The post number keeps its own call button, so there is exactly 1 `.tn-call` on the screen.

1.6 **Front form** (`pages-forms.js` listing edit):
- add an optional `tel` field `landlord_phone` (label "Chủ nhà"), filled from the detail;
- the primary_phone label no longer says "chủ nhà".

1.7 **R13: landlord_phone never appears, in any form (checked by digit run), in:**
- the `/s/` page in every language;
- the web send preview and the web send message;
- the bot message to the client;
- `post_template.build_post` in vi/en/ru/zh/ko with `show_phone` on;
- the text cards in `utils.py` (`listing_line`, `_confirm_summary`);
- the renter offer card (`renter_offers._public_home`) and the debrief card (`renter_debrief._listing`);
- the reply log (`db/reply_log`: text and fields are masked).

## 2. phone_is_own (outline item 3)
- Domain, pure: `db/listing_rules.py` `phone_is_own(broker_id, parsed) -> bool`.
  - True only when the normalised `parsed["primary_phone"]` equals the normalised broker phone (`db.brokers.get_broker_phone`).
  - Empty on either side gives False.
  - A broker phone saved as "+84 905 123 456" still matches "0905123456".
- API detail adds:
  - `phone_is_own` (bool);
  - `phone_own_label_vi`: a server label using `db.brokers.broker_pronoun`, null when not own.
- Front: `span.tn-own` containing exactly that label, inside the "Số trong tin" row, only when `phone_is_own` is true.

## 3. 6b bot = web, clients matching one listing
- `GET /api/listing/<id>/clients` (cap 20) and the bot `lclients:<lid>` screen list the same client ids in the same order, for Free and Premium. Neither refuses Free ("cần gói" never appears).
- The bot uses the same cap (today it is 8): one shared constant or domain call. With 22 matching clients, both show 20.
- Bot pages:
  - at most 4 client buttons `client:send:<cid>:<lid>`;
  - the next page is "➡️ Xem thêm" `lclients:<lid>:<page+1>` (existing names);
  - at most 6 buttons per message.
- Measured on 77b9089 with 20 clients: a middle page has 4 clients + ⬅️ + ➡️ + "⬅️ Menu" = 7 buttons, over 6. Default: 3 clients per page (the reference copy uses 3 and passes). 4 per page is only allowed if the nav fits in 2 buttons.

## 4. R1 test updated for R2b (round 0, by Claude)
`test_redesign_r1.py::test_detail_has_no_landlord_row_or_market_line_without_fields` now asserts the new rule in 1.5: an empty Chủ nhà row ("Chưa có", `data-edit-field="landlord_phone"`), exactly one call button (the post number), and no market line without data. It is red on 77b9089 and turns green with this lane.

## Chờ chủ dự án duyệt (defaults used until decided)
1. Own-number label text: "Số của anh/chị/bạn".
2. Bot landlord edit through the `editphone:` sub-menu, because the menu is at the 6-button limit.
3. The empty landlord row is always visible ("Chưa có", one tap to edit).
4. 6b bot: 3 clients per page (today 4) so a middle page stays at 6 buttons or fewer.
