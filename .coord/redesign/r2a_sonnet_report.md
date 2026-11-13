R2a Sonnet - bao cao (tam, R26 va do tre chua xong)

Tep da sua: db/matching.py (client_matches them listings=, header_matches, client_match_count), db/send_rules.py (dung header_matches), db/today.py (open_clients_for, _FOLLOWUP_WHERE dung chung, _client_row), market.py (listing_market_summary), webapp/api.py (get_today: match_count, open_clients, open_clients_total, OPEN_CLIENTS_API_LIMIT; listing_detail: market), webapp/static/v2/pages-hub.js, pages-listings.js (marketLine), app2.css (.tn-mk, .tn-bd). Khong dung db/__init__.py.

Muc 1, 2, 3: xong. tests/acceptance/redesign/test_redesign_r2a.py: 14 passed.
tests/acceptance/redesign (R1+R2a), chay truoc khi sua dong hub cuoi: 43 passed, 3 failed; sau do sua 2 loi hub cua R2a. Hai loi con lai cua R2a da xanh (14/14). Chua chay lai ca thu muc sau sua cuoi.

XUNG DOT R21 (khong sua test): tests/acceptance/redesign/test_redesign_r1.py::test_hub_without_followups_has_no_client_group_no_greeting_and_nav_values do (R1) khach moi lien he van la "open client" nen nhom "Khach can can" nay hien (spec R2a 2.3: hien khi open_clients khong rong). Test R1 dong 288 mong nhom an. Can dieu phoi quyet: sua test R1 hoac doi spec.

R26: chay 249 tep nhac toi cac tep da sua; 11 tep loi thu thap FileNotFoundError (bf2, fwdfix x3, intake2 x3+matrix x2, intake3_gaps, trialfix_r6; co the co san tren main, chua doi chieu). Chay 238 tep con lai: chua co ket qua (qua lau, >30 phut) - Codex/dieu phoi can chay lai.
Do tre (spec 4): chua do. Script o scratchpad lat.py (args: cay, duong dan broker_bot.db); can so sanh c117020 (git stash) va nhanh nay.
