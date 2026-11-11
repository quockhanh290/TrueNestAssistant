# GEOLITE spec (round 0, 10/11/2026)

Base: main 33184bf, branch geolite, worktree D:\TrueNest\TrueNestGEOLITE.
Acceptance tests: tests/acceptance/geolite/ (ACCEPTANCE, rule R21: the coder never edits, skips or xfails them).
Read first: D:\TrueNest\codex_rules.md (R1-R26), CLAUDE.md of the repo (UI rules), this file.

Owner decisions this lane encodes (Khanh, 10/11/2026, via the coordinator):
- D1 The AI listing reader must not read the street "Hóa Sơn N" as the commune Hòa Sơn (Hòa Vang).
- D2 District quick buttons whenever the bot or the mini app asks again for the district, for EVERY listing whose
  district is empty: a street the existing tables know gives the districts of that street, otherwise the 7 districts.
  One shared function for bot and web. The street-segment work (commit 43f78da, branch geoseg,
  data/street_segments.json, street_segment_area, street rules inside locations.py) is NOT merged (Khanh 10/11).
- D3 The bot name of the notify_trial switch equals the web name "Lượt thử và hạn gói".
- D4 /welcome: a registered broker goes to the hub; an unregistered one still sees the welcome card.
- D5 The velocity_flag migration must not raise "duplicate column name" when it runs again.
Older decisions that still apply: memory "Bot = mini app" (one shared function, bot=web test), R24 (logic in db/ or a
domain module, UI only renders), CLAUDE.md A3 (Back from a replaced page must not return to it), HOASON2 rules in
locations.py:698-790 (a numbered street named like an old unit is not that unit).

Measured on main 33184bf: 34 tests, 25 red (all AssertionError), 9 green (must-stay partners).
Per item: 1 = 9 red / 3 green, 2 = 9 red / 3 green, 3 = 3 red / 1 green, 4 = 2 red / 1 green, 5 = 2 red / 1 green.
Run: python -m pytest tests/acceptance/geolite -q -p no:cacheprovider (about 30 s; needs node for 3 page tests).

## Files expected to change (and only these)
- listing_ai.py (item 1)
- db/listing_rules.py (item 2: district_options, district_code, district_from_code)
- feat_intake.py (item 2: district buttons in the missing-field question, answer mapping, packing)
- feat_listings.py (item 2, only if the button value must be mapped in edit_value_cb; see 2.5)
- webapp/api.py (item 2: listing_detail adds district_options)
- webapp/api_clients_deals.py (item 2: parse_text_api adds district_options)
- webapp/static/v2/pages-forms.js (item 2: chips on the edit form and the new-listing form)
- db/core.py (item 3 label, item 5 migration)
- webapp/static/v2/pages-more.js (item 3: drop the notify_trial override)
- webapp/static/v2/pages-hub.js (item 4)
Must NOT change: locations.py, data/*.json, cities.py, webapp/share.py, any /s/ route, pages-me|offers|schedule|debrief|
contacts|kept.js, renter_* files, tests outside tests/acceptance/geolite except to add new unit tests.

## 1. Hóa Sơn N is not Hòa Vang (listing_ai.py)
Mechanism (measured): when the AI answers district null or "", read_listing (listing_ai.py:519-531) drops the parser
district (Hải Châu from the street table) and the fill step (listing_ai.py:521-531) calls _legacy_unit_district
(listing_ai.py:269-302). That function matches the folded street "hoa son 5" by prefix against the old unit "hoa son"
(Hòa Vang), and its text scan matches "hoa son" inside "Hóa Sơn 5" as well. Result: Hóa Sơn 1, 2, 4, 5 stored as Hòa Vang;
the rule parser alone stores Hải Châu.
Rule: a written old-unit name immediately followed by a street number ("Hóa Sơn 5") is a street, not the unit, in both
the street-value match and the text scan of _legacy_unit_district. Reuse the HOASON2 helpers already on main
(locations.street_table_area / the numbered-street test in locations._street_shadows_unit) by calling them; do not copy
or change locations.py and do not use street_segments. A unit written as a unit ("xã Hòa Sơn", "thôn X, Hòa Sơn",
no number after it) is still read. Acceptable results for the street: district empty (then item 2 asks with buttons)
or the street-table district (Hải Châu). Never Hòa Vang, never a ward of Hòa Vang.
Do not take from 43f78da: _street_segment_hit, _street_is_ambiguous, street_district_for_ward, the AI-district skip
based on segments.
Tests: test_gl1_hoason.py (red: numbered street x {None, ""} for 1, 2, 4, 5; AI-on agrees with AI-off; green partners:
written commune, unnumbered commune, written district wins).
Mutations (each must turn the named test red):
- M1.1 restore the prefix match "folded_value.startswith(name + ' ')" for numbered streets -> test_gl1_numbered_*.
- M1.2 keep the value check but drop the number guard in the text scan -> test_gl1_numbered_* (value path empty case).
- M1.3 drop every "hoa son" unit match -> test_gl1_written_commune_hoa_son_stays_hoa_vang, test_gl1_commune_named_without_number_still_read.

## 2. District quick buttons, one list for bot and web
2.1 Shared function (domain, db/listing_rules.py, imports nothing from telegram or webapp):
  district_options(fields) -> list of district names (display form from locations.OLD_DISTRICTS).
  - fields has a district (plain value or {"value": ...}) -> [].
  - street = fields["street"] (plain or {"value": ...}). Lookup keys: locations._strip_road_prefix(locations._norm(street)),
    plus the same key without a leading house number (as listing_ai._street_candidates does).
  - Known districts of the street = union of: data/street_district_counts.json row (district -> count, count >= 1),
    data/street_district_conflicts.json row district_counts (folded names, map to OLD_DISTRICTS by locations._norm),
    and the catalogue street_districts entry (locations._load()["street_districts"], weight 0 if not counted).
    Read these through the existing loaders (locations._street_evidence, locations._load); no new data file.
    Keep only names in locations.OLD_DISTRICTS.
  - Order: count descending, ties in OLD_DISTRICTS order.
  - No known district (unknown street, no street, or every row filtered out) -> list(locations.OLD_DISTRICTS) (7).
  district_code(name) -> callback-safe ASCII code (e.g. "ngu_hanh_son"); district_from_code(value) -> district name or None.
  The 43f78da versions of district_code / district_from_code may be reused; its district_options body may NOT
  (it calls locations.street_district_options, a segment function).
2.2 Bot (feat_intake.py): the district question of _ask_missing gets one button per district_options item, label = name,
  callback editval:<lid>:district:<district_code>:0:s:a:i (same grammar as the other intake buttons,
  feat_intake.py:3805-3822). The list comes only from district_options(parsed of the listing).
2.3 Packing: district buttons must not change the question plan of feat_intake.py:3836-3858. A district question
  is planned exactly as on main (it had 0 buttons); its buttons are not counted in the 6-button budget, or the
  district question goes in its own message without causing a hand-off. The hand-off "Căn còn thiếu ... Mở form bổ
  sung" happens for exactly the same field sets as on main.
2.4 Answer: feat_intake._handle_answer district branch accepts district_from_code(value) first, then the existing
  listing_parser.parse_district(text) (typed answers unchanged).
2.5 edit_value_cb (feat_listings.py:1435): the stale/foreign checks stay as on main. The 43f78da exception
  "a district tap on a draft skips _intake_button_refusal" is NOT taken: the question is asked on pending_info
  listings (feat_intake.py:2629-2635), where no refusal applies; an expired draft session keeps main's refusal.
  Another broker's tap and a second tap must not change the district (R11).
2.6 Web (handlers only call the shared function): webapp/api.py listing_detail adds "district_options":
  listing_rules.district_options(parsed); webapp/api_clients_deals.py parse_text_api adds "district_options" for the
  listing kind when the list is not empty (fields without a district).
2.7 Mini app (pages-forms.js): on /listings/:id/edit and on the new-listing paste form, when the district is empty and
  district_options is not empty, show chips under the district row: class tn-chip, attribute
  data-district-pick="<name>", text = name, hint text in Vietnamese (no claim that the street spans several districts
  when the list is the 7 districts). A tap sets the district field (formApi.set) and removes the chips; haptic tap.
  No hex colours, no new fetch (CLAUDE.md A1, B8). Front-end never computes the list.
Tests: test_gl2_district_options.py.
Mutations:
- M2.1 district_options returns OLD_DISTRICTS always -> test_gl2_known_street_gets_only_its_districts_most_seen_first.
- M2.2 order by OLD_DISTRICTS instead of count -> same test.
- M2.3 web handler computes its own list (e.g. [] or a copy without the street lookup) -> test_gl2_bot_and_web_offer_the_same_list, test_gl2_paste_parse_offers_the_same_list.
- M2.4 _handle_answer without district_from_code -> test_gl2_tapping_a_district_button_saves_that_district.
- M2.5 count district buttons in packing -> test_gl2_buttons_do_not_push_the_question_to_the_web_form.
- M2.6 edit_value_cb skips the owner/answered checks for district -> test_gl2_second_tap_and_other_broker_tap_change_nothing.
- M2.7 chips not rendered (or rendered from a JS list) -> test_gl2_edit_page_shows_the_same_chips.
- M2.8 district_options returns [] for no street -> test_gl2_no_street_gets_the_seven_districts.

## 3. One name for the notify_trial switch
Source of truth: db/core.py NOTIFY_PREF_LABELS (already read by the bot, feat_notify.py:39-93, and by the API,
webapp/api_clients_deals.py:1032-1045). Set NOTIFY_PREF_LABELS["notify_trial"] = "Lượt thử và hạn gói" and remove
notify_trial from PREF_NAMES in pages-more.js (the page then shows the API label without its emoji). Leave the
other labels and the notify_match override alone (open question Q2).
Tests: test_gl3_notify_label.py (bot list + button, bot one-tap off reply, API label + real page; green partner: other names).
Mutations: M3.1 revert the db/core.py label -> all three red tests. M3.2 keep a JS override with different text -> test_gl3_api_label_and_page_name_match_the_bot.

## 4. /welcome for a registered broker
pages-hub.js:90-97: when /api/today says registered is not false, call App.replace('/') (replace, so Back does not
return to /welcome) and render no error state. registered === false keeps the welcome card with the bot button.
A network error keeps the normal error state (no redirect on failure).
Tests: test_gl4_welcome.py (Pro and Free registered -> replace '/', no "Không tìm thấy"; unregistered -> card, no redirect).
Mutations: M4.1 App.go instead of replace -> test_gl4_registered_broker_goes_to_hub. M4.2 redirect regardless of
registered -> test_gl4_unregistered_still_sees_welcome. M4.3 restore errorState 404 -> both registered tests.

## 5. velocity_flag migration runs clean twice
db/core.py:1302-1309: read PRAGMA table_info(listing_refresh_log) and ALTER only when velocity_flag is missing (same
pattern as _migrate_broker_notify_prefs, db/core.py:1241-1248). Remove the try/except-pass. Measured: on main the
only SQLite error of init_db run twice is this one.
Tests: test_gl5_velocity_migrate.py (two direct calls record 0 SQLite errors; init_db twice has no duplicate-column
error; green partner: an old table without the column gains it once, default 0).
Mutations: M5.1 restore the unconditional ALTER inside try/except -> first two tests. M5.2 skip the ALTER always -> test_gl5_old_table_without_the_column_still_gains_it.

## Must not happen
- Any read of data/street_segments.json or any street-segment rule; any change to locations.py or data/.
- A district list computed in a Telegram handler, an HTTP handler or JS (R24).
- A listing with a written district losing it; a typed district answer no longer read.
- More hand-offs to "Mở form bổ sung" than on main.
- /welcome redirecting an unregistered broker, or showing "Không tìm thấy" to a registered one.

## Open questions for Khanh (not encoded in tests)
- Q1 Thin street evidence: a street seen once in one district gives a single button. Keep (as decided), or require
  N listings and otherwise show the 7? Tests use Nguyễn Tất Thành (57 listings) only.
- Q2 notify_match also differs: bot "Lead phù hợp", web "Khách khớp căn đang có". Same treatment?
- Q3 Data defect seen while measuring: at least 11 keys of data/street_district_counts.json lost a leading "Đ"
  (e.g. "ang huy ta" for Đặng Huy Tá), so those streets get the 7 districts. Fix the table in a later lane?
