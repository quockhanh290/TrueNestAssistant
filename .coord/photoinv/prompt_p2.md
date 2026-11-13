Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây: D:\TrueNest\TrueNestPHI (detached tại 0750939; có sẵn test chấp nhận trong tests/acceptance/photoinv/, KHÔNG sửa, đổi tên, skip hay xfail các test đó). Đặc tả: D:\TrueNest\TrueNestAssistant\.coord\photoinv\spec.md — đọc toàn bộ, chú ý mục 9 và các mục "Quyết định Khanh 5/11".

Việc: lượt PHOTOINV-2 — chỉ làm cho xanh test_photoinv2_renter.py và test_photoinv2_r2.py:
- Ảnh Telegram tạm cho trang đề xuất khách thuê (link ký hạn 1 giờ, chỉ căn trong đề xuất của chính khách, kiểm ở máy chủ trước khi gọi Telegram; /s/ công khai không có).
- R2 làm kho chính khi R2_PHOTOS_ENABLED=1, thứ tự hiển thị R2 → /media local → ảnh tạm; ảnh mới vẫn ghi bản local dự phòng.
- scripts/push_photos_r2.py theo spec (chạy khô mặc định, --apply sao lưu DB trước, giữ tệp local, R2 lỗi thì không đổi gì).
- start-all.ps1 bật R2_PHOTOS_ENABLED=1.
Chỉ sửa: renter_offers.py, api_renter.py, webapp/server.py, webapp/api.py, photos.py, scripts/push_photos_r2.py (mới), start-all.ps1. KHÔNG sửa feat_intake.py, bot.py, webapp/static/v2/*, share.py, db/listing_supplements.py, db/paste_drafts.py (lượt khác đang sửa). Không gọi mạng thật, không đọc token thật. Bản lượt PHOTOINV-1 (test_photoinv_receipt/web/dupnotice) để đỏ, không làm.

Máy đang chạy một bộ test lớn khác: chạy test với `-n 4` tối đa. Kiểm trước khi nộp: tests/acceptance/photoinv/test_photoinv2_*.py xanh hết; test nhắc tới các tệp đã sửa (R26) chạy `python -m pytest <danh sách> -n 4`; so với main 0750939 chỉ báo trượt MỚI. KHÔNG chạy pregate. Không commit.

Báo cáo tiếng Việt ≤ 30 dòng: tệp đã sửa, số đạt/trượt, trượt mới (nếu có).
