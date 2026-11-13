# Bàn giao luồng khách thuê — 3/11/2026 08:30 Calgary (22:30 VN)

Thay .coord/HANDOFF-clientflow-2026-11-02.md. Phiên điều phối e06e5305 dừng sau tệp này.

## Đã xong (main = Prod = 09d2d9d, deploy 08:24 Calgary)
- LEADPRIO cad8614 (phiên c3) — chờ Khanh thử máy.
- Bảng khoảng trống v3 (.coord/clientbot/framework-v3-gap.md) dòng 2.1 đã sửa: điểm chất lượng có, chỉ hiển thị + xếp ưu tiên S3.
- MKT30 416ba67: get_request trả trường market (2 dòng Facebook/Nhà Tốt mỗi ô). Chưa màn nào hiện số; data/market_cells.db CHƯA dựng ở Prod (API trả no_data). Dựng: python scripts/build_market_cells.py --rid \\wsl.localhost\Ubuntu-24.04\home\hatch\workspace\rental-leads\rental.db --nhatot D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db --out <tệp> (chạy trong PowerShell, Git Bash làm hỏng đường UNC). Đo thật: NT NHS 1PN 396; FB HC studio 926 (82 loại studio + ~840 có chữ studio, số PN trống; trung vị 7,0tr gần studio 8,4tr, xa 1PN 11,0tr → đúng). Mốc RID 25/10, Nhà Tốt 12/10.
- CONTACTLOG 09d2d9d: 69/69 test; tôi thêm route /api/renter/contacts/{request} vào danh sách trong tests/test_backend_hardening.py (route kiểm chủ trong SQL).

## Việc kế (theo thứ tự)
1. Khanh thử máy LEADPRIO + CONTACTLOG. Sau đó một lượt sửa nhỏ CONTACTLOG: icon ⓘ ở câu báo, ngày 03/11 thay 03-11, nhãn SĐT góc phải như mẫu ui/mock-contactlog-2026-11-03 (Khanh chọn sửa sau khi thử). Kiểm thêm: cuộn cuối màn lịch, câu báo ghim đáy có che nội dung không.
2. Test bù LEADPRIO (đột biến 27/24 bắt): quyết định cửa sổ lưu một lần (L5), chủ yêu cầu khi đã đầy (L7, code có kiểm ở db/lead_priority.py:265), dòng DB cũ max_brokers 3/10 (L6). Sonnet/Opus viết, không Codex.
3. Hiện số MKT30 cho khách (màn/bot) — cần mẫu + quyết định; dựng market_cells.db định kỳ ở Prod.
4. S9, S8, S3b; RID ngừng thu từ 25/10 (Khanh: để sau).

## Ghi chú
- Hạn mức Claude ĐỐT PHÍ (~chạm 04/11 10:15 Calgary, đặt lại 05/11 21:00): không agent Claude, không cổng Opus tới khi đặt lại.
- start-all.ps1 bị bộ chặn tự động từ chối lần đầu; lần hai chạy được sau khi Khanh nói "Bạn deploy đi".
- Cây làm việc: TrueNestMKT, TrueNestCT, TrueNestLP đã xong, có thể gỡ (git worktree remove).
- Phiên môi giới (b5) commit song song (MSGSHAPE 3d725b9): luôn git log -3 trước khi ff.
