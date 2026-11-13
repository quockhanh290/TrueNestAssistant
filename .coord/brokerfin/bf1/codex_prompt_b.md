First read D:\TrueNest\codex_rules.md and follow it.

Tree: D:\TrueNest\TrueNestBF (detached at 21604db). Work only there. Do not commit. Do not edit any test. Do not touch D:\TrueNest\TrueNestNAME or any real DB. If you run out of quota, STOP and say so.

Files you may edit: `schema.py`, `locations.py`, `scripts/e2e/scenarios/q.py` (function `Q30` only), and `utils.py` line 151 (one label string only). Nothing else.

Tasks
1. `schema.py`, photo wording. The label `"Ảnh (tối thiểu 3)"` (COMMON_SCHEMA["photos"]) must say "should have 3 photos" (Vietnamese, contain "nên", "3", "ảnh"; no "tối thiểu", no "ít nhất"). The reason string in `quality_rows` ("Thêm ít nhất 3 ảnh") gets the same meaning ("Nên có 3 ảnh"). Do NOT change scoring: 1 photo still publishes and still earns 0 of the 7 quality points; 3 photos earn 7. Same label in `utils.py:151` (COMPLETENESS_FIELDS["photos"]).
2. `schema.py`, required flags. The `required` boolean (2nd element of each COMMON_SCHEMA tuple) must be derived from `db.listing_rules.REQUIRED_LISTING_FIELDS`, not typed by hand. The rule says `pet_policy`; the schema row for it is `pet_friendly`, so map that one name. Result: exactly 12 rows flagged (price_vnd, primary_phone, district, photos, bedrooms, bathrooms, property_type, furnishing, available_from, min_lease_months, deposit_months, pet_friendly). Keep the 4-tuple shape and all weights (sum 75). A top-level `from db.listing_rules import REQUIRED_LISTING_FIELDS` was measured to cause no import cycle in any load order (schema, db, db.listing_rules, db.referral, webapp.api, db.listings first); if it breaks for you, use a lazy lookup and say so.
3. `locations.py` `find_street_in_text` (about line 641): make the result deterministic. Candidates of equal length are tried in set (hash) order. Add a secondary sort key, e.g. `sorted(cands, key=lambda s: (-len(s), s))`. Do not change which candidates are generated. Do NOT touch the broad match of "Đường Đà Nẵng"; leave it.
4. `scripts/e2e/scenarios/q.py` `Q30`: the owner decided not to store the forward source. Delete exactly the statement `r.ck.missing("Kênh Cho Thuê Đà Nẵng" in str(it) or bool(row.get("forward_source")), "nguồn forward chỉ nằm ở …")` (2 lines, currently lines 775-776). Keep every `r.ck.hard(...)` check and the `r.fwd_one(..., "Kênh Cho Thuê Đà Nẵng", 1)` call. In the docstring (line 750) drop the word "nguồn" ("cùng giá, ảnh, trạng thái").

Test (must go green; run from the tree root)
`cd D:\TrueNest\TrueNestBF && python -m pytest D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf1\test_bf1.py -q -p no:cacheprovider`
Expected: 19 passed (7 are red before your change). Also run the tests that mention the files you changed, e.g. `python -m pytest tests -q -k "schema or quality or location or street or listing_rules" -p no:cacheprovider`, and `python D:\TrueNest\TrueNestAssistant\.coord\brokerfin\bf1\street_seeds.py D:\TrueNest\TrueNestBF` which must report 0 differing rows for seeds 1,2,3 on rental.db (read-only; it takes about 1 minute). Do not change any `tests/` file; if an existing test pins the old photo wording, report it instead of editing it.

After your last edit, paste verbatim the last summary line of the BF1 test run (for example `19 passed in 35.5s`) and the "union differing rows" line from street_seeds.py.

This tree already holds your partial work, stopped by a usage limit. Read git diff first and continue, do not redo.
