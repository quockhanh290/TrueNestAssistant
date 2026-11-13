# Bàn giao luồng môi giới — 10/11/2026 (tối, giờ Calgary)

Mốc Prod: main có a9fccec (HOASON2) + 73e7a70 (AUDIT5b); main hiện 3cdf7d6 (thêm commit phiên khách). Health ok.

## Nhánh tích hợp integ10 (worktree D:\TrueNest\TrueNestINTEG), chưa merge
Cherry-pick không xung đột lên 3cdf7d6: CONCFIX (f457748, c60c480) · E2EG (af58ec0) · PWUI (57741ba) · UIFIX5 (7ab48f8).
- Đang chạy: C:\tmp\conc100\integ_check.sh → integ_check.log (e2e --all mong 165 ĐẠT, lint, bộ đầy đủ -n 8). Có INTEGDONE là xong.
- Xanh → `git -C D:/TrueNest/TrueNestAssistant merge --ff-only integ10` (main phải chưa đi tiếp; nếu đi thì rebase integ10), `.\start-all.ps1`, health. WAL bật ở Prod khi bot khởi động.

## Cổng tải CONCFIX (integ10, máy rảnh, C:\tmp\conc100\ig_*.json)
| n | ack p95 | done p95 | kết quả |
|---|---|---|---|
| 10 | 0,47 | 4,59 | ĐẠT |
| 50 | 0,48 | 4,88 | ĐẠT (trước 2,32/10,0) |
| 100 ×2 | 3,80 / 4,38 | 10,77 / 10,47 | trượt (cổng 10 s) |
Nút cổ chai: 2.493 lần gọi Telegram/61 s ≈ 41/s > ~30/s. SQLite commit tổng 0,3 s. → bước (e) đang làm: worktree TrueNestCONCE nhánh conce (từ integ10), tim/"đang gõ" chỉ gửi khi bộ giới hạn còn ≥10/30. Xong thì đo lại: `bash C:/tmp/conc100/run_gate_integ.sh` (sửa đường dẫn sang TrueNestCONCE) lúc máy rảnh.

## Đang chạy khác
- GEOSEG vòng 0 (Opus): worktree TrueNestGEOSEG nhánh geoseg — spec .coord/geoseg/spec.md + tests/acceptance/geoseg. Khanh duyệt: đường ≥2 quận không phường/toà → để trống quận + hỏi MG; bảng tĩnh từ ranh giới OSM lịch sử (ODbL); phía khách cùng hàm; ca golden đổi liệt kê để Khanh duyệt; gộp Mỹ An. Sau vòng 0 → Sonnet code.

## Cập nhật cuối phiên
- main đã đi tiếp (16442a6, phiên khách) → rebase integ10 trước ff-merge.
- e2e trên integ10: catalogue 165, lint PASS; bộ đầy đủ đang chạy (C:\tmp\conc100\integ_check.log, chờ INTEGDONE).
- CONCE f67c83d (tim/"đang gõ" ≥10/30 chỗ, hàm chung send_soft_signal) — đo cổng 100 người sau khi máy rảnh; ƯỚC LƯỢNG chỉ giảm ~41→32 lần/s, có thể vẫn trượt → hỏi Khanh bước 4 lộ trình (bớt tin mỗi thao tác).
- GEOSEG: spec r3 8818ad9 (tải đủ hình dạng, C:\tmp\geo\ways.json; 195 đường ≥2 quận, 12 giữ do áp đảo, 183 để trống, tối đa 565 tin hỏi lại; Mỹ An 7/5 → NHS). Khanh chốt sàn ≥2 điểm/đoạn. Sonnet đang code trên nhánh geoseg; phải nộp asked-count.md + golden-diff.md + chứng minh golden guard đỏ được (lần trước tệp kết quả rỗng). Sau đó Khanh duyệt ca golden + dòng test_street_shadows_area.py phải đổi.
- Ảnh UIFIX5: chấm độc lập 11/13 lỗi HẾT + bảng sửa giá đạt (tự xem). Còn chụp: welcome-loading, profile-notif (L14), deals/:id, bảng sửa giá có bàn phím (C:\tmp\audit5\shoot6.py).
- Khanh giao làm sau: ảnh chat bot↔MG theo trường hợp; soát menu bot. Phiên bảo mật riêng: .coord/security/BRIEF-2026-11-10.md (Khanh tự mở).

## GEOSEG — Khanh quyết 10/11: KHÔNG merge luật đường
- Code xong 43f78da (nhánh geoseg, worktree TrueNestGEOSEG): test chấp nhận 55 passed, 6 đột biến đỏ. Đo độc lập 8.076 tin Nhà Tốt (C:\tmp\geo\audit\): đúng 4684→4692, sai 248→240, trống 3144 không đổi; 59 đúng→trống, trống→có đúng 70/84 (83%); Mỹ An 7 sai 1→2. Lợi ≈ 0 → không merge.
- LƯỢT GEOSEG-LITE (chưa giao): tách từ 43f78da chỉ 2 phần: (1) listing_ai không đọc "Hóa Sơn" thành Hòa Sơn → Hòa Vang khi AI trả quận rỗng; (2) nút gợi ý quận khi bot/web hỏi lại quận, cho MỌI tin thiếu quận (3.144/8.076 tin Nhà Tốt trống): đường biết quận → các quận đó, không biết → 7 quận; một hàm chung bot=web (district_options trong db/listing_rules.py, callback editval:...:district:<mã>, chip tn-chip ở pages-forms.js, ngoại lệ feat_listings.edit_value_cb cho tin nháp — soát lại). Giữ data/street_segments.json + scripts/geo/build_street_segments.py ở nhánh geoseg để dùng sau; KHÔNG nối vào locations.py.
- Nhánh geoseg giữ lại (đừng xoá) tới khi GEOSEG-LITE lấy xong phần cần.

## ĐÃ LÊN PROD (11/11): integ10 rebase lên 16442a6 → main 33184bf; kiểm lại nhóm từng đỏ 343 passed 2 xfailed; start-all, health ok, journal_mode=wal. Còn: cổng CONCE 100 người (máy rảnh), FIXPACK3 (545fba1+0dcffd6) chưa merge, GEOSEG-LITE chưa giao. 5 test pwui "3 căn quá 60 ngày" đỏ 1 lần rồi xanh (căn biên 59 ngày?) chưa rõ gốc.
- Khanh hỏi 11/11: khối bo góc ở đáy màn Hồ sơ trên iPhone (Telegram iOS giao diện mới). Đọc mã: trang /profile hết ở dòng Hướng dẫn, không nút đáy, nút gốc ẩn, setBottomBarColor = --c-bg → chưa thấy mã mình vẽ; Khanh xác nhận BotFather cũng có → của Telegram (kính mờ iOS), API không có lệnh ẩn; chỉ giữ dòng cuối không bị đè.

## Việc nhỏ đã biết
- Màn Chào mừng khi MG đã đăng ký hiện "Không tìm thấy mục này" (pages-hub.js /welcome cố ý trả 404) → nên chuyển về trang chính.
- L14: nhãn tin `notify_trial` đổi trên web ("Lượt thử và hạn gói"), bên bot (db/core.py) chưa đổi → bot≠web, cần lượt nhỏ.
- PWUI: flake ERR_NO_BUFFER_SPACE không tái hiện khi chạy riêng nhóm Playwright → bản thử lại chưa chứng minh; flake chạm-đổi-ngôn-ngữ tplen2 / multi_ui dưới tải cần lượt riêng.
- sqlite op_errors "duplicate column name: velocity_flag" trong concur_load (migrate chạy lặp, vô hại nhưng nên dọn).
- e2e /s/ ko/zh/ru (sau E2EG).
- Khanh: thử máy thật theo .coord/testplan/device-checklist-2026-11-10.md; bật DESC_AI; mời ≤5 MG.

## Dọn
Worktree đã xong việc, xoá sau merge: TrueNestUIFIX5, TrueNestCONCFIX, TrueNestE2EG, TrueNestPWUI (+ nhánh). KHÔNG xoá SFIX (phiên khách).
