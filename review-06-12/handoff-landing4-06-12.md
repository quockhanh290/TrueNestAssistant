# Bàn giao landing 06/12 (phiên landing4 / landingcache) — chốt phiên

Main lúc chốt: 6d714414. Worktree đã dùng: C:\tmp\landingcache-0612 (nhánh claude/landingcache-0612; chỉ đẩy HEAD:main, nhánh trên GitHub cũ hơn main, không đẩy ép).
Deploy: `PYTHONIOENCODING=utf-8 python landing/deploy.py --target staging` (in «KET QUA: DAT»; thiếu biến này thì deploy.py chết ở dòng in cp1252 — lỗi chưa sửa).
Test landing: `python -m pytest tests/test_landing4.py tests/test_landing_page.py tests/test_landingprice.py -q --timeout 120` → 47 đạt. Câu chữ Khanh duyệt gom trong test_khanh_copy_edits_06_12.

## Đã lên truenest.vn (đã xác minh: đọc trang thật Việt + Anh, 390 + 1280, tràn ngang 0)
| Commit | Nội dung |
|---|---|
| fd3ddc21 | Bộ đệm landing: số cũ tối đa 60 s (đo lại 12 mục, chậm nhất 55,2 s) |
| 36a517b2 | Góp ý Khanh mục A (1–20), C (Điều khoản mục 08 «Kho tin cho thuê chung»), D (bản Anh); B «10 tin mỗi giờ» không làm |
| 02a4b399 | Thẻ trang MG cá nhân bỏ «Tính năng gói Premium.» |
| e7660a42 | Bước 1 bỏ «để bạn kiểm tra» |
| b4b7f416 | #mg-more bỏ nhãn nhóm «Quản lý nguồn nhà cho thuê» |
| 2b71ac61 | Điều khoản + Hỏi đáp: «Bản nháp · 03/12» → «Cập nhật · 06/12/2026» |
| a760e01f | Ghi chú * gói Miễn phí câu mới, nghiêng .72rem; Premium tô nổi |
| e5f125e7 | Bỏ khối «Phí giới thiệu khách»; link «Xem chi tiết quyền lợi…» vào cuối cả hai box |
| 13bc7adb | Premium: nhóm «Premium only» cuối danh sách (2 dòng tô nổi) |
| 9cae3fb0 | «Ưu tiên nhận khách từ hệ thống TrueNest so với gói Miễn phí» / «Priority over Free for renters from TrueNest» |
| 6d714414 | Trang khách thuê câu 1–6, 8, bỏ ghi chú #kh-feat; tiêu đề lớn trang MG giãn dòng .95 → 1.12 |

## Câu chữ chờ duyệt (chưa ai duyệt)
- Mọi bản Anh do phiên này dịch (36a517b2, 6d714414): ảnh `*-en-390.png`.
- Câu Bước 3 trang khách thuê (A7) — CHƯA đưa lên. Code: liên hệ khách (tên, SĐT hoặc @Telegram) chỉ tới MG khi MG xác nhận giờ (renter/renter_schedule.py:966 confirm, :1026–1066); giờ rảnh đi tới mọi MG có căn khách chọn (:459–486), khách không chọn MG, không xác nhận lịch. Câu duyệt «…các môi giới mà bạn quyết định sẽ làm việc cùng sau khi xác nhận lịch xem» sai vai. Đề xuất sát code: «…thông tin liên lạc của bạn chỉ được chia sẻ với môi giới đã xác nhận giờ xem với bạn.»
- «trang Môi giới cá nhân» (M hoa) còn ở hd.035, hd.037, dk.027 — danh sách chỉ nêu thẻ + bảng gói.
- Giá Premium trên trang Anh in kiểu Việt «149.000 ₫» (một số dùng chung hai tiếng) — có từ trước.

## Dở / treo
- B. Màn mẫu trang MG cá nhân (thẻ mkho): 6 lỗi theo /m/ thật — chưa làm.
- C. Thẻ liên MG (m5): thêm ảnh màn đăng yêu cầu (chụp thật), bản Anh 3 ảnh «Đề xuất nhận được», nút «Mini app» mở thẳng — chưa làm. Chụp 390 cho Khanh duyệt độ dài trước deploy.
- Cách làm B/C (đã đọc): thẻ `.dm[data-demo]`; kịch bản home-3.js (TN_DEMOS), ảnh home-1.js (TN_IMG → landing/static/img/*.webp, có bản -toi), màn vẽ home-4.js (LSCR). Ảnh thật chụp bằng ui/mock-landing-2026-11-29/v8/real_*.py (server DEV_MODE trên DB mẫu seed_demo ở thư mục tạm, Playwright 390x820); m5 = real_m5x.py.
- E. Bảng gói cách A + khối nổi bật theo artifact S9YYWECMJHgMFxEBaaVnev (#mg-plans) với chỉnh Khanh tối 06/12 (Free «Lịch xem, nhắc trước giờ xem, ghi giao dịch và hoa hồng» + «Báo ngay khi khách đặt lịch xem, bản tin việc mỗi sáng»; Free «Liên môi giới: nhận yêu cầu không giới hạn, đăng yêu cầu 3 lần»; Premium «Liên môi giới: đăng yêu cầu 3 lần → không giới hạn» + «Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng») — chưa làm. Ba câu liên MG/Dashboard chờ Khanh duyệt ảnh. Chỉ lên truenest.vn SAU khi nhánh claude/tiersplit-0612 lên staging; trước đó commit nhánh + chụp 390 sáng/tối Việt + Anh.
- Thẻ m5 hiện trạng: đã có chat bot + 4 màn mini app (3 ảnh thật chỉ tiếng Việt + 1 màn vẽ).

## Ảnh và số đo
- D:\TrueNest\TrueNestAssistant\review-06-12\landing4\admin-gate\ (BAO-CAO.md, run\, run2\ — đo bộ đệm)
- D:\TrueNest\TrueNestAssistant\review-06-12\landing4\gopy\ (BAO-CAO.md, do.json, ảnh 01–18: khối đã sửa, 12-m5-truoc-*, 13–16 bảng gói, 17-tieu-de-truoc/sau-*, 18-kh-*)
- Script cổng: gopy_gate.py, admin_watch.py, admin_change_timer.py, table2.py (bản sao trong admin-gate\).
