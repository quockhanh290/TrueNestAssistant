# MULTICITY1: the city exists in data and matching, and nobody sees a difference

Base: main 21604db or newer, in D:\TrueNest\TrueNestCity. Read D:\TrueNest\codex_rules.md first. Report in Vietnamese. FWDFIX is on main and the client bot's _passes_hard lines are on main. INTAKE2 touches no file of this lane, so the lane does not wait for it; section "Re-measure after INTAKE2" says what the coordinator checks when it lands.

## Goal

Level 1 of the multi-city frame. A city column exists on listings, clients and renter requests, a broker has a default city, every catalogue is reached through one per-city lookup, and matching never pairs a client with a listing of another city. With one city registered, every text, button, score and screen stays exactly as it is on main.

Not in this lane: level 2 (prompts, example text, hard-coded district lists in parser, utils, renter_rules, feat_clients, feat_match, pages-forms.js, listing_ai_prompt.txt, demand_ai) and level 3 (a second city, per-city board channel, per-city market prices, asking the renter for a city).

## Owner decisions (30/10 and 31/10), each with its test

1. Level 1 changes nothing a user sees. Tests: group A, test_mini_app_json_gains_no_city_key, test_public_propose_page_gets_no_city, then the full suite and sim 114 of 114.
2. City default is Da Nang. Tests: test_migration_fills_the_default, test_new_broker_and_client_default_to_danang.
3. The city belongs to each listing, client and request. A broker has only a default city. Tests: test_fresh_db_has_the_columns, test_broker_default_reaches_new_listing_and_new_client, test_client_keeps_a_registered_city_and_drops_an_unknown_one.
4. Matching a client with a listing always filters on the same city. Tests: group F.
5. A renter is only asked for a city, and the question is not shown while one city exists. No question is added in this lane. The renter request column just takes the default.
6. A listing takes its city from the post; if none, it is inferred from the address, in the order stated city, ward, district, building, street. Tests: test_danang_clues, test_clue_order_is_stated_city_ward_district_building_street.
7. A listing whose city cannot be inferred takes the broker's default city; a one-tap question comes before a second city opens, not in this round (31/10 number 1). Tests: test_no_clue_with_one_city_stays_on_the_default, test_broker_default_applies_only_when_there_is_no_clue.
8. When a broker edits an address, the listing's city changes only when the new address points clearly to exactly one city; otherwise the old city stays (31/10 number 2). Tests: group E2.
9. A post naming an unsupported city is saved as today, not blocked (31/10 number 3). Test: test_a_post_naming_an_unsupported_city_is_saved_as_today.

Two cities matching a NEW listing is not decided: see Open points.

## Measured on 21604db (read from code, not from the audit's estimates)

- Every match goes through db/matching.py _passes_hard (line 288): _rank (client_matches, responder_candidates) at line 473, listing_clients at line 564, and db/renter_scan.py prefilter_broker_ids at line 85. So one check in _passes_hard reaches all of them, and db/renter_scan.py needs no change. Its rows come from SELECT l.* (line 54).
- Row readers on the matching path all use SELECT *: get_listing, list_broker_listings, list_listings_for_map, gate.usable_listing, get_client, list_clients. api.py get_client_matches (395) and get_listing_clients (468), db/send_rules.py (79, 166) and feat_clients.py (1702, 1772, 2052) all reach them through client_matches or listing_clients. db/webreads.py listing_titles (selects id, parsed, status) only feeds titles on three API lists; it never reaches the matcher.
- db/send_rules.py keeps every sendable listing in the manual picker and uses the match only for order, matched_count and suggested_ids. So a listing of another city stays pickable by hand; see Open points.
- db/renter_scan.py and feat_renter_dispatch.py have no area or city logic of their own. The renter's hidden client row carries the criteria; the dispatch file is only transport. The one board channel is level 3.
- db/share.py has no area logic. A share page holds listing ids a broker picked, and each listing has its city. share_pages needs no column.
- match_requests gets its criteria from the client, or from requirements_snapshot, which db/match.py line 411 writes as request_criteria output, which comes from client_criteria. Adding city to client_criteria carries it into snapshots. match_requests needs no column; a broker-to-broker request's city is its client's city.
- renter_drafts needs no column: a later city question stores its answer in parsed_fields like every other draft answer, and create_request reads it from there.
- INSERT sites: tg_listings 1 (db/listings.py create_listing, line 99); clients 2 (db/clients.py create_client line 47, db/renter.py sync_virtual_client line 202); brokers 2 (db/brokers.py get_or_create_broker line 79, db/renter.py line 154); renter_requests 1 (db/renter.py line 240). The two db/renter.py client and broker inserts take the column default.
- Writes that change a listing's address, three in db/listings.py: update_listing (parsed, line 194, reached from feat_clients.py 2005, feat_intake.py 1456 and 1904, webapp/api.py 652, write_core.py 96), update_listing_field with field location (line 394) and with field district, ward, street or building_name (line 407). No other runtime writer: set_listing_map only touches parsed.map, core.py line 497 is a migration, the rest are scripts.
- Rows in the real DB on 1/11/2026: tg_listings 14, clients 1, brokers 3, renter_requests 0, share_pages 1, match_requests 0, renter_drafts 0. That is the owner's 19 rows. 18 get a value; the share page needs no column.
- Data files and readers are unchanged since dcc232c (git diff is empty for data/, locations.py, buildings.py, client_request.py, normalize.py, map_geo.py, listing_ai.py, db/validate.py, db/core.py), so golden_multicity1.json and old_schema_dcc232c.sql still hold.
- Eight test files open data files by path, and test_write_routes_more.py runs git show HEAD:data/locations.json. Moving files would mean editing them, which R2 forbids here. So the files stay where they are and only the lookup is new. A second city gets its own folder through the registry.
- db/validate.py catalog_location accepts only the Da Nang catalogue, so a ward or district of a second city cannot be saved through update_listing_field or a strict create. Level 3 work. The edit tests use street and building_name, which take free text.
- parser, schema and listing_ai have no city key, so parsed never holds one. db/listings.py does not refuse the key: a caller passing parsed city would get it stored. No runtime caller does; webapp/api.py line 718 refuses keys outside MASTER_SCHEMA.
- webapp/api.py line 1276 returns the whole request_criteria as requirements when hold_on_submit is off (line 1241). After this lane that dict has one more key, city. It is the one JSON key the lane adds, on a broker page, and the page reads named fields only (pages-more.js needTags). Accepted; the hold-on-submit page goes through public_request_criteria, whose allowed list must not gain city.
- renter_rules.py _criteria_from_fields (line 443 area) builds a dict with no city for renter edits. It counts as the default, right with one city. Level 3 must carry it; listed under Coordination.

## Re-measure after INTAKE2 reaches main

Read from the uncommitted diff of D:\TrueNest\TrueNestNAME against 30cbdaa (13 files). INTAKE2 touches bot.py, db/__init__.py, db/listing_rules.py, db/paste_drafts.py, feat_clients.py, feat_intake.py, feat_listings.py, feat_payment.py, parser.py, utils.py, webapp/api_clients_deals.py, plus tests and a doc. None of the 12 files of this lane. It adds no column, no table and no INSERT, and no call of create_listing or create_client. That diff is still moving, so the coordinator redoes these four lines on main once it lands, before the lane merges:
- "Writes that change a listing's address": INTAKE2 adds one more db.update_listing(listing_id, parsed=parsed, lenient=True) in feat_intake.py. It passes the same place, so nothing changes; recount the callers and their line numbers.
- "INSERT sites": confirm with git grep that no new INSERT INTO tg_listings or clients appeared.
- "parser ... have no city key": confirm, and rerun test_city_is_a_row_value_never_a_parsed_field, the one test that goes through parser.py.
- Line numbers of feat_clients.py and feat_intake.py above, and the parser.py line in Do not touch.
Group A does not read parser.py, so INTAKE2 cannot move the golden digests.

## Design

### 1. New file cities.py (domain layer: no telegram, no DOM, no database, no import of locations)

Exact names, the tests use them:
- DEFAULT_CITY = "danang"
- CITIES: dict keyed by code. Entry keys: code, name_vi, name_en, aliases (accent-free lower-case), districts (tuple), data_dir, files (dict of logical name to file name). danang has at least the alias "da nang"; that one alias serves both "Đà Nẵng" and "da nang", because cities_named_in folds the text first. test_danang_clues needs both.
- Logical file names: locations, ward_map, ward_aliases, legacy_catalog, street_conflicts, street_district_learned, street_ward_learned, street_district_counts, building_catalog, buildings, client_landmarks. For danang they map to the existing file names in data/.
- known_cities() returns a tuple of codes.
- city_info(city=DEFAULT_CITY) raises ValueError for an unknown code.
- register_city(code, *, name_vi, name_en, aliases, districts, data_dir, files). A code already registered raises ValueError and leaves the entry as it was: a silent overwrite would swap the catalogue of a live city.
- catalog_path(name, city=DEFAULT_CITY) returns the path.
- clean_city(value, fallback=DEFAULT_CITY) returns value when it is exactly a registered code, else fallback. It is a code, not a text: no folding of case, no trimming, so "DANANG" and " danang" give the fallback. Empty and None give the fallback.
- cities_named_in(text) returns the sorted codes whose alias is a whole phrase of the accent-free text. Folding is the same as locations._norm (đ becomes d, lower case), written again here because cities.py must not import locations. A whole phrase means no letter or digit right before or after it, the rule of locations._whole_phrase: "xda nang", "da nang2" and "da, nang" do not count. None or empty text gives an empty result.

### 2. locations.py

- _load(city=DEFAULT_CITY) with one cache per city. reload() clears all of them and returns the default catalogue, as today. The catalogue dict gains a key districts.
- New city_catalog(city=DEFAULT_CITY), the one lookup, and districts(city=DEFAULT_CITY).
- OLD_DISTRICTS stays a module tuple with the same value and order. About 25 outside uses keep reading it; they move in level 2. Do not touch them.
- Optional keyword city=DEFAULT_CITY on guess_area, area_levels, areas_match, find_street_in_text and the private helpers they call. Inside these functions read the district list from the catalogue of that city. With the default, output is byte for byte main (R1).
- Hand rules that name Da Nang places stay as they are and stay global: main_units, hoi an hoac da nang, hoang sa, landmark_only_phrases, origin danang_old. They are level 2. A second city simply never hits them.
- Add infer_city, section 4. It lives here because it reads catalogues; cities.py must not import locations.

### 3. Every other reader of a data file goes through cities.catalog_path

buildings.py, client_request.py (two loaders), normalize.py, map_geo.py, db/validate.py, listing_ai.py (three learned files; pass full paths to its inner load helper). One line each, same file, same result. Do not add a city parameter to these in this lane.

Rule: always `import cities` and call `cities.catalog_path(...)` by attribute, never `from cities import catalog_path`; test_every_loader_asks_the_registry_for_its_file spies on the attribute. That test checks the structure of the reading, the golden catalogues check its result; both are needed. buildings.py keeps _CATALOG_PATH as a module constant, set at import through cities.catalog_path, because add-building writes to it (buildings.py 153 to 159). The test imports a private copy of the module, so do not read the path in a way that needs a reload. listing_ai_prompt.txt stays out of the registry: level 2.

### 4. locations.infer_city(parsed=None, raw_text="", default_city=DEFAULT_CITY)

Returns a dict with city, source, candidates. source is one of explicit, ward, district, building, street, default, ambiguous.
- default_city goes through cities.clean_city first.
- Stated city: cities_named_in(raw_text) only. The city is a value of the row, never a key of parsed (see Measured). Do not read a city key from parsed, do not add one to MASTER_SCHEMA, FIELD_ALIASES, the parser or listing_ai, and never write city or city_source into the parsed JSON.
- Then, per registered city in order, use only parsed fields:
  - ward: the accent-free ward is in ward_by_norm, alias_by_norm or old_unit_by_norm.
  - district: the accent-free district, without a leading quan or huyen, is in that city's districts.
  - building: the accent-free building_name is a key of building_districts or of any entry in buildings.
  - street: find_street_in_text(parsed street, city) finds something.
- Step with exactly one city: return it with that source.
- Nothing at any step: default_city, source default, empty candidates.
- More than one city at a step: default_city, source ambiguous, candidates listed. This cannot happen with one registered city. The edit rule in section 6 relies on this source; nothing else may.

Do not call guess_area on raw_text inside infer_city: the parsed fields already hold what the readers found, and it would slow every save.

### 5. Schema, in db/core.py

CITY_COLUMNS: tg_listings.city TEXT NOT NULL DEFAULT 'danang'; tg_listings.city_source TEXT NOT NULL DEFAULT 'migrated'; clients.city TEXT NOT NULL DEFAULT 'danang'; brokers.default_city TEXT NOT NULL DEFAULT 'danang'; renter_requests.city TEXT NOT NULL DEFAULT 'danang'.

- New _migrate_city(conn), called in init_db next to _migrate_area_levels, before _migrate_type_triggers. For each entry: read PRAGMA table_info; if the table does not exist, skip; if the column exists, skip; else ALTER TABLE ADD COLUMN. That makes it idempotent, and two runs leave sqlite_master identical.
- db/migrate.py main already calls renter.migrate before core.init_db, so production gets renter_requests.city. Do not change db/migrate.py or db/renter.py. On a test DB built by init_db first, renter_requests may lack the column; no code reads it in this lane.
- city_source exists so that level 3 can find listings whose city was never really inferred (default, migrated). It is the data the open owner question needs.
- No index: the filter runs in Python on rows already read, like every other hard filter.
- broker_default_city(conn, broker_id) in db/core.py: the broker's default_city, or DEFAULT_CITY for an unknown broker. Listings are created for brokers with no row in some tests, so do not raise.

### 6. Write paths

- db/listings.py create_listing: inside the existing connection, before the INSERT, call locations.infer_city(parsed, raw_text, default_city=broker_default_city(conn, broker_id)), and store city and source in the same INSERT. Keep the signature.
- db/listings.py, an edited address (owner 31/10 number 2). One helper, called from all three writers listed under Measured, in the same transaction:
  ```python
  ADDRESS_FIELDS = ("ward", "district", "building_name", "street")

  def _follow_address_edit(conn, listing_id, old, new):
      if all(old.get(key) == new.get(key) for key in ADDRESS_FIELDS):
          return
      import locations
      row = conn.execute("SELECT city FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
      place = locations.infer_city(new, "", default_city=row["city"])
      if place["source"] in ("default", "ambiguous"):
          return
      conn.execute("UPDATE tg_listings SET city = ?, city_source = ? WHERE id = ?",
                   (place["city"], place["source"], listing_id))
  ```
  raw_text is passed empty on purpose: the old post must not outvote the new address. An edit outside the four fields reads nothing. No text, no event, no log line: with one city the only change a user could see is none. update_listing reads the stored parsed inside its final connection; update_listing_field keeps before = dict(parsed) right after json.loads. Signatures and return values stay. The stored FieldError behaviour stays.
- db/clients.py create_client: append city to the column list after the language block, as clean_city(requirements city, broker default). Keep the signature. Mind that language is inserted at a fixed position in the column list: append city after it.
- brokers and renter rows: the column default does the work. No code change.

### 7. Matching, in db/matching.py

- Add city to client_criteria.
- New same_city(listing, client): both sides use value or DEFAULT_CITY, compare by equality. A missing key counts as the default: tests and old snapshots build dicts with no city.
- In _passes_hard, directly after the import line and before the renter pet rule: if not same_city, return False.
- Do not filter inside SQL, do not change raw_score or score. Keep the rest of _passes_hard as it is (see Coordination).

## Files you may change

New: cities.py.
Edit: locations.py, buildings.py, client_request.py, normalize.py, map_geo.py, listing_ai.py, db/validate.py, db/core.py, db/listings.py, db/clients.py, db/matching.py.
That is 12 product files (11 edited, 1 new). The first prototype was deleted; only its count remains.
Tests: none of the old ones, unless .coord/multicity/old-tests.md names it.
ACCEPTANCE, do not edit (R21): tests/acceptance/multicity1/ (copied from .coord/multicity/tests/ by the coordinator, including frozen_db_2026-11-01.sql).

## Do not touch

- INTAKE2 is changing parser.py, feat_intake.py, db/paste_drafts.py, db/__init__.py, db/listing_rules.py, utils.py, bot.py, feat_clients.py, feat_listings.py, feat_payment.py, webapp/api_clients_deals.py. This lane needs none of them: new functions are reached as cities.x, locations.x and db.matching.x, not through db/__init__.py. parser.py line 561 uses OLD_DISTRICTS and keeps doing so.
- Client bot files: db/renter.py, db/renter_scan.py, db/renter_owner.py, feat_renter.py, feat_renter_dispatch.py, renter_bot.py, renter_post.py, renter_rules.py, renter_text.py.
- webapp/ and webapp/static/: no API, no screen. New row keys reach API dicts only where a handler dumps a whole row; see old-tests.md for the measured result.
- data/: no file moved, renamed or edited. scripts/: none.
- Text and buttons anywhere. Do not fix the USD rate mismatch here (25000 in demand_ai.py, 26000 in listing_ai_prompt.txt): a separate lane.
- The real DB and the data in D:\RentInDanang: read-only.

## Coordination with the client bot session

The client bot session owns the renter tables and its code. Its bedroom and pet lines in _passes_hard are on main; keep them exactly (R25) and add the same_city check above them. On 1/11 D:\TrueNest\TrueNestCB1 sits on 21604db with uncommitted work on 31 files (the viewing booking lane), among them db/match.py, db/renter.py, db/renter_owner.py, db/renter_scan.py, renter_rules.py, write_core.py. None is a file of this lane and db/matching.py is clean there; it adds its own columns to renter_requests through renter.migrate, which does not meet _migrate_city. Check again at the start.

What this lane gives that session, with no change to its logic:
- renter_requests.city exists after db.migrate, default danang.
- A renter's hidden client row gets clients.city from the column default, and _passes_hard filters on it, so renter dispatch already stays in the city.

What that session does later, at level 3 or when it adds the city question, in its own lane:
1. Add city to its CREATE TABLE for renter_requests, so a fresh DB built without db.migrate has it too.
2. Store the renter's answer in the draft's parsed_fields as city; create_request writes renter_requests.city; sync_virtual_client (db/renter.py, both its UPDATE and its INSERT) writes clients.city from it, and renter_rules.py _criteria_from_fields passes it on. Without this step a renter's hidden client silently stays on danang.
3. The board channel per city, and request texts.

## Open points, not decided, do not build

- A NEW listing whose clues match two cities: the owner's 31/10 answer covers "cannot be inferred"; whether it covers "two cities match" must be asked before level 3. Street names repeat across cities. Today infer_city gives the broker default with source ambiguous, which cannot happen with one city.
- The manual send picker keeps a listing of another city (db/send_rules.py). With one city it cannot happen. Whether a broker may send it by hand must be asked before level 3.
- Moving the catalogue into data/cities/danang/ waits for level 3.

## Must not happen

- Any change of text, button, order, score or count for a user. Group A and the sim must show nothing.
- A file moved in data/.
- An edit to any FWDFIX or client bot file listed above. Check with: git diff --name-only against the base.
- A second copy of the same-city rule (R24): only same_city. Domain code stays free of telegram imports.
- Rebuilding golden_multicity1.json or old_schema_dcc232c.sql. If a golden test goes red the code is wrong, not the anchor. Say so in the report if you believe otherwise (R21).
- An error from a missing city key or an unknown city in stored rows. same_city compares plain strings; only city_info and city_catalog raise.
- A city or city_source key in the parsed JSON, or any new JSON key other than requirements.city described under Measured.

## R24 layers

All new code is domain: cities.py, locations.py, db/core.py (schema and one read), db/listings.py, db/clients.py, db/matching.py. No handler changes.

## Gate

1. tests/acceptance/multicity1/test_multicity1.py: all green. On the clean base: see the count in old-tests.md section F. Test time about 12 minutes on one worker, of which the 9,960 real posts and the 13,323 frozen inputs take most.
2. Full suite: same failures as the same suite on your base commit, nothing new beyond old-tests.md section A. Run the base once in your tree before you change code; do not use a count from a report.
3. Sim 114 of 114. Decision 1 at bot text level rests on this and on the full suite: the acceptance file pins the API keys, not every sentence.
4. Hash group A unchanged, which includes the 9,960 posts (rule G4 is satisfied with zero posts changed). 16 of 13,323 frozen inputs and 314 of 9,960 posts are left out by name in the golden file: find_street_in_text breaks a tie of equal length by set order, so on main their answer depends on the hash seed. Do not fix that tie in this lane.
5. git diff --name-only: only the files above.
6. Mutations, each must turn the named test red (run on this file only, skip the RID test unless named):
Run python tests/acceptance/multicity1/run_mutations.py <tree root> tests/acceptance/multicity1/test_multicity1.py on a throwaway copy. M1 to M23 follow the deleted prototype, M24 to M33 follow section 6, M34 to M39 follow a second prototype, also deleted. Where your code differs the script prints NOT APPLIED, then adapt the mutation, do not skip it. Every line must print KILLED. The list:
- M1 same-city check removed
- M2 filter is a ban on non-default, not equality
- M3 criteria drop the city
- M4 missing city refuses instead of defaulting
- M5 ward and district swapped
- M6 building and street swapped
- M7 stated city ignored
- M8 broker default ignored
- M9 unknown default city accepted
- M10 listing does not store the city
- M11 client ignores broker default
- M12 wrong migration default
- M13 migration not idempotent
- M14 renter_requests left out
- M15 catalogue ignores the city
- M16 cache shared between cities
- M17 unknown city reads Da Nang
- M18 loader bypasses the registry
- M19 loader bypasses the registry
- M20 district order changed
- M21 area rule drifts: ward equality dropped
- M22 reader rule drifts: longest phrase no longer wins
- M23 data file swapped
- M24 an edit never moves the city
- M25 an unclear edit is written anyway
- M26 every edit reads the city again
- M27 the old post text counts on an edit
- M28 update_listing_field forgets the city
- M29 the city goes into parsed
- M30 the public propose page shows the city
- M31 client stores an unknown city
- M32 a client summary dumps the row
- M33 infer_city reads a parsed city field
- M34 the bot's lenient update forgets the city
- M35 a city name counts inside a longer word
- M36 register_city overwrites a live city
- M37 clean_city folds the code
- M38 a street of two cities stops a new listing
- M39 a ward edit is read as no clue

## Report

R3, R4, R19, R20, R26 as usual. List every caller of each changed function (R1): locations public functions, create_listing, update_listing, update_listing_field, create_client, client_criteria, _passes_hard. Use .coord/multicity/old-tests.md section D for R26.
