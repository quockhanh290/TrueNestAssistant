# REDESIGN R2a spec (Claude Opus, 05/11/2026, base main c117020 with R1 merged)

Scope: items 1, 1b and 4 of `.coord/redesign/r2-outline.md`. Items 2 (landlord_phone), 3 (phone_is_own), 5 and 6b are NOT in this round: do not add those fields or tests.

Acceptance: `tests/acceptance/redesign/test_redesign_r2a.py` (14 tests, revised after the G12 review and the owner decisions of 05/11) and its helper `tests/acceptance/redesign/render_v2.js`. Codex must not edit either (R21). Run:

    python -m pytest tests/acceptance/redesign/test_redesign_r2a.py -q --no-header -p no:cacheprovider

Measured on c117020: 12 red by AssertionError (missing function / missing key / missing badge), 2 green on purpose: `test_followups_unchanged_for_dashboard` (guard) and `test_class_texts_reads_nested_spans` (self-test of the .tn-mk reader). A scratch reference implementation (not committed) made all 14 green, so the fixtures are sound. The front tests run the real `ui2.js` + `pages-hub.js` / `pages-listings.js` in Node 20 (`node` on PATH) with the real API JSON; only data loading and the DOM are stubbed. No browser.

Also run before submitting (R26): `tests/acceptance/redesign/` (R1 tests included), every test that names `db/today.py`, `db/matching.py`, `db/send_rules.py`, `market.py`, `webapp/api.py` get_today / get_listing, `pages-hub.js`, `pages-listings.js`.

## 0. Layers (R24) and file rules
- Logic lives in domain functions: `db/matching.py`, `db/today.py`, `market.py`. `webapp/api.py` only calls them and shapes JSON. The front only reads fields.
- Do NOT touch `db/__init__.py` (another lane edits it). Import new functions by module path (`from db.today import open_clients_for`, `from db import matching`). If a re-export is unavoidable, list it as a manual merge snippet (R18) in the hand-back, do not apply it.
- Spy-able R24 (G12 S7): `webapp/api.py` reaches the two domain functions through the module object, e.g. `from db import matching` / `from db import today` and calls `today.open_clients_for(...)` and `matching.client_match_count(...)` at call time. No `from db.today import open_clients_for` / `from db.matching import client_match_count` in api.py. A test plants marker values with monkeypatch on those module attributes and expects them in the /api/today JSON (open_clients ids/names/needs_callback and match_count of followups and open_clients).
- Keep every line of main you do not need to change (R25). No new hex colours, no `fetch`/`window.Telegram` in UI files (R1 guards stay green).

## 1. match_count (outline item 1)
Domain, `db/matching.py`:
- `client_match_count(broker_id, client) -> int`: the number the matches screen prints as "N căn hợp". It MUST equal `db.send_rules.send_listing_options(broker_id, client_id)["matched_count"]`, which is `len(client_matches(broker_id, client, include_stale=True, limit=None)["items"])`.
- Correction to the outline: the outline said include_stale=False. The real header counts stale listings (send_rules.py:166, include_stale=True). The owner rule is "hub badge == header", so stale listings count. Tests lock this (3 fresh + 1 stale = 4; no photo, other district, draft, over budget never count).
- Make `send_listing_options` and `client_match_count` share one helper so the count cannot drift (no second count formula).
- For latency `client_match_count` may take an optional keyword `listings=` (rows already loaded once by the caller), so get_today loads the broker's listings once and still calls `matching.client_match_count` per client (the spy test patches that name; extra keywords are accepted by the spy).
- No plan gate here (owner 05/11, Q6): a Free broker who has used the 10 monthly sends still gets the real count, in the domain function and in /api/today (followups and open_clients). Tested.

Web, `webapp/api.py` `get_today`: add `"match_count": int` to every `followups` item and every `open_clients` item (0 is sent as 0, never omitted or null).

## 2. open_clients (outline item 1b)
### 2.1 Domain, `db/today.py`
`open_clients_for(broker_id, *, now=None, limit=None) -> list[dict]`
- Every client of `broker_id` whose status is not in `CLOSED_CLIENT_STATUSES` ("rented", "cancelled", "closed"), each once. Never another broker's client.
- Each dict is the client row (same shape as `followup_clients_for` rows) plus `"needs_callback": bool`.
- Order: first the call-back block, then the rest.
  - Call-back block = exactly `followup_clients_for(broker_id, limit=None, now=now)`, same ids, same order (urgent, then no-show newest first, then silent more than 3 days oldest contact first). `needs_callback` is True for these and only these.
  - Rest (`needs_callback` False): default order oldest `COALESCE(last_contact_at, created_at)` first, ties by id. Not locked by tests; see Q2.
- Share the follow-up rule through one key/predicate used by both functions (no copied SQL with a second threshold). `followup_clients_for` output must not change.
- `limit` cuts the ordered list; the total is `len(open_clients_for(broker_id))` or a COUNT with the same WHERE.

### 2.2 Web, `get_today` adds
    "open_clients": [{"id", "name", "summary", "days_since_update", "needs_callback", "match_count"}],
    "open_clients_total": int
- `summary` and `days_since_update` use the same rules as the existing followups items (no-show text, `api2._client_summary(...)["req_summary"]`, whole days since last contact or creation). The test compares them per client.
- `open_clients` = first 10 of `open_clients_for` (constant `OPEN_CLIENTS_API_LIMIT = 10`, same cost bound as followups). `open_clients_total` = real number of open clients, not capped.
- `"followups"` stays exactly as R1 (ids, order, limit 10, keys); only `match_count` is added. Dashboard ("Theo dõi" tile) keeps reading followups.

### 2.3 Front, `webapp/static/v2/pages-hub.js` (mock `UI/mock-redesign-2026-11-05/home.html`)
- The "Khách cần căn" group reads `open_clients` (not `followups`); shown when `open_clients` is non-empty; at most 3 rows, in server order.
- Section header shows the total in the TITLE span of `.tn-sec` (the first `<span>` that UI.sec writes): `UI.sec('Khách cần căn · ' + open_clients_total, link to /clients)`. The number is open_clients_total, never the row count: the test sends 5 rows with total 9 and expects 9 (not 3 or 5) in the title. Link text stays "Xem tất cả" (Q4 default, not locked).
- Row: unchanged R1 row (`a.tn-cr` to `/clients/<id>/matches`), plus in `.tn-ln2` right: `span.tn-bd` "<match_count> căn hợp" only when `match_count > 0`. At 0 print nothing (no span, no text).
- Days text gets `tn-late` when `needs_callback` is true. Remove the R1 display threshold `days >= 4`.

### 2.4 Bot
Out of scope R2a (owner 05/11, Q5): the bot's today/morning brief keeps its own list; open_clients and match_count reach the bot in a later round.

## 3. market in the listing detail (outline item 4)
Domain, `market.py`: `listing_market_summary(listing) -> dict | None`
- Calls `get_market_insight(listing["parsed"], exclude_id=listing["id"])` (same call as the share page, webapp/share.py:295) and `insight_badge_text(insight)`. No second formula.
- Returns `{"vs_median_pct": insight["vs_median_pct"], "count": insight["count"], "label_vi": insight_badge_text(insight), "source": "truenest", "source_label_vi": "so với căn trên TrueNest"}`, or `None` when `insufficient_data`. Owner 05/11 (Q3): show the line and name its source; `source` is the machine value, `source_label_vi` the small text the front prints (wording free, it must name TrueNest; tests check the idea, not the sentence).

Web: `api.listing_detail` adds `"market"` (key always present; `null` when the summary is None). Every caller of `listing_detail` then carries it, so a re-render after an edit keeps the line: GET /api/listing/<id> (get_listing), PUT /api/listing/<id> (update_listing, api.py:688), DELETE /api/listing/<id>/photo/<entry> (delete_listing_photo, :705), POST /api/listings (create_listing, :806). Note: PUT .../status (set_status) and POST .../refresh (refresh_listing) do not return listing_detail today; nothing to add there. Tests cover get_listing (in process + HTTP), update_listing and delete_listing_photo; create_listing is not tested (needs the full submission workflow) but must carry the key too.

Front, `pages-listings.js` `renderDetail`: inside `div.tn-dh`, after `p.tn-da`, one `span.tn-mk` block (chart icon + `label_vi`, first letter upper-cased is fine, + a small `source_label_vi` text inside the same block, nested spans allowed) only when `d.market` is non-null. The test flattens the whole block and checks round(abs(vs_median_pct)) followed by % and the word TrueNest. Colour by sign with existing tokens only: lower than median `var(--c-good)`, higher `var(--st-attn-fg)`, |pct| < 0.5 muted. Add the `.tn-mk` rule to `app2.css`. Null -> nothing drawn.

## 4. Latency gate (threshold set before measuring)
Measure on a COPY of `broker_bot.db` made with the sqlite3 backup API into a temp folder; point `config.DB_PATH` at the copy. Never open the live DB for anything but the backup read. Pick the broker with the most open clients in the copy.
- `/api/today` (call `api.get_today(broker)` in process, 5 warm-up + 30 timed calls), c117020 vs your branch: p50 increase <= 150 ms and p95 after <= 1000 ms.
- `/api/listing/<id>` (`api.get_listing`) for 10 listings of that broker: p50 increase <= 50 ms.
- Put the table (before p50/p95, after p50/p95, broker open-client count, listing count) in the commit message. Over the threshold: use `client_match_counts` (one listings load) before anything else; do not cap or cache the count differently from the header.

## 5. Out of scope
landlord_phone, phone_is_own, per-chip counts, `_send_listing_item` extra fields, "Đã gửi N lần", bot = web parity for listing clients (6b). Do not add keys for them.

## Decisions (owner 05/11) and remaining defaults
- Q1 decided: call-back clients first (rule 1b). The mock order is only an illustration. Tests unchanged.
- Q2 default, NOT locked by tests: non-call-back clients longest silence first (oldest contact), ties by id.
- Q3 decided: show the market line and name its source: `market.source = "truenest"` + `source_label_vi` printed inside .tn-mk (section 3). Tested by idea (source field present, the block mentions TrueNest).
- Q4 default, NOT locked by tests: title "Khách cần căn · N" (N = open_clients_total), link "Xem tất cả".
- Q5 decided: bot later; out of scope R2a (section 2.4).
- Q6 decided: a Free broker with the 10 sends used still sees the real count (section 1). Tested.
