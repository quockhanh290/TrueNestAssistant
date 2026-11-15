# Kế hoạch: tiện ích tự điền + điểm nổi bật đúng nghĩa + tin nhiều căn/giá

Ngày 14/11/2026. Khanh quyết: LÊN KẾ HOẠCH NGAY, TRIỂN KHAI SAU KHI BOT CHUYỂN LÊN VPS. Luồng môi giới vẫn đóng băng đến lúc đó. Chưa có dòng code nào bị sửa.

## 1. Định nghĩa (Khanh chốt 14/11)
- **Tiện ích** (`amenities`, nhãn "Tiện ích"): mã cố định trong `data/listing_aliases.json`, 18 mã (hồ bơi, gym, thang máy, bãi xe, bảo vệ, ban công, bồn tắm, máy giặt...). 0,5 điểm/mục, tối đa 10, có cảnh báo chống khai gian.
- **Điểm nổi bật** (`highlights`, nhãn "Điểm nổi bật"): điểm bán hàng NGOÀI các ô riêng và ngoài tiện ích. Ví dụ view cầu Rồng, phí quản lý + internet đã gồm, mới renovate, yên tĩnh, gần biển. Không lặp một ô riêng.

## 2. Số đo gốc (so sánh trước/sau, tất cả đo 14/11, scratchpad hl_*.py, tg_*.py, measure_*.py)
Kho: 300 tin RID (scripts/e2e/fixtures/rid_texts.json, 166 en) và 1.936 bài Telegram sau bỏ trùng (D:\RentInDanang\DanangRental\rental-leads\hidden_files\telegram-grouped-recollect\, 1.912 en).
- Tiện ích tự điền từ bài dán: 0 tầng điền (đọc code; machine_features chỉ test gọi). Bảng alias bắt ≥98% các loại phổ biến (đo theo bộ từ của agent, có phần tự khớp).
- parse_highlights: 37 nhãn; Telegram 127 nhãn, 127 là tiện ích, 0 đúng nghĩa; RID 88 nhãn, 44% đúng nghĩa. Bài có điểm bán hàng mà parser bỏ sót: Telegram 95%, RID ~80%.
- view: 44% bài Telegram tiếng Anh không nguồn nào bắt.
- Nhiều giá: RID 11/300 bắn cảnh báo + 7 tin nhiều loại không bắn; Telegram 10/1936, 3 bài sót vì cách viết "milions"; 1 bài trộn 1BR/2BR lệch căn.

## 3. Việc A: tiện ích tự điền từ bài dán
Mục tiêu: bài dán/forward có "swimming pool", "bồn tắm", "elevator" thì trường `amenities` có mã tương ứng, môi giới thấy và sửa được.
1. Nối `listing_codes.match_field("amenities")` (bảng alias) vào đường nhận tin, một chốt duy nhất (một hàm dùng chung cho bot và web, luật "Bot = mini app").
2. Chặn dương tính giả: "no gym", "gym nearby", "pool view" (view chứ không phải hồ bơi), "security deposit" (cọc, không phải bảo vệ; ~4,5% theo ghi chép NORM 19/10). Có danh sách phủ định/ngữ cảnh và bài kiểm riêng.
3. Điểm: **KHANH CHỐT 14/11: tiện ích tự điền TÍNH ĐIỂM NGAY** (không chờ môi giới xác nhận). Hệ quả phải thiết kế: (a) tiện ích sai tự điền không được bị coi là "khai gian" của môi giới; (b) môi giới gỡ một tiện ích tự điền sai thì mất điểm đó mà không bị trừ uy tín; (c) vì điểm cộng ngay nên ngưỡng dương tính giả càng phải chặt (xem điều kiện hoàn thành). Chi tiết (a)(b) Opus chốt trong đặc tả, hỏi Khanh bằng popup nếu đụng luật điểm đã duyệt.
4. Mã còn thiếu: view (44% sót), thú cưng/nội thất đã có trường riêng nên không nhân đôi.
Hoàn thành khi: đo trên bộ giữ riêng, độ phủ ≥ 90% mỗi mã phổ biến VÀ dương tính giả ≤ 2% tin có chữ gây nhầm (số ngưỡng phải đặt trước khi đo, đổi thì ghi lý do).

## 4. Việc B: điểm nổi bật đúng nghĩa
1. Bỏ khỏi parse_highlights 10 nhãn tiện ích + 6 nhãn view (chuyển sang A và ô view); giữ 20 nhãn đúng nghĩa; thêm kiểu điểm bán hàng thật (đo 14/11, regex chưa kiểm chính xác): sáng/thoáng, gần biển/landmark, phí/dịch vụ đã gồm, yên tĩnh, mới/renovate, vào ở ngay, tầng cao/góc, hợp đồng linh hoạt.
2. Văn bản tự do ("đã gồm phí quản lý + internet") không phủ hết bằng bảng cố định → AI đọc bài rút điểm nổi bật, dịch MỘT lần rồi lưu (đường db/translations.py đã có cho dòng môi giới gõ tay). Trần chi phí AI theo quyết định bảo mật 10/11 (MG 100/ngày, tổng 5 USD/ngày); chạm trần thì lùi về parser.
3. Dịch: 37 nhãn × 4 ngôn ngữ = 148 mục đang có; thêm ~10 nhãn mới = 40 mục (en/ko/zh/ru).
4. Trần hiển thị: tin Telegram nhiều tiện ích/điểm nổi bật cùng lúc → đặt thứ tự ưu tiên và trần số dòng (chưa kiểm hiện có trần không).
5. Bộ lọc "lặp ô riêng" (db/listing_rules.py:1044-1080) hiện chỉ báo, chỉ chạy lúc gõ tay, không đọc tiện ích/view: mở rộng cho cả đường tự rút.
6. db/matching.py:632 dùng highlights để khớp khách: đổi nguồn highlights thì khớp đổi. Cần bài kiểm so khớp trước/sau trên cùng bộ tin.
Hoàn thành khi: 0 nhãn tiện ích còn trong highlights; điểm bán hàng đúng nghĩa được bắt trên bộ giữ riêng ≥ ngưỡng đặt trước; khớp khách không đổi ngoài chủ ý.

## 5. Việc C: tin nhiều căn / nhiều giá (việc rẻ, tách riêng)
1. rent_amounts đọc cả "milions/millions/mil" (Telegram bỏ sót 3 bài).
2. Cảnh báo nói rõ: "bài có nhiều giá: theo kỳ hạn, theo loại căn hay theo quốc tịch khách?" (RID 6/11 cảnh báo thực ra 1 căn).
3. Bảng giá theo loại ("Studio <10M | 1BR 8-20M") làm giá bỏ trống: hỏi môi giới thay vì để trống.
4. Lỗi giá thuê xe máy thắng giá căn hộ (1/300): sửa luật chọn giá.
KHÔNG làm trong đợt này: tách một tin thành nhiều căn (đụng luật 31/10 "một tin là một căn"; Telegram chỉ có 10/1.936 bài nhiều giá, RID 11/300).

## 6. Quy trình (đã chốt trong CLAUDE.md và ghi nhớ)
- Opus viết đặc tả + bài kiểm nghiệm thu TRƯỚC; Sonnet code; kiểm chạy qua pytest. Không để người code viết bài kiểm chấm của chính nó.
- **Bộ giữ riêng:** TÁCH NGAY một bộ bài chưa dùng để chỉnh mẫu (ví dụ 300 bài Telegram + 100 RID theo seed cố định, lưu danh sách id, chưa được đọc khi chỉnh mẫu). Các bộ đã dùng đo 14/11 (tg_sample.json, rid_texts.json) coi là bộ ĐÃ DÙNG. Chạy 3 lần vì AI không tất định (luật 31/10).
- Bài kiểm dùng tin thật từ RID/Telegram, không tin bịa (luật 11/11). Tin có số điện thoại chỉ dùng nội bộ, che số trước khi đưa vào bài kiểm trong repo.
- Mỗi việc A, B, C một nhánh, một commit chủ đề; danh sách tệp tường minh.

## 7. Thứ tự và điều kiện bắt đầu
- ĐIỀU KIỆN: bot đã chuyển lên VPS (xem project-todo-vps-13-11) và đo xong trên VPS. Không bắt đầu trước.
- Thứ tự: tách bộ giữ riêng và đặt ngưỡng → C (rẻ, ít rủi ro) → A → B. Đo lại sau mỗi việc bằng cùng script (scratchpad), so với mục 2.
- Đã chốt 14/11 (Khanh): tiện ích tự điền tính điểm ngay; việc B CẦN AI (AI rút điểm nổi bật + dịch một lần, bảng cố định không đủ); ngôn ngữ tin môi giới chủ yếu TIẾNG ANH và TIẾNG VIỆT, nên bộ giữ riêng chia theo hai ngôn ngữ này (cỡ mẫu tiếng Việt phải đủ lớn: kho Telegram chỉ 24 bài tiếng Việt, phải lấy thêm từ RID, 134 tin, và từ bài thật môi giới dán sau đợt thử). Các ngôn ngữ khác (ko/zh/ru) chỉ cần ở khâu dịch lúc gửi khách.
- Còn mở: chi tiết (a)(b) ở mục 3.3; ngân sách AI của B so với trần 10/11 (đo số lần gọi mỗi bài); tỷ lệ en/vi thật chờ số từ bot thật.

## 8. Rủi ro đã biết
- Điểm uy tín: tiện ích sai làm môi giới bị trừ điểm vì "khai gian".
- Telegram bị phình vì một chủ đăng nhiều lần cùng khuôn; không suy ra cả thị trường.
- 792 bài bị coi là trùng (29%) chưa xem có bài đăng lại với giá khác.

## Ghi chú 15/11 (phiên VPS)
- Khôi phục từ sao lưu `D:/TrueNest/backups/git-cleanup-2026-11-14/untracked/zen-chatelet-3a1699/` (tệp chưa commit, worktree zen đã xoá 14/11).
- Điều kiện "bot lên VPS" đã đạt ở bản thử: staging chạy main mới nhất trên VPS. Bản thật chưa chuyển (chờ tên miền, khoá sao lưu, giờ chuyển).
- Sau gộp package 15/11: `listing_codes` nằm ở `listings/listing_codes.py`; `db/listing_rules.py`, `db/matching.py`, `db/translations.py` giữ nguyên. Số dòng ghi trong kế hoạch có thể lệch, đọc lại trước khi sửa.
- Quy trình sửa → bản thử: CLAUDE.md mục "Quy trình sửa code → bản thử VPS".
