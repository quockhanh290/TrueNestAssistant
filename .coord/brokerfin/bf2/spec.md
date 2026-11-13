# BF2 spec, round 0 (1/11/2026, owner answers added 2/11 VN)

Base measured: D:\TrueNest\TrueNestNAME at 30cbdaa plus uncommitted INTAKE2 (copy at C:\tmp\bf2_name, refreshed 1/11 20:51 Calgary, parser.py sha256 2BE228EC5450). Start only after INTAKE2 is on main. If INTAKE2 still changes parser.py after this date, the coordinator re-measures the frozen rule sha in test_bf2.py.

Acceptance: test_bf2.py next to this file. Counts: see the end of this file. Owner answers Q1 to Q5 are built here, Q6 stays as it is. Decisions: memory project-brokerfin-decisions-01-11, part "Khanh chọn 2/11 VN". The mini app money cell (tr, triệu, k) of the same decisions is not part of BF2.

Layers (R24): every rule goes in a shared function, handlers only call it. New or changed functions go in db/listings.py or a small rule module, db/listing_rules.py, parser.py, db/paste_drafts.py, db/brokers.py, db/gate.py. feat_intake.py and bot.py get calls, context keys and replies only.

Files allowed: db/listings.py, schema.py (allowlist home), webapp/api.py, db/listing_rules.py, parser.py, db/paste_drafts.py, feat_intake.py, bot.py, config.py, db/brokers.py, db/gate.py, db/__init__.py, webapp/static/v2/ui2.js, webapp/static/v2/api2.js, docs/flows/flows-2026-10-18.md, docs/design/api-writes-2026-10-17.md. No other file. No test file. No frozen rule.

## Task 1. DB layer refuses unknown field names

Today create_listing, update_listing (parsed=) and update_listing_field accept any key, strict or lenient (measured: foo_bar, zzz_unknown, qqq stored). Only the web form refuses them (webapp/api.py:719).

Measured list of keys product code writes:
- 39 MASTER_SCHEMA keys and 2 FIELD_ALIASES keys (furnished, deposit).
- Outside those: telegram_username (parser.py:1386, 3.531 of 9.960 RID posts), availability_note (parser.py:1410, 3.305 of 9.960), photo_count (parser.py:1490; web PUT also pushes it through update_listing), map (set_listing_map).
- location is a wrapper handled only inside update_listing_field. private_note and description have their own branches there.
- broker_bot.db real rows (14 listings): photo_count and telegram_username outside schema, nothing else.
- Recording every write during the test run on the copy: 9.160 calls in two runs, the only key outside the list from product code is photo_count (web PUT). Test code alone writes title, address, owner_phone. The second run covers the 7 FWDFIX and INTAKE2 files that errored in the first.

Build:
1. One source: a set of allowed parsed keys = MASTER_SCHEMA + FIELD_ALIASES + the 4 keys above. One function, no second list. listing_rules REQUIRED and EDITABLE stay as they are.
2. _check_parsed_fields refuses a key outside the set with FieldError reason unknown_field when strict. When lenient it drops the key: not stored, not in the returned dropped list that feeds missing_fields, no exception, because a broker must never be asked to fill a key named by code.
3. update_listing_field: same refusal, location and private_note keep their branches. _try_bot_field_update already turns FieldError into a reply; it must return a non empty message.
4. Web keeps its own narrower form gate: the 4 internal keys stay refused by the form exactly as today. The stored row is written back as a whole by the area edit (webapp/api.py:652), so stored bot keys must pass strict.
5. set_listing_map may stay as it is (it writes parsed.map directly).

Coordinator, before handing out: three test files write keys nothing in the product writes, and go red after this task. Codex may not edit tests, so settle them first:
- tests/test_bottom_bar.py:125,128: title (13 calls), plain sample data, swap for a known key.
- tests/test_share_page_full_info.py:72-74: address, owner_phone in SECRETS, written on purpose to prove the public page does not leak them. Do not just delete them: keep the leak check with a row planted past the DB layer, or lenient.
- tests/test_sales_flow_fixes.py:51: owner_phone (with contact on a plain dict), and the update call in test_single_listing_builder_strips_owner_phone_fallback.

## Task 2. "occupied until" gives the free-from date, same on bot and web

Today parse_listing reads none of the three phrases, also inside a full post. Asked for available_from, "đang thuê đến 15/12" and "khách đang thuê tới tháng 12" read as renter_request and the bot offers clients:frompost (also paste:fix with a summary), no date stored. "hết hợp đồng 15/12" answers "Ngày chưa đúng". Web refuses all three with bad_date.

Frequency on 9.960 RID posts: 1 hit (0,01%), and its shape is "Ngày 19/10 hết hợp đồng cũ", date first. So this rests on the owner's report of real broker wording, not on corpus weight. RID holds finished posts, not answers to a bot question, so it says little about replies.

Build:
1. One function in db/listing_rules.py that reads the phrase, with and without accents, any case. normalize_available_from and parse_availability both call it. Date = the date as said, no plus one day, year by the same rule as a bare 15/12 (normalize_available_from, today= keeps working).
2. Q1, decided: a month only phrase means the first of that month, by the same rule as a bare 1/12. Covers "đang thuê tới/đến tháng 12", "hết hợp đồng tháng 12" and "trống từ tháng 12", also without accents.
3. Q1, decided: the date said first is read the same: "Ngày 19/10 hết hợp đồng cũ", "15/12 hết hợp đồng". Note: 19/10 on 1/11 follows the bare rule, a passed date inside the 6 month window becomes today.
4. Renter verdict stays. Do not touch looks_like_renter_request or intake_verdict. In route_intake, when field_name is available_from, or a listing is waiting, and the shared function reads a date, the action is context, so the existing correction path stores the date. _handle_confirm_correction calls intake_route again, so that door needs the same step or it still offers a client.
5. Path ud["editing"] and the web POST and PUT go through normalize_available_from and need no new branch.
6. Nothing waiting and no question open: behaviour unchanged, no test.

## Task 3. Current listing has no room for the held photos (Q2, decided)

Measured: 20 photos on the listing, 1 or 3 held, tap paste:cur: "Đã thêm 0 ảnh vào tin đang xác nhận ✓", held photos gone, no way back. kept_paste_callback takes the hold first, then asks can_add.

Build:
1. Check room before taking. Read the hold without removing it (a new function in db/paste_drafts.py).
2. No room: the hold stays. Edit the question: names the limit of 20 and the number added, 0, as a digit (guard test_guard_note_no_room_at_all_is_told in test_intake2_r3 holds this), no check mark, buttons "Bài i" (same _late_photo_drafts) and "Căn mới", no "Tin đang xác nhận".
3. Room for some: add the part that fits in order, keep the rest in a hold, same question with the same buttons, reply says how many were added. The rest keeps working: "Căn mới" and "Bài i" get only the rest.
4. Room for all: unchanged, the hold is gone and nothing is asked.
5. A second tap of the old button loses nothing: a full listing answers again, the hold stays.

Not measured: single photos make one question each, so a large surplus means many questions.

## Task 4. Two plans, 300 listing cap stays (Q3 answer B, decided)

Remove enterprise from config.RATE_LIMITS_PER_HOUR. Reader is db/listing_rules.py:404 with free as fallback. 0 enterprise rows in every DB measured: broker_bot.db 3 free, TrueNestE2E free 1 and pro 1, 2 backups, rental.db has no broker tier table. 1 pro row in premium_requests.

Build:
1. TIER_ORDER = free, premium. Nothing else named enterprise stays in product code: drop ENTERPRISE_LISTING_THRESHOLD, requires_enterprise_tier, the enterprise_volume key in db/gate.py FEATURE_TIER and FEATURE_NAME_VI, the comments in db/brokers.py:183 and db/gate.py:376, the exports in db/__init__.py, feat_intake.py:877 and 1565 and 1585, webapp/api.py:748, api2.js:200, ui2.js:157. Careful order: removing it from TIER_ORDER alone makes TIER_ORDER.get(min_tier, 99) stop every broker above 300 listings with no plan to buy, so the gate must leave tier_allows.
2. New db.brokers.LISTING_CAP = 300, the same limit, still "more than 300 active listings" (300 passes, 301 stops), free and premium alike.
3. One rule: listing_rules.listing_cap_refusal(broker_id) returns None or {"kind": "listing_cap", "text_vi": ...}, shaped like listing_rate_limit_attempt. Text says to contact admin, with the broker's pronoun, no upgrade words, no price.
4. Bot, both doors (feat_intake.py:877 new post button, 1585 final submit): send text_vi with menu_button_keyboard, no "Xem các gói" button. Not send_gate: no plan opens this.
5. Web: {"error": kind, "error_vi": text_vi}, 403, not 402, because paying does not lift it. ui2.js: ERROR_TEXT key listing_cap with an admin sentence replaces enterprise_required. error_vi wins in that function already.
6. Docs: docs/flows/flows-2026-10-18.md lines 187, 199-201, 224, 1016, 1055 and docs/design/api-writes-2026-10-17.md lines 84, 126, 148, 157 say the new rule. docs/reviews stays, it is history.

Open, no build: "contact admin" has no tool behind it. With enterprise gone nothing lifts the cap for one broker. Measured need: 1 account of 1.331 above 300 on Nhà Tốt, the platform account of 940 listings.

Coordinator, before handing out: Codex may not edit tests. These old tests name enterprise and must be changed first, exact lines:

tests/acceptance/planrules/test_planrules.py
874: def test_i2_guard_enterprise_volume_gate_is_untouched(h):
875:     """Green on main on purpose: over 300 active listings needs Enterprise, for Free and paid alike."""
881:     assert not db.requires_enterprise_tier(FREE) and not db.requires_enterprise_tier(PREM)
885:     assert db.requires_enterprise_tier(FREE) is True
886:     assert db.requires_enterprise_tier(PREM) is True                 # paying Premium does not lift it
887:     assert gate.FEATURE_TIER["enterprise_volume"] == "enterprise"
888:     stored(h, ADMIN, "enterprise")
889:     h.listing(uid=ADMIN)
890:     bulk_listings(h, ADMIN, 300)
891:     assert db.requires_enterprise_tier(ADMIN) is False

tests/test_gate.py
22:     "followup": "free", "broadcast": "premium", "enterprise_volume": "enterprise",
39:     for broker_tier in ("free", "premium", "enterprise"):

tests/test_money_premium.py
39: def test_enterprise_volume_gate_uses_displayed_pro_price_not_empty_brackets():
40:     text = feat_premium.premium_gate_text("enterprise_volume")
41:     assert "Premium 💎 (149k/tháng)" in text
42:     assert "()" not in text

tests/test_admin_test_tier.py
71:     result = brokers.set_test_tier(ADMIN, "enterprise")
Line 71 stays green as a "bad tier" sample once the tier is gone: measured on the reference tree. tests/test_money_premium.py 39-42 also stays green, because premium_gate_text does not read the key, but it names enterprise: rename it to a feature that exists. Red on the reference tree: test_i2_guard_enterprise_volume_gate_is_untouched and test_feature_refusal_for_every_feature_and_tier.

## Task 5. Junk at the selling points step (Q4, decided, replaces the 1/11 rule for this cell)

Measured on the INTAKE2 tree: "Thu mua laptop cũ giá cao, gọi ngay 0905123460 để được báo giá tốt nhất nhé" (75 characters) changes the listing's phone, reads the phone as a price of 905.123.460, adds the words to the post. The broker is not told about the phone.

Build:
1. route_intake: a new context key highlights_stage, set in bot.py where field_answer is set. When it is true, the text is at least 40 characters, raw_kind is not_rental and parse_listing reads primary_phone or price_vnd, the action is fixask. Nothing is written to the listing, no strike, the stage stays open. Only those two fields decide. Sale and renter still leave first, as they do today.
2. The button runs the existing correction path, so the text then applies.
3. Every phone change at this step names the old number and the new number in the same message: typed text under 40 characters, the button, and a photo caption while the stage is open (_handle_confirm_photo). One small function in db/listing_rules.py builds that sentence. No sentence when the number did not change or the listing had none.

Left open by the owner's answer, do not build: under 40 characters with a phone still applies, the broker now sees both numbers ("Vay tiền nhanh lãi thấp 0905123461"). From 40 characters with no phone and no price still goes down the old path, property type can change ("Thu mua laptop cũ giá cao, thu mua điện thoại cũ, sửa máy tính tận nhà" reads house, 70 characters). "Thu mua laptop cũ giá cao" (25) stays a selling point. A phone change on the plain summary, outside this step, stays silent.

Do not change the area stage.

## Task 6. Length limits and the frozen rule (Q5 and Q6, decided)

Keep 40 and 120. Frozen sale rule v8 (sha 2f0534119952) stays; guards test_guard_t6_* hold them.

Build (Q5): in route_intake, where a not_rental text from 120 characters returns refuse, return fixask when pending_listing is true. No strike, nothing written. The same line serves photo captions, as the 40 to 119 branch already does.
Stays refuse with strike: nothing waiting, a basket with no summary, a question with no summary, forwards (their route context carries no pending listing). Applied as written: "lúc căn chờ" = a summary is waiting, so a basket alone does not count. Sale from any length stays refused.

Changed cells of .coord/intake2/matrix, measured on a reference tree holding tasks 3 to 7, 104 cells run (every t_junk, t_junk_long and t_hl), all 12 green on the copy before the change:
- Q4, flow becomes fixask: S13 t_junk.
- Q5, refuse becomes fixask: t_junk_long in S06, S07, S08, S09, S10, S11, S12, S13, S17, S26, S27.
L1 S13 t_hl stays. S33 blocked stays. S03 to S05, S14 to S16, S18 stay refuse. S17 and captions from 120 count as a waiting listing because the same route context says so; that is the literal reading.
The matrix is generated: the coordinator changes summary_row and stage_row in tests/acceptance/intake2/test_intake_matrix.py, 12 cells, before handing out, and regenerates matrix.md. The other 1.049 cells were not run on the reference tree.

## Task 7. Bold mark inside a price (corpus post 5)

Rule bug, not AI. "💰 1**5,000,000 VND/month**" reads 5.000.000 in parse_price, so parse_listing and read_listing with AI off both store a price 10 million too low, and nothing tells the broker. AI on read 15 million. The rule is called with text as is.

Measured on 9.960 RID posts, full_text, read only: 898 hold **. The rule below changes the price of 66 posts: 66 now equal the RID stored price, 0 worse, 0 neither. intake_verdict changes on 0 of 67 posts the rule touches. 2 range posts stay as they were. Stripping every ** instead changes 83 posts: 68 right, 14 lose a right price, 1 neither. RID price_vnd is the rule of another system, not ground truth.

Frequency for the bot is lower than for RID: the bot reads message.text (no text_markdown in bot.py or feat_intake.py), so ** arrives only when a broker pastes the literal marks. The ** in corpus and RID come from how RID stored text. Not measured on bot traffic.

Build: in parse_price only, before _norm, drop a run of exactly two stars that sits inside a number, that is after a digit, or after a digit plus comma or dot, and before a digit, a comma or dot plus digit, or a money unit. Do not drop every **: that was measured and it breaks 15 posts, for example "**Price:** **$302** ... (8M VND)" turns from 8.000.000 to the USD conversion. Do not touch _norm, intake_verdict or any _SALE_ pattern.

## Done when

test_bf2.py all green, unchanged. R26 test files green. Reported: every new or changed function with its layer.

Counts: 66 tests. On the copy of the base 40 red, 26 green. On the reference tree (tasks 3 to 7, tasks 1 and 2 left out on purpose) 9 red, 57 green: only those 9 are red, 7 T1 and 2 T2. The reference does not show tasks 1 and 2 can go green: 7 T1 and 2 T2 tests stay unproven.
