# DUPWEB - old tests touched (measured 31/10 on a scratch copy of e4f6515 with a 10-line prototype of the API change)

Method: copied the tree at e4f6515 to C:\tmp\dupweb_run (git archive; the measured tree D:\TrueNest\TrueNestUI6 was not edited), applied a throwaway change to webapp/api.py only (409 + delete the draft), ran the 22 test files that mention api.create_listing or POST /api/listings (330 tests). Product code was not kept.

## Will turn red because the old behaviour was the bug (need an edit by the test owner, not by Codex)
1. tests/test_write_routes_more.py::TestMoreWriteRoutes::test_rate_cap_has_no_spam_strike
   Posts the same listing body 11 times and expects 201 for the first 10. From the second post on, the body is a suspected duplicate, so it will answer 409. Change: send duplicate_action new in these posts (the test is about the hourly cap, not duplicates). Also check the cap still counts: after the change a refused 409 must not count as a created listing, and the draft deleted by the 409 must not be counted by count_recent_listings in a way that makes the 11th post refuse too early. Open point for the implementer: say in the commit which way it counts.
2. tests/test_write_routes_more.py::TestMoreWriteRoutes::test_catalog_aliases_and_original_location_names
   Same cause: posts several similar listings and expects 201 each. Change: duplicate_action new or vary bedrooms.

## Failing on e4f6515 before any change in the scratch copy (not related; the copy has no git history / untracked files)
tests/test_write_core.py: test_head_and_write_core_bot_flows_are_equivalent, test_same_input_bot_and_web_save_identical_required_fields, test_every_enqueued_kind_is_behaviourally_dispatched; tests/test_write_routes_more.py::test_new_catalog_keeps_every_old_area_and_street_name (needs git show HEAD:data/locations.json). Re-run these four in the real tree before saying anything about them.

## Unchanged (all green with the prototype)
The other 20 files of the list: err1_clean, paste_no_photo, pet_q7, regen, reqspecs_clean, reqspecs_clean2, uipolish6, test_api_reads, test_area_levels, test_intakereq, test_listing_amenity_create_cleaning, test_listing_create_parity, test_pet_legacy_missing, test_required_listing_mutations, test_required_listing_specs, test_web_photo_upload, test_web_wiring_19_10, test_write_core (rest), test_write_parity, test_write_routes.

## Not measured
The add-client form tests (add-client page was not changed by the prototype and the real change is in a different route block of pages-forms.js; run tests that open /clients/new after the change). A full-suite run (about 6000 tests) was not done.
