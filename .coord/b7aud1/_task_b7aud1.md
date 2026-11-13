# B7 AUD1 spec (gate round 0, 29/10/2026, main 52859c8)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) and D:\TrueNest\gate_rules.md before coding.
Owner decisions 29/10 (popup, memory project-b7-aud1-decisions-29-10): fix all 8 bot/mini app differences found by the AUD1
audit. Rule behind it: feedback-bot-web-parity (one shared function, bot and web only call it).
Acceptance tests: tests/acceptance/b7aud1/test_b7aud1.py (written by the gate, rule R21: do not edit, skip or xfail).
Layers (R24): every new function below is DOMAIN (plain functions in db/ or schema.py, no telegram, no HTTP code, no DOM).
Handlers (feat_*.py, utils.py UI helpers, webapp/api*.py) only call them. ui2.js is front-end display only.
Start after B6 is committed (both touch webapp/api.py). Do not touch changed_by anywhere.
update_listing (webapp/api.py about 535-660) already goes through edit_listing_field: it needs NO change.

## 0. Test status on main 52859c8 (measured 29/10)

38 tests: 27 red (each by AssertionError on the wrong value), 11 green (controls that must stay green, listed in section 9).

## 1. What changes, item by item

### 1. "Still missing" hint of completeness
Today: bot feat_listings.py:405 _detail_content calls utils.completeness_score (old 9-row weights, utils.py:150-175);
web listing_detail (webapp/api.py:219) calls master_schema.quality_score(p, photos) with p WITHOUT the listing status,
so a rented listing loses the "unavailable" date row.
Fix: add listing_rules.listing_quality_missing(listing) in db/listing_rules.py, next to listing_quality (line 390). It returns
the list of missing labels, in schema order, from schema.quality_score(parsed + status, listing_photo_count(listing))[1], i.e.
exactly the rows that listing_quality counts. Both _detail_content and listing_detail call it; the web key stays quality_missing.
The bot keeps its text layout (header line, one bullet line per label, three leading spaces and a bullet).
utils.completeness_score and COMPLETENESS_FIELDS lose their last caller here: delete them only if no other caller or test
needs them (grep first; tests/acceptance/matchfix_b2/test_mf2_missing_info.py mentions completeness_score: read it, keep what it needs).
The percent line already comes from listing_quality on both sides (green control).
Do NOT change webapp card chips (_card_missing): they are a different, shorter surface.

### 2. Pets: every reader and filter uses pet_policy
Decision: pet_policy (allowed, small_only, not_allowed, ask) is the truth; pet_friendly is legacy compatibility only.
- Add listing_rules.listing_pet_policy(parsed) -> one of the 4 codes or None: pet_policy if valid, else derived from legacy
  pet_friendly (True -> allowed, False -> not_allowed) through listing_codes.pet_policy. Use it in utils.listing_line (utils.py:708):
  a paw bit for allowed or small_only ("Pet OK" style) and for not_allowed ("No pet" style), nothing for ask or None. Texts may be kept as is.
- Filter key stays named pet_friendly (callers keep working), meaning: True = policy allowed or small_only, False = policy not_allowed;
  ask and unknown match neither. Legacy rows with only pet_friendly are read through listing_pet_policy. Apply in db/listings.py
  search_listings (line 788) AND count_search (line 857) (same SQL rule, one shared helper inside db/listings.py or listing_rules),
  and in webapp/api.py get_listings (line 341, currently p.get pet_friendly after normalize_parsed which only derives policy FROM the flag).
- Bot edit path: remove the legacy yes/no editor for pet_friendly in feat_listings.py (the field branches at about 996, 1020, 1044,
  1143, 1234). A stale button editfield:<id>:pet_friendly:... must not show editval:<id>:pet_friendly buttons nor set
  user_data editing to pet_friendly; showing the pet_policy editor instead is fine (the test accepts that), or a plain refusal.
  The pet_policy editor (feat_listings.py:880, 1175) stays untouched.
- Keep: db/listing_rules.py:490-495 still writes pet_friendly beside pet_policy for old readers; db/matching.py:212 may stay (it already reads both).
- listing_rules.EDITABLE_LISTING_FIELDS: remove "pet_friendly" only if no web/bot test needs it (grep; R26).

### 3. Studio filter
Decision: studio = property_type studio OR bedrooms 0, one shared rule for bot and web.
- Add listing_rules.is_studio(parsed) -> bool for Python-side use, and make db.search_listings / db.count_search accept
  filters["studio"] = True that expands in SQL to (property_type = 'studio' OR CAST(bedrooms AS REAL) = 0).
  The pair (Python rule, SQL rule) lives side by side in db/listings.py or db/listing_rules.py with one comment saying they must agree.
- utils._filters_to_search with br = "0" returns the studio filter (and no longer bedrooms 0.0); webapp/api.py get_listings with
  bedrooms == "studio" returns the same filter (no longer property_type studio only). Other bedroom values unchanged (1PN, 2PN, 3PN, 4PN+ do not pick up studios).
- A property_type filter that the user chose explicitly (property_type param) stays as is.
- feat_listings._describe filter text and callbacks for br 0 stay.

### 4. Price text: one function
- New db/money.py function format_vnd(vnd) -> str (db/money.py already exists and imports only re): None, 0, negative, non-number,
  NaN -> empty string; >= 1 000 000 -> value in millions rounded to ONE decimal, comma as decimal mark, trailing ",0" dropped, then "tr"
  (12 500 000 -> "12,5tr"; 7 000 000 -> "7tr"; 12 345 678 -> "12,3tr"; 1 000 000 -> "1tr"); below 1 000 000 -> thousands rounded to an integer + "k"
  (500 000 -> "500k"; 750 000 -> "750k").
- utils.fmt_price(v) = format_vnd(v) or "?" (keeps every existing bot call site's visible "?" for a missing amount, so no bot text changes except the number format).
- webapp/api.py _fmt_price(v) = format_vnd(v) (empty string when missing; was the dash). Callers: api.py:122 (summary key price),
  api.py:944 (title builder, already skips empty values: also remove "—" from its skip tuple only if nothing else needs it),
  api.py:1051 (share), webapp/api_posts.py:39. Check the JS that shows summary.price for an empty string (no dash expected; if a screen printed the dash, show nothing or the existing "Chưa có giá" text there).
- db/send_message.py _fmt_price_lang(v, "vi") = format_vnd(v) + "/tháng" (kept suffix); empty keeps its current "?" fallback. Other languages (en, ko, zh, ru) keep their own units and are NOT part of this change.
- webapp/static/v2/ui2.js: fmtPrice and fmtMoney give the same text as format_vnd for amounts above zero: "12,5tr", "7tr", "500k" (no space before tr).
  fmtPrice of missing/0 stays "". fmtMoney of 0 or NaN may stay a zero amount ("0tr") because it renders totals. Update the callers that strip " tr"
  (pages-lists.js:73, :463; pages-more.js:77) so they still show what they show today (a number without the unit where they chose so).
- Do not add a fifth price formatter anywhere.

### 5. Share without a price
webapp/api.py:1051: price = _fmt_price(...) or "Liên hệ để biết giá" now works because item 4 makes the empty case an empty string.
The test only needs: description is not empty, not a dash, not a question mark, has no "tr", and is repeated in the caption.
Keep the fallback wording as it is in the code.

### 6. Client need summary: one text source
- Move the summary content to db/client_rules.py as client_req_summary(c) -> str. Content = current bot content of
  feat_clients._client_req_summary: bedroom choices label, area label, budget (min and max: "a-b", max only: "<b", min only: ">a", numbers through format_vnd), property_type, joined by one space.
  It returns "" when nothing is known.
- Bot: _client_req_summary(c) = client_rules.client_req_summary(c) or "chưa rõ nhu cầu" (feat_clients.py:145; keep the function name, other tests import it).
- Web: webapp/api_clients_deals.py _client_summary req_summary = client_rules.client_req_summary(c) or requirements_raw or "—" (the web keeps its own empty fallback).
- Result: same text on both sides for any client with data, including budget_min only and property_type (both were dropped by the web).
The mini app already prints req_summary in the client page; no front-end change is needed for this item.

### 7. Blank client name and phone
- Add two constants in db/client_rules.py (names free): CLIENT_NAME_EMPTY_TEXT = the bot's current "(chưa có tên)" and CLIENT_PHONE_EMPTY_TEXT = "chưa có SĐT".
- Bot (feat_clients.py:167-168) uses the constants. Web _client_summary: name = c.name or CLIENT_NAME_EMPTY_TEXT (was the dash), and a NEW key phone_text = c.phone or CLIENT_PHONE_EMPTY_TEXT.
  The raw phone key stays raw ("" when blank) because the call button depends on it. Also add phone_text to get_client_api detail if it builds the summary on its own.
- JS: where a list row prints the phone for a blank phone, use phone_text if present. If no screen prints a blank phone today, no JS change.

### 8. Move-in date
- api_clients_deals.py client detail (around line 194) adds a NEW key move_in_text = client_rules.move_in_text(move_in_date) when a date exists (dd/mm/YYYY), and "" when move_in_date is empty
  (client_rules.move_in_text itself keeps returning its "(chưa rõ)" text for the bot; the API must not pass that placeholder through).
  move_in_date keeps the raw ISO value for forms.
- webapp/static/v2/pages-lists.js:115 (Dọn vào tile) shows c.move_in_text when it is not empty, else the old clean(c.move_in_date). The rendered page must contain 05/11/2026 and not 2026-11-05 for a client moving in on 5 Nov 2026.
- Other screens that print move_in_date (pages-more.js, forms prefill) are not part of this item; forms keep ISO.

## 2. Files you may change (nothing else)
db/money.py, db/listing_rules.py, db/listings.py, db/client_rules.py, db/send_message.py,
utils.py, feat_listings.py, feat_clients.py,
webapp/api.py, webapp/api_clients_deals.py, webapp/api_posts.py,
webapp/static/v2/ui2.js, webapp/static/v2/pages-lists.js, webapp/static/v2/pages-more.js (only the " tr" strip at line 77),
webapp/static/v2/pages-listings.js, forms.js, pages-tools.js, pages-hub.js ONLY if a test shows their output must follow the new price text (otherwise leave).
New test files are NOT allowed. Do not touch tests/acceptance/**. Do not touch changed_by. Do not touch the other 3 langs of price text.
Frozen shared components (R25): forms.js, api2.js and feat_clients.py pickers give every existing caller byte-for-byte the same output as main.

## 3. Owner decisions and the test that encodes each (R10)
- Fix all 8 differences: one test group per item below.
- Missing hint from the one score rule: test_missing_hint_bot_equals_schema, test_missing_hint_web_equals_schema, test_missing_hint_with_most_rows_filled.
- Pets read pet_policy everywhere, bot edit path removed: test_listing_line_reads_pet_policy, test_pet_filter_yes_*, test_pet_filter_no_*, test_bot_has_no_edit_path_for_the_legacy_pet_flag.
- Studio = type studio OR bedrooms 0: test_studio_is_studio_type_or_zero_bedrooms_on_both_paths, test_studio_count_matches_the_list.
- Price 12,5tr / 7tr / 500k, empty is empty: test_python_price_text_is_one_format, test_python_empty_price_is_an_empty_string_for_the_web,
  test_listing_summary_price_matches_the_bot_line, test_mini_app_price_text_matches_python.
- Share fallback: test_share_without_a_price_uses_the_fallback_not_a_dash.
- Client need summary one source: test_client_need_summary_is_the_same_text_on_bot_and_web (3 cases: budget_min only, min+max+type, max only).
- Blank name and phone: test_blank_client_name_and_phone_read_alike.
- Move-in text: test_client_detail_api_gives_a_formatted_move_in_date, test_client_detail_api_move_in_text_is_empty_without_a_date, test_client_page_shows_the_formatted_move_in_date.
Older decisions that still apply: bot = mini app parity (feedback-bot-web-parity); pet_policy 4 values (norm decisions 19/10);
anh/chị and pronouns untouched; cap of 6 buttons per bot message untouched.

## 4. Must not happen
- No second price function; no new "—" or "?" placeholder returned by a shared function.
- No change to the numeric value of any price, only its text.
- The bot picker, list order, tap counts and callback data of every existing screen stay as on main.
- pet_friendly is not removed from stored data and not removed from old rows' readers (legacy rows keep their paw and their filter match).
- No SQL change that makes a 1PN/2PN/3PN filter return a studio.
- Do not edit update_listing or any changed_by value.
- No domain function imports telegram or webapp HTTP code (R24 / G8).

## 5. R26 near-test list (run them in ONE pytest call and paste the counts)
Test files that name symbols in the changed code (measured by grep on main 52859c8):
- fmt_price: tests/acceptance/b2ask/test_b2ask.py, tests/acceptance/groupc/test_gc_e1_price_confirm.py, tests/test_xbroker_one_source.py
- completeness_score: tests/acceptance/matchfix_b2/test_mf2_missing_info.py
- pet_friendly / pet_policy: tests/test_backend_hardening.py, test_bot_callback_limits.py, test_listing_card_fields.py, test_listing_detail_layout.py,
  test_listing_edit_all_form_fields.py, test_listing_edit_fields.py, test_listing_labels_everywhere.py, test_listing_quality.py, test_match_parity.py,
  test_migrate_listing_codes.py, test_pet_legacy_missing.py, test_reqspecs_r17.py, test_share_page_full_info.py, test_xbroker_one_source.py,
  tests/acceptance/pet_q7/*, reqspecs_clean/test_rc_pet_parity.py, reqspecs_clean2/*, matchfix_b2/test_mf2_pet_note.py, test_mf2_gate_r1.py, test_mf2_gate_r3.py, pronoun/test_pron_gate_r3.py
- req_summary / _client_line / _client_summary: tests/acceptance/clientbr_web/test_cbw_gate_r1.py, test_cbw_gate_r2.py, test_cbw_page_api.py,
  reader_en2/test_en2_two_areas.py, wardform/test_wardform_form.py, wardform/test_wardform_summary.py, tests/test_client_flow_fixes.py
- move_in_text / move_in_date: tests/acceptance/clientgender/test_cg_bot_edit.py, groupe/test_ge_c1_paste_summary.py, pronoun/test_pron_gate_1b.py,
  reader_en2/test_en2_*.py, tests/test_write_groundwork.py
- quality_missing: tests/test_listing_card_fields.py; prepare_share: tests/test_w2_share.py
- ui2.js / fmtMoney / fmtPrice (price text change, " tr" -> "tr"): tests/test_listing_card_fields.py, test_listing_detail_layout.py, test_detailfix.py,
  test_miniapp_*.py, tests/acceptance/multi/*, uistates/*, pronoun_web/*, wardform/test_wardform_form.py, matchfix_b2/test_mf2_gate_r3.py, groupc/test_gc_e1_price_confirm.py
Also repeat the grep yourself for each changed file name and each renamed or deleted symbol. Red there that is green on main is your regression (R26).
If an existing test asserts the old text ("12.5tr", "12,5 tr", "—" for a missing price, "?"), do not edit it: report the file:line as a CONFLICT with the owner decision and stop that item.

## 6. Layer list to paste in the report (R24)
New or changed functions and layer: format_vnd (domain), listing_quality_missing (domain), listing_pet_policy (domain), is_studio + SQL studio filter (domain),
client_req_summary + two empty-text constants (domain), fmt_price / _fmt_price / _fmt_price_lang (thin wrappers, UI), _detail_content / listing_detail (UI: call only),
_filters_to_search / get_listings (UI: call only), _client_line / _client_summary (UI: call only), ui2.js fmtPrice/fmtMoney (front-end display).

## 7. Mutation list (gate round 0, R5): each mutation breaks a PRODUCT function and must turn the named tests red
M1 listing_quality_missing returns [] -> test_missing_hint_bot_equals_schema, test_missing_hint_web_equals_schema, test_missing_hint_with_most_rows_filled.
M2 listing_quality_missing drops the status (calls quality_score with parsed only) -> test_missing_hint_*[rented].
M3 listing_pet_policy ignores pet_policy (reads pet_friendly only) -> test_listing_line_reads_pet_policy, test_pet_filter_yes_*, test_pet_filter_no_*.
M4 pet filter True also matches ask -> test_pet_filter_yes_*.
M5 is_studio / studio SQL drops the bedrooms 0 branch -> test_studio_is_studio_type_or_zero_bedrooms_on_both_paths, test_studio_count_matches_the_list.
M6 studio SQL drops the property_type branch -> same two tests.
M7 format_vnd uses a dot as decimal mark -> test_python_price_text_is_one_format[12500000-12,5tr], test_listing_summary_price_matches_the_bot_line.
M8 format_vnd returns "0,5tr" for 500000 -> test_python_price_text_is_one_format[500000-500k].
M9 format_vnd returns "—" for None -> test_python_empty_price_is_an_empty_string_for_the_web, test_share_without_a_price_uses_the_fallback_not_a_dash.
M10 ui2.js fmtMoney keeps the space before tr -> test_mini_app_price_text_matches_python.
M11 client_req_summary drops budget_min -> test_client_need_summary_is_the_same_text_on_bot_and_web[need0], [need1].
M12 client_req_summary drops property_type -> [need1].
M13 web phone_text missing / name dash -> test_blank_client_name_and_phone_read_alike.
M14 API move_in_text returns ISO -> test_client_detail_api_gives_a_formatted_move_in_date, test_client_page_shows_the_formatted_move_in_date.
M15 API move_in_text returns the "(chưa rõ)" placeholder for an empty date -> test_client_detail_api_move_in_text_is_empty_without_a_date.
Codex runs the mutations in-process (R5) against the files above and pastes red/green per mutation.

## 8. Spec choices the owner did not state (listed so the gate can flag them, not chosen silently)
a) One decimal for millions (12 345 678 -> "12,3tr"): chosen because web and the mini app already round to one decimal; the bot's :g gave up to 6 digits.
b) Below 1 million: rounded thousands + "k" (decided: "500k"); an amount like 999 999 would print "1000k" - not tested, acceptable.
c) The bot's "?" for a missing price stays through the thin wrapper utils.fmt_price (owner said callers add their own fallback; the wrapper is that fallback and keeps all bot text unchanged).
d) fmtMoney(0) stays "0tr" (commission totals), only fmtPrice returns "" for missing.
e) Client phone: raw phone stays raw, display text is the new key phone_text.
f) Only the vi text of _fmt_price_lang changes; en, ko, zh, ru units are language-specific and untouched.

§8 đã duyệt bởi điều phối 29/10: a) 1 chữ số thập phân (12,3tr); d) fmtMoney(0)='0tr' cho tổng; f) chỉ đổi phần số tiếng Việt ở _fmt_price_lang; c) bot giữ '?' khi không giá; ngày dọn vào khoá 05/11/2026 ở mục 8 (kiểm định dạng một ngày cố định, không phụ thuộc đồng hồ).

## 9. Green controls on main (must stay green)
test_missing_hint_web_equals_schema[submitted], test_missing_hint_score_line_still_matches_web_score, test_listing_line_legacy_pet_friendly_still_reads,
test_listing_line_unknown_pet_policy_has_no_paw, test_bot_pet_policy_edit_is_still_offered, test_numbered_bedroom_filters_are_unchanged,
test_python_price_text_is_one_format[7000000-7tr] and [1000000-1tr] (already right), test_mini_app_missing_price_stays_empty,
test_client_without_needs_keeps_a_fallback_on_both_sides, test_filled_client_name_and_phone_are_untouched.

## 10. How to run
python -m pytest tests/acceptance/b7aud1/test_b7aud1.py -q   (from the repo, each file alone with BOT_DB_PATH set to a new temp file, R3).
The tests import the GROUPB harness from tests/acceptance/groupb (read-only) and node for the two JS tests.
