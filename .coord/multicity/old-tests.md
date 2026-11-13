# MULTICITY1: old tests

Counts below were measured on dcc232c. Main moved (21604db, 568 tracked files in tests); the numbers are history, not a target. Compare against a run of your own base commit.

Measured on a throwaway prototype of the spec built on dcc232c: full tests/ folder, 4 workers, 6030 passed, 1 red, 40 xfail, 266 subtests, 28 minutes 46 seconds. The prototype is 12 product files (11 edited, 1 new), +170/-82 in the edited files. The one red was then sorted below.

## A. Old tests that must change

None. The lane changes no string, no screen and no API shape, and the prototype needed no old test edited. If an old test goes red under your code, your code differs from the design: fix the code, do not edit the test (R2).

## B. Must stay unchanged

Everything. 259 test files name a Da Nang district (1,489 lines, 234 of them assert lines in 74 files) and 20 name Da Nang itself (49 lines). None is touched in this lane. Moving these to a second city is level 2 work.

The data files stay where they are: 8 test files open data/*.json by path and tests/test_write_routes_more.py reads git show HEAD:data/locations.json. Moving a data file breaks them; that is why the registry maps a name to today's path.

## C. Red in the prototype, not related (1 test)

tests/test_share_page.py, SharePageHTTPCase, test_old_relative_target_resolves_to_missing_route: WinError 10053 connection aborted, under load. Run alone it passed on the prototype and on main (1 passed each). Treat it as a load flake unless it fails alone.

The full suite ran while other sessions used the machine. Compare your red list with main before calling anything new.

## D. R26 list: run all of these in one pytest call before reporting

Changed file, then the tests that reach it. The list comes from a search of import lines at dcc232c; also run your own search as R26 says.

- locations.py (11 files import it directly, 32 name it): git grep -l locations -- tests
- client_request.py (17 import, 28 name): git grep -l client_request -- tests
- listing_ai.py (6): git grep -l listing_ai -- tests
- buildings.py (2 name it), map_geo.py (1), normalize.py (1): git grep -lE "buildings|map_geo|normalize" -- tests
- db/matching.py (42 import, 55 by the wider pattern): git grep -lE "matching" -- tests
- db/core.py, schema: the 22 test files that read PRAGMA table_info or sqlite_master, git grep -lE "PRAGMA table_info|sqlite_master" -- tests
- db/listings.py, db/clients.py, db/validate.py: the full suite is the real check, they are reached everywhere. Run it once at the end, not per round.

## E. New row keys and the API

tg_listings.city, tg_listings.city_source, clients.city, brokers.default_city and renter_requests.city appear in row dicts because db reads use SELECT *. Measured on 21604db with the columns added to a temp DB: 10 mini app handlers return none of these keys (listings, listing, client matches, listing clients, send listings, send clients, today, clients, client, profile). test_mini_app_json_gains_no_city_key pins that.

One key is added on purpose: webapp/api.py get_propose returns request_criteria as requirements when hold_on_submit is off, so requirements.city appears there. The page reads named fields only. The hold-on-submit path filters through public_request_criteria and stays clean (test_public_propose_page_gets_no_city). A test that pins the exact requirements keys of that response would go red: tests/acceptance/r2web names it in MUTATIONS.md; if one does, stop and report it, do not edit it.

## F. Acceptance counts on a clean base

Measured 1/11/2026 on clean archives of 21604db and of cc51e76, one worker each, 18 minutes with three runs side by side: 115 tests, 12 passed, 68 failed, 35 errors, and the same red list on both.
- The 12 green are the anchors and guards: 8 of group A, test_mini_app_json_gains_no_city_key, test_public_propose_page_gets_no_city, test_old_schema_has_no_city, test_snapshot_sees_an_old_value_change_and_ignores_a_new_column.
- All 103 red are the missing feature: cities.py, infer_city or a city column. The 35 errors are fake_city and two_city_street fixtures stopping on the missing cities.py.
- After your code all 115 must pass. A throwaway prototype of the spec on 21604db passed 115 of 115, and M1 to M39 were all killed on it. It was deleted; do not look for it.
