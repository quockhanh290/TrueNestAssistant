AIFIELDS round 2. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestAIF (uncommitted round 1 work is there; keep it).

Spec: D:\TrueNest\TrueNestAssistant\.coord\aifields\spec.md section 1 item 5 changed: only an EXPLICIT AI null empties property_type, bedrooms or available_from. A reply that leaves one of these keys out keeps the parser value.

Today 4 tests are red:
- tests/acceptance/aifields/test_aifields.py::test_key_missing_from_the_reply_keeps_the_parser_value (3 params)
- tests/acceptance/parsefix/test_parsefix.py::test_guard_rule_fields_stand_when_ai_answers
Both files are acceptance files: do not edit them.

Change only listing_ai.py (the merge loop near line 417). Every other field keeps today's behaviour exactly.

Before you finish run, from the tree root, with LISTING_AI=1 PYTHONUTF8=1:
  python -m pytest tests/acceptance/aifields tests/acceptance/parsefix tests -q -p no:cacheprovider -k "listing_ai or aifields or parsefix"
All must pass. Report the diff and the counts in under 15 lines.
