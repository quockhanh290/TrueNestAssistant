# INTAKERACE C1 spec — one inbox and one clock per broker (owner direction C, 5/11)

Written 6/11/2026 by Opus, read-only on main faa6b05 with the DUPUPDATE change staged (not
committed) in the working tree. C0 (.coord/intakerace/spec.md, 5 fixes) is NOT on main yet: grep
for album_collecting / photo_first_text_route / photo_belongs_to_refusal / _intake_refused_at in
product code returns nothing. Line numbers below are for orientation only and WILL move; every lane
must re-read the named functions on the main it starts from (rule R25: keep every DUPUPDATE and C0
line).

Start condition: DUPUPDATE on main -> C0 on main -> RID50 re-run measured -> C1 lanes.
Read first: codex_rules.md (R1-R26), .coord/intakerace/approach-review.md (sections 1, 2, 4),
.coord/intakerace/spec.md (C0 behaviour, including "Owner decisions 5/11" at the end).

Labels used: [VERIFIED] file/count read today; [NO EVIDENCE] reasoned, not measured; [UNCHECKED].

---------------------------------------------------------------------------------------------
## 0. What C1, C2, C3 deliver (and what they do not)

C1 (this spec, live): every intake message, photo and intake button tap is written to a DB event
log first; the broker gets the receipt line at once (decided only from the event and the inbox
state, never from routing); ONE timer task per broker replaces the 15 detached basket/album timers;
when that timer fires, the EXISTING routing code (legacy executor) runs on the due parts, one at a
time, in arrival order. The RAM dicts utils._buffers / utils._media_groups stay in C1 as a cache
that the inbox rebuilds from the DB after a restart (see Q3). Business behaviour must not change
except where C0 already changed it.

C2 (shadow): a pure function decide_batch(snapshot, events, now) runs beside the legacy executor on
every closed batch, only logs its decision, and a comparison row is stored. No user-visible effect.

C3 (switch): decide_batch drives the executor; legacy becomes the shadow; later removed.

Mechanisms removed (approach-review section 2): C1 removes mechanism 1 (two timers deciding out of
order) and 4 (receipt tied to the decision), and the "lost basket/album on deploy" gap. Mechanisms 2
and 3 (state product, tests unlike production) are removed only by C2/C3.

---------------------------------------------------------------------------------------------
## 1. Current rules that must survive (read from code, 6/11)

Each row is an answer key for C1 (unchanged behaviour) and for decide_batch in C2. "Tests" = folders
under tests/acceptance whose files reference the rule (grep), not an exhaustive list.

| # | Rule | Code (function) | Constant | Tests pinning it |
|---|---|---|---|---|
| K1 | Text basket closes after 5 s quiet: text+photo -> listing; one side only -> kept post + "Em đã giữ bài" (Huỷ bài này); fallback "gửi đủ chưa?" (buf:done / buf:more) | feat_intake._flush_after_inner, db.buffer_ready, db.should_keep_buffer, _keep_paste_buffer, _kept_notice | utils.COLLECT_WINDOW=5 (+<=0.5 s poll slack) | paste_no_photo, intake2, photoack, netfail, intakerace |
| K2 | Manual album handled after 2 s without a new member; branch order: adding_photos -> awaiting photos -> open card (unless a basket with text owns it) -> db.route_photo (attach / attach_recent / ask / join_photo_first) -> merge into basket or start a photo basket | feat_intake._flush_media_group_inner | utils.MEDIA_GROUP_WINDOW=2 | intake2, latephoto, trialfix, intakerace |
| K3 | Late member of an album already handled joins the same target for 60 s; captioned member after handling = new unit (Telegram reuses mg id) | _handle_album_photo, _append_to_album_target, _remember_materialized_album, DB album_listing_links | feat_intake.MEDIA_GROUP_LINK_TTL=60 | fwdalbum, fwdsplit, dataloss |
| K4 | Forward join: forwarded text + photos of the same source within 5 s and original posts <=120 s apart -> one post; burst rule (2+ texts -> route) | db._forward_state_valid, forward_photo_action, forward_text_action, user_data forward_join | paste_drafts.FORWARD_JOIN_WINDOW=5, FORWARD_ORIGIN_GAP=120 | fwdfix, fwdsplit, trialfix |
| K5 | TEXTFIRST: forwarded text of a person before an album of the same person -> ask to join; other person -> separate, no question | handle_forward_text, _pending_forward_album, db.matching_forward_text_drafts, _ask_forward_text_choice | — | textfirst |
| K6 | LATEPHOTO: captionless photo, several text kept posts: newest <=600 s with no photo -> attach_recent + "Không phải bài này" (paste:notthis); else ask which post | db.route_photo, _attach_recent_photos, _undo_recent_attach | paste_drafts.LATE_PHOTO_AUTO_WINDOW=600 | latephoto, intake2 |
| K7 | C0-2: photo-only kept post + new text: <=600 s auto-join; older -> "Ghép với ảnh ... lúc HH:MM[ ngày dd/mm]?" Ghép / Không (VN time) | photo_first_text_route (C0), complete_photo_first_text, kept_paste_callback merge/nomerge | 600 | intakerace |
| K8 | C0-3: captionless photos <=15.0 s after a refused or renter-request text of the same broker are dropped silently; a valid post inside the window clears it; album measured at first member | photo_belongs_to_refusal, _intake_refused_at (C0), _mark_album_rejected | 15 s | intakerace |
| K9 | C0-1: basket never closes while the same broker has a manual album collecting; decide right after the album; 10 s safety cap with log "basket hold timeout" | album_collecting (C0), _flush_after_inner | 10 s cap | intakerace |
| K10 | C0-4: open card is the album target only for a captionless album; captioned album gets the photo receipt and then the queue sentence | _handle_album_photo explicit_target | — | intakerace, photoack |
| K11 | C0-5: no "Đang đợi ảnh" while the broker's album is collecting | bot.on_text step 5 | — | intakerace |
| K12 | Receipt lines: "Đã nhận ảnh, em đang đọc tin của …" once per unit; "Em nhận 1 ảnh rồi! Đang đợi text mô tả…" once per photo-only unit; "Em nhận text rồi! Đang đợi ảnh…"; card open + new full post: "Em nhận bài mới rồi! … gửi ảnh trong 5s" | _ack_photo_batch, _tell_photo_first_wait, bot.on_text, _handle_confirm_correction | photo receipt <=2 s (PHOTOACK 5/11) | photoack, intakerace, netfail |
| K13 | Card open (user_data confirming): full new post -> queued (confirming_queue) + "Em đã lưu nháp tin này rồi … xác nhận tin trước"; short text -> correction of the card; queue promoted after save | _handle_confirm_correction, db.route_intake (pending_correction / new_post), _process_buffer queue branch, _promote_next_confirming | — | intake2, replyjoin, xbfix, fwdfix |
| K14 | REPLYJOIN: swipe-reply to a summary card fills that listing (DB summary_card_listing_links, survives restart) | bot.on_text card_link branch, handle_summary_card_supplement | — | replyjoin, replyai |
| K15 | Text typed as reply to a "ghép ảnh này vào…" question -> nudge only, not a post | is_photo_choice_question, photo_choice_nudge | — | latephoto, trialfix |
| K16 | Same content within 10 min -> repeat / duplicate ask | db.recent_same_intake, db.route_intake | 600 s literal in recent_same_intake | intake2 (matrix), trialfix |
| K17 | DUPUPDATE: forwarded existing listing -> update old / ask Đổi-Giữ; holds in DB listing_duplicate_holds; no new listing | hold_duplicate_intake, dup_action_cb, _dup_check_timeout | dup timeout 60 s, DUP_REMIND_SECONDS=600 | dupupdate |
| K18 | Kept posts live 3 days, at most 5 per broker | db.create_paste_draft, keep_buffer, expire_paste_drafts_for_broker | PASTE_DRAFT_TTL=3 d, PASTE_DRAFT_MAX=5 | paste_no_photo, dupupdate, fwdfix |
| K19 | Photo cap 20 per listing, told once per unit | photo_rules.MAX_PHOTOS, photo_cap_told | 20 | brokerfin/bf2, photoinv [grep not done for bf2] |
| K20 | Tier rate limit for a new listing, album rejected once (DB rate_limit_albums); ban blocks everything | listing_rules.listing_create_gate, _allow_new_listing, _mark_album_rejected | per tier | fwdfix (r4, r5) |
| K21 | Refusal: not_rental (xe máy, bán) refused, 3rd in 1 h -> strike; renter request -> suggestion | db.intake_route, send_intake_refusal, send_renter_suggestion | 3 / h | intake2, trialfix |
| K22 | Explicit photo modes win before intake: web_photo_target, adding_photos (own 3 s timer), awaiting photos, guided (non-photo step holds photo), receipt_pending | feat_intake.on_photo gate order, feat_listings add-photo timer | utils.ADD_PHOTO_WINDOW=3 | photoinv, xbfix, regen |
| K23 | Processing failure: basket/album kept durably + one message, never lost (NETFAIL) | _run_intake_task, _recover_failed_buffer, _recover_failed_album | — | netfail, dataloss |
| K24 | Unrelated text flows (onboarding, contact edit, forwarded text door, edit post, client flows, edit field, deals, guided...) are routed BEFORE intake in this order | bot.on_text lines before route_intake, unrelated_flow tuple | — | many; order is the contract |
| K25 | Write-post basket ("viết tin") reuses _buffers with COLLECT_WINDOW | feat_write handler that sets _buffers[uid] and create_task(_flush_after) | 5 s | [tests not identified] |

Counts behind the plan [VERIFIED 6/11]:
- Detached basket/album timers: 15 call sites of create_task(_flush_after / _flush_media_group):
  bot.py 1, feat_intake.py 13, feat_write.py 1. Other detached work stays as is: photo upload/dup
  hash tasks (_upload_photos_and_check_dups, 3 sites), _dup_check_timeout (call_later),
  MEDIA_GROUP_LINK_TTL expiry (call_later), feat_listings add-photo timer.
- Calls to the slow reading step (_process_buffer, _detach_and_flush_buffer, _complete_kept_photo,
  complete_photo_first_text): 33 sites in bot.py + feat_intake.py; those reached from a handler
  (on_text, on_photo, callbacks) hold up EVERY broker for the AI time (2.5-4.6 s) because
  updates are processed one by one (no concurrent_updates in bot.main).
- Product code already has a table named tg_events (listing status audit). The new table must not
  reuse that name.
- 30 test files touch _buffers/_media_groups directly; 789 test functions in the 22 intake acceptance
  folders (fwdfix 150, intake2 138, pronoun 77, dataloss 68, regen 64, trialfix 47, paste_no_photo 42,
  intakerace 31, photoinv 27, replyai 25, dupupdate 22, msgshape 18, xbfix 13, latephoto 10, replyjoin 9,
  fwdalbum 8, fwdsplit 8, intake3 8, textfirst 7, photoack 7, netfail 6, intake2gap 4).

---------------------------------------------------------------------------------------------
## 2. Data: event log, batches, retention

### 2.1 Table intake_events (db/core.py schema + new db/intake_events.py)
One row per incoming Telegram item that touches intake (text, photo, intake button tap, intake
command such as /huy while something is open, mini-app draft/photo handoff). Album = one row per
photo.

Columns: id INTEGER PK AUTOINCREMENT; broker_id INTEGER NOT NULL; chat_id INTEGER; update_id
INTEGER (Telegram update id, idempotency); message_id INTEGER; kind TEXT NOT NULL (text | photo |
callback | command | web); received_at REAL NOT NULL (time.time() at handler entry, keep ms);
tg_date REAL (message.date); media_group_id TEXT; file_id TEXT; file_unique_id TEXT; caption TEXT;
text TEXT; callback_data TEXT; forward_source TEXT; forward_origin_ts REAL; forward_origin_key TEXT;
reply_to_message_id INTEGER; reply_to_is_bot INTEGER; door TEXT (where the legacy router sent it,
see 2.3); batch_id TEXT; status TEXT NOT NULL DEFAULT 'open' (open | consumed | immediate |
dropped); meta TEXT NOT NULL DEFAULT '{}' (JSON, legacy part flags, see 4.6); purge_after REAL NOT
NULL (received_at + 7 days).

Indexes: UNIQUE(update_id) WHERE update_id IS NOT NULL (Telegram can re-deliver after a restart;
second insert is ignored and the handler returns at once); (broker_id, status, received_at);
(batch_id); (purge_after).

### 2.2 Table intake_batches
id TEXT PK ("ib:" + 16 hex); broker_id; opened_at; closed_at; snapshot TEXT JSON (taken when the
first event of the batch arrives, section 5.1); legacy_effects TEXT JSON (C2a); shadow_decision TEXT
JSON (C2b); verdict TEXT (same | diff | error | null before C2); diff_class TEXT (new_wrong |
old_wrong | undecided | new_right | null); purge_after. Index (broker_id, closed_at), (verdict).

A batch = the events consumed between the moment a broker's inbox goes from empty to non-empty and
the moment every part of it has been executed (section 3). Immediate events (2.3) get their own
one-event batch so the shadow sees them too.

### 2.3 door values (written by the legacy router, used for the shadow and for debugging)
basket, album, forward_text, forward_album, card_correction, card_queue, card_photo, supplement,
choice_nudge, awaiting, adding_photos, guided, web_target, receipt, refused, renter, search, repeat,
duplicate, rejected_window, rate_limited, banned, other_flow. A door is set once, at the branch that
takes the item; tests assert one door per event.

### 2.4 Retention (owner 5/11: content kept 7 days, then deleted)
- Daily job in bot.post_init (app.job_queue.run_daily, like feat_reminders.purge_reminder_log_job):
  DELETE FROM intake_events WHERE purge_after < now; same for intake_batches. Log one line with the
  counts. Also run once at start-up.
- Diff rows used by C2 reports keep only ids, kinds, door and normalised labels (no text, caption,
  file_id); they live in intake_batches and therefore also go after 7 days. See Q4.
- bot.log keeps its current shape-only lines (msg_shape.describe); nothing with content is added to
  bot.log.

### 2.5 Write path
db.record_intake_event(...) -> event id, a plain DB function (no telegram import). It must cost one
INSERT; a DB error must never block intake: log once "intake event write failed" and continue on
the legacy path (counted by the gate). Called as the FIRST intake step of: bot.on_text (after the
ban/onboarding gates, before the forwarded-text door), feat_intake.on_photo (same place),
bot.on_callback for the intake families listed in 4.5, feat_intake.handle_web_draft_saved.

---------------------------------------------------------------------------------------------
## 3. The inbox: state, pure step function, one timer per broker

### 3.1 Inbox state (pure data, module intake_inbox_core.py, no telegram/db imports)
InboxState(broker_id, parts: ordered list, executing: bool, version: int, last_refusal_at,
batch_id). A Part is one of:
- BasketPart(deadline, version) — mirrors the legacy _buffers[uid] entry (text basket, photo basket,
  web-target basket, guided photo basket, write-post basket; the flags stay in the legacy dict).
- AlbumPart(key, first_at, last_at, has_caption, is_forward, web_target, version) — mirrors a
  collecting _media_groups entry.
- TapPart(event_id) — an intake button tap waiting for its turn (only if Q2 = option 1).
- ImmediatePart(event_id) — legacy work a handler wants run under the broker's turn (moved
  inline slow reads, section 4.4).

### 3.2 Pure step: inbox_step(state, now) -> Step
Returns exactly one of: Wait(until) | RunAlbum(key) | RunBasket | RunTap(event_id) |
RunImmediate(event_id) | Idle.
Order rules (they encode K2, K9 and the owner decisions on C0):
1. Nothing runs while state.executing (one thing at a time per broker).
2. Parts run in arrival order of their first event, except rule 3.
3. A BasketPart never runs while an AlbumPart that is manual (not forward, not web target, not
   rejected) is still collecting (now < last_at + MEDIA_GROUP_WINDOW): C0-1 generalised. When the
   album runs and merges into the basket, the basket is due at once (owner 5/11: no fresh 5 s).
   Safety cap: a basket held past deadline + 10 s runs anyway, log "basket hold timeout".
4. An AlbumPart is due at last_at + MEDIA_GROUP_WINDOW (2 s). A BasketPart is due at its deadline
   (legacy deadline, extended by each new item as today). Tap/Immediate parts are due at once but
   still wait behind rule 1 and behind any due album/basket that arrived earlier.
5. Wait(until) = the earliest due time among parts that may run.

### 3.3 Receipt: ack_for(event, view) -> AckKind | None (pure, same module)
view = {card_open, basket_has_text, basket_has_photo, album_collecting, unit_photo_ack_sent,
unit_photo_wait_sent, explicit_photo_mode, refusal_window_open, text_class (on_text arrival class:
new_post | correction | waiting_photo | none), durable_route (db.route_photo kind for a captionless
photo, read before routing), recent_listing_2h}.
AckKind: PHOTO_RECEIVED ("Đã nhận ảnh, em đang đọc tin của …"), PHOTO_FIRST_WAIT ("Em nhận 1 ảnh
rồi! Đang đợi text mô tả…"), TEXT_WAIT_PHOTO ("Em nhận text rồi! Đang đợi ảnh…"), NEW_POST_WHILE_CARD
("Em nhận bài mới rồi! … gửi ảnh trong 5s"). Same Vietnamese strings as today (cite the current
function in a comment, rule R8). Rules = today's conditions in _handle_album_photo, bot.on_text step 5
and _handle_confirm_correction, plus C0-3/C0-4/C0-5:
- photo, no caption, refusal window open -> None (K8).
- photo in an explicit photo mode (web target, adding_photos, awaiting photos, captionless album with
  card open and no text basket) -> None; that mode answers as today.
- photo with caption, or basket has text, or durable_route in (attach, attach_recent) ->
  PHOTO_RECEIVED once per unit.
- captionless photo, no basket, durable_route none, no listing in the last 2 h -> PHOTO_FIRST_WAIT
  once per unit.
- text classified waiting_photo and no album collecting and basket has no photo -> TEXT_WAIT_PHOTO.
- text classified new_post while card open -> NEW_POST_WHILE_CARD.
The ack is sent by the handler right after record_intake_event, BEFORE any routing or slow work.
Decision messages (kept notice, which-post question, summary card, queue sentence, refusal) stay
with the executor.

### 3.4 Runtime: intake_inbox.py (one timer task per broker)
- arm(uid, ctx, part_change): update InboxState in RAM, persist nothing new (events are already in
  DB), bump version, and make sure the broker's single worker task exists
  (asyncio.create_task(_worker(uid, ctx)) once; this is the ONLY create_task for intake timing).
- _worker loop: step = inbox_step(state, time.time()); Wait -> await asyncio.sleep(until - now) and
  then treat the wait as OVER (do not re-read the clock to decide; re-loop only if state.version
  changed while sleeping). Reason: the test harnesses (pnp_harness instant sleep with a frozen
  clock; race_harness virtual sleep by task) rely on "sleep returned = time passed"; a clock re-check
  would spin forever under pnp_harness. Run* -> set executing, call the legacy runner, clear
  executing, mark the part's events consumed, loop. Idle -> close the batch row and exit the task.
- Legacy runners (feat_intake): RunAlbum calls feat_intake._flush_media_group(key, ctx) and
  RunBasket calls feat_intake._flush_after(uid, ctx, buf) THROUGH THE MODULE ATTRIBUTE, with their
  internal sleeps/deadline loops removed (the inbox already waited). pnp_harness replaces
  feat_intake._flush_after with a no-op and runs the real one in settle(); keeping the attribute
  call keeps the 30 harness-based test files working without edits.
- Every exception in a runner goes through _run_intake_task recovery (K23); the worker survives and
  continues with the next part.
- Different brokers never share a worker, a lock or a part; one broker's AI time never delays
  another broker's worker (each worker awaits its own to_thread read).

### 3.5 Restart rebuild
On start-up (bot.post_init, after db.init_db): select events with status 'open' (and received_at
within PASTE_DRAFT_TTL); group by broker; rebuild the legacy dicts (_buffers texts/photos/flags,
_media_groups entries with photos/caption/forward_source/reply_to_message_id; Telegram Update objects
are not restorable, so the runners must work from chat_id + message_id when entry["update"] is
None) from event columns + meta; set every deadline to now; arm each broker. Effect: an open basket
or album is closed right after the restart through the normal legacy path, without new receipt
lines. If a broker's rebuild fails, the events go to _recover_failed_buffer (kept post + one
message). Guided baskets are not rebuilt (guided state is RAM-only today); their photos are kept as
a kept post and the broker is told once. Known remaining gap: user_data confirming /
confirming_queue (the open card pointer) is still RAM and still lost on restart, as today
[VERIFIED: approach-review 1.3]; C2a moves it into the snapshot, C3 into the DB.

---------------------------------------------------------------------------------------------
## 4. Join points in the current code

### 4.1 Replace the 15 detached timers
Each create_task(_flush_after(...)) becomes intake_inbox.arm(uid, ctx, basket=buf); the album
create_task in _handle_album_photo becomes intake_inbox.arm(uid, ctx, album=key) (and the
entry["task"].cancel() debounce becomes a version bump). Sites: bot.on_text step 5; feat_intake
_wake_flush, buf_confirm_more, stray_confirm_new, _handle_confirm_correction (new_post),
_flush_media_group_inner (web target basket and the new photo basket), on_photo (two basket
openings), _handle_single_photo, the guided arm/photo step helpers (_guided_arm_photos and the
one near the end of the file), feat_write's write-post basket. Re-grep "create_task(_flush_after"
and "create_task(_flush_media_group" on the starting main; the gate requires 0 left outside
intake_inbox.py.

### 4.2 Remove internal waits
_flush_after_inner: drop the deadline poll loop (the worker owns the wait) but keep its identity
check (buf is target) and everything after it. _flush_media_group_inner: drop the leading
asyncio.sleep(MEDIA_GROUP_WINDOW). MEDIA_GROUP_LINK_TTL expiry: keep processed_at checks, the
call_later pop may stay (it is not a decision).

### 4.3 Receipt lines move to one place
Delete the receipt sends inside _handle_album_photo (the explicit_target / has_text block),
bot.on_text step 5 "Đang đợi ảnh", the "gửi ảnh trong 5s" line in _handle_confirm_correction, and
_tell_photo_first_wait call sites; replace with intake_inbox.acknowledge(event, view) called by the
handler right after record_intake_event. unit_photo_ack_sent / photo_wait_sent flags move from the
legacy entry/buffer dicts to InboxState per unit, so a merge of album into basket never sends a
second receipt.

### 4.4 No slow reading inside a handler
Handler paths that await the slow reading step today (bot.on_text: _detach_and_flush_buffer at the
new_post branch, _process_buffer in the step-2 basket branch, complete_photo_first_text;
feat_intake: on_photo captioned single photo, handle_forward_text completion paths,
_handle_confirm_correction, _handle_single_photo, callbacks buf:done / paste:merge / stray:yes ...)
enqueue an ImmediatePart with a closure-free description (event id + action name + args that are
plain values) and return. The worker runs it in turn. The handler still sends its receipt line
first. Gate: no handler awaits listing_ai.read_listing or to_thread (static check, c1-gate G7).

### 4.5 Intake button taps
Families that read or change intake state: paste:* (merge, nomerge, notthis, cancel, new, fix,
pick, cur, list, conflict-*), buf:done, buf:more, stray:yes, stray:new, dup:*, imgdup:*,
cfm:save:*, cfm:edit:*, cfm:area:*, cfm:add_hl:*, cfm:hl_done:*, batch:done, batch:more,
drafts:resume. Not intake: guided:* (its own flow), addphoto:/photos: (listing management),
everything else. How they enter depends on Q2.

### 4.6 What goes into meta
The legacy flags needed to rebuild a part after restart: allow_no_photo_draft,
check_rental_relevance, reply_to_message_id, forward_source, web_photo_target, write_post,
guided (bool only), photo_ack_sent, photo_wait_sent, refused (for rejected albums).

### 4.7 Flags
INTAKE_EVENTS=1 (default on from C1a; 0 = no writes, for emergencies), INTAKE_INBOX=1 (C1c; 0 =
old create_task timers, kept ONLY until the C1 gate passes, then removed in C1f), INTAKE_SHADOW=1
(C2), INTAKE_DECIDER=legacy|new (C3). All read in one place (utils or config), never in pure code.

---------------------------------------------------------------------------------------------
## 5. C2 shadow mode

### 5.1 Snapshot (C2a)
intake_inbox.snapshot(uid, ctx) -> plain dict taken when a batch opens: open card listing id + its
raw_text/photo count, confirming_queue ids, awaiting field, adding_photos listing id, guided step,
web_photo_target, kept posts (id, created_at, has_text, photo count, source, forward_origin_key),
photo holds (id, count), newest listing (id, created_at, status), last refusal time, forward_join
state, live album links (mg id -> target), receipt_pending, tier gate result. Stored in
intake_batches.snapshot.

### 5.2 Effect journal (C2a)
The legacy executor appends normalised effects to the open batch: new_listing{events, photos},
card_correction{listing}, card_photos{listing, photos}, queued{events}, kept{events, photos},
kept_completed{kept_id, photos}, attach_recent{kept_id, photos}, ask_which{photos, choices},
ask_merge_old_photo, hold{photos}, stray{photos}, dropped_refusal{photos}, rate_limited{photos},
refused{event}, renter{event}, repeat{event}, duplicate_hold{events}, supplement{listing},
nudge{event}, messages{kind list}. Hook points: _process_buffer (result), _keep_paste_buffer,
_complete_kept_photo, _attach_recent_photos, _handle_confirm_photo, hold_photos_for_choice,
_store_stray, _mark_album_rejected, send_intake_refusal, send_renter_suggestion, hold_duplicate_intake,
handle_summary_card_supplement, photo_choice_nudge.

### 5.3 decide_batch (C2b, new module intake_decide.py, pure)
decide_batch(snapshot, events, now) -> list of the same normalised effects (without ids it cannot
know: new items are labelled by their event ids). Encodes K1-K25 directly; no db, no telegram, no
clock, no AI. Classification of text (intake_route / route_intake verdicts) is passed in through the
event (arrival class computed by the legacy router and stored in meta), so C2 compares grouping and
routing, not the parser.

### 5.4 Comparison
At batch close: normalise both sides to (a) the partition of event ids into groups, (b) each
group's destination kind, (c) receipt kinds. verdict=same when all three match, else diff; an
exception in decide_batch = error (never affects the broker). One log line per batch:
"intake shadow uid=.. batch=.. verdict=.. groups_old=.. groups_new=..". Report script
scripts/dev/intake_shadow_report.py prints every diff batch with both sides and the events
(content read from intake_events while < 7 days).

### 5.5 "A batch where the new code is wrong" (owner's 0 threshold)
diff_class is set by review (Opus with the report, owner popup for undecided):
- new_wrong: the new decision breaks an invariant of c1-gate.md (automatic) OR contradicts an owner
  decision / rule K1-K25 that the old side followed.
- old_wrong: the old side breaks an invariant or rule and the new side follows it.
- undecided: no rule covers the case -> owner decides; until decided it counts as new_wrong.
- new_right: both acceptable, new better per a rule (counts as fine).
Switch condition (owner 5/11): 3 RID50 runs of 50 posts each in shadow + 0 new_wrong (undecided
counts as new_wrong) + 0 error. The 3 runs must include the send shapes RID50 run 1 lacked
(forward, single photo, late photo, swipe reply, refused text + album, tap during a batch) — see
gate G10.

---------------------------------------------------------------------------------------------
## 6. Lanes (each one Codex session; one owner per file at a time)

| Lane | Delivers | Files | Depends |
|---|---|---|---|
| C1a | intake_events + intake_batches schema, record_intake_event, door tagging at every legacy branch, purge job, idempotent update_id | db/core.py, db/intake_events.py (new), db/__init__.py, bot.py (record at on_text/on_callback entry, purge job), feat_intake.py (record in on_photo, handle_web_draft_saved; door= at branches) | C0 on main |
| C1b | intake_inbox_core.py: InboxState, parts, inbox_step, ack_for (pure) | intake_inbox_core.py (new) only | none (parallel to C1a) |
| C1c | intake_inbox.py runtime + replace the 15 timers + remove internal waits (INTAKE_INBOX flag, old path kept) | intake_inbox.py (new), feat_intake.py, bot.py (one site), feat_write.py (one site) | C1a, C1b |
| C1d | receipts through ack_for at handler entry; delete receipt sends inside routing | feat_intake.py, bot.py | C1c |
| C1e | no slow reading in handlers (ImmediatePart) + intake taps per Q2 | bot.py, feat_intake.py, intake_inbox.py | C1d |
| C1f | restart rebuild from intake_events; remove INTAKE_INBOX=0 path after the C1 gate | intake_inbox.py, bot.py (post_init), feat_intake.py | C1e + C1 gate green |
| C2a | snapshot + effect journal + batch rows | intake_inbox.py, feat_intake.py (hooks only), db/intake_events.py | C1f |
| C2b1 | decide_batch: manual paths (K1-K3, K6-K13, K15, K18-K22) | intake_decide.py (new) | C1b |
| C2b2 | decide_batch: forward/repeat/duplicate/reply paths (K4, K5, K14, K16, K17, K23-K25) | intake_decide.py | C2b1 |
| C2c | shadow runner, comparison, report script | intake_inbox.py, scripts/dev/intake_shadow_report.py (new) | C2a, C2b2 |
| C3 | INTAKE_DECIDER=new executes decide_batch effects; legacy as shadow | intake_inbox.py, feat_intake.py | C2 gate + owner |

C2b1/C2b2 only need the pure state shapes from C1b and can be written while C1c-C1f are in
progress (different file). Acceptance tests for each lane are written by Opus before the lane
(G1, R21); Codex does not write its own pass/fail tests. Tests for C1b are pure (no harness).

---------------------------------------------------------------------------------------------
## 7. Open questions for the owner (to ask by popup; recommendation first)

Q1. Quiet windows: keep 5 s (text) / 2 s (album) or re-measure?
Measured [VERIFIED, scratchpad gaps.py over logs/bot.log 3-5/11, 391 intake lines, 2 test
accounts driven by the trial script; real broker habits UNCHECKED]:
- gap between photos of one album: n=204, median 0.24 s, max 0.76 s; album first-to-last: median
  1.23 s, max 2.78 s. The 2 s window has 2.6x margin over the largest gap.
- text, then album start (same broker, < 60 s): n=18, 3 of 18 were over 5 s (5.42, 6.09, 6.78 s);
  the gap is mostly upload time of the photos. Under a 5 s window those 3 split into a kept post +
  late-photo join, with the wrong "giữ bài" line first.
- album end, then text: n=15, 10 of 15 under 2.0 s (text arrives while the album is still
  collecting, C0-5 case).
Options: (A, recommended) C1 keeps 5 s / 2 s exactly, so C2 compares architecture, not timing; the
event log gives ms-precise gaps from real use, and the window is decided before C3 with that data.
(B) Raise the text-only window to 8 s now: covers 18/18 measured gaps; text-only posts get their
kept notice 3 s later (5 -> 8 s). (C) Lower the album window to 1.5 s: decisions 0.5 s faster
(receipt is already instant in C1, so the gain is small).

Q2. Intake button taps: through the inbox, or only a per-broker lock?
Not measurable from logs: taps are not logged (grep found no callback lines) and the trial script
records none. Mechanism [VERIFIED code]: updates are handled one at a time for the whole bot, so a
tap handler that WAITS for a per-broker lock while that broker's batch is being read (2.5-4.6 s
AI) stops every other broker for that long.
Options: (1, recommended) taps in 4.5 are recorded as events and run by the broker's worker in
arrival order (handler only answers the tap and returns); a tap can never interleave with a
half-finished batch and the shadow sees taps. Cost: the tap's visible effect comes after the
current batch (up to ~5 s if a read is running). (2) per-broker lock only: less code, but either the
whole bot waits (above) or it needs per-user concurrent updates (the CONCUR lane, not on main).

Q3. In C1, keep utils._buffers / _media_groups as a cache rebuilt from the DB, or delete them now?
Recommended: keep as cache until C3. Deleting them in C1 means rewriting the ~1,900 routing lines
and 30 test files that read them, which is C3's job. With the cache the DB is still the source of
truth (restart rebuild), which is what "thay bộ đệm RAM" needs for durability. Option 2: delete in
C1 (C1 becomes C3-sized).

Q4. Diff batches older than 7 days: content is deleted with the events, so a diff found on day 6
may lose its evidence before review. Options: (1, recommended) review within 7 days; the report
exports only ids and labels; (2) allow exporting diff batches with content to .coord/ for test cases
(RID50 uses fake numbers, so no real broker data while real brokers are not invited).

---------------------------------------------------------------------------------------------
## 8. Must not happen
- Any business rule K1-K25 changing in C1 (C1 tests = the existing 789 intake acceptance tests
  green, plus the C1 acceptance set).
- A handler awaiting the slow reading step or a per-broker lock (C1e onwards).
- A receipt line depending on the routing result.
- Event content in bot.log; events older than 7 days in the DB.
- Editing files under tests/acceptance/ (R21) — harness compatibility is the product's job (3.4).

## 9. Not explained / not checked (do not close the books)
- 6 album photos of RID-fae1ea63de left no trace in the DB [UNCHECKED]; C1a's event log is the first
  tool that would show where such photos go. Touches invariant I1 (no photo lost).
- What a deploy does to an open basket/album today [UNCHECKED]; C1f tests it.
- Effect of the whole-bot one-at-a-time processing with several brokers sending at once
  [UNCHECKED]; C1e removes the in-handler slow reads, which is the known source.
- The number of Codex sessions per lane is an estimate [NO EVIDENCE].

## Owner decisions 6/11 (override any open wording above)
1. Windows: keep text 5 s / album 2 s in C1 so the shadow run compares architecture only; re-measure on the event log before C3.
2. Inbox-flow callbacks go through the broker's inbox and run after the batch in progress (not just a per-broker lock).
3. Keep _buffers/_media_groups in C1 as a cache rebuilt from the DB; remove them at C3.
4. Shadow-run mismatches are reviewed within the 7-day content window, right after each 50-post run; no extra export.

## Questions from test writer (round 0, C1a + C1b, 6/11; tests in tests/acceptance/c1)
Each item says what the tests assume today; the spec owner confirms or corrects before the lane.
1. (2.4) No name for the purge function. Tests assume `db.purge_intake_events()` reading
   time.time() (frozen in tests); rule `purge_after < now` (exactly 7 days kept, 7 days + 1 s
   deleted) for both tables. Spec says the job goes in bot.post_init; on main every daily job is
   in bot.register_jobs (feat_menu.post_init is the builder hook). Test d5 accepts either.
2. (2.5) Return value of record_intake_event on a duplicate is not stated. Tests require a falsy
   value (None) so the handler can "return at once"; returning the old id would hide it.
   received_at: tests do not pass it; they expect time.time() at the call (kept to ms).
3. (2.1) Spec names only UNIQUE(update_id). The coordinator's brief adds chat_id + message_id as a
   second key. Tests b6/b7 assume: for text/photo with no update_id, the same chat_id+message_id
   writes once; for callbacks it must NOT be a key (two taps on one bot message share it).
   Confirm or drop b6.
4. (2.3) No door for callback / web / command events in the door list. Tests check one door only
   for text and photo rows.
5. (2.5 + 4.7) Where the INTAKE_EVENTS flag and "log once" live: tests assert intake goes on and
   one WARNING-or-higher line mentions an intake event write failure (table dropped, real DB error).
   "Once" = once per failed write, or once per process? Tests accept >= 1.
6. (3.1 vs 3.2 rule 3) Rule 3 excludes a "rejected" album, but AlbumPart has no such field. Tests
   assume `AlbumPart(..., rejected: bool = False)`.
7. (3.2 rule 3) The 10 s hold cap has no constant name; tests use 10.0 and avoid the exact
   boundary (held at deadline + 9.5, runs at deadline + 10.5; Wait never later than the cap).
8. (3.2 rule 2 vs rule 3) Arrival order would run an overdue basket BEFORE the album that held it,
   but 3.2 ("album merges into the basket, basket due at once") and the C1c gate ("album, album,
   basket") want the album first. Tests (e2) assume: a basket held by a manual album runs after
   that album. Please write this as an explicit rule.
9. (3.2 rule 4 vs owner 6/11 decision 2) Rule 4 makes a tap due at once, waiting only behind
   EARLIER parts that are DUE; the owner says taps run "after the batch in progress". For a tap that
   arrives while a basket is still collecting (not due), the two readings differ (tap now vs after
   the basket). Tests cover only the cases where both agree (tap while executing; tap behind an
   earlier due part; tap first). Same reading (due parts only block) is used in d8 for a
   collecting forwarded album followed by a due basket.
10. (3.2 rule 1) What step returns while executing is not stated. Tests require: not a Run* and not
   Idle (Idle closes the batch).
11. (3.3) view.refusal_window_open is a bool computed outside the pure module, so the gate's
   "15.0 s vs > 15.0 s" boundary cannot be tested in C1b. Who computes it from
   state.last_refusal_at, and is 15.0 s exactly inside? Needs a named pure helper or a C1d test.
   durable_route is assumed to be the string kind of db.route_photo ("none", "attach", ...).
12. (3.3) Not stated: captioned photo inside the refusal window (tests: PHOTO_RECEIVED, it is its own
   post); text_class "correction" and new_post with no card (tests: only "none" -> None is pinned).
13. (3.1 vs brief) Windows "imported from utils": utils imports telegram and db, so a pure module
   importing utils breaks "no telegram/db imports". Tests read the windows from utils themselves and
   forbid only DIRECT telegram/db/sqlite3/asyncio imports in intake_inbox_core.
