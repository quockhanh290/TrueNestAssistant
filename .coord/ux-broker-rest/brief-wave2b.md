UX-BROKER-REST dot 2b - de bai (24/11/2026): muc 12 + muc 22a

Thu muc: D:\TrueNest\TrueNestAssistant\.claude\worktrees\ux-broker-rest-0daded (nhanh claude/ux-broker-rest-0daded, dinh b1462a37 = dot 1 + 2a + main 53f27fb7 da co UXFLOW B1).
Doc truoc: .coord/ux-broker-rest/spec.md muc 12, muc 22 (dau muc + 22a), muc "Ten can trong cau chu". Doc theo doan, khong doc nguyen tep lon.

Chi duoc sua cac tep:
- broker_clients/feat_viewings.py (luong vw:lc tu can, _save_scheduling, vw_confirm, vw:del:<vid> hoi lai, vw:del:ok:<vid>)
- reminders/feat_remind_viewings.py (chi vw:cancelrem:y: khoa bang mot nut "✓ Đã hủy" noop:done sau khi huy)
- bot.py chi khi route vw:del:ok: khong toi duoc ham moi (kiem truoc, nhieu kha nang route vw:del: da chuyen nguyen vao feat_viewings)
Khong sua tep nao khac, khong sua test, khong commit, khong push, khong stash. Khong chay code app ngoai pytest (setUp co the xoa DB that).
Cau chu khop tung chu voi spec. Thay spec sai hoac mau thuan voi test thi DUNG va noi ro, khong lach.

Muc tieu (phai xanh): tests/acceptance/ux_broker_rest/test_ubr_wave2.py ca 9 ca (i12 x2, i22a x3 hien dang do; 4 ca con lai dang xanh, giu xanh).

Tu kiem truoc khi nop:
1. python -m pytest tests/acceptance/ux_broker_rest tests/acceptance/uxflow tests/acceptance/btnlock -q -n 4 -p no:cacheprovider  -> 0 do.
2. python -m pytest tests -k "viewing or vw_ or lich or remind" --ignore=tests/acceptance -q -n 4 -p no:cacheprovider
   Ca do: chay lai ca do tren git show HEAD (git worktree add tam o thu muc scratchpad, KHONG stash) de biet do san hay do moi.
   Ca do moi vi test cu ghim cau chu/hanh vi cu (vd huy lich mot cham, tin "Đã đặt lịch xem 1 căn ✓ — ..."): KHONG sua test,
   liet ke ten test + dong assert de gac cong sua. Ca do moi vi code sai: sua code.
3. Tang nhanh (PowerShell): python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ }) -n 4
   Muc nen tren nhanh nay: 1183 passed, 5 skipped.

Toi da 100 luot. Bao cao tieng Viet <= 30 dong: tep da sua, so test buoc 1-3, danh sach test cu do vi hanh vi moi (ten + ly do), cho lech spec.
