# Bàn giao điều phối — 06/12/2026 tối (Calgary)

## Trạng thái máy
- main = 6a2808a5 (Windows + staging đã chạy bản này, deploy OK 18:22).
- Cây gộp `C:\tmp\merge-0612b` = 341d801c: main + askviewings 8b7f02fb (bot trả lời câu hỏi lịch xem bằng danh sách /viewings) + bridgekeep 0655ec91 (deploy không khởi động lại cầu Zalo/WA khi tệp phụ thuộc không đổi) + 341d801c (sửa test_bridgefix3.js: cấp logMsgio vào sandbox; node 11/11 qua).
  - Tầng 2 trên 29c179a6: 4 đỏ = xoa_spelling, wavps README (cũ trên main), send_clients_cancelled (chạy riêng qua: lật), bridgefix3 (đã sửa ở 341d801c).
  - Test cầu liên quan chạy nền: tasks\b4wnr1jgb.output — CHƯA đọc kết quả.
  - Việc kế: đọc kết quả → `git push origin merge-0612b:main` → pull + `.\run-bots.ps1` ở D:\TrueNest\TrueNestAssistant → `.\deploy\vps\deploy-staging.ps1 <hash>` chạy nền.
  - Cổng VPS bridgekeep: deploy đầu khởi động lại cầu; deploy tiếp một commit chỉ docs → `systemctl show -p ActiveEnterTimestamp truenest-zalo@staging truenest-wa@staging` không đổi, log in «cau zalo: giu»; `--restart-bridges` thì đổi.
- `C:\tmp\merge-0612` (cũ) vẫn còn dù agent dọn báo xong — chưa kiểm vì sao.

## Phiên/agent đang chạy (đã nhắn: làm nốt, commit, ghi bàn giao, dừng)
- OPSLOG local_d2aab98d (nhánh claude/opslog-0612-0320df): lưu tin ops + dọn 90/30 ngày + lỗi /s/ chưa commit lúc nhắn; UI theo mẫu claude/opslog-mock-0612 9afbc71f (bộ lọc 1 nút). Bàn giao: review-06-12/handoff-opslog-06-12.md trong worktree đó.
- LANDING4 local_da7b291c: đang làm A trang khách thuê 9 chỗ (câu duyệt nguyên văn trong tin giao), B 6 lỗi mẫu trang MG cá nhân, C thẻ liên MG làm cả 3 hướng, D giãn dòng tiêu đề MG. Bàn giao: review-06-12/handoff-landing4-06-12.md.
- Agent đổi gói (worktree agent-a319dbba9c5a62c3f, nhánh claude/tiersplit-0612): Dashboard thống kê → Premium; liên MG giữ 3/3 (Khanh rút 10/10). Đụng db/gate.py, webapp/api.py → phải qua tầng 2 trước khi gộp.

## Cập nhật 07:10 Calgary
- LANDING4 chốt (e90c25e3, review-06-12/handoff-landing4-06-12.md): đã lên 6d714414 (trang khách thuê 7 câu + giãn dòng tiêu đề MG). Treo: A7, B, C, E.
- A7 bước 3 trang khách thuê: Khanh phản bác landing «chọn căn = chọn môi giới» (đúng). Khanh DUYỆT câu: «Với quy trình này, thông tin liên lạc của bạn chỉ được chia sẻ với môi giới của căn bạn đã chọn, sau khi họ xác nhận giờ xem với bạn.»
- OPSLOG + agent đổi gói: đã nhắn lần 2 chốt + ghi bàn giao riêng; lúc ghi chưa commit.
- Câu lệnh mở phiên mới: review-06-12/prompts-ban-giao-06-12.md.

## Chờ Khanh
- Liên MG gói Miễn phí: Khanh CHỐT đăng 3 lần trọn đời, nhận không giới hạn. Đã giao agent đổi gói (code) + LANDING4 việc E (bảng gói A; 3 câu liên MG/Dashboard do điều phối soạn, chờ Khanh duyệt ảnh; lên truenest.vn chỉ sau khi code đổi gói lên staging).
- Nợ phí → tạm ngừng khách TrueNest: ĐÃ duyệt + câu bot duyệt nguyên văn (memory project-tier-split-06-12). Chưa giao code.
- Kế hoạch mời MG: docs/pilot/ke-hoach-moi-moi-gioi-2026-12-06.md trên nhánh claude/pilot-invite-plan-834586 (CHƯA gộp main; bản chép review-06-12/ke-hoach-moi-moi-gioi-2026-12-06.md). Cổng G1–G18 mục 1; dọn DB xoá mã nhóm/link mời/pilotmode → chụp lại trước, nhập lại sau (mục 9).
- main = 583d4fe3 (lịch xem + giữ cầu + LANDINGKH) đã đẩy, bot Windows đã chạy lại 06:47; staging 583d4fe3 OK (cầu khởi động lại, đúng vì đổi tệp cầu). Cổng giữ cầu: deploy bec40008 (chỉ tài liệu) in «cau zalo/wa: giu (khong doi), chay tiep release 583d4fe3», release đó không bị xoá, health 200, 0 lỗi. Chưa thử `--restart-bridges` và chưa đọc ActiveEnterTimestamp bằng systemctl.
- Trước khi mời MG: settings row 3; pilot_reset_staging.sh --yes; trần AI 5/10 USD; /pilotmode on; kiểm cổng nhóm; Điều khoản ghi lưu nhật ký thử 30 ngày.

## Bài học hôm nay
- Góp ý artifact Khanh chưa «gửi cho Claude» (sent_by_user:false) không hiện ở read_comments; luôn dùng read_all_comments và liệt kê ngay các luồng chưa gửi.

## Chốt 07:20 Calgary
- OPSLOG dừng: claude/opslog-0612-0320df fdeadf9b (máy chủ: ops_events, dọn 30/90 ngày, lỗi /s/, API admin) + a78c4475 (màn /v3/admin/ops + bàn giao review-06-12/handoff-opslog-06-12.md). Chưa gộp main.
- Đổi gói: claude/tiersplit-0612 365fe132 (Dashboard thống kê chỉ Premium, công tắc TIER_PREMIUM_DASHBOARD; liên MG Free nhận không giới hạn, đăng 3 lần trọn đời). Chưa gộp, cần tầng 2. Tệp bàn giao riêng chưa có lúc ghi.
- LANDING4 dừng (e90c25e3).
- Đổi gói đã báo (bàn giao trong nhánh: review-06-12/handoff-tiersplit-06-12.md). Còn mở cho Khanh: /matchstats + số ở màn Hồ sơ có tính là thống kê Premium không; câu thẻ gói trong app (db/brokers.py) «Được báo khách mới trước (vài giây)» nên đổi theo landing; câu landing/Hỏi đáp/Điều khoản theo gói mới (agent liệt kê). 2 test acceptance/redesign/test_redesign_r2b2.py đỏ, chưa đối chứng main.
