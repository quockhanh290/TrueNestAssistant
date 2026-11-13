# INTAKERACE spec (round 0, gate rules G1 G9 G10)

Source: .coord/intakerace/findings.md (5 real bugs from RID50 run 1, 5/11 22:18-23:15 Calgary,
owner decisions 5/11). Code reference when written: main 44642a9.

ORDER AND FILE OWNERSHIP. Another Codex is changing feat_intake.py, db/paste_drafts.py, write_core.py
and db/listings.py for DUPUPDATE in the TrueNestDUP tree. INTAKERACE starts only AFTER DUPUPDATE is on
main. Therefore this spec names functions, never line numbers. Rebase on the main that contains
DUPUPDATE, re-read each named function there, keep every DUPUPDATE line (rule R25).

Acceptance tests: tests/acceptance/intakerace/test_intakerace.py with the clocked helper
tests/acceptance/intakerace/race_harness.py (both ACCEPTANCE, rule R21: do not edit). Run:
python -m pytest -q -p no:cacheprovider tests/acceptance/intakerace
On main 44642a9: 16 red (each on an AssertionError at the line named below), 9 green controls.

Read codex_rules.md first (R1-R26). Layers (R24): every new rule (age window, refusal window,
"is an album collecting for this broker") is a plain function in db/paste_drafts.py or utils.py
with no telegram import; feat_intake.py and bot.py only call it and render.

Timers in production (all from utils.py, unchanged by this lane):
COLLECT_WINDOW = 5 s (text basket; feat_intake._flush_after_inner polls and closes at deadline
+ up to 0.5 s), MEDIA_GROUP_WINDOW = 2 s (manual album handled 2 s after its last photo, in
feat_intake._flush_media_group_inner), LATE_PHOTO_AUTO_WINDOW = 600 s (db/paste_drafts.py).

---------------------------------------------------------------------------------------------
## 1. Basket closes while a manual album of the same broker is still collecting

Today: a text arriving while a summary card waits opens a 5 s basket
(feat_intake._handle_confirm_correction, action new_post). An album starting at second 3-5 is
handled only after 2 s of quiet. feat_intake._flush_after_inner closes the basket without looking at
utils._media_groups, keeps the text as a kept post ("Em đã giữ bài..."), and the album then sees a
card plus a kept post and asks which one (route ask in _flush_media_group_inner). Without a card
the listing ends right but the broker still reads the wrong "giữ bài, gửi ít nhất 1 ảnh".

New behaviour (owner 5/11): when the basket deadline passes and the same broker has a MANUAL album
still collecting, the basket waits for that album, then decides.
- "Manual album still collecting" = an entry in utils._media_groups whose uid is this broker, with
  photos, not rejected, not is_forward, not web_target, processed_at is None. Put this test in one
  plain function, e.g. utils.album_collecting(uid) -> bool, and use it in sections 1 and 5.
- In _flush_after_inner, after the deadline loop and before buffer_ready / should_keep_buffer: if
  album_collecting(uid), do not close; keep polling (same 0.5 s step) until no album is collecting,
  then re-read the basket. The album flush already merges its photos into an existing basket
  (branch "buf = _buffers.get(uid)" in _flush_media_group_inner), so the basket now has text + photos
  and goes to _process_buffer as one post.
- The open card must not steal the album: _flush_media_group_inner already skips the card when
  hand_owns_album is true (basket has texts). Keep that.
- Should: after the album merges into a basket that was held for it, the basket decides at once
  (do not add a fresh 5 s). Not tested; see owner question Q1.
Edge cases:
- Album rejected by the rate limit or the refusal window (section 3): entry has rejected -> not
  collecting -> basket closes as today.
- Album with its own caption that is a new post: unchanged (album flush detaches the basket).
- Forwarded albums: unchanged (they never join a manual basket).
- Guided basket: unchanged (guided baskets never become kept posts).
- Safety cap: stop waiting 10 s after the original deadline even if an entry is somehow left over,
  and log it (one line, "basket hold timeout").
Tests (red today):
- test_text_then_album_racing_the_basket_with_open_card_makes_one_listing (red at photos_of RACEB:
  no listing, post kept, album asked)
- test_text_then_album_racing_the_basket_without_card_says_nothing_about_keeping (red at
  "not any_text_has giữ bài")
Controls (green, must stay green): test_album_inside_the_basket_window_with_open_card_still_queues_one_listing,
test_album_after_the_basket_closed_completes_the_kept_post.

---------------------------------------------------------------------------------------------
## 2. A photo-only kept post of any age completes the next text

Today: db.route_text (db/paste_drafts.py) returns the sole photo-only kept post whatever its age
(kept posts live 72 h); bot.on_text calls feat_intake.complete_photo_first_text with it, so a photo
sent 2 hours ago is merged silently with an unrelated pasted text.

New behaviour (owner 5/11):
- Photo-only post created at most LATE_PHOTO_AUTO_WINDOW (600 s) before the text: auto-join as
  today.
- Older: do NOT join. Keep the text as its own kept post (bài chờ ảnh, same store and same keep
  function as an ordinary text-only post, source text) and send ONE question:
  text (owner wording 5/11): "Ghép với ảnh {pn} gửi lúc {HH:MM}?"  (HH:MM = photo post created_at
  in Vietnam time, db.vntime.fmt(created_at, "%H:%M"); if the photo post is from an earlier Vietnam
  day, add the date: "lúc {HH:MM} ngày {dd/mm}")
  buttons, one row, labels and callback data (lower case, paste:* family):
    "Ghép"  -> paste:merge:{text_draft_id}:{photo_draft_id}
    "Không" -> paste:nomerge:{text_draft_id}:{photo_draft_id}
  Draft ids look like pd: plus 16 hex, so the longest data is 51 bytes (< 64).
- "Ghép" reuses the existing paste:merge handler in feat_intake.kept_paste_callback unchanged
  (it checks both rows belong to the tapping broker, completes the text post with the photo post's
  photos through _complete_kept_photo, deletes the photo post).
- "Không" (new branch in kept_paste_callback): check both ids belong to the tapping broker; leave
  both kept posts as they are; edit the question into the normal kept notice of the text post
  (_kept_notice + _kept_markup, so the broker gets the Huỷ bài này button). No listing, no photo
  move.
- Rule in one plain function in db/paste_drafts.py, e.g. photo_first_text_route(broker_id, now=None)
  -> {"kind": "attach"|"ask"|"none", "row": ...} using time.time() (shared clock). Keep route_text
  with its current return for other callers (R1); bot.on_text step "photo_first" uses the new
  function. The persisted_photo_waiting flag in the route_intake context stays as today.
- Forwarded text path (feat_intake.handle_forward_text) already offers "Ghép với ảnh đã gửi"
  instead of auto-joining; leave it.
Edge cases (R11):
- Tap "Ghép" twice: second tap finds the photo post gone -> "Bài này đã hết hạn hoặc đã được xử
  lý." and no second listing.
- Another broker's tap on either button: nothing changes for anyone (ids are checked with
  broker_id).
- Tap after either kept post expired or was cancelled: the expired reply, nothing else.
- Tap after restart (importlib.reload): works, everything is read from the DB.
- More than one photo-only post: route_text already returns none -> unchanged.
- Exactly 600 s old: auto-join (<=).
Tests (red today):
- test_old_photo_only_post_is_not_merged_silently_with_new_text (red at "listing_with RACEB == []":
  merged at once)
- test_old_photo_question_no_keeps_text_waiting_and_old_photo_untouched,
  test_old_photo_question_merge_makes_the_listing_with_the_old_photo,
  test_old_photo_question_merge_tapped_twice_makes_one_listing,
  test_old_photo_question_buttons_do_nothing_for_another_broker (all red at "merge and no": no
  question today)
The first test sets the clock to 01:15 Vietnam time, when Calgary/UTC is still the previous day
(R12): the HH:MM in the question must be Vietnam time.
Control: test_recent_photo_only_post_still_merges_with_text_at_once.

---------------------------------------------------------------------------------------------
## 3. Captionless photos right after a refused text stick to the newest kept post

Today: a text refused as not a rental (xe máy, bán, tìm nhà; bot.on_text step 5, the in-basket
branch, feat_intake._handle_confirm_correction) followed by its captionless album: the photos go
through db.route_photo and complete whatever kept post is waiting.

New behaviour (owner 5/11): captionless photos that arrive within 15 s after a refused text of the
SAME broker are that text's photos: not joined, no listing, no extra bot message.
- Record the refusal time per broker in RAM (e.g. utils._intake_refused_at[uid] = time.time()) at
  every place a pasted/forwarded text is refused or answered with the renter suggestion:
  send_intake_refusal, send_renter_suggestion and the inline refusal text of bot.on_text step 5.
- Rule in one plain function, e.g. paste_drafts.photo_belongs_to_refusal(refused_at, now, caption)
  -> True when caption is empty and 0 <= now - refused_at <= 15.
- Single photo (feat_intake.on_photo, before any routing or ack, after the ban/onboarding gates):
  if the rule says so, drop silently (the heart reaction is fine).
- Album: the window is measured at the album's FIRST photo (store first_at on the entry). In
  _handle_album_photo do not send the photo ack while the entry has no caption and the rule holds.
  In _flush_media_group_inner, if the entry still has no caption and the rule held at first_at,
  drop the album, mark the key rejected (_mark_album_rejected) so late members are dropped too, log
  route=rejected_window.
- A caption anywhere in the album makes it a normal album (its own post) as today.
Edge cases: another broker's refusal never affects this broker; a photo at 15.0 s is dropped, at
more than 15 s it takes the normal path; restart forgets the window (acceptable, RAM only); a new
accepted text from the same broker clears the window (the photos then belong to that text).
Tests (red today):
- test_album_right_after_refused_text_is_not_attached_anywhere (red at "listings == []": album
  completed kept post A)
- test_single_photo_right_after_refused_text_is_not_attached_anywhere (red at "listings == []")
Controls: test_album_twenty_seconds_after_refused_text_takes_the_normal_path,
test_captioned_album_right_after_refused_text_is_its_own_post,
test_refusal_window_belongs_to_the_refused_broker_only.

---------------------------------------------------------------------------------------------
## 4. Captioned album while a card is open loses its photo ack

Today: in _handle_album_photo, explicit_target is true whenever a card is open and no basket is
active, so a captioned album sent while a card waits gets no "Đã nhận ảnh, em đang đọc tin của
anh…" and the broker waits 7-10 s (2 s album quiet + AI) before the queue sentence
("Em đã lưu nháp tin này rồi... xác nhận tin trước...").

New behaviour: the card counts as the album's target only for an album WITHOUT caption. Use the
entry caption (the caption rides on the first photo; later members have none). A captioned album
with a card open gets the normal ack (_ack_photo_batch) at its first photo, within 2 s, then the
queue sentence as today. Its photos never join the card.
Test (red today): test_captioned_album_with_open_card_is_acknowledged_within_two_seconds (red at the
"PHOTO_ACK_WORDS in early" assert: no ack at 1.9 s, none at all).
Control: test_captionless_album_with_open_card_still_goes_into_the_card.

---------------------------------------------------------------------------------------------
## 5. Text while the broker's album is still collecting gets "Đang đợi ảnh"

Today: album first, text 1.3 s after the first photo (before the album's 2 s quiet). bot.on_text
step 5 opens a basket and replies "Em nhận text rồi! Đang đợi ảnh... 📥" although the photos are
already arriving; the album then joins the basket correctly.

New behaviour: if utils.album_collecting(uid) (section 1) is true when the text opens the basket,
open the basket exactly as today but send NO reply for the text (the album's summary follows).
Everything else unchanged.
Test (red today): test_text_during_album_collection_gets_no_waiting_for_photo_line (red at "not
any_text_has Đang đợi ảnh").
Controls: test_text_with_no_album_collecting_still_says_waiting_for_photo,
test_another_brokers_album_does_not_silence_the_waiting_line.

---------------------------------------------------------------------------------------------
## 6. One log line per album naming its route

Every manual album handled by _flush_media_group_inner (and every album dropped by section 3)
writes exactly one INFO line on logger linh:
  intake album route uid={uid} key={key} route={route} photos={n}
route words (the tests check the first five plus rejected_window):
  attach         route_photo attach -> _complete_kept_photo
  attach_recent  route_photo attach_recent
  ask            any "which post" question (kept-post ask or summary-photo choice)
  confirm        photos added to the open card (_handle_confirm_photo)
  buffer         merged into, or started, a collection basket
  rejected_window dropped by section 3
Other branches use their own word (join_photo_first, add_photos, awaiting, new_post, refused,
web_target, forward); still exactly one line per album.
Tests (red today, scenario asserts pass, red only at the log assert):
test_each_album_logs_its_route_once[attach|ask|confirm|buffer],
test_album_dropped_after_refusal_logs_rejected_window (red earlier at "listings == []", bug 3).

---------------------------------------------------------------------------------------------
## Mutations the gate will run (each must turn the named tests red after the fix)
M1 utils.album_collecting always False -> both section 1 tests and the section 5 test.
M2 photo_first_text_route ignores age (always attach) -> section 2 tests except the control.
M3 "Không" branch moves the photos like "Ghép" -> test_old_photo_question_no_keeps_text_waiting_and_old_photo_untouched.
M4 photo_belongs_to_refusal window 0 s -> both section 3 red tests and the rejected_window log test.
M5 photo_belongs_to_refusal ignores the caption -> test_captioned_album_right_after_refused_text_is_its_own_post.
M6 explicit_target counts the card for captioned albums again -> section 4 red test.
M7 refusal time stored globally instead of per broker -> test_refusal_window_belongs_to_the_refused_broker_only.

## Must not happen
- A listing created from photos of a refused text; photos joined to the card from a captioned
  album; a kept post silently merged with a photo older than 10 minutes.
- Any change to the forwarded-album paths, guided intake, or DUPUPDATE behaviour.
- Editing any file under tests/acceptance/ (R21).

## Not in this lane (findings, still open)
- 6 album photos of RID-fae1ea63de have no trace in the DB: not explained.
- Whether /huy is meant to delete kept posts: nobody has checked (PASTE-NOPHOTO 23/10 said /huy
  keeps kept posts).

## Owner decisions 5/11 (after round 0) — these replace the "should/open" wording above
1. Bug 1: decide IMMEDIATELY when the album finishes (no extra 5 s).
2. Bug 3: a valid rental message inside the 15 s window clears the window; photos after it go the normal way.
3. Bug 3: the "tìm nhà" (rent request) suggestion counts as a rejected text for the 15 s photo window.
4. Bug 2: if the photo-only post is from an earlier VN day, the question adds "ngày dd/mm" (VN time).

## Owner decision 6/11 — scope of the 15 s refusal window
The window applies ONLY to texts refused as a clear non-rental type: sale (SALE_REASON), vehicle/motorbike, and renter requests ("tìm nhà", send_renter_suggestion). A text refused as "chưa đủ dấu hiệu bất động sản" (too little to read, often a short rental post) does NOT open the window: photos after it take the normal path (photo-only post waiting for text), as on main. tests/acceptance/intake2/test_intake2.py test_guard_b6 must stay green unchanged.
Separate bug, not in C0: two short texts that together form a rental post are each refused. Logged for later (C1 inbox).
Clarification (coordinator 6/11, within the owner's intent "xe máy / bán / tìm nhà"): a vehicle post is judged by its text, not only by the parser reason. The parser labels "Cho thuê xe máy Vision giá 150k/ngày..." as "chưa đủ dấu hiệu bất động sản", yet it is a motorbike post the owner meant. So the window opens when the text was refused AND (sale reason, vehicle reason, renter request, or the refused text mentions a vehicle: xe máy, xe số, xe ga, ô tô, oto, motor, honda/yamaha model names are optional). A refused text with none of these (e.g. "Cho thuê 2PN An Thượng") does not open the window. The acceptance fixture MOTORBIKE stays as is.
