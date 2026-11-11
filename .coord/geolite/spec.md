# GEOLITE spec (round 0, 10/11/2026)

Base: main 33184bf, rebased on main ca4141a (round 0b, same day), branch geolite, worktree D:\TrueNest\TrueNestGEOLITE.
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
Round 0b (Khanh 10/11, answers to Q1-Q3 of round 0):
- D6 (Q1) Threshold: a street whose TOTAL in data/street_district_counts.json is under 3 listings gets the 7 districts;
  from 3 listings on, the districts that have listings, most listings first.
- D7 (Q2) notify_match follows the mini app ("Khách khớp căn đang có"); one shared label source; every NOTIFY_PREFS
  key has one name bot = web.
- D8 (Q3) Fix the lost "Đ" of the street tables in this lane; data/ may change, rebuilt from the source with the
  existing script; no listing lost.
Older decisions that still apply: memory "Bot = mini app" (one shared function, bot=web test), R24 (logic in db/ or a
domain module, UI only renders), CLAUDE.md A3 (Back from a replaced page must not return to it), HOASON2 rules in
locations.py:698-790 (a numbered street named like an old unit is not that unit).

Measured on main ca4141a (round 0b): 48 tests, 37 red (all AssertionError), 11 green (must-stay partners).
Per item: 1 = 9 red / 3 green, 2 = 13 red / 3 green, 3 = 5 red / 1 green, 4 = 2 red / 1 green, 5 = 2 red / 1 green,
6 = 6 red / 2 green. (Round 0 on 33184bf: 34 tests, 25 red, 9 green; unchanged on ca4141a.)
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
- scripts/build_street_district.py (item 6: street key from the accented address)
- data/street_district_counts.json, data/street_district_learned.json, data/street_ward_learned.json (item 6: rebuilt
  by that script only, never edited by hand)
Must NOT change: locations.py, any other data/*.json (street_segments.json must not appear), cities.py, webapp/share.py, any /s/ route, pages-me|offers|schedule|debrief|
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
  - Known districts of the street (round 0b, D6) = the data/street_district_counts.json row only, read through
    locations._street_evidence (the tests inject rows through its cache locations._STREET_EVIDENCE; reading the file
    another way fails them). Keep only names in locations.OLD_DISTRICTS with count >= 1. The conflicts table and the
    catalogue street_districts are NOT used (round 0 text replaced).
  - Threshold: row total (sum of all its counts) < 3 -> the 7 districts. Total >= 3 -> the districts of the row.
  - Order: count descending, ties in OLD_DISTRICTS order.
  - No row (unknown street, no street), total < 3, or every name filtered out -> list(locations.OLD_DISTRICTS) (7).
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
- M2.9 no threshold, threshold 4, or threshold per district instead of the row total -> test_gl2_threshold_three_listings
  (cases: exactly 2 in one district -> 7; exactly 3 in one district -> that one; 3 over 2 districts -> both, most first;
  2 over 2 districts -> 7).

## 3. One name for the notify_trial switch
Source of truth: db/core.py NOTIFY_PREF_LABELS (already read by the bot, feat_notify.py:39-93, and by the API,
webapp/api_clients_deals.py:1032-1045). Set NOTIFY_PREF_LABELS["notify_trial"] = "Lượt thử và hạn gói" and remove
notify_trial from PREF_NAMES in pages-more.js (the page then shows the API label without its emoji).
Round 0b (D7): also NOTIFY_PREF_LABELS["notify_match"] = "Khách khớp căn đang có" and remove PREF_NAMES (or leave it
empty) so db.core.NOTIFY_PREF_LABELS is the only name source. Measured on ca4141a over all 7 NOTIFY_PREFS keys: only
notify_match and notify_trial differ bot vs page, so no xfail case was needed.
Note: tests/test_miniapp_u1e.py:35 feeds the literal "🎯 Lead phù hợp" to stripLeadingEmoji; it tests the helper,
not the label, and stays green unchanged (R2).
Tests: test_gl3_notify_label.py (bot list + button, bot one-tap off reply, API label + real page; green partner: other names).
Mutations: M3.1 revert the db/core.py label -> all three red tests. M3.3 revert notify_match only -> test_gl3_bot_names_notify_match_like_the_web, test_gl3_every_switch_has_one_name_bot_and_web. M3.2 keep a JS override with different text -> test_gl3_api_label_and_page_name_match_the_bot.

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

## 6. Street tables lost every "đ" (round 0b, D8)
Mechanism (measured 10/11): scripts/build_street_district.py builds the street key from address_norm of
D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db, and that column already dropped every "đ"
("ang huy ta phuong thanh khe tay ... a nang"). normalized_json.address keeps it ("Đăng Huy Tá, Phường Thanh Khê Tây, ...").
The defect is not only the first letter: "tran hung ao" (Trần Hưng Đạo, 167 listings), "pham van ong", "le inh ly".
Rebuilding with the current script reproduces the three committed tables exactly (checked), so the script is the
source of truth.
Fix: in scripts/build_street_district.py take the nhatot street key from normalized_json.address folded with đ -> d
(then the same _nhatot_street_key path), falling back to address_norm when address is missing; for the street_geo rows
of rental.db (ward table) restore the "d" the same way from display_name when its folded first segment differs from
street_norm only by restored "d"s. Run the script once; commit the three outputs it writes; never edit them by hand.
Definition used by the tests: a "lost-đ key" is a key of tests/acceptance/geolite/lost_d_keys.json = a key of the counts
table on ca4141a whose rebuilt key differs only by "d" restored at the start of one or more words (271 keys).
Measured on a prototype of that fix (not committed): data/street_district_counts.json 1330 -> 1323 keys; 271 keys
re-keyed (1769 listings); lost-đ keys also present: 118 in street_district_learned.json, 88 in street_ward_learned.json;
total listings 8045 -> 8053 (+9 "Đầm Phương" rows whose old key was cut to "dam" and dropped, -1 row whose old key was
the whole address "xa hoa son huyen hoa vang a nang"). Khanh asked for equal totals meaning "no listing lost": the test
checks total >= 8045 and that each re-keyed street keeps at least its old count per district.
Consequence to measure (G4): the learned tables now find streets with "đ" (Trần Hưng Đạo, Phạm Văn Đồng...), so the
parser and listing_ai fill more districts and wards. Round 1 must run the golden/parser suites and the 9,960-post
corpus (better / worse / unclear on 12 samples) before the gate. test_gl1 and test_gl2 do not depend on these rows
(Nguyễn Tất Thành and Ngô Quyền have no "đ"; test_gl6_streets_without_d_unchanged).
Tests: test_gl6_street_counts_d.py (red: no lost-đ key in counts / learned / ward tables, rows carried to the fixed
key, Đặng Huy Tá found with Thanh Khê, Trần Hưng Đạo one key with >= 167; green: total not lower, streets without "đ"
unchanged).
Mutations: M6.1 rebuild from address_norm -> the three no-lost-key tests. M6.2 rebuild counts only -> sibling-table
test. M6.3 drop rows whose address is missing -> test_gl6_total_listings_not_lower / rows-carried test.

## Must not happen
- Any read of data/street_segments.json or any street-segment rule; any change to locations.py; any data/ change other than the three tables of section 6 written by the script.
- A district list computed in a Telegram handler, an HTTP handler or JS (R24).
- A listing with a written district losing it; a typed district answer no longer read.
- More hand-offs to "Mở form bổ sung" than on main.
- /welcome redirecting an unregistered broker, or showing "Không tìm thấy" to a registered one.

## Open questions for Khanh
Round 0 questions Q1-Q3 answered 10/11 (D6-D8). None open. Gate note: section 6 changes parser input tables; the
round 1 corpus measurement may surface district changes that need Khanh's review.
