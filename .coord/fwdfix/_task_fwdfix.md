# FWDFIX: forwarded text and photos of one post become one listing

Base: main at 8802f90 (rebase on the newest main before you start). Read D:\TrueNest\codex_rules.md first. Report in Vietnamese.
Acceptance tests: tests/acceptance/fwdfix/test_fwdfix.py (the coordinator copies it from .coord/fwdfix/tests/). They are ACCEPTANCE under R21: do not edit them. Old tests: see .coord/fwdfix/old-tests.md, the only old tests you may change.

The owner settled every open question on 31/10 (.coord/fwdfix/_decisions.md); the rules below are final. Both timing numbers are unmeasured on real Telegram and will be re-tuned after the real session, so keep each value in one named constant.

## What is wrong today (measured on main with the mock harness, 39 of 54 acceptance tests red)

1. A post forwarded as text plus a separate photo does not join, in either order. Text first: the text stays kept and the photo makes a listing with empty text. Photo first: a listing with empty text and a separate kept text. Cause: the forward branch at the top of feat_intake.on_photo goes to _handle_single_photo, whose forward branch calls _process_buffer directly and never reaches db.route_photo. bot.on_text does the same through handle_forward_text and never reaches db.route_text.
2. Photos that arrive without media_group_id: 3 photos make 3 listings. The docstring of utils.get_forward_source says the 5 second buffer groups them. That is false: forwards never touch the buffer.
3. A forwarded photo meant for a listing already saved always makes a new listing with empty text, even when the broker just tapped Add photos, when the bot is asking for photos, or when the mini app photo handoff is armed.
4. The kept-post choice button is 82 bytes of callback_data: paste:pick: is 11, the draft id is 35, the separator 1, the hold id 35. python-telegram-bot 21.6 gives MAX_CALLBACK_DATA = 64. The mock does not check this, so no test ever saw it. Not tested on real Telegram, so treat the question as broken there.
5. python-telegram-bot 21.6 has no forward_from_chat on Message. Only forward_origin reaches production, so the old harness tests go down a branch production never uses. The acceptance tests use forward_origin.

## Words

- Loose unit: a forwarded photo, or a whole forwarded album after its 2 second quiet time, whose caption is empty after strip_forward_noise. A caption that is only a channel footer counts as empty.
- Complete post: a forwarded photo or album with a real caption.
- Forward text: forwarded text, not empty after strip_forward_noise.

## Rules

R-A. A complete post is always its own new listing, created at once as today, whatever was forwarded before it. Never join it to anything.
R-B. A forward text is never joined to another text. Two texts are two kept posts (owner decision 21/10).
R-C. No listing is ever created from a loose unit alone. A loose unit with nothing to join is kept as a photo-first paste draft through db.keep_buffer, with the normal kept notice asking for text. This replaces the old empty-text listing.
R-D. Automatic joining needs all of the following, measured from the previous forward of this broker:
   - gap at most FORWARD_JOIN_WINDOW = 5 seconds (owner, 31/10). Use time.time() taken when handling finishes, so the 1 to 1.5 second typing delay and the AI read in _process_buffer do not eat the window. Updates are handled one at a time (no concurrent_updates in bot.py).
   - same label from get_forward_source.
   - when both messages carry forward_origin.date, the two original dates differ by at most FORWARD_ORIGIN_GAP = 120 seconds (owner, 31/10). When either date is missing, skip this check.
R-E. Outside those conditions nothing joins by itself. One tap decides (owner, 31/10), see the table.
R-F. The join state for one broker lives in ctx.user_data["forward_join"], with kind, source, origin_ts, at, and where needed draft_id, listing_id, hold_id, album, burst. Add forward_join to PENDING_STEP_KEYS in utils.py. It is only a short helper: every post stays durable in paste_drafts, so a restart loses no post, it only turns an automatic join into a one tap question.
R-G. Layer rule R24: the decision is a plain function in db/paste_drafts.py, exported from db/__init__.py, with no telegram import. Suggested names: forward_photo_action(state, is_album=, source=, origin_ts=, now=) and forward_text_action(state, source=, origin_ts=, now=), returning an action name. feat_intake.py only reads the message, calls the function and acts. There is no web forward path, so there is no web caller and no bot = web parity test; keeping the rule in db/ is what keeps it shared.

## Decision table for a loose unit

State still valid under R-D, by state kind:

- text, one text in this burst: join. Complete the kept row with the photos through _complete_kept_photo. New kind open for a single photo, closed for an album.
- text, two or more consecutive texts in this burst (count burst in state; old kept posts do not count): ask, as below. Owner decision 21/10: several posts means the broker chooses.
- photos: a single photo onto a single-photo row is added with db.add_photos_to_draft. If either side is an album, start a new kept row. Different albums never pool.
- open: a single photo is attached to that listing, respecting photo_rules.can_add. Over the cap: send the refusal once and make no new listing. An album starts a new kept row.
- closed: start a new kept row, with no question.
- held: a single photo joins the same hold (new db function add_photos_to_hold). No second question. An album starts a new kept row.
- stray: a single photo joins the open question's list. No second question. An album starts a new kept row.

State not valid (or missing, or its row is gone):

1. Kept text posts exist: hold the photos with db.hold_photos_for_choice, ask with one button per text post plus one button for a new post, callback paste:new:<hold id>. New kind held.
2. Otherwise a listing of the broker created within 2 hours, same statuses as _handle_single_photo: ask the existing stray question with stray:yes and stray:new, holding all photo ids in stray_photo["file_ids"]. Keep the file_id key for the typed path. New kind stray (owner, 31/10: ask once per batch).
3. Otherwise start a new kept row.

## Decision table for a forward text

- State valid and kind photos: complete that row through complete_photo_first_text, keep forward_source and reply to the forwarded message. New kind closed. Closing matters: in photo A, text A, photo B, text B, photo B must not join listing A.
- Otherwise keep the text as today through _process_buffer. New kind text, burst = previous burst + 1 when the state was a valid text state, else 1. If exactly one photo-first row exists (db.route_text), the kept notice also carries a button paste:merge:<text id>:<photo id>. Tapping it completes the text row with those photos and deletes the photo row.

## Complete posts set state

- A complete single photo sets kind open with its listing id, so a caption on the first of three photos with no media_group_id still gives one listing with 3 photos.
- A complete album sets kind closed.

## Explicit photo modes (owner, 31/10)

Before any of the above, in the forward branch of on_photo: when a loose unit arrives and one of these is armed, send it down the existing typed path, unchanged: web_photo_target that has not expired (an expired one counts as not armed; disarm it as the typed path does), adding_photos, or awaiting with field photos. A complete post keeps ignoring these modes and stays a new listing (comment F0 keeps its meaning for captioned posts; update its wording).

## Hourly cap

Owner decisions Q8 and Q11 of 23/10 stay: at the hourly limit a photo that starts a post is refused with one strike and one reply, and an album is one strike and one reply however many photos it has. tests/acceptance/err1_clean/test_e1c_strike.py pins this and stays unchanged.
So in the forward branch of on_photo: a photo with media_group_id calls listing_rate_limit_attempt as today, keyed by album. A single loose photo calls it only when the decision function says it starts a post (not valid state, or a start action). A single photo that joins, is added, is attached or extends a question is part of a post already counted, and must earn no strike. A refused photo must not change forward_join. The cap also still runs in _complete_kept_photo and complete_photo_first_text, and for complete posts and forward text as today.

## Button size

Every paste button must fit 64 bytes. Shorten new ids in db/paste_drafts.py to uuid4().hex[:16] for both pd: and ph:, which gives 50 bytes for paste:pick and 51 for paste:merge. Keep the format paste:pick:<draft id>:<hold id>, which old tests parse. Rows made before deploy keep long ids and live at most 3 days; that is accepted. kept_paste_callback gets the two new actions new and merge, both checked by owner, both safe to tap twice, on an old message and from another broker (R11).

## Design check already done

A throwaway prototype of exactly these tables, outside the repo, passed all 54 acceptance tests, so the tests do not contradict each other. It is not a code source; write your own. It touched no bot.py logic and needed no schema change. Its full suite run listed the old tests in old-tests.md.

## Rental check on forwarded posts (owner decision 4, 31/10)

Measured on main: a forwarded motorbike sale (corpus post 9, 24.5 million) becomes a listing, Nhà, 24,5tr (sim check FW3). A forwarded post must pass the same rental-relevance check as a hand paste.

- The check is the existing shared function listing_parser.is_rental_relevant (parser.py), the one bot.on_text calls at step 5. Call it; do not write a second rule in feat_intake or anywhere else.
- Where: every forward that carries real text, after strip_forward_noise: forward text, a single photo with a real caption, an album with a real caption. It runs first, before the hourly gate, before any join decision and before forward_join is read or written. A loose unit has no text and is not checked.
- A post that fails: no listing, no kept row, no confirmation summary, forward_join unchanged. The broker gets one reply in the wording of the hand paste refusal (Tin này em thấy ..., không giống tin cho thuê nhà), built with get_pronoun. Photos of a failed captioned post are dropped with it. A failed text never takes kept photos of another post and never closes or breaks a pending pair: photos already kept stay kept.
- No spam strike for a forward in this round. The hand paste counts a strike on the third such post in an hour; a broker forwarding other people's channel posts is not the same as pasting spam. Coordinator: confirm with the owner before release.
- Measured trap: today the shared function itself returns (True, ok) for post 9, because the Vietnamese filler word nha counts as a property word beside the price 24.5 trieu, so the hand paste lets the same post through too. Calling the function is therefore not enough: tighten is_rental_relevant in parser.py so post 9 is rejected. This changes the hand paste as well; that is intended, one function, one rule.
- Gate, all measured on the 30 real posts in sim/corpus.json (labels in the acceptance test): the 29 rental posts all pass through every forward form (text, captioned photo), 0 rental posts wrongly stopped; post 9 makes no listing in any form. If tightening the function would stop even one rental post, do not loosen the test and do not special-case: report it and stop. The whole parser test group must stay green (R26).
- Tests: TestForwardRentalCheck in the acceptance file. The forward and hand paste verdicts must agree on all 30 posts.

## Files you may change

parser.py (only is_rental_relevant and the helpers it alone uses, for the rental check above), feat_intake.py, db/paste_drafts.py, db/__init__.py, utils.py (add forward_origin_ts next to get_forward_source, fix its docstring so it says what the code does, add the pending key), bot.py (only the stale comments near the forwarded text branch and near step 2; no logic), docs/flows/flows-2026-10-18.md (add the forward rules in plain words), and the old tests named in old-tests.md.

## Do not touch

Renter code and the renter bot: client_bot, every feat_client* file, the renter request bridge from commit 8802f90, webapp/ and webapp/static/. Typed paths must give byte-for-byte the same result (R25): db.route_photo, db.route_text, and the non-forward parts of on_photo, _handle_single_photo, _flush_media_group, bot.on_text. No schema change. No new text in the listing confirmation summary.

## Text rules

Every new broker-facing sentence uses get_pronoun, never a fixed address word: the pronoun scanner in tests/test_pron_check.py and tests/acceptance/pronoun/ fails on any fixed form. Reuse _kept_notice for kept rows. New button labels are a proposal the coordinator can reword: Căn mới, and Ghép với ảnh đã gửi.

## Must not happen

- A listing with empty raw_text from a forward.
- Text of one post with photos of another, joined with no question, when the two can be told apart by caption, source, window, order or original date.
- A photo lost: every forwarded photo ends in a listing, a kept row, a hold or an open question.
- More than one question for one burst of loose photos.
- A question caused by an old kept post in the middle of a fresh text plus photo pair.

## Known limit, accepted by the owner on 31/10, do not try to code around it

Text only post A, then a photo with no caption from post B, then text B, all from one source, within 5 seconds, originals within 120 seconds of each other: the photo joins A. Nothing in the messages tells them apart. The broker still sees the confirmation summary, with its save and edit buttons, before anything is saved; an acceptance test pins that the summary is shown. The real Telegram session must try this case.

## Done means

- All acceptance tests green, full suite no new red, sim green.
- R19: name for each rule above the test that fails without it. Prove with in-process mutations (R5): at least window ignored, source check removed, origin date check removed, closed state treated as open, album treated as single, explicit modes skipped, hourly gate put back on loose units, ids back to 32 hex.
- Add to the mutations: rental check skipped on forward text, skipped on captions, run after the hourly gate, and a second private rule in feat_intake instead of the shared function.
- R20 pregate output, R26 list from old-tests.md.
- Layer list per R24 (the rental check stays in parser.py, shared; feat_intake only calls it).
- Say plainly in the report: not tried in real Telegram. Open points the owner must see on a real phone: order and spacing of a forwarded text plus photos, and whether a forwarded album keeps its group id. Do not write that Telegram always or never keeps media_group_id: no source says either way.
