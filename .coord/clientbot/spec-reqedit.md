# REQEDIT spec: the renter edits an open request in the mini app (30/10/2026, base main 8802f90, round 0)

Status: spec and acceptance tests only. No product code. Read together with .coord/clientbot/reqedit-scan-2026-10-30.md (the survey with line numbers) and the owner decisions of 30/10 (memory file project-reqedit-decisions-30-10). Where this spec disagrees with the survey, this spec wins.
Labels: [MEASURED] ran it, [READ] read in code at the given place, [DECIDED] owner decision, [CHOSEN] a detail chosen here because the owner did not answer and the choice is cheap to reverse, [UNCHECKED] nobody has checked.
Layer rule R24: every rule is a pure function in a domain module; the bot handler, the HTTP handler and the page JS only call it.
Out of scope: choosing a broker (CB3), the compare screen (sample D), telling the renter about proposals, any free-text edit by AI.

## 1. Measurements that shaped this spec

1.1 [READ] The web server checks initData against one token only (webapp/server.py lines 73 and 587). A renter opens the mini app from the SALE bot, so the signature is made with the sale bot token: today it is a 401. Start-all.ps1 puts RENTER_BOT_TOKEN into the environment before Start-Process, so the webapp process can read it from os.environ [READ, not run]. If renter_token.txt is missing the variable is missing too: that case must be a clear refusal (section 3).
1.2 [READ] _auth calls db.gate.note_bot_use for every verified id (server.py 588): a renter would be written into pilot_round_usage as a broker. [MEASURED by test: test_renter_calls_leave_no_broker_record_and_no_pilot_usage turns the pilot on so the leak is visible.]
1.3 [READ] The hidden client row (clients, id prefix of the virtual owner) is written once at create time (db/renter.py _virtual_owner) and never again. It never writes pets, excluded_areas, move_in_date. So today pets and excluded areas of a renter do nothing in matching, new or edited.
1.4 [READ] How the matcher uses them: excluded_areas is a HARD filter (db/matching.py _passes_hard, line about 316, _excluded_area_matches: a ward is exact, a district is broad). pets is NOT a filter: _pet_note/_pet_banned only demote a pet-banned listing in the ranking (tie-break within 5 points) and add a negotiation note (matching.py 201-230, owner decision B7 29/10). See Open decision Q1.
1.5 [READ] request_criteria (db/match.py line 12) returns the saved requirements_snapshot when one exists. sync_requirement_change writes a snapshot five minutes after the first edit. So between an edit and the next sync, the matcher of the SECOND and later edits reads stale criteria, while the first edit reads the live row. The edit must make the criteria live at once (section 6).
1.6 [READ] The count of 3: match_requests.change_count rises by one only when pending_sync is 0, so edits inside one open five-minute window count once (mark_requirement_changed, db/match.py 346). The 4th edit today is dropped silently for a renter request: sync_requirement_change line 375 returns [] for a virtual owner and clears pending_sync without a snapshot (survey 5g).
1.7 [READ] Old requests: mark_requirement_changed makes the FIRST edit of a request older than 299 seconds due on the next tick (first_edit_due, X4). That is right for broker-to-broker requests. For renter requests the owner asked for five minutes of batching (section 7), so the shortcut must not apply to a virtual owner. The broker behaviour is protected by tests.
1.8 [READ] send_queue has a unique index on (request_id, broker_id, kind) and enqueue uses INSERT OR IGNORE: a broker who ever had a row for the request can never be queued again. A row dropped by lead_still_due (request full) gets status failed with attempts still 0 (db/send_queue.py, the check runs before the attempts increment), while a Forbidden or exhausted send has attempts of 1 or more. That difference is how section 8 tells them apart without changing the index.
1.9 [MEASURED 30/10, python on 8802f90] renter_post.build_broker_post({"pets": "none"}) returns the line "Có thú cưng" (the check is truthiness). Any renter who says no pets would be shown as having pets. Fixed in section 5.
1.10 [READ] The send path (send_queue.send_due) loads the payload when it selects the rows and uses that copy to send. A rewrite done by an edit between the select and the send would not be seen by the row already in memory. Section 8 requires a re-read.
1.11 [READ] The board post text uses match_requests.requirements_summary, which only changes at the sync (five minutes later). The edit must refresh it at once for renter requests (section 6).
1.12 [READ] forms.js has Vietnamese strings written in code (for example the discard confirmation). The page must not show them to a renter; see section 11.

## 2. Decisions fixed by the owner (not reopened)

D1 Who is told: a broker who proposed gets ONE "the renter changed the need" message; a broker who newly matches gets the first lead with the new content; a broker who only received the old lead and did nothing gets nothing more (opening the page shows the new content).
D2 At most 3 edits per request, same counter as the broker rule, edits inside 5 minutes count once. The 4th is refused out loud in the renter language, never dropped silently.
D3 Eight editable fields: budget, bedrooms (multi), areas (multi), property type, move-in date, broker count 3/5/10, pets, excluded areas. Pets and excluded areas must really act in matching.
D4 No lowering the broker count below the number who proposed; raising it after full requeues the brokers dropped for lack of room; an edit never extends the 7 days; entry is a button Edit beside Close on /my, /start and the just-saved message; a renter who chose a broker is locked.
D5 The form never calls AI and never counts an AI use.

## 3. Two tokens, two roles (reused by sample D)

3.1 webapp/server.py: new module constant RENTER_BOT_TOKEN = os.environ.get("RENTER_BOT_TOKEN", "").strip(), read at REQUEST time from the module global (tests replace server.RENTER_BOT_TOKEN). It is not used by any broker route.
3.2 Route gets an attribute role, default "broker". Routes under /api/renter/ have role "renter". Handler gets one function that returns the verified telegram id for a given role: role broker = current _auth behaviour unchanged (BOT_TOKEN, note_bot_use, demo mode); role renter = initData signed with RENTER_BOT_TOKEN only, no note_bot_use, no demo bypass, no row in brokers. initData signed by the other bot is a plain 401 on both sides, even for the same telegram id.
3.3 RENTER_BOT_TOKEN empty, None, or equal to BOT_TOKEN counts as not configured (same rule as renter_bot.py line 47): every renter route answers 503 with body {"error": "renter_auth_not_configured"} before looking at any signature. Broker routes are not affected.
3.4 Ownership: the handler passes the verified id to the domain; ownership is renter_requests.renter_telegram_id checked in the domain function, never in JS, never from start_param. A request that is someone else's and a request that does not exist return the same 404 body {"error": "not_found"}. The new path parameter kind is added to UNOWNED_PARAMS (the domain checks it); the ownership matrix test must stay green.
3.5 Sample D reuses 3.1 to 3.4 and adds its own routes with role renter. Nothing else in this lane may be written for sample D.

## 4. The shared rule module (renter_rules.py, pure, imports no telegram and no webapp)

Input shape of an edit is a dict called changes. Only these keys are accepted; any other key (phone, language, status, id, name...) is an error with code unknown_field and nothing is saved:
- min_price: integer VND or None. max_price: integer VND, required (None is an error), 1,000,000 to 200,000,000 (the bot rule 1 to 200 million). min_price must not exceed max_price AFTER the change is applied to the stored values (so changing only min_price above the stored max_price is an error, code price_range).
- accepted_bedrooms: list, not empty, values from client_rules.BEDROOM_OPTIONS (studio, 1, 2, 3, 4+). The stored bedrooms scalar is recomputed as the bot does (smallest count).
- areas: list, not empty, values from the six district names of AREA_KEYS. Stored as the bot stores them (list of dicts name/district/ward), district and ward scalars recomputed.
- property_type: None or a code from schema.PROPERTY_TYPES. None clears.
- move_in: None or an ISO date string YYYY-MM-DD. [CHOSEN] from today in Vietnam to today plus 365 days; earlier is code past_date, later is out_of_range, a string that is not a real date is bad_date.
- max_brokers: exactly the integer 3, 5 or 10 (a string or a bool is an error).
- pets: "allowed" (has pets) or "none". [CHOSEN] stored as given; anything else is bad_value.
- excluded_areas: list (empty allowed). Each entry is a district name of the six or a ward name resolved by locations.area_levels(None, name)["ward"]. Unknown name = unknown_area. An entry equal to one of the chosen areas = code overlap_area. Stored as the matcher expects (district entries as {"district": name}, ward entries as {"ward": canonical}).
Error object: {"field", "code", "text"} where text is in the request language (section 9). For unknown_field the field is the offending key itself (for example "phone").

Functions (names are fixed because the tests call them):
- validate_edit(changes, current_fields, now) -> {"ok": True, "fields": normalized patch} or {"ok": False, "errors": [...]}. Never partial.
- edit_status(row, now) -> {"editable": bool, "reason": None | "closed" | "expired" | "chosen" | "limit", "edits_used": int, "edits_left": int, "min_brokers": int}. THIS IS THE ONE FUNCTION that answers "can this still be edited". CB3 chooses a broker by making status chosen, which locks this function; CB3 changes nothing else here. Order of reasons: expired (status expired, or expires_at at or before now even if the expiry job has not run), closed, chosen, limit. edits_used is match_requests.change_count of the linked request (0 before the request is bridged). limit means edits_used is 3 and no sync window is open (pending_sync 0). min_brokers is the smallest of 3, 5, 10 that is at least the number of brokers who proposed listings (owner decision, not the empty match_responses rows; see section 18).
- edit_request(tg_id, request_id, changes, now) -> dict. Order of gates: not_found (also when not the owner) -> not_editable (why = closed / expired / chosen) -> invalid -> no change (ok, changed [], nothing touched, nothing counted, nobody told) -> limit_reached (only when the change touches a requirement field, see below) -> below_proposed (only when max_brokers is lowered under min_brokers; carries proposed and min_allowed) -> save. Every failure result has ok False, reason, and text in the request language; invalid also has errors; not_editable also has why. Success has ok True, changed (sorted list of keys that really differ), edits_used, edits_left, fields (stored fields after the save), text.
- Requirement fields are all keys except max_brokers. An edit that only changes max_brokers is not an edit for the count, sends no change notice and is allowed after the limit [CHOSEN, not in the owner answers, see Q2].
- set_max_brokers(tg_id, rid, n, now) (the bot button rb:nb) becomes a thin call of edit_request(tg, rid, {"max_brokers": n}, now) and maps results to its old strings (ok, bad_value, not_found, not_yours, closed) plus the new string below_proposed. edit_request answers not_found for a stranger and for a missing request alike, so set_max_brokers keeps its own cheap ownership read to tell not_yours from not_found; any not_editable result (closed, expired or chosen) maps to closed. The bot button and the form obey the same floor.
- edit_view(row) -> the fields in the edit input shape (areas as district names, excluded_areas as names) used by GET. Reading it and sending it back unchanged is a no-change edit.

## 5. Hidden client row and matching (section D3, tests in test_reqedit_match.py)

5.1 One function in db/renter.py (name free) writes the hidden client row from parsed_fields: budget_min, budget_max, bedrooms, accepted_bedrooms, district, ward, accepted_areas, excluded_areas, pets, property_type, move_in_date, requirements_raw. create_request and edit_request both call it, so a new request and an edited one give the same row [tested by comparing a fresh request made from the edited fields with the edited row].
5.2 pets in the row: "allowed" writes "allowed"; "none" or missing writes NULL (the matcher treats any other non-empty word as pets, so "none" must never be written).
5.3 Legacy alias keys (budget_max, budget_min, bedroom_options, budget_approx) in parsed_fields must be removed when the canonical key is written, because _virtual_owner prefers the alias. Tested with a row in the older shape.
5.4 [CHOSEN, Q1] For a request with pets "allowed", a listing that bans pets (pet_policy not_allowed or pet_friendly false) is not matched: it is excluded in the prefilter, in scan_request, and in request_matching_listings for a renter request, so the page behind the Send button does not offer it. Broker-to-broker clients keep today's soft rule (demote and note): protected by existing tests. Listing with unknown policy still matches.
5.5 renter_post.build_broker_post prints the pets line only when pets is "allowed".

## 6. Making an edit live (inside the same database transaction where the data layer allows)

In order: write parsed_fields (aliases removed) -> write the hidden client row -> if the request is bridged and a requirement field changed: call mark_requirement_changed(client id, changed client columns) with the renter rule that last_change_at is set to the time of the LAST edit of the window (no first_edit_due shortcut when the owner is the virtual owner); the existing sync rule stays unchanged (due when that time is 299 seconds or more old, owner decision 31/10), and no test pins the exact second -> clear match_requests.requirements_snapshot and refresh requirements_summary at once so criteria, board text and lead text are live -> rewrite or cancel unsent leads (section 8) -> done. If the request is not bridged yet, steps three to five are skipped: nothing counts, the bridge later reads the new row.
If any step raises, nothing from this edit stays (one transaction or an undo); a refused edit changes no row at all (tests compare a before and after dump).

## 7. Who is told

7.1 Proposers (match_responses rows with at least one listing): exactly one message per window, sent by the existing sync path (sync_requirement_change, feat_match tick) five minutes after the last edit. Edits inside the window do not add messages. The text carries the updated summary verbatim (the same string as match_requests.requirements_summary after the sync) and never the sentence about resetting 60 minutes: that sentence is for broker-to-broker requests only and stays for them (protected by a test).
7.2 If a proposer's listing no longer fits, the same single message says so (existing behaviour, struck listings).
7.3 Brokers who only received the lead: nothing. Brokers newly matching: the normal scan enqueues them with the new content (unique row per broker and request stays).
7.4 Every message keeps the CB2b masking: no renter phone, no email, no raw note, no negative chat id.
7.5 A broker in debt or banned keeps the reduced message: a rewritten queue row keeps its limited marker and still shows no details.

## 8. Queue, count and the send race

8.1 After a save, in one function of db/send_queue.py or renter_scan.py (name free): for every renter_lead row of the request with status queued: re-evaluate the broker against the live criteria with the scan rule (rank, score at least 40, pets rule). Still matches: rewrite the payload text with the new content (keeping the limited marker if any). No longer matches: set status failed. Rows with status sent are never touched.
8.2 send_due must re-read the row (status and payload) immediately before it sends, inside the loop, and skip it if it is no longer queued. Test: an edit lands while the first row of a slice is being sent; the second broker must never receive the old text.
8.3 Requeue dropped leads: a lead row with status failed and attempts 0 whose broker has no match_notifications row and no match_responses row is set back to queued (attempts 0, next_try_at now, payload rewritten) when the broker matches the live criteria and the request is NOT full (held count below the cap). Run it after every save and in the scan tick (cheap). A row with attempts of 1 or more (blocked bot, exhausted retries) is never requeued. While the request is still full nothing is requeued, so no row flips between failed and queued every tick. The unique index is NOT changed. [This is the answer to the owner rule 7 without a schema change.]
8.4 Lowering the count: refused under min_brokers (section 4). Raising: section 8.3 runs, and the request is open for new Send presses as soon as held count is below the new cap (the cap is read live from parsed_fields).

## 9. Texts (renter_text.py, five languages, bot and web share them)

9.1 New kinds, all five languages (vi en ru zh ko), exported as the tuple EDIT_KINDS in renter_text.py and also added to KINDS: edit_title, btn_edit_request, btn_edit_save, btn_edit_saving, edit_saved, edit_no_change, edit_loading, edit_empty, edit_error_network, edit_session_expired, edit_confirm_discard, edit_limit_reached, edit_locked_closed, edit_locked_expired, edit_locked_chosen, edit_below_proposed (slot n = smallest allowed number), edit_invalid, edit_edits_left (slots left, used), edit_field_min_price, edit_field_max_price, edit_field_bedrooms, edit_field_areas, edit_field_property_type, edit_field_move_in, edit_field_max_brokers, edit_field_pets, edit_field_excluded_areas, edit_pets_yes, edit_pets_no, edit_err_required, edit_err_out_of_range, edit_err_price_range, edit_err_unknown_area, edit_err_overlap_area, edit_err_past_date, edit_err_bad_date, edit_err_bad_value, edit_err_unknown_field, edit_notice_proposer_head. At least 25 kinds (tests check). Texts are in meaning-only tests: no sentence is pinned; each kind must exist, be non-empty, have no unfilled slot, and differ in at least three languages.
9.2 edit_note_temp stops being used: with the flag on, every screen that showed it shows edit_note_miniapp (existing kind, five languages already present). The old temp sentences may stay in the file for history but nothing calls them.
9.3 The text language is renter_requests.language (not the Telegram language code).

## 10. API (webapp/api_renter.py new, routes added to server.py ROUTES)

GET /api/renter/request/{rid} -> 200 {"request": {"id", "language", "status", "editable", "reason", "edits_used", "edits_left", "min_brokers", "days_left", "fields": edit_view}, "options": {"accepted_bedrooms": [...], "areas": [six names], "property_types": [...], "max_brokers": [3,5,10]}, "texts": {key: text}} where texts holds the EDIT_KINDS strings in the request language. It never contains phone, email, name, original text or telegram id. 404 not_found, 401, 503 as in section 3.
PUT /api/renter/request/{rid} body {"changes": {...}} -> 200 {"ok": true, "changed": [...], "request": same as GET}; 400 {"error": "bad_field", "errors": [...], "text"}; 409 {"error": "not_editable"|"limit_reached"|"below_proposed", "text", "why" (closed, expired or chosen for not_editable; equal to the error for the other two), plus proposed and min_allowed for below_proposed}; 404; 401; 503. The handler only calls renter_rules.edit_request (module attribute, so a test can spy) and renter_rules.edit_view; it holds no rule of its own.

## 11. Page (webapp/static/v2, new files only)

pages-request.js registers the route /request/:id (App.route) and also the path /v2/request/<id> works as a direct open (the SPA shell already serves any /v2 path [PROTECTED]). router.js fromStartParam gets the short code r_<12 hex> mapping to /request/rr:<12 hex> (lowercase, digits, underscore only). api2.js gets API.renterRequest(id) and API.renterSave(id, changes) (the only place that knows the URL). The page uses forms.js and the .actionbar bottom button (one button, the Save text from the server texts, hidden while an input is focused), dirty tracking and setClosingConfirm for unsaved changes, BackButton hidden (single screen), the four states (loading, empty or locked with the reason text, network error with retry, session expired shown as one sentence from the texts "open again from the bot"), colors only through tokens.css, fonts as the other pages. All words on the page come from the texts the server sends: the file must contain no Vietnamese letter. If a forms.js string written in code would show to a renter (for example the discard confirmation), forms.js gets an OPTIONAL cfg.texts override added without changing its default behaviour; this is the only allowed edit to forms.js.
Layout: one column: status line (days left, edits left), budget (two money fields), bedroom chips (multi), area chips (multi), property type chips (single, one of them "any"), move-in date, broker count chips 3/5/10 (values below min_brokers disabled with the edit_below_proposed text), pets switch, excluded areas chips. First screen answers "what did I ask and can I change it". No new colors: status uses the status palette only.
Screenshots at 390 px for the four states and a keyboard-open shot are part of the final gate, not of these tests.

## 12. Entry points (feat_renter.py)

12.1 renter_rules.MINIAPP_EDIT_READY becomes True in the same commit that ships the page, and nowhere earlier.
12.2 _open_view(request, lang, mine) (used by /my and /start) returns the Close button as today plus ONE web_app button (text kind btn_edit_request) opening webapp_url("/request/" + request id), unless the request status is chosen, closed or expired (then no Edit button). When the edit limit is used up the button stays: the screen explains why.
12.3 New pure builder _saved_view(request_id, lang) -> (body, markup) used by the "ok" callback: text saved + ask_brokers, the three count buttons rb:nb:<rid>:<n> as today, plus the same Edit web_app button. Tap count from the bot: /my then Edit = 2 taps; the just-saved message = 1 tap.
12.4 The button must be a web_app button of the SALE bot (so Telegram signs initData with the sale token).
12.5 docs/design navigation file gets the new page, the startapp code and the tap count (page map rule of CLAUDE.md).

## 13. Board post (feat_renter_dispatch.py, db/renter_scan.py)

13.1 A request whose board_message_id is set and whose current board text differs from the text last synced gets ONE edit_message_text (same message id, new text, masked). Remember the last synced text with one new column on renter_requests (for example board_text_hash, added in renter.migrate by ALTER TABLE like board_message_id). It is set only after Telegram accepted the edit.
13.2 A Telegram error does not fail the save (the edit is not made inside edit_request) and is logged; the next 30-second tick tries again; no more than one edit per request per tick; no edit when nothing changed (a no-change edit never touches the board); two edits before a tick give one edit with the last text.
13.3 A request edited before it was ever posted is posted with the new text. The closing edit (board_closed_at) keeps working and happens once.

## 14. Must not happen

- A broker route accepting sale-token initData, or a renter route accepting broker-token initData, for any telegram id.
- A renter becoming a row in brokers or pilot_round_usage.
- A refused edit changing any row, or a partial edit.
- Any text of this lane in one language only.
- A second message to a proposer for edits inside one window, a message that says reset 60 minutes for a renter request, an old budget in any unsent or later message.
- The 7 days moving.
- A change to the unique index of send_queue.
- An edit counted for a no-change save or for a broker-count-only change.
- A phone, email or raw note in any message, board text, API body.
- The edit form calling the AI reader or counting an AI use.

## 15. Open decisions

Status 31/10: Q1 (hard pet filter for renter requests only) and Q2 (a broker-count-only change is not counted and tells nobody) CONFIRMED by the owner. Q3 to Q5 were applied by the coordinator as the defaults below. The board post edit (section 13) is kept. The tests use the defaults.

Q1 Pets: the owner said a client with pets must not be matched with a pet-banned listing. Today for broker clients that listing is only demoted with a note (decision B7 of 29/10, matching.py 201-230). I chose a hard exclusion for renter requests only (section 5.4). Alternative: keep the soft rule for renters too (demote and note) and change the five pet tests. The five tests that depend on this are the ones named test_*pets* in test_reqedit_match.py and one test in test_reqedit_notify.py; flip them together.
Q2 Does changing only the broker count count as one of the 3 edits and notify proposers? Chosen: no (it changes no requirement a broker works from). Tests: test_changing_only_the_broker_count_is_not_a_requirement_edit.
Q3 Move-in date window: today to today plus 365 days (chosen). Cheap to change.
Q4 Notice timing for renter requests is counted from the LAST edit with the existing 299 second rule, with no shortcut for an old request (the owner said gom 5 phut); the broker-to-broker shortcut stays (protection tests).
Q5 excluded_areas accepts districts and wards; because areas are only districts, a district in both lists is refused (overlap_area). Wards of a chosen district are the useful case.

## 18. Changes made after round 0 (31/10, these override the sections above)

18.1 Public texts. GET /api/renter/texts/{feature} (public=True, role="renter") gives the page its status sentences before any signed call, in the renter's language, so a first-time open does not show a blank box.
18.2 Limit screen. When the edit limit is used, the page keeps only the broker count field: changing the count stays allowed (Q2), the other fields are locked. The first version showed a blank screen with no way to change the count.
18.3 Unchanged fields. validate_edit leaves out a field whose submitted value equals the stored value from edit_view; lists compare without order. A stored date that has passed, or an old area, no longer blocks a save that does not touch it. Cross-field checks still run on the merged result when a related field did change.
18.4 Broker floor. Only brokers who proposed listings count, per the owner. Section 4 is updated.
18.5 One gate at send time, replaces patching each gap in section 8. Every renter_lead payload carries request_fingerprint, built by renter_rules.edit_fingerprint from edit_view. renter_scan.lead_still_due compares it with the current request just before sending. A difference means no send, status failed, attempts 0, and the next tick rebuilds it through the normal path, so the broker gets exactly one message with the new content. A payload with no fingerprint sends as before. Broker-to-broker requests never pass this check. No schema change.
18.6 Lead text. For a renter request, lead text takes its summary from the request's current fields, never from the stored match_requests summary.
18.7 Sync and bridge. The 5-minute sync for a renter request writes only if updated_at is unchanged, otherwise it keeps pending_sync and retries. After linking, the bridge compares the summary with the hidden client row and marks a sync if they differ.

## 16. Files Codex may change

Product: renter_rules.py, renter_text.py, feat_renter.py, feat_renter_dispatch.py, renter_post.py, db/renter.py, db/renter_scan.py, db/send_queue.py, db/match.py (mark_requirement_changed and the holder text for virtual owners only), db/renter_owner.py (only if needed), db/matching.py (only a renter-only pet hard filter hook if the prefilter needs it), webapp/server.py, new webapp/api_renter.py, webapp/static/v2/pages-request.js (new), webapp/static/v2/request.css (new, optional), webapp/static/v2/api2.js, webapp/static/v2/router.js, webapp/static/v2/index.html, webapp/static/v2/forms.js (only the optional texts override), docs/design/navigation-2026-10-17.md (or the current navigation file), tests that fixed the old sentences (list them in the commit).
Do NOT touch (UIPOLISH5 is editing them): utils.py, feat_notify.py, db/listing_rules.py, db/send_rules.py, db/send_message.py, webapp/api.py, webapp/static/v2/pages-more.js, pages-hub.js, pages-lists.js, app2.css, ui2.js. Nothing in this spec needs them. If Codex finds it does, stop and report instead of editing.
Acceptance tests (this folder, to be copied to tests/acceptance/reqedit/): Codex must not edit, skip or xfail them.

## 17. Commands

From the repo root of the work tree (a copy of this folder at tests/acceptance/reqedit):
python -m pytest tests/acceptance/reqedit -p no:cacheprovider -q
Per file while working: test_reqedit_rules.py, test_reqedit_match.py, test_reqedit_notify.py, test_reqedit_auth.py, test_reqedit_bot_web.py.
Before handing in: the existing tests that mention renter_rules, renter_scan, send_queue, feat_renter, webapp server ownership matrix, and the cb2a and cb2b acceptance folders (they must stay green).
Run from outside the repo (as the gate did) with CB2A_ROOT set to the work tree: the harness finds the root by itself.
