You work in D:\TrueNest\TrueNestPF (detached at main d117cb5, built by the coordinator). Do not commit.
This tree must contain INTAKE2 and BF2. If it does not, stop and report.

Read D:\TrueNest\codex_rules.md first; rules R1 to R26 apply.

Task: D:\TrueNest\TrueNestAssistant\.coord\parsefix\spec.md, sections 1 to 5 and 8. Section 6 is not part of this work.

Fix four listing reads: property type, words inside links, bedrooms, and the available date. New behaviour sits behind
a `listing=True` parameter passed from `parse_listing`; every other caller keeps today's result (R1). Dates change
inside `normalize_available_from` and `parse_availability`, so bot and web keep one reader.

Files you may edit: parser.py, db/listing_rules.py. Anything else: stop and report first.
Never touch listing_ai.py, feat_*.py, webapp/, client_request.py, data/.
Never read D:\TrueNest\TrueNestAssistant\.coord\parsefix\holdout\ or rental.db, and do not tune rules to any RID row
beyond the texts in the acceptance file. price_vnd, street, district and ward must not change on any post.

Acceptance test: copy D:\TrueNest\TrueNestAssistant\.coord\parsefix\test_parsefix.py to
tests/acceptance/parsefix/test_parsefix.py and do not edit it (R21). Run it from the tree root:
`LISTING_AI=0 python -m pytest tests/acceptance/parsefix/test_parsefix.py -q -p no:cacheprovider`
It is 68 red, 112 green on main d117cb5 (measured 2/11). All test_guard_ tests must stay green.

Run every Python test that mentions parser.py, parse_property_type, parse_bedrooms, parse_availability or
normalize_available_from (R26), each file alone. If your usage limit is reached, stop and say so. If a test seems
wrong, stop and report file:line and the reason; do not change it.

Submit in English: files changed, anything you could not run. After your last edit, paste this line verbatim:
`git status --short` output followed by `git diff --stat`.

Coordinator notes (2/11): main d117cb5 holds INTAKE2 (cec17f3) and BF2 (d117cb5). The acceptance file is already copied into the tree. BF2 added listing_rules.occupied_until_date, called by normalize_available_from and parse_availability: keep it. BF2 also made the DB layer refuse parsed keys outside schema.ALLOWED_PARSED_FIELDS, so do not add new parsed keys. Line numbers in the spec are from an older main; find code by function name.
