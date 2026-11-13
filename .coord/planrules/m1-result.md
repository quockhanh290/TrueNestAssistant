# M1 result: are the template and detailed-stats features really gated on the server? (measured 30/10/2026, main f350a6f)

Method: real server Handler on 127.0.0.1 port 0 (demo auth, DEV_MODE patched), temporary SQLite file, three brokers made with the harness of tests/acceptance/groupb: 8801 Free, 8802 Pro, 8803 Max. Bot side: the real handlers feat_templates.cmd_templates and feat_match.cmd_matchstats called with fake Telegram objects. No real DB, no port 8765, no Telegram. The probe script was deleted after the run (it was only a measuring tool).

## Measured HTTP codes (same request, three tiers)

| Route | Free | Pro | Max |
|---|---|---|---|
| GET /api/templates | 200 | 200 | 200 |
| POST /api/templates (valid name + content) | 201 | 201 | 201 |
| GET /api/today | 200 | 200 | 200 |
| GET /api/premium/status | 200 | 200 | 200 |
| GET /api/viewings | 403 tier_required | 200 | 200 |
| GET /api/deals | 403 tier_required | 200 | 200 |
| GET /api/xbroker | 200 | 200 | 200 |
| GET /api/trial/xbroker_match | 200 | 200 | 200 |
| GET /api/send/clients | 402 tier_required | 200 | 200 |

Bot: /templates shows the template list to Free and Max alike (text "Mẫu tin nhắn", no lock). /matchstats shows "Thống kê match" to Free and Max alike.

## Conclusions

1. Message templates (feature key templates, Pro in db/gate.py:33): NOT gated anywhere on the server or in the bot. A Free account creates a template with HTTP 201 and opens the list in the bot. The Pro plan card still advertises "mẫu tin nhắn" (db/brokers.py:478). Verified by call: yes.
2. Detailed stats (feature key analytics, Max in db/gate.py:39): NOT gated, and also there is nothing to gate. Grep finds no route and no handler that calls feature_refusal or requires_tier with analytics. The only stats-like surfaces are GET /api/today (open to all tiers), the dashboard week chart (it calls GET /api/viewings, so Free loses it because of the viewings gate, not because of analytics) and the bot command /matchstats (feat_match.py:1456, open to all). So "Thống kê chi tiết" on the Max card (db/brokers.py:479) promises a feature that does not exist as a gated thing.
3. Consequence for PLANRULES: templates need a NEW gate (create/update/delete custom templates = Premium, reading and the three built-in templates = Free, per the proposal table). Analytics needs a DECISION first (see OPEN QUESTIONS in the spec): there is no existing surface to split into "basic" and "detailed".

Not measured: PUT/DELETE of a template (same module webapp/api_templates.py, no tier call in the file by Grep); bot buttons tpl:new / tpl:use (feat_templates.py has no tier call by Grep). Labelled: verified by call for create and list, verified by Grep only for update and delete.
