# PRICEFIX spec, round 0 (2/11/2026, measured on main d117cb5, tree D:\TrueNest\TrueNestAssistant)

Five price and street faults that PARSEFIX left out (parsefix/spec.md section 6). Code goes to Codex after PARSEFIX is
done. Labels used below: [do] measured here on the corpus, [doc] read from code only, [chua] nobody checked.

## 0. Where the fix reaches the broker

- AI is on by default (`listing_ai.py:51` turns it off only when LISTING_AI=0). `_AI_FIELDS` (listing_ai.py:23) holds
  price_vnd, district, street, ward. When AI answers and `_valid` accepts, AI wins for these four, so the rule fix is
  the fallback: AI error, AI off, AI value rejected. [doc]
- Paths that always use the rule, even with AI on: `parser.parse_listing(` called straight from feat_intake.py at lines
  1953 (`old.get("parsed") or ...`), 2463 (correction at the selling-points step), 2610, 2683 (photo caption). Four
  call sites by grep today; the PARSEFIX spec said three, lines moved. Which of the four really reach a broker was not
  traced. [doc, chua for the trace]
- AI accuracy on price/street was not measured and no key is used here. [chua]
- Corpus: 9,960 posts, `D:/RentInDanang/rental-leads/rental.db` table listings (full_text), opened `mode=ro`. Same
  file as parsefix/diff_rid.py. Clock pinned 2026-11-01 for diff_rid; price/street do not read the clock.

## 1. Re-measured numbers (main d117cb5, BF2 and INTAKE2 included)

| Fault | Spec (6066a4a) | Now | How counted |
|---|---|---|---|
| 1 guard: night/week/day word, no "/month" | 27 (mil or "Price from"); guard fires on 134, 112 readable, 45 with "/ month" | fires 134, 113 readable w/o guard, 45 with "/ month"; mil/from subset 26; **112 posts go None to a number with the fix below**; 1 real night rate (549958) must stay None | [do] sets.py G |
| 2 USD beats written VND | 92 posts, 88 on one line | 78 by the strict test (result equals a USD amount x 26,000 and differs from the result with USD amounts removed); 97 / 90 same-line by the loose test (a USD amount equals the result, any VND written, includes posts where both agree) | [do] sets.py U |
| 3 price under 1.5tr | 44 (21 stars, 9 motorbike, 4 fee, 2 ruble, 2 night, 6 other) | **26**: 10 motorbike, 9 fee/utility/other-money-word (2 of them return 0), 2 ruble, 4 other (1 returns 0), 1 night-rate range (057759). The 21 "stars" are gone (BF2 Task 7 strips `**` inside a number, parser.py:87-88); sorted by keyword, not traced one by one | [do] sets.py L |
| 4 badge "₫x - 55" | 442 | 444 posts where the result equals the badge number, but removing the badge changes the result on only **28**: 9 give a different value, 19 turn into None. 3,153 posts carry a badge. 72 carry "₫9,999,999 - 55", 12 of those get 9,999,999 as price | [do] sets.py B |
| 5 street is an area name | 107 (106 Ngũ Hành Sơn) | **107, all "Ngũ Hành Sơn"**; 3 have a real "Ngu Hanh Son street/road" form, 104 do not | [do] sets.py S, S_real |

Overlaps: G with S 1 post, L with B 1 post, all others 0. Union of the five 346 posts; price-only union (G, U, L, B) 243.
Every number above reproduces with `python sets.py <tree> out.json` on the start tree.

## 2. Fault 1: night-rate guard

Now (parser.py:95-99). The guard returns (None, None) when a night/day/week word appears anywhere and no "/month",
"per month", "monthly", "tháng" appears. Two holes: (a) "Weekly room cleaning", "cleaning weekly", "one time/week",
"per week" about cleaning count as a night rate; (b) the month test `(?:/|per\s+)(?:month|mo)` misses "/ month" with a
space (45 posts). [doc, 134 fires [do]]

Narrow fix to propose: the guard fires only when the night/week/day unit is tied to an amount (an amount directly
followed by `/night`, `/week`, `per day`, `a day`, or the words nightly/daily/weekly/"rate" right before an amount); and
the "month" evidence accepts spaces around "/". Keep every existing night case unread (GUARD_NIGHT_STAYS in the test).

Keep: `6,000,000 VND/night`, `5 million per week`, `weekly rate 4 million`, `Studio $500/week`, `Cleaning weekly. Rate:
1.2 million per night` all None. A post with both a month word and a night word keeps reading as today.

Gate. Price changes allowed only on the 112 posts of set G, all None to a number. Post 549958 (real night rate)
stays None. Other 21 of the 133 posts the new test unfires have no readable price anyway (0 change expected).
Every other field (street, district, ward, bedrooms, property_type, available_from) 0 changes on all 9,960.

## 3. Fault 2: USD beats a written VND amount

Now. A "$880" directly after "Price:" gets +100 (parser.py:179-182, score 45+100) and beats the written "22 Million
VND" (score 80, no label bonus), then `max(candidates)` at 236. Example: `Price: $880 USD / month (22 Million VND)`
gives 22,880,000, the broker wrote 22,000,000. The explicit regex at 121 cannot see the VND because the "$" sits between.
The `labeled_vnd` path (128-133) needs "VND" with a thousands-grouped number, so "22 Million VND" and "15M VND" miss it. [doc, effect [do]]

Narrow fix: when the same line (or the parentheses right after the USD amount) holds a written VND amount of 1.5M or
more, drop the USD candidates and take the written VND. USD stays the answer when no VND is written on that line.
Do not let a VND deposit/fee on another line beat a USD rent (`Rent: $600/month, deposit 15 million` stays 15,600,000).

Gate. Price changes allowed on the set U only (78 posts, up to 97 by the loose test; any post outside set U with a
price change is an unexpected move). On a changed post the new value must equal a VND amount written in the text.
Zero changes in set-complement posts, zero changes in other fields.

## 4. Fault 3: a stray small amount is read as the rent

Now. Four early returns in parse_price have no floor and no context check (the floor of 500,000 sits only inside
`add()` at 145): `labeled_range` 106-111 and `labeled_plain_range` 112-117 take the first number of "price ... 1-1.5
million" or "Price: 37,700 - 39,100 ₽"; `explicit` 121-124 takes "Giá điện 4k" because the label is followed by up to 8
free characters; and a value of 0 can come out of `explicit`/`symbol_price` (3 posts return 0). [doc, effect [do]]
Groups (keyword sort, overlap possible): motorbike line 10 posts, ruble 2, electricity or fee word 9, zero 3, other 4, night range 1. The exact early return per post was not traced for all 26. [chua]

Narrow fix, mechanism by mechanism, not a global floor (a global floor would break `giá 900k` and a cheap-room range
`giá thuê 1 - 1.5 triệu/tháng`, both in the test as guards):
- a range early return is skipped when its line names a vehicle (motorbike, scooter, xe máy, bike, parking) or the
  amount is next to ₽;
- the label of `explicit` must be followed directly by the amount, no utility/fee word (điện, nước, wifi, internet,
  phí, fee, electricity, water, quản lý) between;
- a result of 0 or a negative is never returned (None).
After the early return is skipped the normal candidate scoring decides.

Gate. Price changes allowed on set L only (26 posts). Direction: a low number to a plausible number or to None. No
post with a price at or above 1.5M changes in this fault. Other fields 0.

## 5. Fault 4: currency badge "₫x - 55"

Now. The line meant to ignore badges, parser.py:119, is a raw string with doubled backslashes (`\\u20ab`, `\\s`,
`\\d`), so it matches the literal characters backslash-u-2-0-a-b and never a badge. The working copy of the same idea
exists in another function (parser.py:401). [doc] The badge then competes as a candidate (VND score 20-50) and beats
the real rent when the real rent is a bare "55M" or an "approx" or comes after a USD. [do: 9 posts change value, 19 lose
the only price]

Narrow fix: make the regex at 119 match a badge (copy of 401). Whether the 19 posts that have only the badge as a price
should keep it is question Q4 in questions.md; the test does not decide it.

Gate. Price changes allowed on set B only (28 posts, up to 9 value-to-value and up to 19 to None, to be settled by Q4);
if the owner says keep a lone badge price, the gate allows 9 changes and 19 stay.

## 6. Fault 5: street is an area name

Now. In parse_street (parser.py:602-611) a word "location/address/street/road/đường" followed by up to 100 characters
is looked up in the street catalog. In `Khue Bac 2 Street – Ngu Hanh Son Area` the label is the word "Street" that
ENDS the real street name, so the fragment starts after the dash and the area "Ngũ Hành Sơn" (also a real street in
the catalog) wins. The explicit path (602-611) is the sure route: the label eats "Street" and the fragment `– Ngu Hanh Son Area` hits the
catalog. A second route may sit in `_stable_catalog_street`, where the -100 area penalty (541-542) is lifted by a
label word (527, 536); not confirmed which route fires on each of the 104. [doc; count [do]; route chua]

Narrow fix: a catalog hit that is also a ward or district name counts as a street only if it is written as a street
itself (`Ngũ Hành Sơn street`, `đường Ngũ Hành Sơn`, `123 Ngũ Hành Sơn`), not when the label belongs to the words before
it or a dash/en dash separates them, and not when "District", "Area", "Quận", "phường" follows. When it fails, return
no street (None) rather than the area. Do not touch district or ward.

Gate. Street changes allowed on set S only (104 posts), new value is None or a non-area string. The 3 posts of
S_real keep their street. district and ward 0 changes on all 9,960.

## 7. Gate, fixed before any fix exists

1. Acceptance: `.coord/pricefix/test_pricefix.py` with `PC_ROOT=<tree> LISTING_AI=0`. On main d117cb5: **24 red, 53
   green, 0 red among test_guard_ and the other "stays" tests**. After the fix: all green (R21: Codex does not edit it).
2. Sets: run `sets.py` on the start tree (the one that holds PARSEFIX), save the ids. If a count differs from section 1
   by more than 2, stop and report: the base moved.
3. Whole corpus (diff_rid.py read on start and on work, then compare). `diff_rid.py` GATE is PARSEFIX's (price and
   street 0 changes) and must be loaded with these limits by the coordinator before use, not by Codex:
   - price_vnd changes: only ids in G, U, L, B (243 ids, sum of set sizes 244); everything else 0.
   - street changes: only ids in S (104); S_real 0.
   - district, ward, bedrooms, property_type, available_from, any other tracked field: 0 changes, any row.
   - a row outside its set that changes: 0 allowed (stricter than PARSEFIX's 10).
   - two runs of one tree differ on 0 rows.
4. Blind sample: every changed row (at most 244 for price, 104 for street), up to 60 per fault, seeded 20261103, old and
   new shown as X and Y, a Sonnet agent that saw no rule picks X, Y, both_wrong or unclear. PASS: worse up to 5%,
   unclear up to 25%, per fault. For the street fault, the agent also sees the original line, since "None" is a valid Y.
5. Run every Python test that names parser.py `parse_price`/`parse_street`, db/money.py or listing_ai (R26).

## 8. Done when

Section 7 passes and `test_guard_bot_and_web_read_the_same` holds (parse_listing direct vs read_listing, same price and
street, AI off).

## 9. Not covered here

- AI prompt (no "written VND wins" rule in it, parsefix spec Q8). [chua]
- Spaced night units ("700,000 VND / night"): 6 posts have a spaced "/ night|day|week" the guard misses and read as a
  monthly number (9 to 23 million; probably monthly, not checked). Not in a test. [chua]
- Whether the post-fix values are correct on the 244 changed rows: the blind sample answers that, not the counts. [chua]
- Truth about the "27" in the PARSEFIX table: it counted posts with "mil" or "Price from" inside the guard set; the real
  harm of the guard is 112 posts. The brief's "mil is not read" is still wrong (parse_price reads mil at 198-199).

## Quyết định chủ dự án (popup 2/11, cả 4 theo đề xuất)
- Q1 USD + VND: lấy VND ghi cùng dòng.
- Q2 chỉ giá đêm/tuần: để trống, bot hỏi giá tháng (giữ guard).
- Q3 Ngũ Hành Sơn: chỉ là đường khi viết dạng đường ("đường/street Ngũ Hành Sơn"); 104 bài chỉ khu vực bỏ đường, quận giữ.
- Q4 nhãn "₫x - 55": bỏ nhãn khi bài có giá khác; nhãn là giá duy nhất thì giữ, trừ 9.999.999 (rác) thì bỏ.
- Q5, Q6 (điều phối): khoảng giá USD lấy mức thấp; PARSEFIX lên main trước, chạy lại sets.py, rồi giao PRICEFIX.
