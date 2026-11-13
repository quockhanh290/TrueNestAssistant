INTAKE2. Read D:\TrueNest\codex_rules.md first; rules R1 to R26 apply. Start only after FWDFIX is on main. Branch from main. Do not commit.

GOAL
Owner decisions of 31/10, two rounds, from a broker simulation (.coord/brokersim/rootcause-2026-10-31.md, Loi 1, rest of Loi 2, Loi 3).
1. A full post, pasted or sent as a photo with a caption that is a full post, while a summary is waiting: the earlier listing stays exactly as it is, the new post queues as a forward does. A short correction stays a correction, including "2PN Hai Chau". The under 5 second path that joins an open basket must not produce a hybrid listing either.
2. Someone looking for a home: no listing; the bot suggests adding a client, with an Add client button that fills the form from the post. A sale post, including "Ban nha 3 ty" and a sale with a sitting tenant such as "Ban 2,9 ty, dang cho thue 12tr", is refused like rubbish. is_renter_request is not the gate. Advert openers aimed at the reader, such as "Ai dang tim phong...", stay listings: a described home at a fixed rent is an offer. A sale is the pair of a sale word anywhere and a price in billions or a sitting tenant; a post that opens with cho thue, or says cho thue hoac ban, stays a rental.
3. A post with several prices: keep one listing, warn "bai co nhieu gia", no auto split. No false warning on a one-price post. One flat priced by client type or by term also warns.
4. A captionless photo after B became a kept draft, while A's summary waits: ask once, one tap, which post it joins. Reuse the existing question.
5. A full post while the bot asks a field other than price leaves A alone and goes on as a new post, as the price question already does.

FILES YOU MAY EDIT
parser.py, db/listing_rules.py, db/paste_drafts.py, bot.py, feat_intake.py, feat_clients.py, webapp/api_clients_deals.py, docs/flows (the flow doc for intake), and the old tests listed in .coord/intake2/old-tests.md. Anything else: stop and report.
DO NOT TOUCH (another session owns them): db/matching.py, db/renter*.py, feat_renter*.py, webapp/static/v2/forms.js.

SHARED RULES (G8, R24: rules live in the domain layer, never in a handler. Bot and web call these same functions.)
A. parser.intake_verdict(text, *, photo_context=False) returns (kind, reason); kind is listing, renter_request or not_rental. Order: sale check, renter check, then the existing is_rental_relevant(text, photo_context=photo_context). Do not change the verdicts of is_rental_relevant. Port looks_like_renter_request from .coord/intake2/measure/cand_v8_frozen.py (sha 09b4c151620c) unchanged, including every pattern and the HEAD limit of 110. The sale rule is already in parser.py since FWDFIX 30cbdaa, under the private name _looks_like_sale, next to _SALE_* patterns: reuse it, no second copy, no rename. Replace the one pattern _SALE_EITHER with EITHER from cand_v8_frozen.py, copied character for character (owner 31/10: a home offered both ways counts as a rental). No other sale pattern changes.
The sale check is not a bare _looks_like_sale call. is_rental_relevant has an exception: a post with a rent price and bedrooms and no billion stays a rental, because "ban" there describes a nearby shop. Move that condition into one private function, _is_sale_post(text), that both is_rental_relevant and intake_verdict call. is_rental_relevant keeps its verdicts on every input. Tests c12 and test_guard_gold cover this.
feat_intake._process_buffer calls is_rental_relevant with photo_context=True; where it moves to the verdict it passes photo_context=True. That file is the measured rule; any edit to a pattern invalidates measure.md. Private names, no second copy.
B. db/listing_rules.py post_is_full_post(text) returns True when (len(text.strip()) >= 40 and price_answer_is_new_post(text)) or len(text.strip()) >= 120. Do not change price_answer_is_new_post; it is pinned by tests/acceptance/e2efix3 and feat_listings.py line 1330 uses it. Do not write a second field check.
C. db/listing_rules.py several_prices_notice(text) returns a warning sentence containing the words nhieu gia (with Vietnamese marks) when has_several_prices from cand_v6_frozen.py is true, otherwise an empty string. Port rent_amounts and has_several_prices unchanged. The sentence says the bot read one listing and that the broker should check the price.

THE ORDER THAT MATTERS, on every entry point
Check the verdict first, then length. A renter or sale text must never be treated as a post or as a correction when it is long, and a short correction must still reach the correction code.
Verdict and length are checked only on text that arrives while no client form or other non-listing flow is active; the existing order in on_text stays for those.

ENTRY POINTS
1. Summary waiting, plain text. At the top of feat_intake._handle_confirm_correction, before awaiting_area and awaiting_highlights:
 renter_request: leave A alone, send the suggestion with the button.
 not_rental with a full post (post_is_full_post true) or a sale: leave A alone, refuse as bot.py step 5 does, including the spam strike, since this is hand typed text. A forward never strikes.
 listing and post_is_full_post true: leave A alone, handle the text as a new post. No photo means it becomes a kept paste draft through the existing _keep_and_tell path, the same as a forward with no photo. A stays in confirming.
 otherwise: today's correction code.
2. Summary waiting, photo with caption, feat_intake._handle_confirm_photo: same four outcomes. A full-post caption builds B with its photo and puts it in confirming_queue through the code the forward path uses around the confirming_queue append at feat_intake.py 985 and 1127. No new queue.
3. Summary waiting, hand album with a caption: same, through _flush_media_group. All photos go to B.
4. Summary waiting, B text then B photo. In on_photo the confirming branch runs before the buffer and pulls the photo into A. Fix: if the user has an open hand basket holding text, the photo goes to that basket before the confirming branch. A keeps its photos, B gets this one.
5. Under 5 seconds, basket open with text and at least one photo, and a new text arrives. In bot.py at the buffer branch (should_keep_text_buffer_before_next_text, then buf["texts"].append): a full post flushes the basket as A and opens a new basket for B. Put the decision in db/paste_drafts.py next to the existing should_keep functions. Short text joins as today. A renter or sale text does not join: A flushes unchanged and the verdict rule runs.
6. Same check in _handle_single_photo for a photo whose caption is a full post, around the basket join near feat_intake.py 2684 (buf["texts"].append(caption)), and in _flush_media_group_inner for a hand album around 2251-2281.
7. bot.py step 4, the natural-language search: run it only when post_is_full_post(text) is false. looks_like_query matches words such as xem tin and tim giup, so a long advert or renter post stops there today and a free broker sees the Premium gate. A short search stays a search. Normal paste, bot.py step 5: replace the is_rental_relevant call with intake_verdict. not_rental keeps its current branch including maybe_strike_for_repeated_event(uid, "spam_content"). renter_request gets the suggestion, no strike, no duplicate check.
8. Forward text, feat_intake._forward_relevance_refusal and every caller; forward photo and forward album: same verdict. A rejected album keeps the existing rejected flag so late photos are dropped.
9. Bot asking a field, feat_intake._handle_answer. The price branch keeps price_answer_is_new_post as it is. Add, before the other fields are read: if field is not price and the verdict is listing and post_is_full_post(text) is true, take the same exit as the price branch (clear awaiting and optional_followup, tell the broker, return False). Renter and sale texts: leave A alone, suggestion or refusal. A short answer stays an answer. Same for a photo with a full-post caption.
10. Late photo. In on_photo and the album flush, when a captionless hand photo or album arrives, a summary waits, no hand basket is open, and the broker has at least one kept draft with text and no photo that arrived after the waiting listing (owner 31/10: a photo after post B). A kept draft older than the waiting listing does not count and gets no button: the photo goes to A as today, tests/acceptance/paste_no_photo/test_pnp_r4.py pins that. Then: hold the photos with db.hold_photos_for_choice and send one question, built like _ask_forward_text_choice. Buttons: one paste:pick:<draft id>:<hold id> per such kept draft, one new paste:cur:<hold id> for the waiting listing, and the existing paste:new:<hold id>. Add a cur action in the paste callback handler: take the held photos for that broker, and only if a summary is still waiting in that broker's state, add them to A with the code _handle_confirm_photo uses. Otherwise answer with the existing expired message and leave the listing alone. A pick on B goes through the existing path; B waits behind A. With no kept draft, the photo goes to A as today. Album photos make one question. A forwarded photo keeps the FWDFIX rules.
Line numbers were checked on main 30cbdaa; find the code by name if they moved. FWDFIX added stray_photos and stray:yes:<id> in _handle_single_photo for the case with no summary waiting; do not touch that path, the late photo rule here runs only while a summary waits.

RENTER SUGGESTION
One message, one inline button, callback data exactly clients:frompost. The post is too long for 64 byte callback data, so store it in ctx.user_data under a new key, latest post wins. The handler in feat_clients sets adding_client to step paste_confirm with parse_client_freetext(text) as parsed, sets active_text_flow to clients as the normal path does, and shows the existing _paste_confirm_text and keyboard. Do not write a second confirm screen. If the stored text is gone, say so briefly and create nothing. Route it in bot.py beside the other clients: callbacks and add it wherever those callbacks are listed. Use the broker's pronoun helper. No client row is created until the broker confirms.

SEVERAL PRICES
Bot: add the notice to the summary and to the kept-draft message, for hand paste, forward and a queued post when it comes up, once per post. Keep exactly one listing and the parser's price. Do not change the stored data.
Web: webapp/api_clients_deals.py parse_text_api, kind listing, adds out["intake_kind"] from intake_verdict and appends several_prices_notice to notice_vi, keeping any area notice in the same string. pages-forms.js already shows notice_vi; no JS edit. For renter_request and not_rental, also set notice_vi with one short sentence; the form still works, because parse_text_api never writes.

DOCS
Update the intake flow doc in docs/flows with the verdict order and the queue rule.

MUST NOT HAPPEN
- Any listing holding text of two posts, or the price of one and the address of another.
- A waiting listing changed in text, price or photos by a full post, a renter post or a sale post.
- A renter post counted toward the spam strike, or creating a listing or a kept draft.
- A sale post creating anything, or offering Add client.
- A short correction, listed in CORRECTIONS in the tests, becoming a new post.
- A second implementation of price_answer_is_new_post, of the verdict, or of the notice.
- is_renter_request called on the verdict path.
- is_rental_relevant verdicts changing on the 300 gold posts.
- Business data in CloudStorage, a new table, or a schema change.

ACCEPTANCE
Copy .coord/intake2/tests/test_intake2.py to tests/acceptance/intake2/test_intake2.py. It imports the FWDFIX harness. Do not edit it; if you think a test is wrong, stop and report. 60 tests on main 30cbdaa: 48 red, 12 green (11 test_guard_ and test_d1, which is green through is_rental_relevant). Those 12 must stay green. Count a failed subtest as red: .coord/intake2/baseline_by_test.sh <tree> <out> prints red and green per test; pytest itself reports a test with a failed subtest as passed. Run with LISTING_AI=0 and a temp BOT_DB_PATH, then the full suite and the simulator. Follow .coord/intake2/old-tests.md; a red old test outside that list is reported, not rewritten.
R26: run every test that mentions a file you edited.

MUTATIONS (the gate will run these in-process; each must turn the named tests red)
M1 drop the verdict check in _handle_confirm_correction: a1, c5, d3.
M2 drop the check before awaiting_highlights and awaiting_area only: a6, a7.
M3 remove the length-120 branch of post_is_full_post: a9, f1.
M4 remove the length-40 condition: guard a10, f2.
M5 photo branch of on_photo stays before the basket: a5, b4.
M6 buffer branch always joins: b1, c6.
M7 _handle_single_photo always joins: b2. Album path always joins: b3.
M8 renter posts go through the spam branch: c4.
M8b sale posts skip the strike: guard d2.
M9 sale check removed from intake_verdict: equivalent while is_rental_relevant refuses every sale and no post is both renter and sale; the gate records it as equivalent, not as a miss.
M10 verdict order swapped so a listing check runs first: c1.
M11 several_prices_notice ignores deposit and fee skipping: guard e5.
M12 web drops the area notice when both apply: e7.
M13 button stored data removed so the form opens empty: c2.
M14 stale button creates something: c3.
M15 search step runs before the full-post check: c9.
M16 late photo goes straight to A: g1, g2.
M17 other-field check removed: a13, a14.
M18 paste:cur ignores the waiting-summary check: g5.
M19 paste:cur ignores the owner: g6.
M20 skip list treats nuoc ngoai as a water fee again: e1, e6 by_client.
M21 sale check requires no rent word: d1 tenant cases.
M22 audience check removed from the renter rule: c7.
M23 offer_shape always false: c7 ai_nhu_cau, ai_can_xem, looking_headline.
M24 AI_OPEN also accepts ai co: c1 ai_co_can.
M25 sale pair needs the word at the start: d1 mid_sentence, gia_ban.
M26 rent opener no longer protects: c7 rent_first.
M27 _SALE_EITHER back to the old pattern: c11.
M28 price-between branch of EITHER removed: c11 price_between, or_price_between.
M29 EITHER drops the guard against cho thue lai: d1 lease_back.
M30 intake_verdict calls _looks_like_sale bare: c12.
M31 intake_verdict ignores photo_context: f7.
M32 a forwarded sale strikes: guard d5.
M33 the strike is dropped while a summary waits: d3.

DO NOT BUILD
A button on the renter suggestion such as This is a rental post (owner, 31/10: not now). Automatic splitting of a post with several prices. Blocking the web form on a renter or sale text: web shows the notice only.

RULE STATUS
The v8 rule is frozen, sha 09b4c151620c: v6 with EITHER changed. It passed the 9 checks of blind set 5 on blind set 7, on 31/10. It failed one added check: a home offered both ways taken as a sale, 3 of 30, need 5%. The owner chose to keep v8 with that known gap and no change of threshold. Do not edit a pattern.
The rule was measured on the tree with bare nha removed from is_rental_relevant (FWDFIX round 3). The renter, sale and several-price checks do not depend on it; the short sale post and rubbish tests do reach is_rental_relevant, so FWDFIX must be on main first.

SUBMIT
Files changed, acceptance count, full suite count against a main baseline, simulator count, any test you could not satisfy. Not checked in real Telegram unless you did; say so.
