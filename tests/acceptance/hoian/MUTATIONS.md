# HOIAN fixed mutation list (gate round 0b, 23/10/2026, base f01dfb2)

Each mutation is applied AFTER the lane fix, as a code edit reverted afterwards (or a monkeypatch in
process). At least the named tests must turn red, each by AssertionError. The gate ran all 16 on its
reference fix (scratch worktree D:\TrueNest\TrueNestCodex50ref, spec section 4): 16 of 16 red, no
error other than AssertionError, clean run 63 passed with --runxfail. Codex runs the same list on its
own fix and pastes one result line per mutation; the gate re-runs them.

The function names are those of the reference fix. If Codex puts the rule elsewhere, break the
function that plays the same role and say which in the report.

| Id | Role (reference function) | How it is broken | Red on the reference (at least these) |
|----|---------------------------|------------------|----------------------------------------|
| M1 | Shared client area reading (db/client_rules.client_area) | Keep the out-of-catalog area when reading the text (no drop, no place) | test_hoian_decided_bot q1 (3), test_hoian_decided_web q7 (2) |
| M2 | Create path (db/clients._typed_requirements) | Do not clear an out-of-catalog area | test_hoian_decided_web q1 direct ward, test_hoian_web direct ward |
| M3 | Edit path (db/clients.update_client) | Do not clear an out-of-catalog area | same two tests as M2 |
| M4 | Confirm screen (feat_clients._paste_confirm_text) | Show only district | test_hoian_bot_paste ward-only area |
| M5 | Confirm screen | Drop the area sentence | test_hoian_bot_paste names the place (4), decided_bot q1 (3), decided_web q7 (2) |
| M6 | Bot area fix (feat_clients._handle_add_client, district) | Store raw text as district when nothing is read | test_hoian_bot_paste area fix (2) |
| M7 | Street rule (locations.guess_client_area) | Do not treat a unit name after đường / street as a street | decided_bot street name not reported (2) |
| M8 | Hoàng Sa rule (same function) | Read Hoàng Sa as the special zone again | decided_bot q5, decided_matching hoang_sa (bot, web), decided_web q4_q5 Hoàng Sa |
| M9 | Homonym (locations._levels_from_names) | Drop the Đà Nẵng preference for Phước Mỹ / Phước Ninh | 11 tests: bot_paste homonym (2), catalog placeable, decided_bot q4 (2), decided_matching (4), decided_web (2) |
| M10 | non_ward_areas placement (same function) | Do not give An Thượng / Bạch Đằng their district | 9 tests: catalog placeable, decided_bot q4 (2), decided_matching (4), decided_web (2) |
| M11 | Web parse route (webapp/api_clients_deals.parse_text_api) | No area sentence | decided_web q1 paste (2), q7 (2) |
| M12 | Web create (same file, _create_client) | No area sentence | decided_web q1 direct ward |
| M13 | Web sentence | Use a different sentence from the bot | decided_web q1 paste (2), q7 (2) |
| M14 | Shared sentence (db/client_rules.area_outside_text) | Ignore the broker pronoun, always "anh" | decided_bot q1 (3), decided_web q1 (3) |
| M15 | Shared client area reading | Use locations.guess_area instead of the client reader | 12 tests: decided_bot q4 An Thượng / Bạch Đằng, q5, decided_matching (6), decided_web (3) |
| M16 | Web edit (same file, _update_client) | No area sentence | decided_web q1 direct ward (the PUT part) |

Not accepted as proof (R5): "and False", an assert False inside pytest.raises, or a fake that replaces
the function under test. The spies in hoian_harness.py record and re-raise; they are not fakes.

## Must not happen

1. Hội An (or any former Quảng Nam unit) becomes a valid LISTING area. db/validate.listing_value
   shares catalog_location (db/validate.py:254-255); the listing behaviour is out of scope (short-stay
   project). The reference fix clears the area only on the client create and edit paths.
2. Free words become an area: "gần biển", "zzz", "Not A Real Area" are still refused when sent as an
   area field (tests/test_write_routes_more.py:115-116, tests/test_matching_ranges.py:149, and the
   guard test_hoian_guard_web_junk_area_still_refused).
3. locations.guess_area output changes for tests/test_area_levels.py:24-56 (unchanged file, Q6).
4. An out-of-catalog client is matched against one district only (Q1 = no area filter).
5. The confirm screen shows "(chưa rõ)" while an area is stored, or the bot and the web show
   different area sentences for the same text (Q7).
6. A Đà Nẵng street (Hoàng Sa, Núi Thành, Đông Giang after đường) is stored as, or reported as, the
   commune or special zone of the same name.
7. data/locations.json loses any name (tests/test_write_routes_more.py:118).
8. db/matching.py is edited by this lane (MATCHFIX B2 and R2WEB edit it). The reference fix needed no
   matching change.
9. Any existing test is edited, renamed or xfailed (R2). On the reference fix the full suite is the
   same as on f01dfb2: 2029 passed, 61 xfailed.

Gate round 4 (24/10): M14 as written above now lands in the unused helper _area_outside_text_future (dead code), so it survives as an equivalent mutation; M14b (same change in the live area_outside_text) is killed by 6 tests (decided_bot q1, decided_web q1). All other round 4 mutations killed by AssertionError: M1 M2 M3 M4 M5 M8 M9 M11 N5m C6m N7e N6m Q9a CLm EX1 EX2 Q9b Q9c I7m R1m R3m G2.
