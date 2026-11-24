UX-BROKER-REST dot 2a - de bai cho Codex (24/11/2026): muc 8b + muc 14

Thu muc: D:\TrueNest\TrueNestAssistant\.claude\worktrees\ux-broker-rest-0daded (nhanh da gop main 4b7dc699).
Doc truoc: D:\TrueNest\codex_rules.md, roi .coord/ux-broker-rest/spec.md: muc 8 (phan 8b va "8b phia mini app" + "Giao dien v3")
va muc 14. KHONG lam muc 12, 22a (feat_viewings.py dang cho phien khac).

Chi duoc sua cac tep:
- broker_clients/feat_clients.py (chi _match_hits_content: nut client:xpost o man co tin khop)
- broker_clients/feat_deals.py (chi tin sau khi luu deal, muc 14)
- db/xbroker.py (chi entry_state)
- db/send_rules.py (chi cho goi entry_state)
- webapp/static/v3/pages-matches.js, webapp/static/v3/pages-clients.js (chi phan loi vao lien moi gioi)
Khong sua tep nao khac, khong sua test (R21), khong commit, khong push. Khong chay app ngoai pytest.
Cau chu khop tung chu voi spec. Thay spec sai hoac mau thuan voi test thi DUNG va noi ro.

Muc tieu (phai xanh):
- tests/acceptance/ux_broker_rest/test_ubr_wave2.py: test_i8b_match_hits_screen_offers_the_cross_broker_post,
  test_i8b_web_entry_matches_the_bot_when_a_listing_fits, test_i14_saving_a_deal_is_one_message_plus_the_fee
  (cac test i12 va i22a con do la dung, dot sau).
- tests/acceptance/ux_broker_rest/test_ubr_v3_8b.py: ca 4 (Chromium that qua pytest).
- tests/acceptance/xbroker2/test_xb2_r1.py va test_xb2_r2a.py: xanh het.

Cong giao dien (tu kiem): khong ma mau hex trong 2 tep js; khong goi fetch, window.Telegram, location trong 2 tep do;
khong them nut day moi.

Tu kiem truoc khi nop:
1. python -m pytest tests/acceptance/ux_broker_rest tests/acceptance/xbroker2 tests/acceptance/uxflow/test_uxflow_a.py tests/test_xbroker_parity.py tests/test_xbroker_one_source.py tests/test_v3_qa1.py -q -n 4
   Duoc phep con do: test_ubr_wave2 i12 (2 ca) va i22a (3 ca).
2. Tang nhanh (PowerShell): python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ }) -n 4
   Muc nen 1182 passed, 5 skipped (co the hon vai ca do main moi).
3. Vi sua db/send_rules.py (tep chung): them python -m pytest tests --ignore=tests/acceptance -n 4 ; ghi so passed/failed,
   neu do thi chay lai cung lenh tren nhanh truoc khi sua (git stash khong duoc dung; dung git worktree tam hoac
   so voi danh sach do da biet) va chi ra ca nao do moi do minh.
Khong chay pregate/R26 dai.

Bao cao tieng Viet <= 25 dong: tep da sua, so test buoc 1-3, cho lech spec.
