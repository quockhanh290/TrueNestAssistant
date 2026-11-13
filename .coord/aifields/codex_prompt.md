You work in D:\TrueNest\TrueNestAIF (detached at main d117cb5, built by the coordinator). Do not commit.
Read D:\TrueNest\codex_rules.md first; rules R1 to R26 apply.

Task: D:\TrueNest\TrueNestAssistant\.coord\aifields\spec.md section 1. The AI reader gains property_type, bedrooms and
available_from, with the parser as fallback. Section 2 is the coordinator's gate, not your work.

Files you may edit: listing_ai.py, data/listing_ai_prompt.txt. Anything else: stop and report first.
The prompt rules for the three fields are the text of D:\TrueNest\TrueNestAssistant\.coord\aimeasure\extended_addendum.txt
(it was measured as is): keep its wording, replace only the fixed date 2026-11-01 with today's ISO date from
db.vntime.today() when the prompt is built. Do not reword other prompt lines.

Acceptance: tests/acceptance/aifields/test_aifields.py (already copied; do not edit, R21). Today 10 red, 15 green on
main. Run from the tree root: LISTING_AI=1 python -m pytest tests/acceptance/aifields/test_aifields.py -q -p no:cacheprovider
Also run alone every Python test that mentions listing_ai, _AI_FIELDS, read_listing or listing_ai_prompt (R26),
each file alone, with the stub each test sets. Never call the real network, never read any anthropic_key file,
never set a real key. Never read D:\TrueNest\TrueNestAssistant\.coord\parsefix\holdout*\ or rental.db.

If an old test asserts that type, bedrooms or date come from the parser while the AI stub returns a value, stop and
report file:line; do not change it. If your usage limit is reached, stop and say so.

Submit in English: files changed, anything you could not run, then the output of git status --short followed by
git diff --stat.
