Hoàn tất A1/A2/A4, không code A3, không sửa test, không commit.
Tệp sản phẩm sửa: db/renter.py, feat_renter.py, renter_debrief.py, renter_offers.py, renter_rules.py, renter_schedule.py.
Tệp web sửa: api2.js, index.html, debrief.css, pages-contacts.js, pages-debrief.js, pages-schedule.js.
A1 — webapp/static/v2/index.html:22,48-86: script lỗi không có retry/màn dự phòng; nay thử tối đa 3 lượt, chờ 500/1500 ms, giữ thứ tự, luôn có skeleton hoặc màn `data-load-error`.
A2 — webapp/static/v2/api2.js:286-291 từng chọn chữ theo ngôn ngữ Telegram; renter_rules.py:27 dùng chung ngôn ngữ yêu cầu gần nhất cho bot/web, hỗ trợ sqlite3.Row.
A2 — index.html:82 xóa chữ tải trước khi mount; debrief.css:4 không viết hoa tên riêng làm rò nhận diện tiếng Việt trên trang Anh.
A4 — renter_schedule.py:86,305 từng dùng fallback “Căn đã chọn”; renter_offers.py:190 là helper tên căn chung, theo ngôn ngữ và giữ compatibility tiếng Việt.
Tầng domain đổi/thêm: get_latest_request, preferred_language, safe_title, contacts_page, schedule_page, page/offer builders; tầng UI chỉ nạp, đọc `lang` và render.
Test salefix: 20 đạt, 0 trượt.
Test cb3: 535 đạt, 0 trượt.
Test contactlog: 69 đạt, 0 trượt.
Test s9: 54 đạt, 0 trượt.
Test compare: 329 đạt, 0 trượt.
R26 một lệnh/55 tệp: 1712 đạt, 1 lỗi socket Windows 10053 sau khi server đã trả 401; tệp đó chạy riêng lại: 8 đạt, 0 trượt.
A3 nguyên nhân: write_core.py:146-154 chỉ lưu `telegram_file_id`; upload nền lỗi thì feat_intake.py:2412-2425 không gắn `web_url`; renter_offers.py:250-251 chỉ xuất ảnh có URL web.
A3(a) proxy có quyền: sửa webapp/server.py, webapp/api_renter.py, photos.py, listing_photos.py, renter_offers.py; không đổi schema, thêm cache đĩa.
A3(a) ảnh cũ: đọc file_id hiện có, gọi getFile bằng bot môi giới khi truy cập đầu tiên rồi cache; file_id hỏng trả ảnh-không-có.
A3(a) token: chỉ nằm trong lời gọi server→Telegram; URL khách phải là URL cùng origin với mã ảnh mờ, tuyệt đối không chứa token/file_id.
A3(b) tải lúc lưu: sửa write_core.py, feat_intake.py, feat_listings.py, photos.py, db/listings.py; không đổi schema, nhưng cần dung lượng blob/local và retry bền.
A3(b) ảnh cũ: chạy backfill file_id→blob→web_url; ảnh không tải được giữ file_id và trạng thái retry, không ghép sai thứ tự.
Đề xuất A3(b): kiến trúc hiện đã có cặp `telegram_file_id`/`web_url`, ảnh phục vụ nhanh và không phụ thuộc Telegram khi khách mở trang.
Hợp đồng acceptance A3: `homes[].thumb` và `home.photos[]` là chuỗi URL ảnh cùng origin; không quyền trả 404 để giấu sự tồn tại, thiếu/hết xác thực trả 401.
Pregate đầy đủ:
PASS C1 changed files: 17 tệp [0.20s]
PASS C2 per-file run: 277 đạt, 0 trượt [614.50s]
PASS C3 clean Git clone: 4 tệp salefix [32.67s]
PASS C4 runxfail [0.89s]
PASS C5 manual merge [0.05s]
PASS C6 fake asserts [0.08s]
SKIP C7 claims: no --claims [0.00s]
PASS C8 separation exit=0 [1.30s]
PASS C9 pronoun scanner diff [0.77s]