# R2WEB fixed mutation list (gate round 0, rule G1)

Written by the gate on 23/10 before any code, on base 45ad178. From round 1
the gate applies each mutation below to Codex's implementation (in process:
monkeypatch, or a code edit re-applied after importlib.reload) and runs ONLY
the named test file. Each named test must turn red. A mutation that leaves
every named test green fails the round. Codex may not edit this file or the
tests in this folder (R21).

Test file:
  PRO = tests/acceptance/r2web/test_r2web_propose.py   (8 tests)

Round 0 proof (base 45ad178, 23/10):
  normal run      : 8 xfailed
  with --runxfail : 8 failed, 8 of them on AssertionError (junit xml checked).
  Every failing line is the web assertion, never a guard: each guard on the
  bot side (db.match.request_matching_listings) already holds on base.

Also in scope (not acceptance files, see spec section 4.3): the strict xfail
tests of XB1 in tests/test_xbroker_one_source.py and the xfail in
tests/test_matching_web_followup.py. With --runxfail on base: 9 failed on
AssertionError, 4 passed. Any of them that starts passing must have its
xfail marker removed in the same round, with no other change, and be named
in the report.

## Mutations

R1. get_propose: build the client without excluded_areas.
    Red: PRO test_excluded_area_is_hidden_on_web_like_on_bot,
    PRO test_ward_exclusion_web_equals_bot.

R2. get_propose: build the client without accepted_bedrooms.
    Red: PRO test_studio_or_one_bedroom_client_same_set_on_web_and_bot.

R3. get_propose: build the client without accepted_areas.
    Red: PRO test_area_list_client_same_set_on_web_and_bot.

R4. submit_propose: recompute candidates with the old single-field client.
    Red: PRO test_submit_refuses_excluded_listing_and_writes_nothing,
    PRO test_submit_mixed_keeps_only_the_listings_in_criteria.

R5. submit_propose: save the response before filtering out listings outside
    the criteria.
    Red: PRO test_submit_refuses_excluded_listing_and_writes_nothing,
    PRO test_submit_mixed_keeps_only_the_listings_in_criteria.

R6. submit_propose: refuse every listing (always 422).
    Red: PRO test_submit_refuses_excluded_listing_and_writes_nothing (guard),
    PRO test_submit_mixed_keeps_only_the_listings_in_criteria.

R7. get_propose: request.requirements payload without the three lists.
    Red: PRO test_propose_payload_carries_the_lists,
    PRO test_propose_page_shows_every_area_choice_and_the_exclusion.

R8. pages-more.js needTags: read single fields only (base).
    Red: PRO test_propose_page_shows_every_area_choice_and_the_exclusion.

R9. Web filter with district-level exclusion only (ignore a ward dict).
    Red: PRO test_ward_exclusion_web_equals_bot.

## Must not happen

N1. No edit, rename, skip or xfail of any file in tests/acceptance/ (R21).
N2. get_propose and submit_propose read the criteria from the one shared
    reader (db.match.request_criteria / request_matching_listings); no
    client dict built by hand in webapp/api.py (R24, G8).
N3. No assertion changed in tests/test_xbroker_one_source.py or
    tests/test_matching_web_followup.py; only xfail markers removed for
    tests that now pass.
N4. No change to slot rules, cooldown, debt, ban or stale refusals
    (submit_propose refusal kinds and codes stay as on base).
N5. No change to scores or order of listings in criteria.
N6. No hex colour, no window.Telegram, no fetch( added to pages-more.js.

Rule R12: not applicable, no behaviour in this lane reads the date.
Rule R17: not applicable, no parser probe in this lane.
