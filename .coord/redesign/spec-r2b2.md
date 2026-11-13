# REDESIGN R2b-2 spec (Claude Opus, 05-06/11/2026, base main 77b9089; builds after R2b-1 is merged; revised after G12)

Scope: outline items 5a (status counts on the Quản lý căn chips), 5b (send items carry the listing summary fields), 5c (listing activity line), the bot list of open clients with match counts (R2a Q5), and the fix of the flaky R1 skeleton test (done in round 0, section 6).

## 0. Running the acceptance
`tests/acceptance/redesign/test_redesign_r2b2.py` has 17 tests (14 + 3 for section 4b). It **runs by default** and skips at module level only when `R2B_ROUND=1`, the flag of the R2b-1 lane. The R1 test of section 7 skips the same way. Once R2b-2 is merged the flag means nothing. Codex must not edit these tests or the render helpers (R21). Run without the flag:

    python -m pytest tests/acceptance/redesign -q --no-header -p no:cacheprovider

Measured on 77b9089 (no flag): r2b2 has 13 red, all AssertionError for the missing feature, and 1 green on purpose: `test_db_package_never_imports_the_webapp`.

Typical reasons for the reds:
- counts equal the whole inventory, and there is no status_group_counts;
- the chip shows no number;
- the send item lacks bathrooms;
- `listing_summary_fields`, `send_item_specs_vi` and `listing_activity` are missing;
- the matches row shows only "2PN";
- the bot open-clients screen is empty, and the menu has no button.

A scratch reference implementation (outside the repo) makes everything green.

Also run before submitting (R26), without the flag: all of `tests/acceptance/redesign/` and every test that names:
- `db/webreads.py`, `db/send_rules.py`, `db/listing_rules.py`;
- `webapp/api.py` listing_summary / get_listings / listing_detail / send listings;
- `feat_sendclient.py`, `feat_menu.py`, `feat_clients.py`, `bot.py` callback routing;
- `pages-listings.js`, `pages-more.js`, `ui2.js`.

## 0b. Layers (R24)
- Logic lives in domain functions. api.py and the bot call them through the module object at call time. The spy tests patch:
  - `db.listing_status_counts`;
  - `db.listing_rules.status_group_counts`;
  - `db.listing_rules.listing_summary_fields`;
  - `db.send_rules.send_item_specs_vi`;
  - `db.listing_rules.listing_activity`;
  - `db.today.open_clients_for`;
  - `db.matching.client_match_count`.
- **`db/` never imports webapp modules** and never puts `webapp/` on sys.path (guard test).
- Do NOT touch `db/__init__.py`. Extend `db/webreads.py` itself; `db.listing_status_counts` is already re-exported.
- R25: keep untouched main lines.

## 1. 5a status counts follow the search
- `GET /api/listings` `status_counts` (raw status mapped to count, deleted excluded) counts the listings matching the current q and the other filters (bedrooms, pets, ...) with the status filter dropped. Picking a chip does not change the numbers.
- Reuse `db.listing_status_counts`: extend it with an optional keyword such as `listing_ids=`, and have api call it through `db.` at call time.
- New `status_group_counts` {active, waiting, inactive, rented}. It comes from **`db/listing_rules.py` `status_group_counts(status_counts)`**, using the same groups as `search_listings`:
  - active = submitted / uncertain / active;
  - waiting = draft / pending_info;
  - inactive = rented / negotiating / deposited;
  - rented = rented.
- For every group g, `status_group_counts[g]` equals the `total` of the same search with `status=g`. The test inventory holds every status, negotiating, deposited and pending_info included.
- Front: the quick chips "Còn trống" (active) and "Đã thuê" (rented) print the number from `status_group_counts` in the chip hint (`UI.chip(label, {hint})`). The browser never counts.

## 2. 5b send items carry the summary fields
- **Move the summary computation into `db/listing_rules.py` `listing_summary_fields(row, *, photo_token=None, viewer_id=None)`**. It returns `bathrooms, area_m2, status, availability, street, ward, photos` (photo entries {id, web_url, thumbnail}).
- `webapp/api.py` `listing_summary` and `db/send_rules.py` `_send_listing_item` both call it through `listing_rules.` at call time (spy test). Neither keeps its own formula.
- Send items also carry `photo` = the first photo's browser URL. Today the code reads `url`, which never exists, so photo is always None.
- Front, Căn hợp với khách (`pages-more.js` `/clients/:id/matches`): rows show bedrooms, bathrooms ("WC") and area ("m²") as `.tn-sp` specs, plus the photo `img.tn-th`, like `UI.listingRow`.
- Bot = web:
  - new `send_rules.send_item_specs_vi(item) -> str` (e.g. "2PN · 3WC · 61m²");
  - the bot picker builds its rows from the same send items (same ids, same order as `/api/send/listings`) and prints this specs line for each visible listing, calling the function through the module;
  - at most 6 buttons per message.

## 3. 5c listing activity on the detail
- Domain: `db/listing_rules.py` `listing_activity(broker_id, listing_id) -> {"sent_count", "page_views", "viewing_count"}`.
  - **sent_count**: share pages of this broker whose `listing_ids` contain the listing. Expired pages and pages with `cancelled_at` set are included, because the send happened.
  - **page_views**: the sum of `view_count` over those pages. `view_count` is NOT NULL in the schema; a page never opened adds 0. A page with several listings counts its full views for each of them.
  - **viewing_count**: viewings of this broker whose `listing_id` is the listing or whose `listing_ids` contain it, with status != cancelled. One viewing naming the listing in both fields counts once.
  - Another broker's listing, pages or viewings give zeros.
- API: `GET /api/listing/<id>` adds `activity` (called via `listing_rules.listing_activity` at call time).
- Front detail: one `.tn-activity` block (mock group "Hoạt động") showing the three numbers in that order. The display when all three are 0 is not tested; the default is to hide the block.

## 4. Bot list of open clients (R2a Q5)
- Callback `openclients:<page>`. The header carries the total ("Khách cần căn · N").
- At most 3 client buttons `send2client:start:<cid>` per message; the next page is "➡️ Xem thêm" `openclients:<page+1>`. At most 6 buttons per message.
- Order and set = `db.today.open_clients_for(broker_id)`, call-backs first. This is the same list as /api/today open_clients, which caps at 10.
- Each line shows the client name and "N căn hợp", with N = `db.matching.client_match_count` (== the matches header). When N is 0, no count is printed.
- Entry: `feat_menu.clients_menu_keyboard()` gets a button with callback `openclients:0` (at most 6 buttons).

## 4b. Three spec slots on every listing row (owner decision 06/11)
- `UI.listingRow` (`ui2.js`, used by Quản lý căn, the Chọn để gửi mode and Căn hợp với khách) always prints exactly three `span.tn-sp` in this order: bedrooms, WC, area.
- A present field shows as today (icon + value; "WC"; " m²").
- A missing field keeps its icon, gets the class `tn-sp tn-sp--none` and the text "?" in place of the value.
- `.tn-sp--none` lives in `app2.css` and is dimmed with the muted token (`var(--c-muted)`), never a hex code.
- Purpose: rows line up, and the broker is reminded to fill the field.
- Tests: `test_listing_rows_always_show_three_spec_slots_on_quan_ly_can`, `test_matches_rows_always_show_three_spec_slots`, `test_missing_spec_slot_is_dimmed_by_a_token`. Red on 25dc18b (only the present slots are printed; no `.tn-sp--none` rule). No R1 test checks that a missing spec is hidden, so R1 is unchanged.

## 5. Latency gate (thresholds fixed before measuring)
- Script: Codex writes it under `.coord/redesign/` and runs it on base 77b9089 and on the branch.
- Data: temp DB only (never the real DB). One broker with ≥ 30 listings, ≥ 20 clients, ≥ 50 share pages and ≥ 10 viewings referencing those listings.
- Measure `api.get_listing(broker, lid)` for 10 listings: 5 warm-up calls, then 30 timed calls each (`time.perf_counter`). Also time 30 calls of `api.get_listings(broker, q=...)` with a status filter.
- Pass:
  - listing detail: p50 increase ≤ 40 ms and p95 on the branch ≤ 300 ms;
  - get_listings: p95 increase ≤ 50 ms.
- Report base and branch p50/p95 and the data sizes.

## 6. Flaky R1 test (done in round 0)
- Test: `test_redesign_r1.py::test_list_loading_skeleton_uses_row_shape`.
- Cause: it used a fixed 400 ms wait. index.html loads 17 scripts in sequence before the app starts, so the skeleton was sometimes not drawn yet.
- Fix: it now:
  - waits for `[role="status"] .tn-cr--sk` (up to 10 s);
  - polls up to 3 s until the held `/api/listings` request is seen;
  - asserts that no loaded row exists and that there are ≥ 3 row-shaped skeletons.
- Result: 10 runs in one pytest process, 10 passed.

## 7. R1 test updated for R2b (round 0, by Claude)
- Test: `test_redesign_r1.py::test_list_shows_no_number_without_an_api_field`. It skips when R2B_ROUND=1.
- New rule: the chips may show numbers, but only values of the API field `status_group_counts`, and the "Còn trống" chip shows its count. The segmented control shows no number.
- It is red on 77b9089 and turns green with this lane.

## Chờ chủ dự án duyệt (defaults used until decided)
1. Chip numbers are counted with the other filters applied; only the status filter is ignored.
2. Activity:
   - expired and cancelled pages count as sends;
   - cancelled viewings do not count;
   - a page with several listings counts its views for each listing.
3. When all activity numbers are 0, the block is hidden (not tested).
4. Bot open clients: 3 per page, entry from the "Quản lý khách" menu, and the client button opens the send picker.
