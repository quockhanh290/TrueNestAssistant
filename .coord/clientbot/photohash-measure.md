# Đo hiện trạng hash ảnh cho lượt mã ảnh (1/11/2026)
Chỉ đọc code (main TrueNestAssistant + TrueNestCB1 chỉ đọc). Không chạy gì, không mở .db.

## 1. Chỗ lưu ảnh và hash (đã xác minh bằng đọc code)
- Ảnh nằm trong cột `photos` (danh sách mục: id, telegram_file_id, web_url): listing_photos.py:53-125; db/listings.py:75-104 (tạo), 227-240 (sửa).
- Hash: hai cột JSON `photo_hashes` (dHash) và `photo_phashes` (pHash), khoá là URL web hoặc `telegram:<file_id>`: db/core.py:732-757; ghi bằng `add_photo_hash` db/listings.py:629-653.
- Thuật toán: photos.py:63 `compute_dhash` (xám, 9x8, so điểm kề, 64 bit); photos.py:125 `compute_phash` (xám, 32x32, DCT, trung vị 8x8, 64 bit). Tính trên bản đã qua `prepare_photo_bytes` (photos.py:324, chỉ nén lại khi cạnh dài > MAX_IMAGE_SIDE).
- Đường bot: feat_intake.py:1595 `_upload_photos_and_check_dups` -> photos.py:559 `upload_listing_photos` -> `upload_photo_sync` photos.py:469 (tải về từ Telegram bằng file_id, lưu `/media/` local trước, R2 chỉ làm đường lùi) -> `_store` feat_intake.py:1630-1640 gọi `db.add_photo_hash`. Gọi ở feat_intake.py:1260, 2379 và feat_listings.py:829. Mục bot giữ cả telegram_file_id lẫn web_url.
- Đường web: webapp/server.py:544-577 `_upload_photo` gọi `photos.store_photo_bytes` (photos.py:433, tính hash trước khi lưu R2 hoặc local) rồi trả `dhash/phash` trong JSON; HẾT. Không đâu gọi `add_photo_hash` trong webapp/ và write_core.py (grep 0 kết quả).
  - Tạo căn: webapp/api.py:758-765 chỉ nhận `photo_add_urls` (chuỗi URL) -> `submit_listing` write_core.py:29: không hash.
  - Sửa căn / thêm ảnh sau: webapp/api.py:653-657 chỉ `add_entry(web_url=url)`: không hash.
  - Bot thêm ảnh sau: write_core.py:146 `attach_photos` chỉ thêm file_id; hash đến từ feat_intake.py:1260/2379 (đã nêu), không nằm trong write_core.
  - Xoá ảnh: write_core.py:338-358 chỉ bỏ mục; hash của URL đã xoá vẫn nằm trong hai cột (không có code dọn) -> ảnh đã xoá vẫn có thể "khớp". Đọc code, chưa chạy.
- Tên tệp ảnh là uuid ngẫu nhiên (photos.py:415, 457), pages-forms.js chỉ giữ url + thumbnail: không suy hash từ tên.

## 2. Căn cũ không có hash: tải lại được không
- Căn web: có `web_url`. Nếu là https (R2) thì tải được; nếu là `/media/...` (local, khi `R2_PHOTOS_ENABLED` != 1, photos.py:39,460) thì `scripts/backfill_phash.py:29-36` dùng urllib với đường tương đối sẽ lỗi và đếm "failed" (đọc code, chưa chạy). Prod đang R2 hay local: chưa ai kiểm.
- Căn bot: có telegram_file_id, tải lại qua getFile cần token bot (photos.py:159-181); thời hạn file_id còn tải được: chưa ai kiểm. Bot nay lưu local `/media/`, hash đã có từ lúc đăng nếu tác vụ nền không hỏng.
- `scripts/backfill_phash.py`: chạy tay, chỉ ghi pHash (truyền dhash=None, dòng 93), bỏ qua mục không có web_url. Căn web cũ sẽ chỉ có pHash, không có dHash. Đã có test (tests/test_photosync_backfill_maintenance.py:94), chưa thử trên căn web thật.

## 3. Mức "giống ảnh" (đọc code)
- So gần giống, không so tuyệt đối: `find_photos_by_hash` db/listings.py:666-724, khoảng cách Hamming <= 5 trên 64 bit, dHash HOẶC pHash đạt là tính; quét toàn bảng `tg_listings`, không lọc môi giới (lọc "cùng môi giới" nằm ở nơi gọi feat_intake.py:1706; db/referral.py:23 dùng cùng ngưỡng 5 giữa người mời/được mời).
- Docstring tuyên bố pHash chịu được resize/nén lại (photos.py:132-134). Chưa có số đo.
- Ảnh qua Telegram nén lại còn trùng không: chưa ai kiểm (không có test tolerance; test hiện có chỉ kiểm lưu/backfill). Ảnh bot đã tải bản Telegram, ảnh web là bản gốc môi giới tải lên; hai nguồn cùng một căn chính là ca cần đo.
- Ngưỡng <= 5 dùng cho dedup cùng môi giới. Dùng giữa hai môi giới (rủi ro nhầm căn khác cùng toà, phòng giống nhau): chưa ai kiểm. Hash phản ánh cả ảnh mặt tiền/ảnh logo chung nên có thể trùng sai: thiếu bằng chứng.
- Hamming OR hai hash tăng khả năng nhầm hơn dùng một hash: thiếu bằng chứng.

## 4. Chỗ màn so sánh sẽ gọi
- D:\TrueNest\TrueNestCB1\renter_offers.py:128 `cheaper_by_vnd(listing)` trả `None` cố định ("điểm mở rộng cho lượt hash ảnh"). Chỉ nhận một căn, không nhận danh sách đối chiếu; lượt này đổi thân hàm (có thể cần thêm tham số hoặc tra DB bên trong).
- Gọi tại renter_offers.py:264 (`gap`), đưa ra `cheaper_by_vnd`, `cheaper_text`, `cheaper_short` (288-290); trang chỉ nhận chữ nếu có trong `_page_texts` (368-371, 429, 467). Câu đã khoá chữ cho 5 ngôn ngữ ở renter_text.py:378,413,445,474,503 (vi: "Có môi giới đang đăng giá thấp hơn {gap}; bạn có thể thương lượng.", ngắn: "Thương lượng giảm {gap}"). Hiện ở pages-offers.js:68,116,161,266.
- Test khoá: tests/acceptance/compare/test_compare_cheaper.py (CB1) ghi rõ "lượt khác chỉ thay thân hàm"; test đầu khẳng định hàm trả None ngay cả với căn song sinh -> lượt mã ảnh phải sửa test đó có chủ đích.

## 5. Tệp sẽ phải sửa (CB3 = trùng tệp CB3 đang sửa)
- photos.py (khả năng không đổi), webapp/server.py, webapp/api.py (tạo/sửa/thêm ảnh gửi kèm hash hoặc tính hash phía server), static/v2/pages-forms.js (giữ dhash/phash từ phản hồi tải lên): không trùng.
- write_core.py: CÓ TRÙNG CB3 (nếu thêm ghi hash khi submit/dọn hash khi xoá ảnh).
- db/listings.py (add_photo_hash, dọn hash), db/core.py nếu thêm cột/bảng khớp căn: không trùng. db/match.py, db/renter*.py: trùng nếu cần tra khoá căn-trùng.
- renter_offers.py (thân `cheaper_by_vnd`, đổi chữ ký): CÓ TRÙNG CB3. pages-offers.js, webapp/api_renter.py: chỉ đụng nếu đổi dữ liệu trả về; mặc định không cần (chữ đã khoá), nếu có thì TRÙNG CB3.
- scripts/backfill_phash.py (hỗ trợ `/media/`, ghi cả dHash): không trùng. Test mới + sửa test_compare_cheaper.py.

## 6. Câu cần chủ dự án quyết (tối đa 4)
1. Hai căn "cùng một căn thật" khi nào? Đề xuất: >= 2 ảnh khớp (Hamming <= 5) giữa hai môi giới khác nhau VÀ cùng toà/khu. Lý do: một ảnh khớp dễ nhầm do ảnh chung (mặt tiền, toà nhà); chưa ai đo.
2. Chỉ nói "rẻ hơn" khi chênh bao nhiêu? Đề xuất: chênh >= 3% và >= 200.000 đ/tháng, lấy giá thấp nhất trong nhóm trùng. Lý do: câu mời thương lượng, chênh vài chục nghìn sẽ gây phiền cho cả hai môi giới; quyết định cũ chưa có ngưỡng.
3. Căn cũ chưa có hash: chạy bù một lần trước khi mở tính năng, hay tính dần? Đề xuất: chạy bù một lần có `--limit`, mở tính năng sau khi đo tỷ lệ tải thất bại. Lý do: ảnh local `/media/` có thể tải lỗi (mục 2), cần biết trước.
4. Nhóm trùng có hiện cho môi giới thấy (căn của mình trùng người khác)? Đề xuất: không, chỉ khách thấy câu "rẻ hơn", không lộ tên môi giới kia. Lý do: tránh lộ kho căn giữa đối thủ; quyết định 31/10 chỉ nói màn khách.

## Chủ dự án sửa hướng 1/11
Đánh giá căn trùng làm ở back end lúc môi giới nhập tin; bot khách chỉ đọc kết quả. Câu 1 mục 6 không thuộc bot khách. Câu 2, 3, 4 đã chốt theo đề xuất. Xem memory project-compare-decisions-31-10.
