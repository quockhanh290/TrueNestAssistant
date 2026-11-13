You work in D:\TrueNest\TrueNestPF (detached at main d117cb5, your round 1 edits are still in the tree). Do not commit.
Read D:\TrueNest\codex_rules.md first; rules R1 to R26 apply.

Round 2 of PARSEFIX. Round 1 failed its gate. Causes, measured on real posts: D:\TrueNest\TrueNestAssistant\.coord\parsefix\r2_findings.md
section (a) and the cases in section (b). Section (c) is for the coordinator; its decisions are below. Spec unchanged:
D:\TrueNest\TrueNestAssistant\.coord\parsefix\spec.md sections 1 to 5 and 8.

Fix, in parser.py and db/listing_rules.py only:
1. parse_availability under listing=True dropped "available from now / from today": bring them back (today's date).
   "available from 6am" and "available from 12 million" stay empty.
2. Bedrooms: a Facebook header line "N phòng ngủ N phòng tắm Căn hộ/Chung cư cao cấp" must not win over the body.
   Keep the order main had (decision D2): only the cases in N2 must change; do not make the body beat the header in
   general.
3. _LISTING_BEDROOM_RE lost "bed/beds", so "Studio có 1 bed, căn 2PN" is no longer seen as a mixed post. The old test
   tests/acceptance/readerfix/test_rf_gate_r4.py::test_studio_with_one_bed_beside_a_two_bedroom_unit_leaves_bedrooms_empty
   is red on your tree and green on main. Keep the new words that read right (N3).
4. Property type: bare "phòng" (inside phòng ngủ, wc riêng từng phòng, homestay rooms, offices) must not make "room";
   bare "nhà" in xem nhà / nhận nhà / chủ nhà / nhà thuốc / nhà trẻ / a street name must not beat an apartment word;
   "apartment or entire house" and a footer "see also: house" keep apartment; "riverside villa area / khu biệt thự" and
   a footer list of types do not make villa; "#VILLA" written as the title word still counts. Keep: Village, Sevilla
   and #PoolVilla hashtags are not villa (round 1 got these right).
5. A type word only inside a link, handle or tag still says nothing (decision D3: no fallback). Round 1 acceptance
   TYPE_NOT stays.

Acceptance: tests/acceptance/parsefix/test_parsefix_r2.py with r2_cases.py (already copied; do not edit, R21) must be
53 passed; today 19 are red on your tree. tests/acceptance/parsefix/test_parsefix.py must stay 180 passed. Run each
from the tree root: LISTING_AI=0 python -m pytest <file> -q -p no:cacheprovider
Also run alone: tests/acceptance/readerfix/ (whole folder) and every Python test that mentions parser.py,
parse_property_type, parse_bedrooms, parse_availability or normalize_available_from (R26), each file alone.

Never touch listing_ai.py, feat_*.py, webapp/, client_request.py, data/, scripts/e2e/. Never read
D:\TrueNest\TrueNestAssistant\.coord\parsefix\holdout2\ or holdout\ or rental.db, and do not tune to RID rows beyond
the texts in the acceptance files. price_vnd, street, district and ward must not change on any post. Keep changes
small: every post whose reading moves counts against the gate.
Known, not yours: sim scenario L2 asks for the type because its sample post has none; the coordinator settles it.
If your usage limit is reached, stop and say so. If a test seems wrong, stop and report file:line and the reason.

Submit in English: files changed, anything you could not run, then paste the output of git status --short followed
by git diff --stat.
