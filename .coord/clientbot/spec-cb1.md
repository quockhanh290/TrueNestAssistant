# CB1 spec: minimal renter bot (written 30/10/2026, base main 63fea7d, round 0)

Status: acceptance tests written, all red today. No product code written.
Labels: [MEASURED] ran it, [READ] read in code, [DECIDED] owner decision, section 13 = open questions.
Where this spec disagrees with docs/design/client-bot-b1-2026-10-19.md, this spec wins (owner decisions of 29/10 and the CB1 brief).

## 1. Scope

In: a separate process renter_bot.py with its own bot token. /start, greeting, free text in, read, ask back for missing fields with buttons, summary and confirm, save one request, view it, close it, cancel a draft. Five reply languages: vi, en, ru, zh, ko.

Out (do not build): posting to brokers or any channel (CB2), phone number (CB3), suggestion page, shadow run, payments, multi-choice areas, reminders, the old broker group as a target.
CB1 only appends one row to the renter message queue (queue_message) when a request is saved, so CB2 can pick it up later.

Out of scope for CB1 [DECIDED 30/10]: the request-edit screen in the mini app (it does not exist yet; the bot only says to close and recreate until MINIAPP_EDIT_READY is set by the lane that builds it).

## 2. Measurements (all [MEASURED] on main 63fea7d, 30/10/2026)

2.1 parse_client_request and is_renter_request on 5 self-written sentences per language (25 sentences; they are in tests/acceptance/clientbot/cb_harness.py, SAMPLES).

| lang | max_price | bedrooms | area (district) | move_in | is_renter_request True |
|---|---|---|---|---|---|
| vi | 5/5 | 4/5 (the room sentence has none) | 5/5 | 2 of 2 stated | 5/5 |
| en | 5/5 | 4/5 | 5/5 | 1 of 2 stated ("moving in November 1" missed) | 5/5 |
| ru | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| zh | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| ko | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

Reading: the reader is Latin-script only (vi with or without accents, en). For ru, zh, ko it returns an empty dict and is_renter_request says False for 15 of 15 genuine renter sentences. The sample is small (5 per language, written by me), so the vi/en numbers are not an accuracy claim; the ru/zh/ko 0/5 is a robust "no support" signal.
Consequences [DECIDED by the brief]:
- CB1 must not call is_renter_request as a gate (it would reject every ru/zh/ko user). Any non-empty text is accepted.
- Reader returns no required field -> the bot asks the missing fields one at a time with buttons, in the customer language. No AI, reader untouched.
- A fully typed vi/en request usually needs 0 questions (1 tap: confirm). A ru/zh/ko user needs text + 3 answer taps + 1 confirm tap.

2.2 Reader with a reference time: with reference_time = an aware datetime the reader uses that date; with None it uses the host date. Text "dọn vào ngày 31/12" at the instant 2027-01-01 01:00 Vietnam (= 2026-12-31 18:00 UTC) gives move_in 2027-12-31 when the Vietnam time is passed and 2026-12-31 with None. So the handler must pass the shared Vietnam clock (R12).
2.3 The reader area result has the shape {"areas":[{"name","district","ward"}], "district", "ward"}. bedrooms 0 is a real value (studio): a falsy trap.
2.4 Phone digits in free text do not disturb the reader (budget 15tr still read next to 0905123456), so redaction can run after parsing.

## 3. Required fields [DECIDED 30/10]

Minimum to save a request: max_price (monthly budget ceiling), bedroom choices (accepted_bedrooms: one or more of studio, 1, 2, 3, 4+; the old single bedrooms integer counts as one choice, 0 = studio), and area (one or more districts; areas[0] is district). Asked in this order, only when missing: budget, bedrooms, area. A "room" (phong tro) still asks for the bedroom count. Never asked: move-in date, lease length, pets, furnishing (kept if found, shown only when present). A request with a field missing is never saved.
After the first screen there are two ways in: mode text (write the whole request, read by demand_ai.read_demand, then only the missing field is asked) and mode ask (budget, bedrooms, area by buttons). Typing straight away counts as mode text. If nothing at all is read (no max_price, no bedrooms, no district; property_type alone does not count), show the two mode choices again and never fall into the button questions on its own.

## 4. create_request facts [READ db/renter.py]

create_request(renter_telegram_id, name, parsed_fields, original_text, language="vi", expires_at=None, now=None, path=None) returns "rr:" + 12 hex.
- expires_at defaults to now + 7 days; now defaults to the host clock, so CB1 always passes now from the shared Vietnam clock.
- It takes no phone; the phone column stays NULL.
- In one transaction it creates the virtual owner: broker row user_id = PLATFORM_BROKER_ID (-900000001) and client row id "renter-client:<rid>" built from parsed_fields (budget_max from max_price, bedrooms from bedroom_options/bedrooms, district from areas[0]). CB1 needs nothing more for the virtual owner.
- ValueError("renter_already_has_open_request") when the account has a request in open, proposed or chosen. ValueError("renter_request_limit_7_days") when 3 or more requests were created in the last 7 days. The open check runs first. Both must become a customer message.
- close_request(rid) checks neither status nor owner. CB1 must check both before calling it (a second close must say "already closed"; another account must not close it).
- The broker and client tables must exist: production gets them from python -m db.migrate in start-all.ps1; renter_bot.py does not migrate.

## 5. Files and layers (R24)

| File | Layer | Content |
|---|---|---|
| renter_text.py (new) | pure logic, no telegram import | text map by kind and language; get(kind, lang, **slots) |
| demand_ai.py (new, the only extra file) | pure; urllib only, no telegram; shared with the RID lead pipeline | read_demand(text, now), mask_contacts(text) |
| renter_rules.py (new) | pure domain logic; may import db.renter, client_request, db.client_rules, demand_ai, db.vntime; no telegram | MINIAPP_EDIT_READY, language_from_code, detect_language, redact_phones, read_request, read_anything, missing_steps, apply_answer, answer_typed, ai_allowed, start_gate, submit_draft, set_max_brokers, close_request_for |
| db/renter.py (additive, plus one small edit of _virtual_owner) | data | tables renter_drafts and renter_ai_calls; save_draft, get_draft, delete_draft, get_active_request, count_recent_requests, record_ai_call, count_ai_calls, update_request_fields |
| feat_renter.py (new) | Telegram UI only | handlers: read input, call renter_rules, render renter_text |
| renter_bot.py (new) | process | token loading, single-instance lock, Application start; exits 0 without a token |
| start-all.ps1 | ops | start, stop and count the renter bot |

Not touched: config.py, bot.py, client_request.py, db/migrate.py, feat_match.py, db/match.py. If a reader change turns out to be needed, stop and add it to section 13.
feat_renter.py holds no rule: no budget option list, no limit numbers, no language choice logic.

## 6. Interfaces (fixed names; the tests call exactly these)

demand_ai (pure, imports no telegram):
- read_demand(text, now) -> dict in the same shape as client_request.parse_client_request (keys only when read: max_price, bedrooms = smallest choice, bedroom_options, areas [{"name","district","ward":None}], district = first area, move_in). It masks contacts, truncates to 2000 characters, calls the model through urllib.request.urlopen(req, timeout=8) in the style of listing_ai._call_model: model claude-haiku-5-5, header x-api-key from ANTHROPIC_API_KEY, anthropic-version header, a system prompt, the masked text as the one user message. Expected model JSON: {"max_price_vnd": int|null, "bedrooms": [int...]|null (0 = studio), "districts": [str]|null, "move_in": "YYYY-MM-DD"|null}.
- Validation (empty is better than wrong): budget 1,000,000 to 200,000,000; each bedroom value 0 to 10; each district matched case- and accent-insensitively against the real catalogue and returned with the catalogue spelling; any value that fails is dropped. If the AI gives at least one valid field its result is used (not merged with the rules); on a missing key, timeout, URL error, non-JSON or broken JSON, or an answer with no valid field, fall back to parse_client_request on the raw text.
- mask_contacts(text) -> text with phone numbers, Zalo numbers and @username tokens removed. A phone is an optional "+", then 0 or 84, then 8 to 11 more digits with single separators (space, dot, dash). Money survives: 15tr, 15.000.000, 12000000-15000000, 10 000 000, 2PN, emails.
- The caller (feat_renter) runs read_demand in a worker thread (asyncio.to_thread), so the bot is not blocked. read_demand itself knows no account and has no counter.
- AI allowance [DECIDED 30/10, replaces 10 per 24 h]: at most 5 AI calls per request, counted in the DB (renter_ai_calls) so it survives a restart. Counted per account: calls since the later of 24 h ago and the account's last saved request; failed attempts count; cancelling a draft or starting a new draft does NOT reset it. Saving a request starts a fresh allowance for the next one. renter_rules.ai_allowed(tg_id, now) -> bool. When it is exhausted only the rules read, and the customer is told once per such text (kind ai_limit).

renter_rules (pure):
- MINIAPP_EDIT_READY = False (flag; the UI reads renter_rules.MINIAPP_EDIT_READY at call time; True only when the mini app has a request-edit screen, which it does not today).
- LANGS = ("vi","en","ru","zh","ko"); STEPS = ("budget","bedrooms","area"); BUDGET_OPTIONS = (5,8,10,15,20,30) million VND; BEDROOM_OPTIONS = client_rules.BEDROOM_OPTIONS = ("studio",1,2,3,"4+"); AREA_KEYS = {"haichau":"Hải Châu","thanhkhe":"Thanh Khê","sontra":"Sơn Trà","nguhanhson":"Ngũ Hành Sơn","lienchieu":"Liên Chiểu","camle":"Cẩm Lệ"}
- language_from_code(code) -> one of LANGS or None. vi->vi, en-US->en, ru->ru, zh-hans / zh-hant / zh->zh, ko->ko; anything else, None, empty -> None (the bot then asks the language).
- detect_language(text) -> one of LANGS or None, by scripts only: any Hangul -> ko; else any Han -> zh; else any Cyrillic -> ru; else Vietnamese diacritics -> vi; else None (Latin text without diacritics, digits, "ok", emoji). No Latin keyword list ("can" was misread as English). None means "keep the language in force".
- redact_phones(text) -> demand_ai.mask_contacts(text).
- read_request(text, now) -> dict(parsed=<reader dict>, clean_text=<mask_contacts(text)>). Rules path only (parse_client_request on the raw text, reference_time=now, never is_renter_request); the AI path is read_demand, called by the UI in a thread.
- read_anything(parsed) -> True when max_price, bedrooms / accepted_bedrooms or district / areas is present (0 counts); property_type alone is False.
- missing_steps(parsed) -> ordered subset of STEPS. Budget missing when max_price is None; bedrooms missing when neither bedrooms (0 present) nor a non-empty accepted_bedrooms exists; area missing when neither district nor a non-empty areas exists.
- apply_answer(parsed, step, value) -> new dict (input untouched); raises ValueError("bad_answer") outside the option set. budget n (1 to 200 million, 12.5 allowed) -> max_price n*1,000,000; bedrooms value in BEDROOM_OPTIONS toggles it in accepted_bedrooms (normalised by client_rules.normalize_bedroom_choices) and keeps bedrooms = the smallest; area key toggles {"name","district","ward":None} in areas, district = first area.
- answer_typed(parsed, step, text) -> new dict or None. A short number answers the pending question: budget "15" or "12,5" (1 to 200 million); bedrooms "0" = studio, 1 to 3, "4" to "10" = 4+, and it REPLACES the selection; None for anything else or any other step.
- start_gate(tg_id, now) -> "ok" | "already_open" | "limit_7d".
- submit_draft(tg_id, token, name, now) -> {"ok":True,"request_id":rid} or {"ok":False,"reason":"stale"|"expired"|"incomplete"|"already_open"|"limit_7d"}. Loads the draft, checks token, expiry and completeness, sets parsed_fields["max_brokers"] = 5, calls create_request(now=now.timestamp(), language=draft language, original_text=clean text), turns the two ValueError into reasons, calls queue_message(tg_id, "renter_request_created", {"request_id": rid, "language": lang}, request_id=rid), deletes the draft. The payload has no name, no phone, no text.
- set_max_brokers(tg_id, rid, n, now) -> "ok" | "bad_value" | "not_yours" | "not_found" | "closed". n in 3, 5, 10; only updates parsed_fields.max_brokers (db.renter.update_request_fields); queues nothing.
- close_request_for(tg_id, rid, now) -> "closed" | "already_closed" | "not_yours" | "not_found".

renter_text (pure): KINDS (tuple, section 9), SLOTS_EXAMPLE (dict with budget, bedrooms, area, move_in, days, n), get(kind, lang, **slots), edit_note_kind(miniapp_edit=False) -> "edit_note_temp" | "edit_note_miniapp" (pure; default is the temporary wording). Unknown kind raises KeyError. Unknown or None lang gives English. Extra slots are ignored. Slot values are HTML-escaped (messages go out with parse_mode HTML). Button labels are kinds too; the five language-button labels are native names and are not kinds.

feat_renter (UI): async on_start, on_my, on_cancel, on_text, on_media, on_callback (each takes update, context), and build_application(token) -> telegram.ext.Application with: CommandHandler for start, my, cancel; CallbackQueryHandler with pattern ^rb: ; a MessageHandler for text that is not a command; a MessageHandler for every other message type. Handlers answer in private chats only; a group chat gets no reply. Every outgoing message goes through update.effective_message.reply_text(...) or query.edit_message_text(...). Time comes only from db.vntime.now() read as vntime.now() on the module, so the shared fake clock works.

renter_bot: load_token(environ, base_dir) -> str or None; main(environ=None, base_dir=None) -> int (0 when the token is missing).

## 7. Flow and callback data [DECIDED 30/10]

Callback data format: rb:<action>:<rest>, at most 64 bytes. Token = 8 hex chars per draft. A request id itself contains a colon ("rr:" + 12 hex), so parse with split(":", 2): action = part 1, everything after it = the rest (the rid, or token[:value]). Never split the rid.

| step in DB | message | buttons (callback_data) |
|---|---|---|
| lang | choose_lang | rb:lang:<tok>:<vi/en/ru/zh/ko> |
| mode | greeting or mode_prompt | rb:mode:<tok>:<text/ask>, plus the five rb:lang buttons |
| text | ask_text / edit_prompt (+ edit note) | none (waiting for the whole request) |
| budget | ask_budget | rb:bud:<tok>:<5/8/10/15/20/30> |
| bedrooms | ask_bedrooms | rb:bed:<tok>:<studio/1/2/3/4+> toggles, rb:bed:<tok>:done |
| area | ask_area | rb:area:<tok>:<haichau/thanhkhe/sontra/nguhanhson/lienchieu/camle> toggles, rb:area:<tok>:done |
| confirm | summary (+ edit note) | rb:ok:<tok>, rb:edit:<tok>, rb:no:<tok> |
| after save | saved + ask_brokers | rb:nb:<rid>:<3/5/10> |

Rules:
- Draft table renter_drafts, one row per Telegram account (section 10). expires_at = updated_at + 24 h. All progress is read from this row on every update (R11), never from memory or context.user_data.
- /start: if the account has an open request, show it with the close button and create no draft. Otherwise create a draft: Telegram language_code in vi/en/ru/zh/ko -> language set, step mode, one message with the greeting, the two mode buttons and the five language buttons; any other or missing code -> step lang, one message with choose_lang and the five language buttons only. A language tap sets the language and moves a lang draft to mode (or, with stashed text, reads it and goes on).
- Free text (non-empty, private chat): start_gate first. already_open -> show the open request with a close button (no draft). limit_7d -> limit message (no draft). ok -> language = detect_language(text) or the language in force (draft, else Telegram code; none known -> step lang with the text stashed in original_text and read after the language tap). Then read (AI in a worker thread when ai_allowed, else rules only plus the ai_limit notice; rules are also the fallback on any AI failure). Nothing read at all -> step mode, mode screen. Otherwise merge into the draft (only fields that were read overwrite, others stay), step = first missing step, or confirm. Every text rotates the token (older buttons become stale).
- While a question is pending, a short number answers it (answer_typed); a longer text is read and merged. Mid-flow text that reads nothing changes nothing and asks the current step again.
- Typing at step mode counts as choosing mode text. Tap on mode text -> step text; mode ask -> step budget.
- Multi-select: each rb:bed / rb:area value toggles; done with an empty selection is refused (answer only, no state change); done moves to the next missing step or confirm. A budget tap moves on at once.
- Edit note [DECIDED 30/10]: the bot says the request should be finalised in the first message, in the write invitation (message after mode text) and in the summary before confirm. Later edits are meant to be made in the mini app, but the mini app has no such screen yet, so the bot must not promise it: two text kinds, edit_note_miniapp (edit through the mini app) and edit_note_temp (to change it, close the request and create a new one; remember the cap of 3 requests per 7 days). renter_text.edit_note_kind(miniapp_edit) chooses; the UI passes renter_rules.MINIAPP_EDIT_READY, default False, so the default is the temporary wording.
- Tap handling uses the draft row of the TAPPING account: no row, expired row, token mismatch, or an action that does not match the current step -> stale answer: query.answer with non-empty text, no state change, no new message. A tap by another account therefore never touches the owner's draft.
- Every callback is answered (query.answer) once, valid or not. Malformed data (missing parts, unknown action, value outside the option set, non-numeric) never raises and never changes state.
- rb:ok -> submit_draft, then the saved message plus ask_brokers with the three rb:nb buttons. ask_brokers says in every language: the number is a maximum, TrueNest does not guarantee that many brokers answer, more brokers may disturb the customer more, and each broker sends at most 5 listings. The request is saved and queued with max_brokers 5 at once; rb:nb:<rid>:<n> only updates it (set_max_brokers), many times; a wrong n, another account's tap, a closed or unknown request changes nothing and is answered. rb:edit -> clear parsed fields, step text, new token. rb:no -> delete the draft.
- Expired draft (updated_at + 24 h <= now): a tap answers draft_expired, deletes the row, creates nothing; a new text starts a fresh draft.
- /my: the open request (summary, days left, close button) or none_open. /cancel: delete the draft (cancelled_draft) or nothing_to_cancel.
- Close: rb:close:<rid> shows close_confirm with rb:closeyes / rb:closeno and changes nothing; rb:closeyes calls close_request_for and answers closed, already_closed or not_yours; rb:closeno shows the request again.
- Empty or whitespace text, photo, sticker, any non-text message: one not_text reply in the user's language, no draft, no row.
- Saved request: renter_requests row (status open, phone NULL, expires_at = now + 7 days, language = draft language, original_text = masked text, parsed_fields with max_price, bedrooms, district, accepted_bedrooms, areas, max_brokers), the virtual client row (budget_max, accepted_bedrooms, accepted_areas), exactly one renter_message_queue row of kind renter_request_created. Nothing is written to match_requests and nothing is sent to any broker.

Tap counts (design target): fully readable text = 1 text + 1 tap (+ optional broker-count tap); only area read = 1 text + 1 budget tap + bedroom taps + done + 1 confirm; buttons only = mode tap + budget + 2 bedrooms + done + area + done + confirm.

## 8. Language rules [DECIDED 30/10]

A Telegram language_code in vi/en/ru/zh/ko is used directly and the greeting carries language-change buttons. A missing or other code means the first screen asks with five language buttons. After that the language follows the choice; each text message is checked by script (detect_language) and a detected script overrides, an undetectable message keeps the language in force. The language in force is stored in the draft and then in renter_requests.language. Buttons and every reply use it. Address: bot says "mình", calls the customer "bạn" (vi); I and you (en); ru, zh, ko use the natural polite form chosen by the author of the text map. R13: one map, no sentence outside it.

## 9. Text map kinds (renter_text.KINDS)

greeting, choose_lang, mode_prompt, ask_text, ask_budget, ask_bedrooms, ask_area, summary, saved, already_open, limit_7d, my_request, none_open, close_confirm, closed, already_closed, not_yours, draft_expired, stale, not_text, cancelled_draft, nothing_to_cancel, edit_prompt, bad_value, error_generic, ask_brokers, brokers_updated, ai_limit, edit_note_temp, edit_note_miniapp, btn_post, btn_edit, btn_cancel, btn_close, btn_close_yes, btn_close_no, btn_studio, btn_mode_text, btn_mode_ask, btn_done, unit_million.
Every kind has all five languages (choose_lang may name all five). The greeting says the service is free and that contact details go only to the broker the customer picks. ask_brokers carries the digit 5 and the three ideas of section 7 (tests check keywords per language, see BROKER_WORDS in the test file, not whole sentences). No phone prompt, no broker text_vi, no internal markers (sb:, _pending). District names are data and stay in Vietnamese.

## 10. DB additions (db/renter.py, additive; PLANRULES and UIFIX lanes verified not to touch it)

Table renter_drafts(renter_telegram_id INTEGER PRIMARY KEY, token TEXT NOT NULL, step TEXT NOT NULL, parsed_fields TEXT NOT NULL DEFAULT '{}', original_text TEXT NOT NULL DEFAULT '', language TEXT NOT NULL DEFAULT 'en', created_at REAL NOT NULL, updated_at REAL NOT NULL, expires_at REAL NOT NULL) and table renter_ai_calls(id INTEGER PRIMARY KEY AUTOINCREMENT, renter_telegram_id INTEGER NOT NULL, called_at REAL NOT NULL), both created in migrate() with CREATE TABLE IF NOT EXISTS. Functions: save_draft(...), get_draft(renter_telegram_id, now, path=None) (None when missing or expired; deletes the expired row), delete_draft, get_active_request(renter_telegram_id) (status open/proposed/chosen), count_recent_requests(renter_telegram_id, now), record_ai_call(tg_id, now), count_ai_calls(tg_id, now) (calls since the later of 24 h ago and the account's last saved request), update_request_fields(rid, fields) (merge into parsed_fields). A missing table reads as "no draft" (R14).
One small non-additive edit: _virtual_owner must also write the clients columns accepted_bedrooms and accepted_areas (JSON TEXT) from parsed_fields (accepted_bedrooms, areas), falling back to the single bedrooms / district it uses today.

## 11. renter_bot.py and start-all.ps1

Token: environment RENTER_BOT_TOKEN, else the file renter_token.txt beside the script (trimmed; empty = missing). A token equal to TELEGRAM_BOT_TOKEN counts as missing (two pollers on one token fight). Missing token: log one WARNING or ERROR line naming RENTER_BOT_TOKEN and renter_token.txt, build no Application, return 0. Single-instance lock on another local port (default 47832, env RENTER_LOCK_PORT) like bot.py. Own log file in TRUENEST_LOG_DIR.
Fixed names the tests grep for in start-all.ps1 (30/10 cross-check): `$renterScript = Join-Path $PSScriptRoot "renter_bot.py"` (same style as `$botScript`), the token variable `$renterToken`, `renter_token.txt` and `RENTER_BOT_TOKEN`.
start-all.ps1: read renter_token.txt into RENTER_BOT_TOKEN (never put the token on a command line); add renter_bot.py to Get-TrueNestProcs so the old renter bot is stopped with the others; start the renter bot only when a token exists; final count 2 bots + 1 webapp with a token, 1 bot + 1 webapp without, counting each bot by its own script path (renter_bot.py must not be matched by the bot.py path: the match is on the full absolute path, keep it that way); a missing renter token is a notice, not exit 1.
Test limit: start-all.ps1 cannot be run safely inside a test (it kills processes, runs git and migrations). Its tests read the file text, so they prove the wiring exists, not that Windows counts correctly. The first real start with a token is the real check (expect "2 bots + 1 webapp", run it twice and count again).

## 12. Must not happen

- A second renter bot after repeated start-all runs; a renter token in a process command line.
- A request saved with fewer than 3 required fields; two open requests; a fourth request in 7 days.
- A phone number stored (renter_requests.phone, original_text, drafts, queue payload) or echoed; any request_contact button.
- A reply in Vietnamese to an en/ru/zh/ko customer, or text outside the map; a raw ValueError code or traceback shown.
- Any message to a broker or a write to match_requests.
- A callback that changes state for a different account, an old message, an expired draft, or malformed data.
- Progress kept only in memory.

## 13. Open questions (undecided only; paste into the owner popup; no test depends on them, G11)

1. Draft lifetime: 24 h from the last update (proposal) or from creation. Tests use a single update, so both pass.
2. Customer name: proposal store empty in CB1 (name arrives with the phone in CB3); alternative Telegram first_name. Tests do not assert it.
3. R14 says never enqueue a kind before its dispatcher exists, the brief says CB1 queues. Proposal: queue renter_request_created in the separate renter_message_queue only (nothing reads it until CB2); closing queues nothing.
4. Wording quality of the ru, zh, ko text map: proposal a native-speaker read before go-live (not a code gate).
5. AI allowance window: 5 per request is decided; the exact window (since the later of 24 h ago and the last saved request) is my reading of "cancelling does not reset". Tests pin it. Do failed AI attempts count (proposal: yes)? Not tested.
6. Mid-flow text that reads nothing: proposal ask the current step again unchanged. Tests pin it.
7. A detected script overrides the language chosen by button (Korean text after choosing English answers in Korean). Tests pin it.
8. The AI result is not merged with the rules result (AI with a valid field wins). Tests pin only "AI used when valid, rules otherwise".
9. _virtual_owner edit (section 10) is a non-additive change to db/renter.py; the lane owner must confirm no other lane touches it.
10. The pre-written quality gate .coord/clientbot/demand_gold.json and demand_ai_gate.py were not found on disk; the 90% per field per language gate for the real model is not covered by these tests.


## 14. Coordinator decisions on section 13 (30/10, these close those questions)
- Draft lifetime: 24 hours from the last update.
- Renter name: stored empty in CB1.
- Queue: renter_request_created goes to renter_message_queue in CB1; CB2 adds the consumer. The bot stays off until then.
- AI counting window: as pinned by the tests. Every call sent counts, including one that fails.
- Unreadable text in the middle of the flow: ask the current question again.
- A detected script overrides the language chosen by button, following the owner decision that the bot follows the language the customer types.
- AI result is not merged with the rule reader. The quality gate measures whether that is enough.
- The small change to _virtual_owner in db/renter.py is allowed: PLANRULES and UIFIX do not touch that file (checked 30/10).
- ru, zh, ko text quality: no human reader needed (owner 30/10). At the gate a model other than the author back-translates every fixed text blind and compares meaning, above all the three warnings at the broker count step.
- Draft shape: the draft normalises at once, so accepted_bedrooms is set as soon as the reader or a button gives a bedroom value, not only at save.
- Draft token changes only when the customer types text; a button tap keeps it.
- An AI failure means exactly one call and no retry.
