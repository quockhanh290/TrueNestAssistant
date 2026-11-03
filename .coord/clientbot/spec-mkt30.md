# MKT30 — market rent numbers for the renter's own cell, two sources, two lines (spec, 02/11/2026)

Base: main 3d62fa9.
Owner decision: Khanh, 2/11/2026, points D1-D8 below (hard criteria, not to be changed). Product frame:
`framework-v3-2026-10-31.md` S2 (confirm card, line 118), S3b (cost card, 143-173), S6/S10 (price-position lines),
section 3 (insight timing map, 460-472). Older decisions kept: renter path has no money (D8); no scraped listing,
photo, Facebook link or phone ever goes to the API or the renter (decision 19/10); the share page `/s/` keeps today's
numbers. Codex rules R1-R26 (`D:\TrueNest\codex_rules.md`) apply.
Acceptance tests: `tests/acceptance/mkt30/` (R21: do not edit them).

## 1. Context

The renter request (`renter_requests.parsed_fields`: districts, bedrooms where 0 = studio, property type, budget; see
`db/renter.py:212-232`) needs a market rent number for exactly its cell. Two scraped stores exist and they measure
different things: the Facebook store (RID) holds what landlords and brokers post, Nhà Tốt holds asking prices
including removed ads. They are shown as **two separate lines**, never merged into one number, never de-duplicated
against each other. A cell with too little data says so and shows no price.

This round builds only: a build script, one shared function, one new field in the renter request API, and ready
Vietnamese sentences for the bot. **No new screen** (a screen needs an approved 390px mock first).

## 2. Rules (numbered; every test names one)

- **M1 Two lines per pair.** The answer is a list of pairs (see M10). Each pair has exactly two rows, in this order: `facebook` (label "Facebook"), `nhatot`
  (label "Nhà Tốt"). No combined number, no cross-source de-duplication.
- **M2 Row content.** Each row: `n` (listings used), `median`, `p25`, `p75` (VND, integers), `as_of`
  (date `YYYY-MM-DD` of the newest row of that source, Vietnam date, measured over ALL rows of the source table before
  any filter), `window_days` (30). Percentiles are linear interpolation between order statistics, position
  `(n-1)*q`, rounded to a whole VND (same method as `market._pct`).
- **M3 Window per source.** A listing counts when `0 <= days_before < 30`, where `days_before` is the Vietnam
  calendar days between the listing date and **that source's own** `as_of` (not today). The newest day is day 0, so the
  window is 30 calendar days including `as_of`. 29 days before: in. 31 days before: out. (Day 30: out, see Q2.)
- **M4 Missing data.** `MIN_N = 10`, one constant in `market_cells.py`. If `n < MIN_N` the row has `enough: false`, `n`
  as counted, `median/p25/p75` all `None`, and `text_vi` says "chưa đủ dữ liệu" and shows `n`. No borrowing from
  another cell, no widening, no number filled in. `n = 9` is missing, `n = 10` is enough.
- **M5 Nhà Tốt rows.** Count removed ads too (`listing_status` = `deleted` or `active`): the line is an asking price.
  De-duplicate inside the source first: for each `dedup_clusters` cluster with `cluster_status = 'confirmed'` keep one
  row, the one with the newest `observed_at` (tie: the larger `external_id`); `singleton` rows and rows with no
  cluster row stay. Dedup runs before the window and price filters. Date = `observed_at` (epoch ms, read as Vietnam
  time).
- **M6 Facebook rows.** Only `dup_of IS NULL`. Date = `posted_at` (`YYYY-MM-DD HH:MM`). District = `district_std`
  (the raw `district` column is messy, 48% NULL, not used).
- **M7 Studio.** A row is a studio when it says so: RID `property_type = 'studio'` or the word "studio" (any case)
  in `title` or `excerpt`; Nhà Tốt the word "studio" (any case) in payload `title`, `description` or
  `property_subtype`. A studio row belongs to bedroom cell 0 whatever its bedroom number says. A row that is not a
  studio and has no bedroom number belongs to no bedroom cell.
- **M8 Price band.** Drop price `< 1,000,000` and `>= 100,000,000` VND (nightly prices, sale ads, errors). Rows with
  no price are dropped. 1,000,000 and 99,999,999 stay; 999,999 and 100,000,000 go.
- **M9 District.** Map the district text of both sources to the 7 old districts by removing accents, case, and the
  words "quan", "huyen" (so `Hai Chau`, `quan hai chau`, `Quận Hải Châu` are one key). A row with no district, or one
  outside the 7, belongs to no district cell. One mapping table, one place.
- **M10 Request to cell.** `market_for_request(parsed_fields)` reads the keys the request stores
  (`areas` as strings or `{"district":..}`, `bedrooms` int or `accepted_bedrooms` list with ints, `"studio"`, `"4+"`,
  `property_type`, `budget_max`):
  - districts = the recognised old districts in `areas` (request order, no repeats); none recognised ->
    `{"pairs": [], "reason": "request_incomplete"}`; no bedroom information at all -> same.
  - **Q1 (owner, 2/11): one pair per combination district x bedroom count, no union.** 2 districts x 2 bedroom
    counts = 4 pairs = 8 rows. Order: districts in request order (outer), bedroom counts in request order (inner).
    Result shape: `{"pairs": [{"district": "Hải Châu", "bedrooms": 2, "rows": [facebook_row, nhatot_row]}, ...],
    "text_vi": str, "basis": {...}}`; `district` is the canonical old-district name with accents, `bedrooms` is an
    int (0 = studio) or the string `"4+"`.
  - `"studio"` and `0` are the same cell. **Q4 (owner): `"4+"` is its own cell**: cell 3 = exactly 3 bedrooms,
    cell `"4+"` = 4 or more (a 3-bedroom listing is not in it, a 5-bedroom listing is). A request for 4 exactly
    gives the same cell as `"4+"`.
  - `property_type` absent: no type filter. Present: type map, one place (`TYPE_MAP` per source in
    `market_cells.py`): RID `apartment, penthouse, studio` -> apartment, `house` -> house, `villa` -> villa, `room`
    -> room, `commercial` -> commercial, `unknown` -> no type; Nhà Tốt `apartment` -> apartment, `nha o` -> house
    except `property_subtype` containing "biệt thự" -> villa. A type a source does not have simply gives `n = 0`.
  - `budget_max` present: an `enough` row also carries `within_budget = {"limit": budget_max, "n": count of its
    listings with price <= budget_max}`; otherwise `within_budget: None`. See Q3.
- **M11 Nothing private.** The result and the build store contain only price points and the basis: no title, text,
  link, phone, image, external id, seller. The API row has exactly the keys `source, label, enough, n, median, p25,
  p75, as_of, window_days, within_budget, text_vi`.
- **M12 Build once, read a table.** `scripts/build_market_cells.py` (CLI over `market_cells.build_cells`) opens the two
  source DBs read-only (`mode=ro`), never writes them, and writes the TrueNest store. At runtime
  `market_for_request` reads only that store (path argument, else env `MARKET_CELLS_PATH`, else
  `data/market_cells.db`); the source DBs may be gone. Missing or empty store -> `{"pairs": [], "reason": "no_data"}`,
  no exception.
- **M13 Bot = web.** The renter request API (`GET /api/renter/request/{id}`) adds the key `market` = exactly
  `market_for_request(parsed_fields)`; the bot uses the same function and `market_text_vi(result)`. `result["text_vi"]`
  is that sentence block (one line per row, grouped by pair, each pair headed by its district and bedroom count).
  Rows' numbers are identical on both sides.
- **M14 `/s/` unchanged.** `webapp/share.py:293` keeps calling `market.get_market_insight` (own listings, today's
  numbers). `market.py` is not touched.
- **M15 No money.** Nothing here reads or writes deals, fees, trials, plans (D8). The API row key set (M11) has no
  commission/fee key.

## 3. Code path that runs today (file:line at 3d62fa9)

- `market.py:28-104` `get_market_insight`: TrueNest's own `tg_listings`, same district + same bedrooms, 5 comparables
  minimum, no window, no scraped data. Caller: `webapp/share.py:293` (`_facts`). Stays.
- `webapp/api_renter.py:9-12` `get_request` -> `renter_rules.py:433-457` `edit_page` (returns `request`, `options`,
  `texts`) -> `renter_rules.py:239-258` `edit_view`. No market number anywhere on the renter path.
- Request fields: `db/renter.py:212-232` (`budget_max`, `bedrooms`, `accepted_bedrooms`, `areas`, `property_type`).
- Old districts: `locations.py:19` `OLD_DISTRICTS`. Property types: `schema.PROPERTY_TYPES`
  (apartment, commercial, house, room, studio, villa).
- Sources (measured read-only 02/11): RID `listings` 42,414 rows (33,652 with `dup_of IS NULL`, `type='rent'`
  everywhere, `title` NULL in 33,652 of 33,652, `excerpt` filled, `district_std` NULL in 2,859 of the 33,652,
  `posted_at` text `YYYY-MM-DD HH:MM`, newest 2026-10-25 05:43). Nhà Tốt `nhatot-evidence.db`: 8,076 rows in each of
  `normalized_observations`, `source_payloads`, `dedup_clusters` (4,390 `confirmed`, 3,686 `singleton`);
  `source_payloads.observed_at` epoch ms text; `payload_json` keys `listing_status` (active/deleted, 4,443 deleted),
  `property_type` (apartment / nha o), `property_subtype`, `title`, `description`; `district_norm` like `quan hai chau`.

## 4. Where the rule lives (R24)

- New `market_cells.py` (root, next to `market.py`; imports no telegram, no webapp, no DOM):
  constants `MIN_N, WINDOW_DAYS, PRICE_MIN, PRICE_MAX_EXCLUSIVE`, `TYPE_MAP`, `DISTRICT_KEYS`;
  `build_cells(rid_db, nhatot_db, out_path) -> basis dict` (below); `market_for_request(parsed_fields, path=None)
  -> {"pairs": [{"district", "bedrooms", "rows": [facebook_row, nhatot_row]}, ...], "text_vi": str, "basis": {...}}`;
  `market_text_vi(result) -> str`.
- Store (SQLite file): `market_points(source, district_key, bedrooms, property_type, price_vnd, day)` — one anonymous
  price point per kept listing (bedrooms 0 = studio, NULL = unknown), already de-duplicated and window-filtered;
  `market_basis(source, as_of, rows_read, rows_used, built_at)`. Points, not finished percentiles, because
  "any type" and the `4+` cell cannot be rebuilt from percentiles.
- `build_cells` returns `{"facebook": {"as_of", "rows_read", "rows_used"}, "nhatot": {...}, "built_at": float}`;
  `rows_read` = rows in the source table, `rows_used` = points stored.
- `scripts/build_market_cells.py --rid PATH --nhatot PATH --out PATH`: thin CLI. Real paths (not hard-coded):
  RID `\\wsl.localhost\Ubuntu-24.04\home\hatch\workspace\rental-leads\rental.db` (open with
  `file:////wsl.localhost/...?mode=ro&immutable=1`), Nhà Tốt
  `D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db`.
- API: `renter_rules.edit_page` (or `api_renter.get_request`) adds `market`; it calls the shared function only.
- Text: Vietnamese sentences built in `market_cells.market_text_vi` (a client-text map, R13): one line per source, e.g.
  `Facebook (đến 15/06/2026, 30 ngày, n=10): trung vị 10,5tr, 8,3-12,9tr.` and, when missing,
  `Nhà Tốt (đến 01/06/2026): chưa đủ dữ liệu (n=7).` Prices in millions with one decimal, comma, suffix `tr`.
  Nhà Tốt line says "giá chào, gồm tin đã gỡ".

## 5. Files Codex may change

`market_cells.py` (new), `scripts/build_market_cells.py` (new), `renter_rules.py` (`edit_page` only),
`webapp/api_renter.py` (`get_request` only), `renter_text.py` (only if a label needs the client-text map),
`db/__init__.py` (no change expected). **Do not touch**: `market.py`, `webapp/share.py`, `webapp/static/`,
`feat_renter*.py` UI layout, `renter_schedule.py`, anything under `tests/acceptance/`.
No new screen, no CSS/JS.

## 6. Edge cases

- Studio row with a bedroom number of 1 -> still bedroom 0 (M7).
- Same price twice in a cell is two points (prices are not de-duplicated, only listings).
- Newest cluster row is out of the price band -> the cluster is dropped, the older row does not stand in (dedup first).
- A source with zero rows: `as_of = None`, row `enough: false`, `n = 0`.
- Request with `bedrooms` as a list or `accepted_bedrooms: ["studio", 1]`: one pair per count (Q1).
- Request area is a ward or `Hội An`/`Hòa Vang` not in the 7: ignored; none recognised -> incomplete.
- Store older than the sources: `basis.built_at` is returned so the caller can show the age.

## 7. Manual check (after the tests pass)

1. Run the build script on the real stores; check `rows_read` equals `SELECT COUNT(*)` of each source.
2. Open one request in the mini app edit page API (`/api/renter/request/<id>`): two rows per pair, dates differ.
3. Pick the cell "2PN Hải Châu" and compare the Facebook median to a hand query on `listings` for the last 30 days
   before 2026-10-25.
4. A cell with few listings (villa Liên Chiểu): both rows say "chưa đủ dữ liệu" with n.
5. Rename the two source DBs; the API still answers.

## 8. Questions for the owner (not decided here; defaults in brackets are what the tests assume)

- Q1. (answered, section 10) One pair per district x bedroom combination.
- Q2. Is day 30 inside the window? [No: 30 calendar days including the newest day, `days_before < 30`; not tested.]
- Q3. (answered, section 10: yes) Add `within_budget` (how many cell listings are at or under the renter's budget, from S3b "nới lên 9tr mở ra Y
  căn")? [Yes, count only, enough rows only.] Dropping it removes one key and one test.
- Q4. (answered, section 10) `4+` is its own cell. Still open: request property type `studio`: [treated as bedroom 0
  with no type filter; not tested.]
- Q5. RID studio text: [title + excerpt only; 98 of 33,652 non-studio-typed rows mention "studio" in the excerpt and
  would move to cell 0; `full_text` not read, 103 more]. Nhà Tốt asks the same of description.
- Q6. RID rows with `district_std` NULL (2,859 = 8.5% of kept rows): [dropped; not recovered from the raw `district`
  column or from the text].
- Q7. Time zone of `posted_at` (text without zone): [read as Vietnam time].
- Q8. Store the finished percentiles per cell instead of price points? [No: points, because the `4+` cell and "any type" need
  them; the points are anonymous.]
- Q9. Nhà Tốt line label "giá chào": the removed ads are counted (D3) so the line is not "what rented"; [wording
  says "giá chào, gồm tin đã gỡ"].
- Q11. `as_of` is the newest row of the whole source table, even a row later dropped (bad price, duplicate): it measures
  how fresh the scrape is. [Yes; tested.] Alternative: newest kept row.
- Q10. Where the bot shows these lines (S2 card, S3b card) is the next round; this round only gives the sentence.

## 9. Acceptance tests (run only this folder)

`python -m pytest -q -p no:cacheprovider tests/acceptance/mkt30` with `BOT_DB_PATH` on a temp file. Counts are in
section 10 once run. Fake source DBs are built from the real table definitions (copied schema only, no data); expected
numbers are hand-computed literals in the test file. Harness: `mkt30_harness.py`.

| Test | Rule |
|---|---|
| test_two_rows_two_sources_in_fixed_order | M1 |
| test_each_row_counts_and_percentiles_match_the_hand_numbers | M2 |
| test_each_row_has_its_own_as_of | M2/M3 |
| test_window_runs_to_each_sources_own_newest_day_not_to_today | M3 |
| test_window_edges_29_days_in_31_days_out_facebook / _nhatot | M3 |
| test_nine_listings_is_missing_ten_is_enough | M4 |
| test_missing_row_has_no_numbers_and_says_so | M4 |
| test_missing_cell_does_not_borrow_from_another_cell | M4 |
| test_nhatot_deleted_ads_are_counted | M5 |
| test_nhatot_confirmed_cluster_counts_once_with_the_newest_row | M5 |
| test_facebook_duplicates_are_not_counted | M6 |
| test_facebook_and_nhatot_are_not_deduplicated_against_each_other | M1/M5/M6 |
| test_studio_by_type_or_by_word_goes_to_cell_zero | M7 |
| test_unknown_bedrooms_without_studio_word_is_in_no_bedroom_cell | M7 |
| test_price_band_edges | M8 |
| test_listing_without_district_is_in_no_district_cell | M9 |
| test_district_spellings_are_one_key | M9/M10 |
| test_request_without_known_district_or_bedrooms_is_incomplete | M10 |
| test_two_districts_by_two_bedroom_counts_give_four_pairs_in_request_order | M10/Q1 |
| test_several_districts_give_one_pair_each_not_a_union / test_several_bedroom_counts_give_one_pair_each_not_a_union | M10/Q1 |
| test_four_plus_is_its_own_cell_three_is_exactly_three | M10/Q4 |
| test_property_type_filters_each_source_by_its_map | M10 |
| test_budget_counts_listings_at_or_under_the_limit | M10 |
| test_store_and_answer_contain_no_link_phone_image_or_id | M11 |
| test_api_row_has_exactly_the_allowed_keys | M11/M15 |
| test_build_does_not_write_the_sources_and_basis_matches | M12 |
| test_runtime_reads_only_the_store | M12 |
| test_missing_store_is_a_safe_default | M12 |
| test_fake_schema_matches_the_real_schema_when_reachable | harness guard |
| test_request_api_carries_market_with_hand_numbers | M13 |
| test_bot_sentence_and_web_field_are_the_same_function | M13 |
| test_text_vi_shows_both_dates_and_says_asking_price | M4/M13 |
| test_share_page_numbers_do_not_change | M14 (guard, green today) |

## 10. Owner answers (Khanh, 2026-11-02)

Answered before the tests (D1-D8 above): two separate lines per cell, one per source, each with its own newest day;
removed Nhà Tốt ads are counted (asking price); studio = a listing that carries the word "studio"; a cell with
n < 10 says "chưa đủ dữ liệu" with n and shows no number.

Answered on section 8:
- Q1: ONE PAIR PER COMBINATION district x bedroom count, no union. 2 districts x 2 counts = 4 pairs = 8 rows, stable
  order = request order. API `market` is a list of pairs, each naming its district and bedroom count; the Vietnamese
  text groups lines the same way.
- Q3: yes, `within_budget` stays.
- Q4: `4+` is its own cell: cell 3 is exactly 3 bedrooms, cell 4+ is 4 or more.
- Q6: listings without `district_std` are dropped, not rescued.
- Q2, Q5, Q7, Q8, Q9, Q10, Q11 and the open part of Q4 (request type `studio`): the coordinator applied the defaults
  written in section 8 (the owner did not answer them).

### Studio (Khanh 3/11): số phòng ghi rõ thì giữ
Replaces the studio rule M7 above (measured on real data: the old rule put 926 Facebook listings in the Hải Châu
studio cell where the studio type alone gives 85, and moved Nhà Tốt 1-bedroom from 397 to 304). New rule: a listing
with a written bedroom number >= 1 keeps that bedroom cell even if the word "studio" appears. It goes to the studio
cell only when: RID `property_type = 'studio'` (type wins), or the bedroom number is empty or 0 AND the word "studio"
is in the title or the opening text (RID: `title`, `excerpt`; Nhà Tốt: `title`, `property_subtype`). Long text is not
read: no Nhà Tốt `description`, no RID `full_text`. Tests: `test_listing_with_a_bedroom_number_keeps_its_cell_even_
with_the_word_studio`, `test_studio_word_only_in_a_long_text_does_not_make_a_studio`, and
`test_studio_by_type_or_by_word_goes_to_cell_zero` (rewritten: Nhà Tốt rows now by title/subtype only, a 0.0 bedroom
number accepted).
