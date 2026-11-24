UX-BROKER-REST dot 1 - de bai cho Codex (24/11/2026)

Thu muc lam viec: D:\TrueNest\TrueNestAssistant\.claude\worktrees\ux-broker-rest-0daded (nhanh claude/ux-broker-rest-0daded, dinh f5f2eb1c).
Doc truoc: D:\TrueNest\codex_rules.md, roi .coord/ux-broker-rest/spec.md (chi lam cac muc DOT 1: 4, 8a, 16, 17, 18, 19, 20, 21, 22b).

Muc tieu: lam xanh tests/acceptance/ux_broker_rest/test_ubr_wave1.py va 9 ca cu da chuyen sang client:xpostok
(tests/acceptance/xbroker2/test_xb2_r1.py, tests/acceptance/matchfix_b2/test_mf2_reasons.py). KHONG lam dot 2.

Chi duoc sua cac tep:
- broker_clients/feat_match.py
- reminders/feat_remind_viewings.py
- broker_clients/feat_sendclient.py (chi ham s2c_sent)
- core/utils.py (chi dong "Dung het chua" trong _confirm_summary)
- bot.py (chi: bo route client:broadcast; them route client:xpostok truoc nhanh bat-moi client:<id>; them mreq:closeyes; them noop:done)
Khong sua tep nao khac. Khong sua bat ky tep test nao (luat R21). Khong sua feat_bridge.py, db/bridge.py,
feat_viewings.py, feat_deals.py, feat_clients.py, feat_intake.py.

Luat:
- Khong chay code app ngoai pytest (setUp co the xoa DB that).
- Khong git commit. Khong push.
- Cau chu hien cho moi gioi phai khop tung chu voi spec.
- Neu thay spec sai hoac mau thuan voi test, DUNG va noi ro, khong lang le lam test xanh bang cach khac.

Truoc khi nop, tu chay:
1. python -m pytest tests/acceptance/ux_broker_rest/test_ubr_wave1.py tests/acceptance/xbroker2/test_xb2_r1.py tests/acceptance/matchfix_b2/test_mf2_reasons.py tests/acceptance/btnlock tests/acceptance/planrules/test_planrules.py tests/acceptance/groupe/test_ge_s7_no_match_next_steps.py tests/test_client_flow_fixes.py tests/test_xbroker_one_source.py -q -n 4
2. Tang nhanh (PowerShell): python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ }) -n 4
   Muc nen: 1182 passed, 5 skipped (con co the it hon vai ca do test_xbcommit da xoa). Khong duoc co do moi.
3. grep: khong con "match_broadcast_send" va "client:broadcast" trong bot.py va broker_clients/.

Bao cao (tieng Viet, toi da 30 dong): danh sach tep da sua, so test xanh/do o buoc 1 va 2, cho nao lech spec va vi sao.
