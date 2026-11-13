# AIFIELDS: the AI reads property type, bedrooms and available date (coordinator, 2/11)

Owner decision 2/11 (popup): measured on holdout 2 (204 blind posts, 3 runs), the AI read type 186-190 right against
the parser's 157, bedrooms 199-200 against 194, available date 199-202 against 141 (.coord/aimeasure/live_score.txt).
The parser stays as the fallback when the AI call fails. Files: listing_ai.py, data/listing_ai_prompt.txt. Nothing else.

## 1. What changes
1. `_AI_FIELDS` gains "property_type", "bedrooms", "available_from".
2. The system prompt gains the three field rules from .coord/aimeasure/extended_addendum.txt (that text, measured as
   is), with one change: the fixed day 2026-11-01 becomes today's date from `db.vntime.today()`, inserted when the
   prompt is built. `_prompt()` returns the prompt with that date in ISO form.
3. The cache key includes today's ISO date, so the same text read on a new day calls the model again.
4. `_valid` for the new fields:
   - property_type: one of apartment, house, villa, room, studio.
   - bedrooms: an int (not bool) from 0 to 20; a float with no fraction is accepted and stored as int.
   - available_from: an ISO date string YYYY-MM-DD, not before today and not after today + 548 days.
5. Merge, same as the existing fields: a valid AI value replaces the parser value; an explicit AI null removes the field (the
   measured setting); a reply that leaves one of the three keys out keeps the parser value (round 2, 2/11: the
   PARSEFIX guard test_guard_rule_fields_stand_when_ai_answers stubs a reply with price only and must stay green); an invalid non-null AI value keeps the parser value. If the whole call fails (`_call_model`
   returns None), every field is the parser's, as today.
6. Bot and web keep one reader: both already go through `listing_ai.read_listing`; do not add a second path.

## 2. Gate (coordinator; fixed before any work run is scored)
Acceptance: .coord/aifields/test_aifields.py (stub model, no network).
Holdout 3 (204 posts, seed 20261105, no overlap with holdout 1 or 2, labelled blind 2/11). Parser on main d117cb5:
type 167, bedrooms 188, date 145. The coordinator runs .coord/aimeasure/ai_holdout.py --mode product --runs 3 on the
work tree and on main. Every one of the 3 work runs must reach:
- property_type >= 186 (167 + half of the 37 not right, rounded up)
- bedrooms >= 195 (188 + 40% of the 16 not right, rounded up)
- available_from >= 187 (145 + 70% of the 59 not right, rounded up)
- price_vnd and street >= the mean of the 3 main product runs minus 2.
Plus: full suite with no new red, sim, broker sim. Real Telegram: not part of this gate.
