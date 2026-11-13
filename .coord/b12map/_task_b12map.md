# B12MAP - approximate-location map for a listing (final spec for Codex, round 1)

ACCEPTANCE: .coord/b12map/test_b12map.py (copy to tests/acceptance/b12map/ before round 1). Rule R21: do not edit it.
Read first: D:\TrueNest\codex_rules.md (R1-R26), repo CLAUDE.md (colors only through tokens.css, no CDN, four UI states).
Owner decisions: memory project-map-decisions-19-10 (19/10 + "Bo sung 29/10" Q1-Q8 + "Popup 29/10 lan 2"). B12 starts only AFTER B7 is committed (never in parallel). Draft with measurements: .coord/b12map/spec-draft.md.
Never open the real broker_bot.db. Never download OSM tiles in tests or while developing: tests replace map_render.http_get.

## 1. What the owner decided (each point has a test, see section 9)
1. Level rule: building in catalog with coordinates -> ring 200 m; else street -> 300 m; else ward -> 1000 m.
2. Only the old district (or a ward without coordinates, a commune) -> NO map, and the broker sees a hint: an apartment/studio is asked for the BUILDING NAME, a house/villa for the STREET (popup 29/10). The hint raises the score only through the existing quality_rows (no new row, no new points).
3. Location the bot only guessed (guessed_fields holds district or ward) -> NO map until the broker confirms.
4. /s/ shows exactly the level the listing has (a street ring stays a street ring; never downgraded to ward). /s/ HAS a Google Maps button on the rounded ring center (popup 29/10).
5. Base map = OSM tiles fetched on demand, own User-Agent, tile cache, attribution "(c) OpenStreetMap contributors" (use the real (c) sign).
6. Old listings are drawn slowly after the 03:00 VN backup job, with a cap per night.
7. The bot never sends the map. Only mini app detail and /s/.
8. Google Maps button opens the rounded ring center.
9. Failure to fetch tiles never blocks saving a listing.
10. Scope (popup 29/10): every listing except status "deleted" is drawn (rented, expired, uncertain included). Images stay on this machine (photo dir), never R2. Caps: 5 listings per 5 minutes, 40 per night.

## 2. New and changed files, with layer (R24)
New:
- map_geo.py            DOMAIN, pure, no network, imports nothing from telegram or webapp. Level rule, center, key, hint, Google URL.
- map_render.py         INFRA. Only place that touches the network (http_get) and Pillow. Tiles, ring, attribution, file store.
- map_service.py        DOMAIN/orchestration. refresh one listing, batch, payload builders for mini app and /s/. No telegram, no HTTP handler.
- feat_maps.py          BOT UI/JOB layer. Two thin async job wrappers (to_thread -> map_service). No rule inside.
Changed:
- db/listings.py        new set_listing_map and list_listings_for_map (also export in db/__init__.py, same pattern as update_listing).
- webapp/api.py         listing_detail(row) adds "map" and "map_hint". listing_summary unchanged.
- webapp/share.py       _facts adds the map payload, _detail renders the block. webapp/share_text.py gets the label and attribution map keyed by language (R13).
- bot.py                register_jobs adds two jobs.
- webapp/static/v2/pages-listings.js (+ ui2.js and tokens.css only if needed): detail page block, four states (loading, no map = block hidden, image error = block hidden, 401 as the page already does). Colors only through tokens.css. Block sits below the specs grid, never pushes price + contact out of the first view at 390 px.
NOT changed: bot.py handlers, feat_sendclient.py, schema.quality_rows (no new quality row, no new points), photos column, listing_photos.py, webapp/server.py (/media serves the file already).
R25: callers of db.update_listing, listing_detail, _facts must stay byte-identical when no map exists.

## 3. map_geo.py (names the tests call)
LEVEL_RADIUS_M = {"building": 200, "street": 300, "ward": 1000}
COORD_DECIMALS = 3   (about 110 m; the only precision stored or exposed)

load_catalog() -> dict with keys: "admin_units" (list of dicts name,type,lat,lon), "streets" (name,aliases,lat,lon),
  "projects_buildings" (name,aliases,lat,lon), "ward_districts" ({ward name: [old district names]}, from data/danang_ward_map.json new_unit -> old_districts).
  Source files: data/danang_locations.json and data/danang_ward_map.json. Cached.
resolve_map_target(parsed, *, catalog=None) -> dict or None. Dict keys: level, lat, lon (already rounded), radius_m.
  catalog=None means load_catalog(). Tests pass a small synthetic catalog of the same shape.
  Order:
  0. If "district" or "ward" is in parsed["guessed_fields"] -> None (whole function, no level is tried).
  1. Building: key = locations._norm(building_name). Candidates = catalog projects_buildings whose normalized name or alias equals key,
     that have lat and lon, and whose name is not junk (locations._is_junk_name). Exact equality only, never substring or fuzzy.
     One candidate -> building. Several: if all lie within 300 m of the first, use the first; otherwise ambiguous -> go to step 2.
  2. Street: name = parsed["street"] with leading house-number tokens removed (a token is leading when it contains a digit, e.g. 45, 12A, K12/3, 5/7)
     and with the road prefix removed (locations._strip_road_prefix on the normalized text). Empty name -> go to step 3.
     Candidates = catalog streets whose name or alias gives the same key through the same function and that have lat and lon.
     0 candidates -> step 3. 1 candidate -> street. Several (same name in several districts, see data/street_district_conflicts.json):
       reference points = the ward's coordinates when parsed["ward"] is a catalog ward with coordinates; else, when only a district is known,
       the coordinates of every ward whose ward_districts list contains that district (compare the point nearest to the candidate).
       Choose the candidate nearest to a reference point if it is within 6000 m; otherwise ambiguous.
       No reference point: all candidates within 3000 m of each other -> the first; otherwise ambiguous.
       Ambiguous -> step 3 (never guess).
     Street ring is not used when the street is only an alley number such as "Kiet 12" with no catalog match (it simply has no candidate).
  3. Ward: parsed["ward"] equals (normalized) an admin_unit of type "ward" with lat and lon -> ward.
     The old district is never looked up as a ward: district "Hai Chau" with no ward must NOT use the ward named Hai Chau.
  4. Otherwise None.
round_center(lat, lon) -> (round(lat,3), round(lon,3)).
map_src_key(target) -> "level:lat:lon:radius" using the rounded values, for example "street:16.055:108.242:300". None target -> None.
google_maps_url(target) -> "https://www.google.com/maps/search/?api=1&query=<lat>,<lon>" with the rounded values.
map_hint(parsed, *, catalog=None, quality_rows=None) -> None or dict:
  - resolve_map_target is not None -> None.
  - "district" or "ward" in guessed_fields -> {"kind": "confirm_area", "text": <Vietnamese, contains "xác nhận">}.
  - property_type apartment or studio: if building_name is empty -> {"kind": "add_building", "field": "building_name",
    "points": <max of the row with field "building_name" in the given quality_rows, 0 when absent>, "text": <Vietnamese, contains "toà" or "tòa">}; else None
    (a building typed but not in the catalog: nothing more to ask; a street typed but not found does not stop the building hint).
  - any other property_type (house, villa, and, as an assumption, room / missing type): if the street name (after the house-number strip) is empty ->
    {"kind": "add_street", "field": "street", "points": <max of the row with field "street", 0 when absent>, "text": <Vietnamese, contains "đường">}; else None
    (street typed but not found: no hint; a house number alone counts as empty).
  The hint adds NO points and changes NO score. "points" only repeats what the existing quality function already awards for the street row
  (measured on main 52859c8: building_name row = 7 points for apartment/studio; street row = 10 points for house/villa only); the text must not promise more than that row gives and must not mention a number when points is 0.
  Where it is shown: in the broker detail payload only (listing_detail "map_hint"), in the Vi tri (location) block of the mini app detail page. Never on /s/.

## 4. map_render.py
OSM_ATTRIBUTION = "\u00a9 OpenStreetMap contributors"
USER_AGENT = "TrueNestAssistant/1.0 (listing map; contact via the TrueNest bot)"   must contain "TrueNest", must not be a library default.
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
ZOOM = {"building": 17, "street": 16, "ward": 14};  IMAGE_SIZE = (640, 400);  TILE_DELAY_S = 0.3 (before every network request except the first of a render)
http_get(url, headers, timeout) -> bytes. The ONLY network call. Raises on any failure, including HTTP status != 200 and 429.
  Always called as the module global (tests replace map_render.http_get). Always passes headers={"User-Agent": USER_AGENT}.
_sleep(seconds): module-level wrapper of time.sleep (tests replace it).
fetch_tile(z, x, y) -> bytes or None. Disk cache under <photos.get_photo_dir()>/_tiles/z_x_y.png, reused while younger than 7 days (OSM policy). None on failure.
render_map_image(target) -> PNG bytes or None. Builds the 3x3 tile block around the center (at most 9 tiles, fewer if cached), crops IMAGE_SIZE centered
  on the target center, draws a ring of the target radius_m (meters per pixel = 156543.03392 * cos(lat) / 2**zoom), outline at least 3 px, a color
  distinct from the base map, and draws OSM_ATTRIBUTION as text in the bottom-right corner on a light box. Any exception or missing tile -> None (never raises).
store_map_image(png_bytes, src_key) -> "/media/<name>" where name = sha256(src_key).hexdigest()[:32] + ".png", written in photos.get_photo_dir().
  The name matches photos.is_safe_local_photo_name so the existing /media route serves it. Same key -> same file (reused). No .thumb.jpg, no R2 upload.
Cache by rounded coordinates: two listings with the same src_key share one file and one set of tile requests.
Tile policy (operations.osmfoundation.org/policies/tiles): no bulk download, own User-Agent, attribution, keep tiles at least 7 days.

## 5. Storage: parsed.map, never the photos column
parsed["map"] = {"url", "level", "lat", "lon", "radius_m", "built_at", "src_key"}  (lat, lon rounded).
It is not in the photos column, not counted by listing_rules.listing_photo_count, not in schema.quality_rows, not in "photos"/"photo_urls" of any payload.
db.set_listing_map(listing_id, map_dict_or_None, path=None): writes only the "map" key inside the parsed JSON (read-modify-write in one transaction, or json_set),
  does NOT change updated_at, confirmed_at or any other column (a map write must not look like a broker edit or trigger the stale-edit 409 of DATALOSS).
db.list_listings_for_map(path=None) -> rows (id, parsed, status, updated_at) for every status except "deleted", newest updated_at first.

## 6. map_service.py (names the tests call)
TICK_LIMIT = 5, NIGHTLY_LIMIT = 40 (listings per run).
refresh_listing_map(listing_id, *, catalog=None, path=None) -> {"status": ..., ...}, never raises. status values:
  "skipped"   no target (district only, guessed, nothing). Also removes an old parsed.map if there is one.
  "unchanged" stored map.src_key equals the current key and the file exists in the photo dir. No network.
  "drawn"     rendered (file with the same key already on disk is reused without network), set_listing_map written.
  "failed"    render_map_image returned None. A stored map whose key is now different is removed (never leave a wrong ring); retried by the next batch.
  Missing listing -> {"status": "missing"}.
run_map_batch(limit, *, catalog=None, path=None) -> {"drawn": n, "failed": n, "unchanged": n, "skipped": n}.
  Takes list_listings_for_map() rows whose current key differs from stored parsed.map.src_key (or stored file missing), up to `limit` rows that need a network or file
  write (rows with status skipped/unchanged do not use the limit), newest first.
  This is how "redraw when the location changes" works: comparing keys, no hook inside the save path. Saving a listing (bot, web, db.update_listing*) never calls the network.
broker_map_payload(row, *, catalog=None) -> dict or None. Used by webapp/api.listing_detail ("map"):
  {"url", "level", "label": "Vị trí gần đúng", "attribution": OSM_ATTRIBUTION, "maps_url": google_maps_url(target), "radius_m"} - no "lat", "lon" keys.
  Returns None when there is no current target OR the stored map.src_key differs from the current key OR the file is missing (a stale ring is never shown).
public_map_payload(row, lang="vi", *, catalog=None) -> dict or None. Used by webapp/share.py: {"url", "level", "label", "attribution", "maps_url"} - maps_url = google_maps_url(target) (rounded center, popup 29/10); no lat/lon keys.
  Same freshness rule. label from a client-text map keyed by language: vi "Vị trí gần đúng", en "Approximate location", ko "대략적인 위치", zh "大致位置", ru "Примерное расположение"; unknown language -> en. webapp/share_text.py also holds the button label "open_maps": vi "Mở Google Maps", en "Open in Google Maps", ko "Google 지도에서 열기", zh "在 Google 地图中打开", ru "Открыть в Google Maps".
Layer note: these are domain functions; webapp/api.py and webapp/share.py only call them and render.

## 7. Presentation
Mini app detail (api.listing_detail): "map" = broker_map_payload(row), "map_hint" = map_geo.map_hint(parsed, quality_rows=...). Page block: image, label, attribution line,
  button "Mở Google Maps" (opens maps_url, only when map exists), the hint line when map_hint exists (add_building / add_street / confirm_area). Four states as CLAUDE.md rule 13.
/s/ (webapp/share.py): inside the detail section of each listing with a public map: an <img class="map" src="/media/<name>.png" data-map-level="<level>" loading="lazy">,
  the label and the attribution as visible text (escaped), and a Google Maps anchor (href = maps_url, target="_blank" rel="noopener noreferrer", label in the page language). The only coordinate text in the HTML is the rounded center inside that href (no more than 3 decimals, no data-lat/lon attributes). The hint ("map_hint") is never rendered on /s/. Not in the photo gallery, not in the photo counter "1/n".
Bot: nothing changes (Q7). No map in any bot message or outbox row.

## 8. Jobs (feat_maps.py, bot.py register_jobs)
map_tick_job(context=None): every 300 s, name "map_tick", runs run_map_batch(TICK_LIMIT) in asyncio.to_thread, catches and logs every exception.
map_nightly_job(context=None): run_daily at a Vietnam-time between 03:00 and 04:00 (use 03:30 VN, vntime.VN_TZ), name "map_nightly", run_map_batch(NIGHTLY_LIMIT), catches and logs every exception.
At most 9 tile requests per drawn listing, 0 when cached; TILE_DELAY_S spacing; so a night of 40 listings is at most 360 requests, normally far fewer through the key cache.
The 17 real listings and the 10 RID test listings are not touched by tests; the first real run is the owner's gate (section 10).

## 9. Rule -> test (R10, R19). Test names in test_b12map.py
Q level rule: test_a1..test_a10, test_a14_*   Q1 district only: test_a9, test_c6   Q2 guessed: test_a10, test_c5
Q3 /s/ level: test_d2, test_d3   Q4 radii: test_a1, test_a5, test_a8   Q5 tiles: test_b1, test_b2, test_b3, test_b6
Q6 batch/cap: test_c8, test_c9   Q7 bot: test_c11 (code scan)
Q8 Google URL: test_a12, test_c1, test_d1, test_d5 (/s/ too)   not counted as photo/quality: test_c2   failure never blocks save: test_b4, test_c3
OSM attribution: test_b3, test_c1, test_d1, test_d5   User-Agent: test_b1   stale ring never shown: test_c4, test_d6

## 10. Mutation list (R5): break the product function, the named test must go red
M1 map_geo.resolve_map_target ignores guessed_fields -> test_a10, test_c5
M2 resolve_map_target accepts substring building match -> test_a2
M3 resolve_map_target uses the old district as a ward name -> test_a9
M4 street choice ignores ward/district reference (always first) -> test_a6, test_a14_duplicate_street_name_uses_the_ward_in_the_real_catalog
M5 LEVEL_RADIUS_M building/street swapped -> test_a1, test_a5
M6 round_center returns 5 decimals -> test_a11, test_c1 (maps_url), test_d1
M7 map_render.USER_AGENT replaced by "python-requests/2.0" -> test_b1
M8 render_map_image does not draw attribution -> test_b3
M9 fetch_tile ignores the disk cache -> test_b2
M10 render_map_image lets the exception out -> test_b4
M11 store_map_image name not 32 hex -> test_b5
M12 set_listing_map bumps updated_at -> test_c7
M13 broker_map_payload skips the src_key freshness check -> test_c4, test_d6
M14 map written into the photos column -> test_c2
M15 run_map_batch ignores limit -> test_c8
M16 public_map_payload includes lat/lon (or an unrounded maps_url) -> test_d5, test_d1
M17 refresh_listing_map calls the network when the key is unchanged -> test_c1b
M18 register_jobs does not register map_tick / map_nightly -> test_c9
Added in round 0b (G12), each with the test that must go red:
M19 map_hint asks the street for an apartment (or the building for a house) -> test_a13, test_c6, test_c6a
M20 public_map_payload / /s/ drops maps_url (no Google button on /s/) -> test_d5, test_d1
M21 run_map_batch skips status rented/uncertain -> test_c8c
M22 run_map_batch counts skipped rows against the limit, or is not newest-first -> test_c8d
M23 TICK_LIMIT / NIGHTLY_LIMIT other than 5 / 40 -> test_c8
M24 refresh_listing_map keeps an old ring after "failed" or "skipped" -> test_c8f
M25 fetch_tile keeps tiles longer than 7 days -> test_b2b
M26 ring radius ignores LEVEL_RADIUS_M or zoom (wrong size in pixels) -> test_b3
M27 a map module imports R2 / the bot sends a map -> test_c11
Rules without a mutation line above: Q1/Q2/Q3 -> M1, M3, M19; Q5 zoom per level -> test_b1; stale file -> test_c8g.

## 11. Files Codex edits and R26 near-test files
Edit: map_geo.py (new), map_render.py (new), map_service.py (new), feat_maps.py (new), db/listings.py, db/__init__.py, webapp/api.py, webapp/share.py, webapp/share_text.py, bot.py, webapp/static/v2/pages-listings.js (+ ui2.js, tokens.css if needed).
R26: for every changed file search tests/ for its module name and run all those files in one pytest call. Expected near-tests include: tests/test_daily_backup.py (bot.register_jobs), tests mentioning
share.py / render_share_page / listing_detail / list_broker_listings / db.update_listing, tests of pages-listings.js (node), tests/test_api_reads.py, tests/acceptance/send_share_link, tests/acceptance/groupb, dataloss.
Run each touched test file alone with BOT_DB_PATH on a temp file (R3). Run scripts/dev/pregate.py (R20).

## 12. Assumptions the tests make (status after the owner decisions of 29/10)
Decided by the owner (popup 29/10, replaces the earlier open questions 1, 4, 6, 8):
1. /s/ HAS a Google Maps button on the rounded center (test_d1, test_d4, test_d5). The "no coordinates on /s/" rule means no coordinate more precise than 3 decimals.
4. Drawn scope: every status except deleted, rented included; caps 5 per 5 minutes and 40 per night (test_c8, test_c8c, test_c8d).
6. Map images stay on this machine, no R2 (test_b5, test_c11). Backup and R2 migration are out of scope.
8. Hint when only the district is known: apartment/studio is asked the BUILDING NAME, house/villa the STREET; points come from the existing quality_rows (building_name 7, street 10), no new points (test_a13, test_a13a, test_c6, test_c6a).
Kept as assumptions, approved by the coordinator 29/10 (điều phối duyệt 29/10):
2. Guessed district/ward but a catalog building typed: no map at all until the broker confirms (rule 0 of resolve_map_target; test_a10, test_c5, test_d7).
3. With no area at all (not even a district) the same hint as district-only is shown (an area-less listing is the same case: no target); other property types (room, missing type) get the street hint with points 0 (not tested).
5. A map write does not change updated_at (protects the 409 stale-edit rule; test_c7).
7. Catalog streets are one point each; very long roads fall to the ward ring by the ambiguity rule. The share of real listings per level is NOT measured (real DB never opened).
9. ko/zh/ru label wording (and the Google button label) is the spec author's, not reviewed by a native speaker.
Q7 (bot never sends the map) is checked by a code scan, test_c11.
