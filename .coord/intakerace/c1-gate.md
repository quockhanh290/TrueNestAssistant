# INTAKERACE C1 gate (and the C2 shadow gate)

Companion of .coord/intakerace/c1-spec.md. Written 6/11/2026 by Opus. Acceptance tests for each
lane are written by the gate before the lane (G1, R21); Codex never edits them. Mid rounds check only
the items being fixed; the full fuzz, mutations, restart test and real-Telegram runs are run only in
the round meant to pass (lean-gate rule 24/10). A red pregate means no expensive gate agent.

---------------------------------------------------------------------------------------------
## 1. Invariants (every check below asserts these)

| # | Invariant | How it is measured |
|---|---|---|
| I1 | No photo lost: every photo the broker sent ends in exactly one place: a listing, a kept post, a photo hold (which-post question), the stray store, or a logged drop (refusal window, rate limit, ban) | join intake_events photo rows (file_unique_id) with tg_listings.photo_file_ids, paste_drafts, paste_photo_holds, user_data stray, and drop log lines |
| I2 | No photo in two places; a manual album is never split across two listings or two kept posts (except the 20-photo cap, which is told) | same join, count destinations per photo and per media_group_id |
| I3 | No cross-broker join: every destination of a photo or text belongs to the sender | broker_id of destination == sender |
| I4 | Exactly one receipt per unit: at most one "Đã nhận ảnh" per photo unit, at most one "Đang đợi text" per photo-only unit; when the rule in c1-spec 3.3 expects it, it is sent <= 2.0 s after the unit's first item (bot clock, ms) | outbox with send times (harness) / new log line "intake ack uid= event= kind= ms=" (production) |
| I5 | Every text or photo unit gets a first reply (receipt or decision) <= 5.0 s | same |
| I6 | No "Đang đợi ảnh" or "gửi giúp em ít nhất 1 ảnh" for a unit that already has photos or while the broker's album is collecting | outbox text check |
| I7 | Captionless photos <= 15.0 s after a refused/renter text of the same broker: no listing, no kept post change, no message; > 15.0 s: normal path | scenario check |
| I8 | Deterministic: the same events at the same arrival times give the same final shape (listings, kept posts, holds, photo destinations, message kinds) whatever the AI delay | run each fuzz seed twice with different AI-delay seeds; shapes equal |
| I9 | Restart in the middle of a batch loses nothing (I1) and sends no second receipt | drop RAM state + importlib.reload mid-batch, rebuild, run out |
| I10 | One clock: at any moment at most one intake worker task per broker; 0 create_task(_flush_after / _flush_media_group) outside intake_inbox.py | runtime counter in the harness + static grep |
| I11 | Every incoming intake item has exactly one intake_events row with exactly one door; re-delivered update_id adds no row and no effect | DB check |
| I12 | No handler awaits the slow reading step or a per-broker lock | AST check: no await of listing_ai.read_listing / asyncio.to_thread / _process_buffer reachable from on_text, on_photo, on_callback intake branches except via intake_inbox; runtime: each handler returns with 0 s of virtual clock spent |
| I13 | Another broker's slow read never delays this broker's receipt | two-broker scenario, broker A's read held 4.6 s, broker B's receipt <= 2.0 s |
| I14 | Retention: after the purge job no intake_events / intake_batches row older than 7 days; bot.log gains no content | DB check + grep of new log lines for text/caption fields |

---------------------------------------------------------------------------------------------
## 2. Must stay green (unchanged behaviour)

- tests/acceptance/intakerace (35 cases) and the C0 acceptance set.
- The 22 intake acceptance folders (789 test functions on 6/11: fwdfix, intake2, pronoun, dataloss,
  regen, trialfix, paste_no_photo, intakerace, photoinv, replyai, dupupdate, msgshape, xbfix,
  latephoto, replyjoin, fwdalbum, fwdsplit, intake3, textfirst, photoack, netfail, intake2gap).
  Baseline = the red/green list on the main the lane starts from, recorded before the lane; the
  lane may not add a red. No file under tests/acceptance edited (R21): harness compatibility
  (pnp_harness instant sleep, race_harness virtual sleep, module-attribute _flush_after) is the
  product's job (c1-spec 3.4).
- tests/test_flows.py and the plain unit suite as recorded on the starting main.

---------------------------------------------------------------------------------------------
## 3. Lane acceptance (written by the gate before each lane; examples of the minimum)

C1a: one row per text/photo/tap/web item with the right door; album of 6 = 6 rows; duplicate
update_id ignored; DB write failure logs once and intake still works; purge deletes rows older than
7 days and keeps younger ones (frozen clock at exactly 7 days: kept; 7 days + 1 s: deleted).
C1b (pure, table-driven, no harness): inbox_step order rules 1-5 with boundary times (album due at
last_at + 2.0 exactly; basket held while a manual album collects; forward/web/rejected album does
not hold the basket; 10 s cap); ack_for for every row of c1-spec 3.3, including refusal window at
15.0 s and > 15.0 s.
C1c: the 4 C0 race tests still green with the worker; one worker per broker (counter); basket +
2 albums of the same broker run album, album, basket in arrival order; pnp-harness folders green.
C1d: receipt <= 2.0 s for captioned album, captionless album with kept post, text-then-album,
album-then-text, card open + captioned album; never two receipts when an album merges into a basket.
C1e: with a 4.6 s simulated read for broker A, broker B's text and photo receipts <= 2.0 s; a tap
during a running batch (Q2 option 1) runs after the batch and acts on the post-batch state.
C1f: restart in the middle of (a) a text basket, (b) an album 3 of 6 photos in, (c) a basket holding
for an album: after rebuild 0 photos lost, one decision, no second receipt.

---------------------------------------------------------------------------------------------
## 4. Fuzz on race_harness (pregate script, final round)

Harness: tests/acceptance/intakerace/race_harness.py as is, plus a gate-owned helper in the same
folder written by the gate (not Codex):
- Slow reading simulated: LISTING_AI=1 with a dummy key; listing_ai.read_listing patched to the
  local parser; asyncio.to_thread patched so the call completes after a virtual delay drawn from
  [2.5, 4.6] s (seeded), i.e. the production interleaving that LISTING_AI=0 hides
  (approach-review mechanism 3).
- Generator: 2 or 3 brokers per scenario, 3-10 items each, interleaved. Item kinds: full post text,
  short correction, refused text (xe máy / bán), renter request, captioned album (2-8 photos, spread
  0.2-2.8 s), captionless album, single photo, captioned single photo, forwarded text + forwarded
  album of the same source, forwarded text of a person then album, swipe reply to a card, tap
  (buf:done, paste:merge, paste:notthis), text as reply to a which-post question. Gaps drawn from
  the measured distribution (0.2-8 s, c1-spec Q1) plus forced boundary gaps: 2.0, 5.0, 15.0, 15.1,
  600, 601 s. Starting state drawn too: no card / open card / queue of 1; 0-2 kept posts (text-only,
  photo-only, with ages 1 min / 2 h); recent listing yes/no.
- Size: final round 2,000 scenarios, seeds 20261106 + 0..1999, fixed; mid rounds 200 (seeds
  0..199). Each red prints seed, the event list and the invariant broken; the seed list of every red
  is kept as a regression file.
- Pass: 0 violations of I1-I8, I10, I11, I13 across all 2,000; I8 checked by running every seed twice
  with AI-delay seeds s and s+7919.
- Replay: RID50 run 1 rebuilt from logs/bot.log (194 intake lines, ms times, 22:18-23:15 Calgary
  5/11) + content from .coord/tgtrial/rid50/cases.jsonl: 40 cases, 0 violations, and the 5 bugs of
  findings.md absent.
- Report to the gate as a summary (counts per invariant, red seeds), never raw outbox dumps.

---------------------------------------------------------------------------------------------
## 5. Mutations (each must turn the named checks red; run by script on the final round)

| M | Mutation | Must turn red |
|---|---|---|
| M1 | inbox_step lets a basket run while a manual album collects | C1b order test, C0 race tests, fuzz (I2/I6) |
| M2 | album gets its own timer task again (create_task per album) | I10 static + runtime counter, fuzz I8 |
| M3 | ack_for ignores the per-unit "already sent" flag | C1d no-double-receipt test, fuzz I4 |
| M4 | acknowledge moved after the legacy routing call | C1d timing tests with simulated read, fuzz I4 |
| M5 | one worker shared by all brokers (key by constant) | C1e two-broker test, I13 |
| M6 | worker re-reads the clock after the sleep to decide the wait is over | pnp-harness folders hang -> harness timeout red |
| M7 | record_intake_event skipped for album members after the first | C1a album-of-6 test, I11 |
| M8 | restart rebuild skips album parts | C1f (b), I9 |
| M9 | purge keeps 70 days instead of 7 | C1a retention test, I14 |
| M10 | duplicate update_id inserted and processed again | C1a idempotency test, I11 |
| M11 | intake tap executed inside the handler (Q2 option 1 chosen) | C1e tap-during-batch test |
| M12 | refusal window measured at the last album photo instead of the first | intakerace 14-15 s album test, fuzz I7 |
| M13 | a handler awaits _process_buffer directly again (one site) | I12 AST check, C1e latency test |

A mutation that stays green means the check is weak: the gate fixes the check before passing.

---------------------------------------------------------------------------------------------
## 6. Real Telegram (final round only)

- RID50 50/50 x 3 runs (fake numbers, R2 photos deleted after each run, DB backup + wipe as in run 1).
- Receipt timing from the bot side in ms: log line "intake ack" minus intake_events.received_at;
  100% of photo units <= 2.0 s, 100% of items first reply <= 5.0 s. (The trial script's photo_ack_s
  uses Telegram message dates rounded to whole seconds: run 1 shows 1.0 x21, 2.0 x5, 3.0 x3, 7-10 x4;
  it cannot prove "<= 2 s" and is reported only as a cross-check.)
- One deploy (start-all) during a run in the middle of a text-then-album case: 0 photos lost.
- 0 violations of I1-I3, I6, I7 found by the gate's DB join after each run.

---------------------------------------------------------------------------------------------
## 7. C2 shadow gate

- decide_batch passes the same 2,000-seed fuzz with the oracle = invariants (0 violations) and the
  RID50 run 1 replay (0 violations).
- Shadow runner: with INTAKE_SHADOW=1 every closed batch has a verdict; an exception in decide_batch
  is verdict=error and changes nothing for the broker (test: decide_batch raising -> legacy outcome
  identical to INTAKE_SHADOW=0).
- Planted diffs: mutation S1 (decide_batch merges two albums of different brokers) and S2
  (comparison ignores receipt kinds) must each produce reported diff batches; if the report shows 0,
  the comparison is broken (a too-round 0 is a tool suspect).
- Switch condition (owner 5/11): 3 RID50 runs of 50 in shadow, every diff batch classified
  (c1-spec 5.5), 0 new_wrong, 0 undecided, 0 error. The 3 runs must contain at least: 5 forwards
  (text + album), 5 single photos, 3 late photos (> 5 s, < 10 min), 3 swipe replies to a card,
  3 refused texts followed by an album, 3 taps during an open batch. RID50 run 1 had only 4 shapes
  (album with caption 23, text then album 7, text only 6, album then text 4), so the trial case list
  must be extended before counting.
- Diff review happens within 7 days of the run (content is purged after 7 days, c1-spec Q4).

---------------------------------------------------------------------------------------------
## 8. Evidence to hand in with each lane (Codex, before submitting)
- pregate output: the lane's acceptance tests, the 22 intake folders baseline diff (new reds = 0),
  the static greps of I10 and I12.
- For the final C1 round: fuzz summary (2,000 seeds, counts per invariant), mutation table with the
  red test name per mutation, restart test output, RID50 x 3 timing table from the bot log.
