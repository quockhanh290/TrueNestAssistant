# PARSEFIX spec, round 0 (1/11/2026, narrowed by the coordinator the same day)

Numbers are measured on main 6066a4a in a git archive at C:\tmp\parsefix_main, clock pinned to 1/11/2026, AI off,
all 9,960 RID posts. RID also holds renter, sale and junk posts and many rows cut at 200 characters, so a count is
a size, not an error rate.

## 1. Scope

Four groups, all outside `listing_ai._AI_FIELDS`. For these the rule result stands even when AI answers
(listing_ai.py:397 only loops over `_AI_FIELDS`), so a wrong read reaches the broker with AI on.

| Group | Size on main |
|---|---|
| a. English house words: type None or wrong | 1,092 posts: 668 None, 247 villa, 177 house. 1,153 with the 61 read as apartment |
| b. Word inside a link, handle or tag sets the type | 110 of the 386 link posts outside the holdout change type once links go: apartment to None 99, to villa 8, to house 3 |
| g. Bedroom count written, read None | 131 outside the holdout: 64 mixed post (designed), 58 sign word beside "studio", 9 other. Word shapes: "one bedroom" 27, "1bdr" 13, "two-bedroom" 9, "4 spacious bedrooms" 8 |
| h. Dates | "available from <month>" 337 posts: 193 read as 2027, 122 None. English date near an availability word, None: 461 outside the holdout |

Out of scope: price and street. Section 6 records them. The gate requires zero change in price_vnd, street,
district and ward. This round does not redo PARSE1: the PARSE1 labels (D:\TrueNest\TrueNestPARSEGOLD\gold_labels.json)
hold area, furnishing, deposit, lease, electricity and water, and none of the four fields here.

## 2. Order and overlap

Start only after INTAKE2 and BF2 are on main.
- INTAKE2 (D:\TrueNest\TrueNestNAME, uncommitted): parser.py lines about 1664-1820 and db/listing_rules.py near 170.
  No field reader in common.
- BF2 Task 2 changes `normalize_available_from` and `parse_availability` for "occupied until" and Vietnamese
  month-only phrases, and test_bf2 reads them. Keep those. Task 7 touches the top of `parse_price`, not used here.
- `client_request._move_in_iso` (client_request.py:805-927) is the renter reader with its own past rule. Do not share or change it.

## 3. Property type (a, b)

Cause: `parse_property_type` (parser.py:728-737) is a substring test over a dict (36-43): apartment before house
before villa, so a word inside "t.me/ApartmentsforrentDaNang" or "nhanh" counts, "villa" loses to "nhà", and English
"house" is not a key.

Change: `parse_property_type(text, skip_negated_studio=False, listing=False)`. `parse_listing` line 1435 passes
`listing=True`. Every other caller stays byte for byte the same: feat_intake.py:2819 (field answer), parse_query
parser.py:1993/1995.

With `listing=True`:
1. Remove links (`https?://`, `www.`, `t.me/`), @handles and #tags before reading.
2. nhà, nha and phòng count as whole words. These are not a house: nhà hàng, tòa nhà, toà nhà, nhà vệ sinh, nhà bếp,
   nhà xe, nhà tắm. phòng ngủ, phòng khách, phòng tắm alone are not a room, the same guard as parse_query.
3. Strong house phrases give house and beat an apartment word: whole, entire, private, rental, garden, new or
   brand-new house; house for rent or lease; townhouse, town house; N-story or N-storey [word] house; N bedroom, br,
   bed or bath(s) house. Reason: "More apartments" footers and the Facebook header "Căn hộ/Chung cư cao cấp" (73 posts).
4. villa or biệt thự turns a house result into villa (82 posts).

Must stay empty: coffee house, guest house, house rules, of the house, warehouse, housekeeping, penthouse, Bath House.

## 4. Bedrooms (g)

`parse_bedrooms` (303-328), with the same `listing=True` idea, passed from `parse_listing`:
reads `bdr`, `bdrs`; `N <adjective> bedroom(s)` with separate, private, spacious, large, big, master, ensuite, not
king, queen or double; number words one to five, with a space or hyphen. The word counts also feed
`_listing_has_multiple_room_types` (291), so "Studio and one bedroom" stays a mixed post. That rule does not otherwise
change. `parse_bedrooms("2")` stays None.

## 5. Dates (h)

Decision, memory project-e2e-decisions-21-10.md line 28: a stated date already past means free now, it is never moved
to next year. Commit e41b781 added the 6 month window to the digit branch of `normalize_available_from`
(db/listing_rules.py:260-272): past within 6 months is today, older and with no year is next year, because on 1/11 a
bare 15/1 means January. The same commit left the month name branch (273-284, lines 282-283) always next year. No
reason for that difference exists in code or decisions: it is left over, against the decision.

`normalize_available_from` stays the one door, so bot field answer, web form (webapp/api.py:581, 735; write_core.py:93)
and parser agree. tests/test_reqspecs_r17.py:134-138 already pins "from october 1" equal to "1/10".
1. One past rule for digits and month names. A written year in the past is today.
2. Shapes: `<month> <d>[st|nd|rd|th][,] [yyyy]`, `<d>[st|nd|rd|th] [of] <month>[,] [yyyy]`, short months with sept,
   optional leading `from`.
3. `parse_availability` (876-927), keeping the existing tail branch at 920-922 (R25): anchors are available
   [from/on/:/for move-in from/for rent], ready to move in [from/on], move-in date, vacant from, free from, with
   `*`, `_`, `:`, dash between. A month alone needs `from` before it.

Must stay empty: "Gym available from 6am", "available from 12 million", "available from 2 bedrooms", "Available may
vary", "Built in October 2024", "Lease until October 5", "Deposit due by Oct 5", "Contract 12 months from March",
"move-in ready".

## 6. Left for later, no test required

Price and street only reach the broker when AI fails or on the three direct `parser.parse_listing` paths
(feat_intake.py:1827, 1924, 1976). AI wins for these when on and valid. AI accuracy on these groups was not measured
here, and the key was not used. Haiku's 98/98 on price is from commit 678bf62, reported by the coordinator, not rechecked.

| Item | Number | Mechanism found |
|---|---|---|
| d. Price None with "mil" or "Price From" | 27 posts, all from the guard at parser.py:92-96, not from "mil" | The brief's cause is wrong: parse_price reads mil at 195-197, and `_RENT_UNIT` exists only in uncommitted TrueNestNAME. The guard fires on 134 posts ("Weekly room cleaning"), 112 with a readable price, 1 real night rate. 45 have "/ month" with a space |
| e. USD beats written VND | 92 posts, 88 on one line | `max(candidates)` at 233 |
| e. Price under 1.5tr | 44 posts: 21 stars (BF2), 9 motorbike line, 4 fee, 2 ruble, 2 night, 6 other | early return at 109-114 |
| Price equals a "₫x - 55" badge | 442 posts | regex at 116 is a raw string with doubled backslashes and never matches |
| f. Street is an area name | 107 posts, 106 Ngũ Hành Sơn | "Street" before the area read as a label: 599-608, 524. Đường Ngũ Hành Sơn is a real street |

The smallest of these is the guard at 92-96. It is left out too: a fix there changes price_vnd and the coordinator's
zero change gate is simpler.

## 7. Gate, fixed before any fix exists

Run in this order. Limits do not move after a result is seen.

Acceptance: tests/acceptance/parsefix/test_parsefix.py. On main 6066a4a: 68 red, 112 green, 0 guard red.

Whole corpus: `diff_rid.py read` on the start commit and on the work, then `compare`. Two runs of one tree differ on
0 rows. PASS needs:
- price_vnd, street, district, ward: 0 changes.
- property_type: up to 1,500 changes, up to 260 to None. bedrooms: up to 300, up to 30 to None. available_from: up to
  1,000, 0 to None.
- Each field: up to 10 moves outside the allowed direction (`expected_move` in diff_rid.py). Rows with an untracked
  change: up to 40.
- Blind sample: `sample` draws up to 60 rows per changed field, seed 20261103, old and new shown as X and Y. A Sonnet
  agent that has seen neither rules nor spec picks X, Y, both_wrong or unclear. `resolve` turns picks into verdicts.
  PASS needs worse up to 5% and unclear up to 25%, per field.

Holdout: `score_holdout.py <run> --base <start run>`. The coordinator runs it, and Codex never sees it.
- Selection (groups.py split): seed 20261102, 22 rows per group a, b, d, e, f, g, h plus 50 random, length 60 or more,
  excluding the 80 rows already seen. 204 rows, labelled by a Sonnet agent that saw no rule. 5 rows match PARSE1
  gold_posts.json by id or head text and are dropped (holdout/dropped_gold_overlap.json), leaving 199. My tracing
  used rows outside this set; holdout results were read as totals only.
- On main today: type 156, bedrooms 189, date 140. Targets: type 178 (half of the 43 not right), bedrooms 193,
  date 162 (70% of the 32 English month rows). Up to 2 rows per field may go from right to wrong.
- BF2 may move the base. The targets stay.
- A failed holdout run is spent: after it, the gate needs a new blind set, not more rule changes against this one.

Tool check: 9 injected bad or good runs, no product code: identity with labels passes, and no labels, worse labels,
price touched, dates dropped, house turned apartment, street garbage, low price, unknown type each fail.

### 7a. Gate tool change after round 1 (owner popup 2/11)
`expected_move` now allows property_type villa to house. Written after round 1 results were seen: round 1 read 16
posts villa to house, all 16 right (Village, #PoolVilla, Sevilla), and spec group a named these villa reads as wrong
before any run. The moves still enter the blind sample. No other threshold changes.

### 7b. Round 2 holdout (written 2/11, before the new labels were read)
Round 1 failed (type 169 < 178, 9 right to wrong; bedrooms 192 < 193, 3 right to wrong), so holdout 1 is spent.
Holdout 2: `groups.py <base> split2`, seed 20261104, same strata and sizes, excluding the 80 seen rows, all holdout 1
rows and the round 1 blind sample (204 rows, overlap 0). Labelled blind by a new Sonnet agent with the holdout 1
labelling text. Scored with `HOLDOUT_DIR=holdout2`; targets go into holdout2/targets.json from base d117cb5 before any
work run is scored, by the same rule as round 1: type = base + half the rows not right (rounded up); bedrooms = base +
40% of the rows not right (rounded up); date = base + 70% of the not-right rows in stratum h (rounded up). Right to
wrong at most 2 per field. All other section 7 thresholds stay.
Base d117cb5 on holdout 2 (scored 2/11 before any work run): type 156/204 (48 not right), bedrooms 194 (10), date 141
(stratum h 21 not right). Targets: type 156+24 = 180, bedrooms 194+4 = 198, date 141+15 = 156 (holdout2/targets.json).

### 7c. Round 2 lean gate (owner popup 2/11, after AIFIELDS was chosen)
The parser becomes the fallback for type, bedrooms and date. Round 2 gate keeps: both acceptance files green, full
suite with no new red, sim, price/street/district/ward 0 changes, date value to None 0. Holdout 2 scoring and the
blind sample are dropped; the targets in 7b are not checked.

## 8. Done when

All of section 7 passes, every Python test naming parser.py or db/listing_rules.py passes (R26), and bot and web
return the same fields (`test_guard_bot_and_web_read_the_same`).

## 9. Questions with no decision

1. Penthouse (63 posts) and duplex (13): apartment?
2. mặt bằng (14) and office (10): commercial? The code exists in schema.py.
3. "ready to move" with no date (517 None rows), "available immediately" (326), "Trống sẵn" (158): today? Holdout
   has 26 rows the labeller read as now. "move-in ready" (409) was labelled no date, so the two differ.
4. Vietnamese "Ngày 11/10 trống", "từ ngày 1 tháng 10" (69 None rows): this round or BF2's area?
5. Mixed posts by a sign word only (58): keep unread?
6. A RID post is read today, not on its posting date, so an old post counts as past. Should the 193 be judged by
   posting date? In the bot, posts are read on arrival, so this only affects the measurement.
7. Should English type words also work in the bot field answer and renter search? They stay unchanged here.
8. Price items of section 6, and the AI prompt, which has no "written VND wins" rule.

## 10. Decisions (owner popup 2/11 VN, coordinator for the rest)
Owner: Q1 penthouse and duplex = apartment. Q2 mat bang and office = commercial. Q3 "ready to move", "available immediately", "Trong san" with no date = available now.
Coordinator: "move-in ready" follows Q3, one rule. Q4 Vietnamese date forms belong to this round. Q5 keep unread. Q6 measurement only, nothing to change. Q7 unchanged here. Q8 stays deferred.
Before handing to Codex: test_parsefix.py and the holdout scoring must take Q1 to Q4 in (26 holdout rows labelled now now count), and diff_rid is re-baselined on the tree that holds INTAKE2 and BF2.
