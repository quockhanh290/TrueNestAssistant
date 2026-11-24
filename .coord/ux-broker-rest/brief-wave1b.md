UX-BROKER-REST dot 1, luot va 1b - de bai cho Codex (24/11/2026)

Thu muc: D:\TrueNest\TrueNestAssistant\.claude\worktrees\ux-broker-rest-0daded. Doc D:\TrueNest\codex_rules.md.
Code dot 1 cua luot truoc dang nam trong cay (chua commit) - sua tiep tren do, khong lam lai.
Doc lai .coord/ux-broker-rest/spec.md muc 8 (doan client:xpostok) va muc 22 (dau muc + 22b): da doi 24/11 theo BTNLOCK luot 2.

Chi duoc sua: broker_clients/feat_match.py, bot.py (neu can). Khong sua tep nao khac, khong sua test (R21), khong commit.
KHONG lam muc 8b phia web (entry_state, send_rules, webapp) - do la dot 2; test_xb2_r1 web_entrance va test_xb2_r2a detail_flag
va test_ubr_wave2 / test_ubr_v3_8b duoc phep con do.

Viec:
1. client:xpostok thanh cong: tin giu chu xpost_message, ban phim chi con MOT nut "✓ Đã gửi HH:MM" (gio Viet Nam luc dang,
   theo dong ho ma code dang dung cho gio VN; callback noop:done). Bo nut "Yeu cau da dang" va "Quay lai" o tin nay.
   Tu choi thi giu nhu cu (khong co dau ✓).
2. mreq:closeyes thanh cong: ban phim chi con MOT nut "✓ Đã đóng" (noop:done). Bo nut "Quay lai".
3. _responses_text_kb: khong vang KeyError khi request khong co client_id (dung r.get va xu ly khach khong co, vd chu "khách").
   Do tu tests/test_html_escape.py::test_match_html_requirement_summary_escapes.
4. match_relay_prompt (mresp:msg): gui cau hoi bang ctx.bot.send_message(chat_id=nguoi bam, ...) thay vi q.message.reply_text,
   de chay duoc ca khi callback khong co message (cau Zalo/WA dung callback gia). Do tu
   tests/test_xbroker_close.py::test_relay_stops_after_close_and_both_told.

Tu kiem truoc khi nop:
1. python -m pytest tests/acceptance/ux_broker_rest/test_ubr_wave1.py tests/test_html_escape.py tests/test_xbroker_close.py tests/test_xbroker_connect.py tests/acceptance/x6close tests/acceptance/xbroker2/test_xb2_r1.py tests/acceptance/matchfix_b2/test_mf2_reasons.py tests/acceptance/btnlock tests/acceptance/planrules/test_planrules.py tests/acceptance/groupe/test_ge_s7_no_match_next_steps.py tests/test_client_flow_fixes.py tests/test_xbroker_one_source.py tests/test_xbroker_parity.py -q -n 4
   Chi duoc con do: test_xb2_r1.py::test_the_web_entrance_shows_only_when_the_client_has_no_matching_stock (dot 2).
2. Tang nhanh (PowerShell): python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ }) -n 4
   Muc nen 1182 passed, 5 skipped.
Khong chay pregate/R26 dai (da chay o luot truoc; gac cong tu do).

Bao cao tieng Viet <= 20 dong: tep da sua, so test buoc 1 va 2, cho lech spec.
