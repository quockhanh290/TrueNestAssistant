# REDESIGN R1 fix 3 - bao cao (Sonnet lam thay Codex)
Nhanh redesign-r1fix3 tren 77b9089. Khong commit. db/__init__.py khong dung.

Trang thai tep: diff Codex de lai la CRLF (758/819 dong) vi autocrlf; da chuyen ve LF = main. Diff thuc: app2.css +1 dong, pages-more.js 2 dong sua (git diff --numstat: 1/0 va 2/2).

1. Anh thu nho Quan ly can: KHONG phai loi san pham, khong sua gi (Codex ket luan, toi xac nhan qua log). Duong di: server.py:273-282 /api/listings truyen bot token vao get_listings; api.py:110-151 listing_summary doi anh chi co o Telegram thanh URL ky + thumbnail; ui2.js:702-707 listingRow lay photos[].thumbnail roi web_url. Harness redesign chi kiem "co anh hoac o rong", khong cap anh tai duoc -> placeholder xam la do harness.
2. Tieu de "Can hop voi khach": pages-more.js:242 doi 'N căn hợp · hợp nhất trước' thanh 'N căn hợp'; nut "Chọn 3 căn hợp nhất" giu nguyen (UI.sec: chu dau da ellipsis, nut flex:none - app2.css:743).
3. Nut Huy (che do chon): pages-listings.js:259 da co class tn-btn--text nhung CSS khong co luat -> hien dac. Them app2.css:277 `.tn-btn--text { background: transparent; color: var(--c-accent-text); }` (token co trong tokens.css).
4. Bo chu "Hồ sơ" o the khach dau man Can hop: pages-more.js:236 (xoa span), giu chevron + the <a> den ho so.

Test (mot pytest mot lan, BOT_DB_PATH tam):
- tests/acceptance/redesign: 46 tests; lan 1 45 passed + 1 failed (test_redesign_r1.py::test_list_loading_skeleton_uses_row_shape, dem 0 .tn-cr--sk - dua toc do luc may dang tai); chay lai rieng: 1 passed. Codex truoc do: 46 passed. Coi la flaky, khong lien quan thay doi.
- R26 (50 tep test tham chieu pages-more.js/app2.css, danh sach C:/tmp/r26files.txt): 1146 passed, 17 xfailed, 0 failed, 0 error (1965 s). Codex chay truoc do bao 48 failed + 66 errors, phan lon la Node EPERM moi truong; luot nay khong tai hien, nen khong can so voi 77b9089.
- Khong can so sanh co so (khong co loi nao).
Test cu chan thay doi: khong co.
Ghi chu: cac bang chung chi tinh den test; chua chup 390px (cam script trinh duyet).
