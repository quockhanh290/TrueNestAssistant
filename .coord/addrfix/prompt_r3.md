Điều phối đã sửa lỗi test dòng 62 (so chữ thường: bits.count(district.lower())) — đúng như bạn báo. Đây là sửa của điều phối, bạn vẫn không được sửa test. Làm tiếp: test_reader_keeps_the_written_old_ward còn đỏ; hoàn tất rồi chạy bộ kiểm cuối.

TIẾP TỤC VIỆC DỞ (lần trước dừng vì hết hạn mức). Cây đã có thay đổi của bạn: xem git status / git diff trước, KHÔNG làm lại từ đầu, không xoá việc đã làm. Chạy test để biết còn đỏ gì rồi hoàn tất theo đề bài gốc dưới đây.

Đọc D:\TrueNest\codex_rules.md trước và tuân thủ (R21 không sửa test chấp nhận; R25; R26).

Cây: D:\TrueNest\TrueNestADR (detached main 0e20c18). Chỉ sửa trong cây này. Không sửa feat_intake.py, parser.py, db/listing_supplements.py, db/paste_drafts.py, translate.py (lượt khác đang sửa); nếu buộc phải, dừng và ghi lý do vào D:\TrueNest\TrueNestAssistant\.coord\addrfix\deferred.md.

Việc: làm XANH tests/acceptance/addrfix/test_addrfix.py (12 đỏ, 5 xanh) theo D:\TrueNest\TrueNestAssistant\.coord\addrfix\rootcause.md (quyết định B 04/11: giữ ward phường mới, lưu ward_written = tên phường người viết khi khác, thẻ hiện "Đường, Phường mới (Phường cũ)", không bao giờ lặp tên liền nhau; bài đăng post_template không lặp). Luật dựng chuỗi địa chỉ đặt trong MỘT hàm dùng chung cho thẻ bot, bài đăng và web nếu web có dựng tương tự (webapp/share.py đã đúng — đừng làm đổi hành vi của nó, chỉ cho dùng chung nếu khớp). Ghép (matching) vẫn theo phường mới.

Trước khi nộp: pytest -q tests/acceptance/addrfix, tests/acceptance/concur (nếu có), và mọi tệp test nhắc tệp bạn đã sửa (grep -l). Ghi số đỏ/xanh thật ở cuối. Không commit.
