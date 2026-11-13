# RAWDESC — mô tả căn lấy từ tin gốc (Khanh duyệt 07/11 ~22:00 Calgary)

## Hiện trạng (đã xác minh bằng đọc code, Sonnet 07/11)
- Nhận tin (forward/dán/album) KHÔNG điền parsed.description; tin gốc chỉ ở raw_text (feat_intake.py ~2106; parser.py không có trường description; feat_intake.py 3380, 3589 loại description).
- Khách (/s/, bài đăng mọi ngôn ngữ, dịch AI) chỉ đọc parsed.description (webapp/share.py 254, 612; post_template.py 277; db/translations.py 33).
- Nút "Lấy từ bài đăng" chỉ lấy chữ tự gõ thêm trong bài đăng đã lưu (db/listing_rules.py 1041; db/post_build.py extract_free_text) → gần như luôn rỗng.
- Bot "Mô tả hiện tại" lùi về raw_text khi description rỗng (feat_listings.py 1016-1020), app thì không → lệch.
- DB thật 07/11: 12/23 căn mô tả trống, 7 trong đó raw_text > 200 ký tự.

## Quyết định
1. Lúc tạo căn từ tin nhận (mọi cửa), nếu parsed.description rỗng: điền = mô tả lọc từ raw_text. Môi giới sửa tay được; bản sửa tay không bị ghi đè lại.
2. Lọc: bỏ dòng giá (đã có ô giá), dòng liên hệ (SĐT mọi dạng, Zalo/WhatsApp/Telegram/@tên, link liên hệ), dòng nhãn rỗng; giữ dòng mô tả, tiện ích, vị trí. Một hàm dùng chung bot = web.
3. Bỏ nút "Lấy từ bài đăng" (app Sửa căn + bot) và nút "Dùng làm mô tả căn" ở màn bài đăng (bot + app) → thay bằng một nút "Lấy lại từ tin gốc" ở ô Mô tả (hiện khi raw_text lọc ra có chữ; hỏi lại trước khi thay chữ đang có).
4. Bot "Mô tả hiện tại" chỉ đọc parsed.description (bỏ lùi về raw_text).

## SỬA 07/11 ~22:10 (Khanh hỏi "vậy môi giới dùng tạo bài đăng làm gì")
Chép gần nguyên tin gốc làm bài đăng nói hai lần (tiêu đề/địa chỉ/PN lặp, lẫn tiếng Anh). Mô tả CHỈ giữ phần tin gốc mà dòng bot dựng chưa nói. Khanh chọn đo thử 50 tin trước (Sonnet, chỉ đọc, C:/tmp/rid_testdb/rid_test.db) rồi mới chốt lọc bằng luật hay AI. Chưa code.

## Cổng
- Quét mù trên tin thật (bộ 3000 bài RID dùng ở SMALLFIX1): 0 SĐT/Zalo/@tên lọt vào mô tả; Sonnet chấm mẫu 50 bài: không mất dòng mô tả có ích.
- Đo chi phí dịch AI tăng thêm (mỗi căn có mô tả → bài ngoại ngữ gọi dịch).
- Test chấp nhận viết trước (Opus), có đột biến.

## Chưa quyết (hỏi Khanh khi tới)
- Tin gốc tiếng Anh → mô tả tiếng Anh chèn vào bài đăng tiếng Việt: có dịch sang vi không.
- Điền bù cho căn cũ đang trống hay chỉ qua nút.

## Tệp (dự kiến)
feat_intake.py (SAU KHI C1a merge — C1a đang sửa), db/listing_rules.py, webapp/api.py (dùng lại route description-preview, không đụng server.py/api2.js), pages-forms.js, feat_listings.py, feat_write.py, pages-more.js (phiên khách ADMINCFG có thể đụng — hỏi trước). Tránh tệp HUBMAP: pages-hub.js, pages-listings.js, ui2.js, app2.css, share.py.

## CHỐT 07/11 ~22:25 (Khanh): AI viết cho MỌI căn, tiếng Việt
Đo 50 tin (luật dòng, Sonnet tự chấm): sạch 30, lặp 14, mất nhầm 4, rỗng 1, rác 1, lộ liên hệ 0 (điều phối quét lại độc lập: 0). ~43/50 tin gốc tiếng Anh. Kết quả: scratchpad rawdesc/measure-50.md + filt.py (phiên 04ff8e6a).
- AI đọc tin gốc + trường đã đọc, viết 1–3 câu đặc điểm riêng TIẾNG VIỆT, không lặp ô có sẵn, không tên/SĐT; sau đó luật cứng chặn liên hệ (dùng luật trong filt.py); môi giới sửa được, sửa tay không bị ghi đè.
- Cổng: bộ tin giữ riêng (chưa dùng chỉnh prompt), chạy 3 lần, 0 lộ, Sonnet chấm mù không mất đặc điểm; đo chi phí trước khi bật.
- Luật cần thêm: tên người ("Mr Nhan"), câu mời liên hệ bằng chữ ("message PT to arrange a viewing").
