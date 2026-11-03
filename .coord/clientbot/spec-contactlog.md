# CONTACTLOG — "Who has my number" page, the sentence on the send screen, release time (spec, 03/11/2026)

Base: main 9d5dda8. Owner decision: memory `project-contactlog-decisions-03-11.md` (Khanh, 3/11, approved mock
`ui/mock-contactlog-2026-11-03/index.html?view=data|empty|error|expired|loading|send`; copy its text and structure,
images `*.png` in the same folder). Older decisions kept: CB3 (`spec-cb3.md`: renter shortlists, sends free hours,
broker fixes one hour, only then the number opens), framework v3 S7 (anonymous until the broker fixes the hour,
plus a contact log). Codex rules R1-R26 (`D:\TrueNest\codex_rules.md`) apply. Acceptance tests:
`tests/acceptance/contactlog/` (R21: do not edit them). Code starts after MKT30 is on main (both touch
`webapp/api_renter.py`).

## 1. Context

Today the renter gives her number once; a broker sees it only after he fixes an hour (`renter_schedule.confirm`).
The renter cannot see, later, which brokers have her number or since when, and the send screen does not say who
will get it. The owner wants: a read-only page "Ai có số của bạn" (who has my number), a sentence right above the
"Gửi lịch rảnh" button naming the brokers, two doors into the page, one row per broker, no abuse button yet.

## 2. Rules (numbered; every test names one)

- **C1 Release time.** New column `renter_contact_intents.contact_released_at REAL`. `renter_schedule.confirm()`
  writes it in the same transaction as `status='booked'`, using `COALESCE(contact_released_at, now)`: written once,
  never cleared or overwritten by cancel, reopen (`save_schedule` reopen branch) or a second confirm. A confirm that
  fails or rolls back (bad slot, viewing refused) leaves it NULL. Decline and pending rows never get it. Old rows
  have NULL: the API returns `null`, the page shows "—".
  *Released* (a row belongs in the list) = `contact_released_at IS NOT NULL OR confirmed_contact IS NOT NULL`
  (`confirmed_contact` is set only inside confirm(): the signal for pre-CONTACTLOG rows).
- **C2 List API.** `GET /api/renter/contacts/{request}` (role renter, initData checked on the server like the other
  renter routes). Only the owner of the request reads it; another renter or an unknown id -> 404 (403 also accepted by
  the tests); no or bad session -> 401. Answer (data contract, `contactlog_harness.py` docstring):
  `{request, count, contact, channel, items:[{key, broker_name, homes:[{title}], slot_at, released_at, channel, state,
  reopen_count}]}`. One item per released broker (reopen merges: `reopen_count`). `homes` = that broker's shortlisted
  homes (`renter_shortlist`). `slot_at` = the agreed hour, read from the viewing (`viewings.scheduled_at` via
  `viewing_id`), so a cancelled row still shows it; NULL while a reopened row waits for a new hour. `state`:
  `active` (status booked), `cancelled` (status cancelled, contact kept), `pending` (reopened, waiting for a new hour,
  contact kept). Newest `released_at` first, NULL last. `key` = the broker offer key already used by the schedule
  answer (`renter_offer_codes`). Nothing else about a broker: no phone, zalo, id, username. Read-only (no write, no
  queue row, no notice).
- **C3 Her own number.** `contact` = the renter's own contact text from `renter_requests.phone`, in full, and
  `channel` = `contact_channel`; both null before she has sent hours. The existing schedule answer keeps its mask
  (`_mask`, renter_schedule.py:46): only the new list shows it in full.
- **C4 The sentence.** On the send screen, directly above the "Gửi lịch rảnh" button, one sentence: the number the
  renter typed (updates while typing), the names of the brokers she is sending hours to, and that only the one who
  fixes an hour gets the number; unfixed brokers do not see it. Names come from ONE server function
  `renter_schedule.share_brokers(request_id, path=None) -> [names]` (shortlisted brokers, display name or name,
  sorted); `schedule_page` returns them as `share_with`. JS only fills the text `schedule_share_note`
  (`{names}`, `{contact}`) from the texts bundle (R24, R13). The bot has no send-hours step: it only opens the web
  page (`feat_renter_outbox.py:54-69`), so no bot sentence; if a bot step ever collects hours it must call
  `share_brokers` (guard test `test_the_bot_has_no_send_hours_step...`).
- **C5 Two doors.** (a) Bot `/my` and `/start` message (`feat_renter._open_view`): one more `web_app` button
  `btn_contacts` to `/v2/contacts/<request>`, shown when the request has sent hours (`availability_sent_at` set) and
  is not closed/expired. (b) A small link `[data-contacts-link]` (`contacts_link`) on the schedule screen, shown only
  after hours were sent. Route `/v2/contacts/:id` (`App.route('/contacts/:id')`), startapp `ct_<12hex>` ->
  `/contacts/rr:<12hex>` in `router.js fromStartParam`. Taps: /my -> button (1 tap); schedule -> link (1 tap);
  every other path <= 2. Telegram BackButton shows on the page (sub-page), no drawn back button.
- **C6 Four states.** loading (skeleton), empty ("Chưa ai có số của bạn"), network error (retry button), 401
  (session state, no retry, no rows). Attributes in the DOM contract at the top of `test_contactlog_ui.py`.
- **C7 Architecture.** New page file `webapp/static/v2/pages-contacts.js`; it never calls `fetch`, never reads
  `window.Telegram`/`location`, holds no URL; the one URL is in `api2.js` (`renterContacts(id)`); colours only through
  tokens; no bottom action button on the list page; text from the schedule-texts bundle in five languages
  (`renter_text.SCHEDULE_KINDS`, keys in `TEXT_KEYS` of the harness). Logic (which rows, state, order, names) lives
  in `renter_schedule.py` (R24); `webapp/api_renter.py` and `webapp/server.py` only parse and call.
- **C8 No abuse button.** No report/abuse control anywhere (no rule to handle it yet).

## 3. Code path that runs today (file:line at 9d5dda8)

- `renter_schedule.py`: `schedule_page` 64-108 (`contact` masked 96, `bookings` 76-83, no names list); `save_schedule`
  111-199 (reopen branch 167-183); `confirm` 270-338 (booked UPDATE 296-299, viewing 320-324, intent UPDATE 327-329,
  commit 335); `cancel_booking` 362- (via `write_core.close_viewing`, which sets cancelled and `slot_at=NULL`,
  write_core.py:251); `decline` 341-359.
- `db/renter.py`: table 100-106, ALTER loop 196-207 (add the column here).
- `webapp/api_renter.py`: `get_schedule` 76-80; `webapp/server.py`: routes 312-319, texts route 297.
- `feat_renter.py`: `_open_view` 108-121 (existing `btn_edit_request` and `btn_offers` web_app buttons).
- `renter_text.py`: `SCHEDULE_KINDS` 43-58, `public_schedule_texts` 708-712; per-language dicts near 522/545/568/589.
- `webapp/static/v2`: `api2.js` 299-301, `router.js` 393-396 (`av_`, `pk_`), `pages-schedule.js` (route `/schedule/:id`,
  `data.contact` card, bottom bar via `buttons()`), `index.html` (script/css list).
- No existing list of "who has the number" anywhere (grep `contact_released_at`, `/contacts` finds nothing).

## 4. Where the rule lives (R24)

- `db/renter.py` migration: `contact_released_at`.
- `renter_schedule.py`: confirm stamp (C1); new `contacts_page(tg_id, request_id, now=None, path=None) -> dict|None`
  (None = not found/not owner; C2, C3); new `share_brokers(request_id, path=None) -> [str]` (C4);
  `schedule_page` adds `share_with`.
- `webapp/api_renter.get_contacts(tg_id, request_id, now=None)` -> `(body, code)`; route
  `GET /api/renter/contacts/{request}` role renter.
- `feat_renter._open_view`: the button (C5a). `renter_text.py`: new keys (C7). JS: render only.

## 5. Files Codex may change

`renter_schedule.py`, `db/renter.py`, `webapp/api_renter.py`, `webapp/server.py` (one route),
`renter_text.py`, `feat_renter.py` (`_open_view` only), `webapp/static/v2/api2.js` (one wrapper),
`webapp/static/v2/router.js` (the `ct_` code only), `webapp/static/v2/pages-schedule.js` (sentence + link),
`webapp/static/v2/pages-contacts.js` (new), `webapp/static/v2/schedule.css` (styles from the mock, tokens only),
`webapp/static/v2/index.html` (load the new file), `docs/design/navigation-2026-10-17.md` (page map: `/v2/contacts/<id>`,
`ct_<12hex>`, tap count), `feat_renter_outbox.py` and `feat_renter*.py` only if a bot step proves necessary (see C4).
**Do not touch:** `market_cells.py`, `scripts/build_market_cells.py`, anything else under `tests/acceptance/`
(R2/R21), `broker_bot.db`, port 8765, cloudflared.

## 6. Edge cases

- Reopen: cancel -> renter sends hours again -> `pending` row keeps contact; second confirm -> `active`, same
  `released_at`, `reopen_count` 1, still one row (tests).
- Confirm that fails in the transaction (viewing refused) leaves status pending and NULL stamp (test, monkeypatch of
  `write_core.schedule_viewing`).
- Old rows (NULL stamp, `confirmed_contact` set) listed with null; pending rows without contact not listed (tests).
- Two brokers confirm at different times: newest first (test). Request closed/expired: list still readable (Q3).
- Telegram-channel contact (`contact_channel='telegram'`): `contact` is the username text, `channel` 'telegram'.
- Privacy: only the picked brokers' names; scan for broker phones and ids (test).
- Language: ru/zh/ko/en texts exist for every key with placeholders intact (parametrised test).

## 7. Manual check (one real phone, after the tests pass)

1. Renter ticks homes of two brokers, opens the send screen: the sentence above the button names both and shows the
   typed number; send. 2. Broker A fixes an hour; renter opens `/my` -> "Ai đã nhận liên hệ": one row (A), full number
   on top, "Nhận lúc" correct in Vietnam time. 3. Broker B not fixed: B absent. 4. Renter cancels A's visit: row stays,
   "Lịch đã huỷ · vẫn giữ liên hệ". 5. Renter sends hours again, A fixes again: still one row, "mở lại lần 1".
6. Airplane mode: error state with retry. 7. Light/dark theme, 390 px, BackButton returns.

## 8. Questions for the owner (not decided here; defaults are what the tests assume)

- Q1. One list per request or one for the whole renter account? [Per request, route `/contacts/<request>`;
  a renter has one active request at a time.]
- Q2. A reopened row waiting for a new hour (contact kept, not booked): label? [Third state `pending`, label
  "Chờ chốt giờ mới · vẫn giữ liên hệ"; the mock has only active/cancelled.]
- Q3. Should the list stay readable after the request closes or expires? [Yes, read-only log.]
- Q4. Door (a): show the `/my` button only after hours were sent, or always? [After hours were sent; the empty state is
  still reachable from the schedule link.]
- Q5. Cancelled row hour: show the old hour as the mock does? [Yes, read from the viewing.]
- Q6. The sentence when only one broker is picked: same sentence with one name. [Yes.]

## 9. Acceptance tests (run only this folder, on main 9d5dda8, 03/11/2026)

`python -m pytest -q -p no:cacheprovider tests/acceptance/contactlog` with `BOT_DB_PATH` on a temp file.
Result: see the table of counts in the coordinator report (numbers measured, not estimated). Files:
`contactlog_harness.py` (CB3 world + data contract), `test_contactlog_data.py` (C1-C3), `test_contactlog_notice_entry.py`
(C4, C5, texts), `test_contactlog_ui.py` (C4 UI, C5-C8, static rules; Playwright, timeout from `tests/ui_timeout.py`).
Green-on-main guards: the schedule mask, the bot has no send-hours step, no hex in `schedule.css`/`pages-schedule.js`.

## 10. Owner answers (Khanh, 2026-11-03)
- Mock approved: the renter's own number is shown in full; the notice sits right above the "Gửi lịch rảnh" bottom button; two entry points (a row in /my and a small link on the schedule screen after sending); one row per broker, reopen shown as "mở lại lần N"; no abuse button this round.
- Q1: one list per request (route /contacts/<request>).
- Q2: a reopened booking waiting for a new confirmed time gets its own label "Chờ chốt giờ mới · vẫn giữ liên hệ".
- Q3/Q4: the list stays readable (read-only) after the request closes or expires; the /my row appears only after the renter has sent free times at least once.
- Q5/Q6: coordinator applied the section 8 defaults (cancelled row keeps the old viewing time; one broker gives a one-name notice).
