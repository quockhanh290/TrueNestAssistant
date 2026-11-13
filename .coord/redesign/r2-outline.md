# REDESIGN R2 outline (no tests yet; round 0 of R2 is written after R1 merges). Claude Opus, 05/11/2026, base main dcbcf3a.

R2 adds the API fields that R1 hides. Each item: domain function first (R24), web handler only calls it, bot uses the same function where the bot shows the same thing (bot = web parity).

## 1. Match count per client in followups ("6 căn hợp" badge on the hub)
- Domain: new db/matching.py function client_match_count(broker_id, client) = len of client_matches(broker_id, client, include_stale=False, limit=None)["items"] restricted to sendable listings (same set as db/send_rules.send_listing_options matched_count, so the hub badge equals the "N căn hợp" header of the matches screen). Prefer reusing send_listing_options(...)["matched_count"] logic through a small shared helper instead of a second count.
- Web: webapp/api.py get_today: add "match_count" to each followups item. Cost: one client_matches per followup (max 10, followup_clients_for limit). Measure /api/today latency before and after on a copy of broker_bot.db (never the live DB); set the threshold first (for example +150 ms at p50).
- Front: pages-hub.js shows span.tn-bd "<n> căn hợp" when match_count > 0, span.tn-bd.tn-bd--q when 0? (owner: show nothing at 0).
- Test: hub badge == matches header count for the same client; 0 matches shows no badge.

## 1b. Hub list of every open client, call-backs first (owner 05/11, Q2)
- R1 keeps followups (urgent or silent more than 3 days, max 10). R2 replaces the source of the "Khách cần căn" group with every open client of the broker.
- Domain: new db/today.py function open_clients_for(broker_id, *, now=None, limit=None): every client whose status is not in CLOSED_CLIENT_STATUSES; order = clients to call back first (the followup_clients_for rule: urgent, then no-show, then silent more than 3 days, oldest contact first), then the other open clients by last contact. Reuse the followup ordering through one shared key function, not a copy of the SQL.
- Web: api.get_today adds "open_clients": [{id, name, summary, days_since_update, needs_callback: bool, match_count}] (match_count from item 1) and "open_clients_total" (real count, so the header may print "Khách cần căn · N"). Keep "followups" unchanged for the Dashboard and other readers.
- Front: pages-hub.js reads open_clients; days text gets tn-late when needs_callback is true (server flag, replaces the R1 display threshold of 4 days).
- Bot: the bot's today/morning brief keeps its own list unless the owner asks; note it as a parity check.
- Test: a client contacted yesterday appears (mock Chị Lan, 2 ngày) after the call-back clients; closed clients never appear; total equals the count of open clients.

## 2. listing.landlord_phone (row "Chủ nhà" with the solid call button)
- Schema: schema.py master_schema: add landlord_phone to ALLOWED_PARSED_FIELDS (db/listings.py:398 and :524 refuse unknown fields since BF2) and to the phone normaliser used for primary_phone.
- Edit contract: db/listing_rules.py EDITABLE_LISTING_FIELDS (line 415) add landlord_phone; field label in the label map near line 516 ("Số chủ nhà"); quality rows unchanged (not required).
- Intake (owner decision 05/11): the phone read from a forwarded post is the poster's number (a broker), never the landlord's. It goes to primary_phone, shown as "Số trong tin". landlord_phone ("Chủ nhà") is never filled by intake, the parser or the AI reader: it stays empty until the broker types it in the edit form. feat_intake.py 1498-1510 (auto-fill of the broker's own phone into primary_phone when the text has none) is unchanged and also never touches landlord_phone. Test: forward a post with a phone -> primary_phone = that phone, landlord_phone empty; edit form sets landlord_phone -> detail shows the "Chủ nhà" row.
- Empty "Chủ nhà": the detail shows the row with "Chưa có" and a data-edit-field=landlord_phone link (no call button), so the broker can fill it in one tap.
- Web: api.listing_detail adds "landlord_phone"; webapp/static/v2/pages-forms.js listing edit form adds a phone input (forms.js shared component: opt-in only, R25); pages-listings.js detail draws the "Chủ nhà" row with the solid .tn-call first, "Số trong tin" row with the quiet call second.
- Bot: feat_listings edit menu gets the same field (parity). Never show landlord_phone on /s/ or in client messages (R13); add a test that the share page and send preview never contain it.

## 3. Flag "the number in the post is my own number"
- Domain: db/listing_rules.py new pure function phone_is_own(broker_id, parsed) comparing normalised primary_phone with db.get_broker_phone(broker_id). Alternative: store phone_autofilled at intake (feat_intake.py 1504-1510 already knows it) as parsed "primary_phone_source": "broker" | "post"; needs ALLOWED_PARSED_FIELDS too. Prefer the pure comparison (no migration, also right for old rows).
- Web: api.listing_detail adds "phone_is_own": bool. Front: label "Số của bạn" style text decided with the owner (pronoun rule: no fixed anh/chị/bạn, use utils pronoun from the server).

## 4. Market price in the detail API (".tn-mk" line)
- Domain: market.py get_market_insight(parsed, exclude_id=None) (line 28) and insight_badge_text(insight) (line 107) already exist and serve the share page. Reuse them; do not add a second formula.
- Web: api.listing_detail adds "market": {"vs_median_pct", "count", "label_vi"} or null when insufficient_data. Wording on broker side: "Thấp hơn 12% so với trung bình khu vực" from insight_badge_text, sign colour by the front (c-good when lower).
- Cost: one market query per detail open; measure.
- Owner decisions MKT30 (2/11): Nhà Tốt and RID are separate rows with their own windows; check which source market.py uses before showing it to brokers.

## 5. Other fields R1 hid (from the R1 spec)
- Per-chip counts on Quản lý căn: domain db.listing_status_counts already exists (used by get_today); api.get_listings adds "status_counts" for the current search without the status filter.
- _send_listing_item (db/send_rules.py:124): add bathrooms, area_m2, status, availability label, street, ward and photo thumbnail entries like api.listing_summary so the matches rows show specs, status and photos. Check bot picker parity (feat_sendclient uses the same items).
- Detail "Đã gửi N lần · N lượt xem trang · N lịch hẹn": needs a domain count over sent records, share views and viewings for one listing; not in any API today.

## 6. db/ ownership warning
Trees TrueNestTRF and TrueNestCC are editing db/__init__.py now (re-exports). R2 must not touch db/__init__.py until both merge; put new functions in db/matching.py, db/listing_rules.py, db/send_rules.py and import them by module path. If a re-export is unavoidable, list it as a Manual merge snippet (R18) for the coordinator. Before giving R2 to Codex, check that no Codex run is active in the target tree (memory rule 3/11).

## 6b. Bot = web parity for matching clients of a listing (owner 05/11, Q3)
- R1 removes the front-end Free lock (pages-listings.js:635). R2 adds a parity test: for a Free broker and a Premium broker, the bot lclients screen (same gate.feature_refusal "auto_match" as api.get_listing_clients) and GET /api/listing/<id>/clients return the same client ids in the same order, and neither refuses Free (plan rules 30/10).

## 7. Order and gates
1 and 4 are read-only additions (low risk). 2 and 3 change the listing contract and the intake path: they need the owner answer on whose number a post carries, a bot = web parity test, and the R13 privacy test. Round 0 of R2: acceptance tests by Opus for 2-3 items at a time (rule 24/10), after R1 merges.
