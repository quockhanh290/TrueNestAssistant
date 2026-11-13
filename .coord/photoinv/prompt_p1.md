Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây: D:\TrueNest\TrueNestPHI (detached tại f8cceb4 = main, đã có PHOTOINV-2). Đặc tả: D:\TrueNest\TrueNestAssistant\.coord\photoinv\spec.md — đọc toàn bộ, chú ý mục 9 (tệp của lượt PHOTOINV-1) và các mục "Quyết định Khanh".

Việc: lượt PHOTOINV-1 — làm cho xanh tests/acceptance/photoinv/test_photoinv_receipt.py, test_photoinv_web.py, test_photoinv_dupnotice.py (KHÔNG sửa, đổi tên, skip hay xfail các test đó; nếu một test có vẻ sai so với đặc tả thì DỪNG và ghi lý do trong báo cáo, không tự sửa test). Ý chính: ảnh được tải + băm + lưu kho ngay khi bot nhận (kể cả nháp), không chờ bấm Lưu; mini app môi giới hiện tạm ảnh Telegram qua máy chủ cho tới khi ảnh vào kho xong; báo trùng theo đặc tả.
Tệp được sửa: feat_intake.py, write_core.py, feat_listings.py, photos.py (hoặc tệp mới photo_store.py), webapp/api.py, webapp/server.py. KHÔNG sửa webapp/static/v2/*, renter_*.py, webapp/api_renter.py, share.py. Giữ nguyên hành vi PHOTOINV-2 vừa commit (test_photoinv2_* phải vẫn xanh). Không gọi mạng thật, không đọc token thật.

Kiểm trước khi nộp:
1. tests/acceptance/photoinv xanh hết.
2. R26: chạy mọi test nhắc tới các tệp đã sửa bằng một lệnh `python -m pytest <danh sách> -n 12 -q -p no:cacheprovider` (KHÔNG chạy từng lô nối tiếp).
3. Test nào đỏ ở bước 2 thì chạy lại riêng tệp đó cả ở cây này và ở bản sao main f8cceb4 trong C:\tmp (máy tải nặng làm vài test UI đỏ giả); chỉ báo test đỏ ở cây này mà xanh ở main.
Không chạy pregate. Không commit. Báo cáo tiếng Việt ≤ 30 dòng: tệp đã sửa, số đạt/trượt, trượt mới.
