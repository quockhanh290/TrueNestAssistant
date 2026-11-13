# PRICEFIX questions for the owner (2/11/2026)

Numbers are from the 9,960-post corpus on main d117cb5 (sets.py). None of these blocks the tests: no test depends on
an answer. Each answer changes a gate limit in spec.md, as noted.

## Q1. A post with both USD and VND: which one is the rent?
Example: `Price: $880 USD / month (22 Million VND / month)`. Main stores 22,880,000 (880 x 26,000).
- A. The VND the broker wrote, when it is on the same line. [recommended] Measured: 78 posts change; the median
  change is 4%, 4 posts move more than 5%, 2 more than 10% (one post moves 337 times, cause not looked at: open
  it by eye first).
- B. Always the USD amount (broker's own currency label). 0 posts change, the 22,880,000 stays.
- C. Ask the broker when the two differ by more than 3%. Needs a new question in the bot and web flow, so it is not a
  parser change.
Why A: the broker typed the VND amount to be read as VND; the USD figure in these posts is the converted copy
(the feed adds a ruble figure too). Evidence level: pattern in 78 posts [do], the broker's intent [chua].

## Q2. A post that gives only a night or week price
Today the parser leaves price empty and the intake asks again. 1 post in 9,960 is a real night rate (549958,
6,000,000 VND/night with a weekend surcharge); another 6 posts write "/ night|day|week" with a space and are read as
a monthly number today (9 to 23 million, probably monthly, not checked).
- A. Keep it unread and ask. [recommended] 1 post affected.
- B. Read it as nightly x 30. Would store 180,000,000 for the post above; no check that this is right.
- C. Store it in a separate "nightly price" field. New schema, outside this round.
Related: a post with a VND monthly price and a motorbike "150k/day" line and no month word is unread today (tested by
hand, 1 synthetic text, not in the corpus count). Fix 1 as proposed would still leave it unread, because "150k/day" is
an amount with a day unit. Keep, or read the larger amount? Recommend keep: no measured post needs it.

## Q3. "Ngũ Hành Sơn" is both a district and a real street
Main stores it as the street on 107 posts. 3 of them write a street form ("Ngu Hanh Son street", "123 Ngũ Hành Sơn");
104 are only the area (`Khue Bac 2 Street – Ngu Hanh Son Area`).
- A. Street only when written as a street (street/road/đường word next to it, or a house number before it); else no
  street. [recommended] 104 posts lose the street (street becomes empty; district stays).
- B. Keep the area as street when nothing else is found. 0 posts change; the broker sees the district as the street.
- C. When the area is the only street candidate, store the street that precedes it ("Khue Bac 2") if the post has one.
  Not measured how many of the 104 have one; the street catalog does not hold most of those names (Khue Bac 2, Vu
  Mong Nguyen). Would need a catalog change; outside this round.
The same question exists for the other area names (Hải Châu, Sơn Trà, Thanh Khê, Liên Chiểu, Cẩm Lệ, Hòa Vang):
they showed 0 posts in the corpus count today, so no rule is written for them. [do for the count, chua for new posts]

## Q4. The "₫x - 55" badge when it is the only price in the post
Measured: 3,153 posts carry the badge; 444 get a price equal to its number, but only 28 would change if the badge
were ignored: 9 would take another value, 19 would lose their only price (price becomes empty, intake asks).
72 of the badges are "₫9,999,999 - 55", a filler; 8 of the 19 lone ones are that filler, 11 are a plausible number
(5.5M to 12M) that may be a copy of the real rent. Whether those 11 are right was not checked. [chua]
- A. Ignore every badge (the code's own comment says "badges are not rent"). 19 posts lose a price; 11 of them may
  have been right.
- B. Ignore the badge when the post has any other price; when it is the only price, ignore only the filler
  "9,999,999". [recommended] 9 posts change value, 8 lose the filler price, 11 keep their badge price.
- C. Keep as today. 0 changes; 12 posts keep 9,999,999 as the price, 9 take the badge over the real rent.
Hazard for any fix: the badge shape also matches a real range like `VND 35–40 million/month`; stripping it empties the
price of 1 post (581270). The test keeps that post's shape green.

## Q5. A written VND range in a USD post, e.g. `$491 – $509 | 37,700 – 39,100 ₽ (13M – 13.5M VND)`
The range minimum is the advertised rent everywhere else (parsefix convention "a labeled range is the minimum").
- A. Minimum (13M). [recommended, same rule as every other range]
- B. Middle value. No measured need.

## Q6. Order of work
These five touch parser.py (price block 85-237, street 592-649, 506-546). PARSEFIX touches the same file. Recommend:
PARSEFIX merged first, then sets.py re-run on the new main, then PRICEFIX. If a count in spec.md section 1 moves by
more than 2 after PARSEFIX, stop and re-measure.
