Read D:\TrueNest\codex_rules.md first and follow it. Work only in this tree (D:\TrueNest\TrueNestCity, main c65946c plus the uncommitted MULTICITY1 work). Do not commit, do not reset or revert the tree, do not edit tests/acceptance/multicity1/test_multicity1.py, do not write to any real DB.

The final gate passed MULTICITY1 with one small defect, F1 (D:\TrueNest\TrueNestAssistant\.coord\multicity\gate_r1.md):
Saving a listing whose street or building name is not a string now raises TypeError, while main saved it. Repro:
  create_listing(111, raw_text="x", parsed={"street": 12, "price": 5000000})
Same with update_listing, update_listing_field(lid, "street", 12) and listing_rules.edit_listing_field(111, lid, "location", {"building_name": 7}). Cause: infer_city treats the values as text without checking. The web API accepts numbers in JSON for these two fields (webapp/api.py lines 575-632).

Fix: in infer_city, read a clue only when it is a non-empty str; anything else counts as empty. Save behaves exactly as on main for these inputs (the value is stored as it was before this lane).
Add tests in a NEW file tests/acceptance/multicity1/test_multicity1_f1.py covering the four calls above (red before your fix, green after).

Run yourself (PYTHONIOENCODING=utf-8 PYTHONUTF8=1, each file alone) and paste summary lines verbatim: the new file; tests/acceptance/multicity1/test_multicity1.py; tests/test_small2_locations.py; tests/test_listing_quality.py. Do not run the full suite.
If your usage limit runs out, stop and say so.
